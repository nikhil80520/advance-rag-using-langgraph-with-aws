variable "aws_region" {
  description = "The AWS region for all services"
  type        = string
  default     = "us-east-1"
}

variable "aws_account_id" {
  description = "Your AWS Account ID (12-digit number)"
  type        = string
}

variable "app_name" {
  description = "Base name for all resources"
  type        = string
  default     = "enterprise-rag"
}

variable "bedrock_llm_model" {
  description = "Amazon Bedrock model ID for the reasoning LLM (Qwen3 32B)"
  type        = string
  default     = "qwen.qwen3-32b-v1:0"
}

variable "db_password" {
  description = "Postgres Password for RDS"
  type        = string
  sensitive   = true
}


variable "langsmith_api_key" {
  type      = string
  sensitive = true
}

variable "langsmith_project" {
  type    = string
  default = "rag_scale_test"
}

variable "vector_table" {
  description = "PostgreSQL table name used for pgvector embeddings"
  type        = string
  default     = "document_embeddings"
}

variable "logfire_token" {
  description = "Logfire observability token"
  type        = string
  sensitive   = true
  default     = "dummy-token"
}
