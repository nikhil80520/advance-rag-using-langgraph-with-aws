# ============================================================
# APP RUNNER SERVICES (replaces ECS Fargate + ALB)
# ============================================================
# App Runner manages:
#   - Container hosting (no cluster, no task definitions)
#   - Auto-scaling (including scale-to-zero)
#   - Built-in HTTPS endpoint (no ALB needed)
#   - Health checks
# We only need a VPC Connector so App Runner can reach
# the private RDS instance.
# ============================================================


# ── 1. VPC Connector — lets App Runner reach private RDS ─────────────────────
resource "aws_security_group" "apprunner_sg" {
  name   = "${var.app_name}-apprunner-sg"
  vpc_id = aws_vpc.rag_vpc.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "${var.app_name}-apprunner-sg" }
}

resource "aws_apprunner_vpc_connector" "main" {
  vpc_connector_name = "${var.app_name}-vpc-connector"
  subnets            = [aws_subnet.private_a.id, aws_subnet.private_b.id]
  security_groups    = [aws_security_group.apprunner_sg.id]

  tags = { Name = "${var.app_name}-vpc-connector" }
}


# ── 2. IAM Role — App Runner Access Role (pulls image from ECR) ──────────────
resource "aws_iam_role" "apprunner_access_role" {
  name = "${var.app_name}-apprunner-access-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "build.apprunner.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "apprunner_ecr_access" {
  role       = aws_iam_role.apprunner_access_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSAppRunnerServicePolicyForECRAccess"
}


# ── 3. IAM Role — App Runner Instance Role (app permissions at runtime) ───────
resource "aws_iam_role" "apprunner_instance_role" {
  name = "${var.app_name}-apprunner-instance-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "tasks.apprunner.amazonaws.com" }
    }]
  })
}

resource "aws_iam_policy" "apprunner_instance_policy" {
  name = "${var.app_name}-apprunner-instance-policy"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # S3 access — read/write raw and processed document buckets
        Effect = "Allow"
        Action = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListBucket"]
        Resource = [
          aws_s3_bucket.raw_data.arn,
          "${aws_s3_bucket.raw_data.arn}/*",
          aws_s3_bucket.processed_data.arn,
          "${aws_s3_bucket.processed_data.arn}/*"
        ]
      },
      {
        # Bedrock — embeddings (Titan v2) + LLM (Qwen3 32B)
        Effect = "Allow"
        Action = ["bedrock:InvokeModel"]
        Resource = [
          "arn:aws:bedrock:${var.aws_region}::foundation-model/amazon.titan-embed-text-v2:0",
          "arn:aws:bedrock:${var.aws_region}::foundation-model/${var.bedrock_llm_model}"
        ]
      },
      {
        # CloudWatch Logs — App Runner writes logs here automatically
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "apprunner_instance_policy" {
  role       = aws_iam_role.apprunner_instance_role.name
  policy_arn = aws_iam_policy.apprunner_instance_policy.arn
}


# ── 4. Backend App Runner Service (FastAPI) ───────────────────────────────────
resource "aws_apprunner_service" "backend" {
  service_name = "${var.app_name}-backend"

  source_configuration {
    authentication_configuration {
      access_role_arn = aws_iam_role.apprunner_access_role.arn
    }
    image_repository {
      image_identifier      = "${aws_ecr_repository.backend.repository_url}:latest"
      image_repository_type = "ECR"

      image_configuration {
        port = "8000"

        runtime_environment_variables = {
          AWS_REGION            = var.aws_region
          AWS_RAW_BUCKET        = aws_s3_bucket.raw_data.id
          AWS_PROCESSED_BUCKET  = aws_s3_bucket.processed_data.id
          BEDROCK_LLM_MODEL     = var.bedrock_llm_model
          VECTOR_TABLE          = var.vector_table
          DB_HOST               = aws_db_instance.postgres.address
          DB_PORT               = "5432"
          DB_USER               = "rag_admin"
          DB_PASS               = var.db_password
          DB_NAME               = "rag_memory"
          LOCAL_MODE            = "false"
          LANGSMITH_TRACING     = "true"
          LANGSMITH_API_KEY     = var.langsmith_api_key
          LANGSMITH_PROJECT     = var.langsmith_project
          LANGSMITH_ENDPOINT    = "https://api.smith.langchain.com"
        }
      }
    }
    auto_deployments_enabled = true   # redeploys automatically on new ECR push
  }

  instance_configuration {
    instance_role_arn = aws_iam_role.apprunner_instance_role.arn
    cpu               = "1024"   # 1 vCPU
    memory            = "2048"   # 2 GB
  }

  network_configuration {
    egress_configuration {
      egress_type       = "VPC"
      vpc_connector_arn = aws_apprunner_vpc_connector.main.arn
    }
  }

  health_check_configuration {
    protocol = "HTTP"
    path     = "/"
    interval = 10
  }

  tags = { Name = "${var.app_name}-backend" }
}


# ── 5. UI App Runner Service (Streamlit) ──────────────────────────────────────
resource "aws_apprunner_service" "ui" {
  service_name = "${var.app_name}-ui"

  source_configuration {
    authentication_configuration {
      access_role_arn = aws_iam_role.apprunner_access_role.arn
    }
    image_repository {
      image_identifier      = "${aws_ecr_repository.ui.repository_url}:latest"
      image_repository_type = "ECR"

      image_configuration {
        port = "8501"

        runtime_environment_variables = {
          # Points at the backend App Runner URL (HTTPS, no ALB needed)
          BACKEND_URL       = "https://${aws_apprunner_service.backend.service_url}"
          LANGSMITH_TRACING = "true"
          LANGSMITH_API_KEY = var.langsmith_api_key
          LANGSMITH_PROJECT = var.langsmith_project
          LANGSMITH_ENDPOINT = "https://api.smith.langchain.com"
        }
      }
    }
    auto_deployments_enabled = true
  }

  instance_configuration {
    instance_role_arn = aws_iam_role.apprunner_instance_role.arn
    cpu               = "512"    # 0.5 vCPU  — UI is lightweight
    memory            = "1024"   # 1 GB
  }

  network_configuration {
    egress_configuration {
      egress_type       = "VPC"
      vpc_connector_arn = aws_apprunner_vpc_connector.main.arn
    }
  }

  health_check_configuration {
    protocol = "HTTP"
    path     = "/"
    interval = 10
  }

  tags = { Name = "${var.app_name}-ui" }
}
