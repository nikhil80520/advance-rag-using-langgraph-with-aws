# --- AWS RDS POSTGRESQL + pgvector ---

resource "aws_db_subnet_group" "postgres" {
  name       = "${var.app_name}-db-subnet-group"
  subnet_ids = [aws_subnet.public_a.id, aws_subnet.public_b.id]

  tags = { Name = "${var.app_name} DB Subnet Group" }
}

resource "aws_security_group" "rds_sg" {
  name   = "${var.app_name}-rds-sg"
  vpc_id = aws_vpc.rag_vpc.id

  # Allow PostgreSQL traffic from everywhere for demo purposes
  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Custom RDS Parameter Group to enable pgvector extension.
# The 'rds.allowed_extensions' parameter must include 'vector' to allow
# CREATE EXTENSION IF NOT EXISTS vector; to run inside the DB.
resource "aws_db_parameter_group" "postgres_pgvector" {
  name        = "${var.app_name}-pgvector-params"
  family      = "postgres15"
  description = "Parameter group with pgvector enabled"

  parameter {
    name  = "rds.allowed_extensions"
    value = "vector"
  }
}

resource "aws_db_instance" "postgres" {
  identifier        = "${var.app_name}-db"
  engine            = "postgres"
  engine_version    = "15"

  # db.t3.medium or higher is recommended for pgvector IVFFlat index builds.
  # t3.micro works fine for development and small datasets.
  instance_class    = "db.t3.micro"
  allocated_storage = 20

  db_name  = "rag_memory"
  username = "rag_admin"
  password = var.db_password

  db_subnet_group_name   = aws_db_subnet_group.postgres.name
  vpc_security_group_ids = [aws_security_group.rds_sg.id]
  parameter_group_name   = aws_db_parameter_group.postgres_pgvector.name

  publicly_accessible = true   # Made true for local demo connections
  skip_final_snapshot = true   # Set to false for production!

  tags = { Name = "${var.app_name} Postgres + pgvector" }
}
