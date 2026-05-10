# --- AUTO-INGESTION (S3 Event + Lambda, replaces Eventarc + Cloud Run) ---

# 1. IAM Role for Lambda
resource "aws_iam_role" "lambda_ingestion_role" {
  name = "${var.app_name}-lambda-ingestion-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_policy" "lambda_ingestion_policy" {
  name = "${var.app_name}-lambda-ingestion-policy"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # Allow reading the raw file from S3 that triggered the event
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:ListBucket"]
        Resource = [
          aws_s3_bucket.raw_data.arn,
          "${aws_s3_bucket.raw_data.arn}/*"
        ]
      },
      {
        # Allow writing processed metadata to the processed bucket
        Effect   = "Allow"
        Action   = ["s3:PutObject"]
        Resource = ["${aws_s3_bucket.processed_data.arn}/*"]
      },
      {
        # Allow calling Bedrock Titan for embeddings
        Effect   = "Allow"
        Action   = ["bedrock:InvokeModel"]
        Resource = "arn:aws:bedrock:${var.aws_region}::foundation-model/amazon.titan-embed-text-v2:0"
      },
      {
        # Allow writing CloudWatch logs
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_ingestion_policy" {
  role       = aws_iam_role.lambda_ingestion_role.name
  policy_arn = aws_iam_policy.lambda_ingestion_policy.arn
}

resource "aws_iam_role_policy_attachment" "lambda_vpc_policy" {
  role       = aws_iam_role.lambda_ingestion_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# 2. CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "ingestion_lambda" {
  name              = "/aws/lambda/${var.app_name}-ingestion"
  retention_in_days = 7
}

# 3. Lambda Function — Container image from ECR (replaces Cloud Run Ingestion Service)
#    The ingestion Docker image runs app/ingestion/processor.py as a Lambda handler.
resource "aws_security_group" "lambda_sg" {
  name   = "${var.app_name}-lambda-sg"
  vpc_id = aws_vpc.rag_vpc.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_lambda_function" "ingestion" {
  function_name = "${var.app_name}-ingestion"
  role          = aws_iam_role.lambda_ingestion_role.arn
  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.ingestion.repository_url}:latest"
  timeout       = 900   # 15 minutes — max Lambda timeout, sufficient for large PDFs
  memory_size   = 2048  # 2 GB RAM

  vpc_config {
    subnet_ids         = [aws_subnet.private_a.id, aws_subnet.private_b.id]
    security_group_ids = [aws_security_group.lambda_sg.id]
  }

  environment {
    variables = {
      AWS_REGION           = var.aws_region
      AWS_RAW_BUCKET       = aws_s3_bucket.raw_data.id
      AWS_PROCESSED_BUCKET = aws_s3_bucket.processed_data.id
      VECTOR_TABLE         = var.vector_table
      DB_HOST              = aws_db_instance.postgres.endpoint
      DB_PORT              = "5432"
      DB_USER              = "rag_admin"
      DB_PASS              = var.db_password
      DB_NAME              = "rag_memory"
      LOGFIRE_TOKEN        = var.logfire_token
      LANGSMITH_API_KEY    = var.langsmith_api_key
      LANGSMITH_PROJECT    = var.langsmith_project
      LANGSMITH_TRACING    = "true"
      LANGSMITH_ENDPOINT   = "https://api.smith.langchain.com"
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.ingestion_lambda,
    aws_iam_role_policy_attachment.lambda_ingestion_policy,
  ]
}

# 4. Allow S3 to invoke Lambda (replaces Eventarc service agent permissions)
resource "aws_lambda_permission" "s3_trigger" {
  statement_id  = "AllowS3Invoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.ingestion.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.raw_data.arn
}

# 5. S3 Event Notification (replaces google_eventarc_trigger watching GCS)
#    Fires whenever a new object is created in the RAW bucket.
resource "aws_s3_bucket_notification" "raw_bucket_trigger" {
  bucket = aws_s3_bucket.raw_data.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.ingestion.arn
    events              = ["s3:ObjectCreated:*"]
  }

  depends_on = [aws_lambda_permission.s3_trigger]
}
