<#
.SYNOPSIS
Orchestrates the deployment of the Enterprise RAG application to AWS.
Handles the chicken-and-egg problem of Terraform needing ECR images by targeting ECR creation first.
#>

$ErrorActionPreference = "Stop"

# Ensure Terraform and AWS CLI are on the PATH in this session
$env:Path += ";$HOME\terraform"
$env:Path += ";$env:ProgramFiles\Amazon\AWSCLIV2"

Write-Host "===========================================================" -ForegroundColor Cyan
Write-Host "     Enterprise RAG - AWS Auto-Deployment Pipeline" -ForegroundColor Cyan
Write-Host "===========================================================" -ForegroundColor Cyan

# 1. Move to terraform directory and initialize
Write-Host "`n[1/6] Initializing Terraform..." -ForegroundColor Yellow
cd terraform
terraform init

# 2. Target ECR creation
Write-Host "`n[2/6] Provisioning ECR Registries..." -ForegroundColor Yellow
terraform apply -target "aws_ecr_repository.backend" -target "aws_ecr_repository.ui" -target "aws_ecr_repository.ingestion" -auto-approve

# 3. Retrieve ECR URLs from Terraform outputs
Write-Host "`n[3/6] Fetching ECR Configuration..." -ForegroundColor Yellow
$backend_repo = terraform output -raw ecr_backend_url
$ui_repo = terraform output -raw ecr_ui_url
$ingestion_repo = terraform output -raw ecr_ingestion_url

if (-not $backend_repo) {
    Write-Error "Failed to retrieve ECR repository URLs. Please check your terraform state."
    exit 1
}

# Extract registry URL and region
# Format: 123456789012.dkr.ecr.us-east-1.amazonaws.com/myapp-backend
$registry_url = ($backend_repo -split '/')[0]
$region = ($registry_url -split '\.')[3]

Write-Host "Registry: $registry_url" -ForegroundColor Green
Write-Host "Region: $region" -ForegroundColor Green

# 4. Authenticate Docker with AWS
Write-Host "`n[4/6] Authenticating Docker to AWS ECR..." -ForegroundColor Yellow
aws ecr get-login-password --region $region | docker login --username AWS --password-stdin $registry_url

# 5. Build and Push Docker Images
Write-Host "`n[5/6] Building and Pushing Docker Images..." -ForegroundColor Yellow
cd .. # Go back to project root to build

# Build Backend
Write-Host "Building Backend Image..." -ForegroundColor Magenta
docker build -t "$($backend_repo):latest" -f docker/backend.Dockerfile .
Write-Host "Pushing Backend Image..." -ForegroundColor Magenta
docker push "$($backend_repo):latest"

# Build UI
Write-Host "Building UI Image..." -ForegroundColor Magenta
docker build -t "$($ui_repo):latest" -f docker/ui.Dockerfile .
Write-Host "Pushing UI Image..." -ForegroundColor Magenta
docker push "$($ui_repo):latest"

# Build Ingestion
Write-Host "Building Ingestion Lambda Image..." -ForegroundColor Magenta
docker build -t "$($ingestion_repo):latest" -f docker/ingestion.Dockerfile .
Write-Host "Pushing Ingestion Image..." -ForegroundColor Magenta
docker push "$($ingestion_repo):latest"

# 6. Final Terraform Apply
Write-Host "`n[6/6] Provisioning Final AWS Infrastructure (App Runner, Lambda, RDS, S3)..." -ForegroundColor Yellow
cd terraform
terraform apply -auto-approve

Write-Host "`n===========================================================" -ForegroundColor Cyan
Write-Host "                DEPLOYMENT SUCCESSFUL!                     " -ForegroundColor Green
Write-Host "===========================================================" -ForegroundColor Cyan

# Print the final URLs
$final_backend = terraform output -raw backend_url
$final_ui = terraform output -raw ui_url

Write-Host "`nBackend API: $final_backend" -ForegroundColor Yellow
Write-Host "Live UI: $final_ui`n" -ForegroundColor Yellow

# Return to root
cd ..
