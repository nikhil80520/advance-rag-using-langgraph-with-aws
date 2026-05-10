output "backend_url" {
  description = "App Runner HTTPS URL for the Backend API"
  value       = "https://${aws_apprunner_service.backend.service_url}"
}

output "ui_url" {
  description = "App Runner HTTPS URL for the UI"
  value       = "https://${aws_apprunner_service.ui.service_url}"
}

output "db_endpoint" {
  description = "RDS PostgreSQL endpoint"
  value       = aws_db_instance.postgres.endpoint
}

output "ecr_backend_url" {
  description = "ECR URL for backend image"
  value       = aws_ecr_repository.backend.repository_url
}

output "ecr_ui_url" {
  description = "ECR URL for UI image"
  value       = aws_ecr_repository.ui.repository_url
}

output "ecr_ingestion_url" {
  description = "ECR URL for ingestion image"
  value       = aws_ecr_repository.ingestion.repository_url
}

output "raw_bucket_name" {
  description = "S3 raw data bucket name"
  value       = aws_s3_bucket.raw_data.id
}
