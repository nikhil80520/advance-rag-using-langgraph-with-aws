# 🚀 Deployment Strategy

The project uses a **fully automated AWS CI/CD pipeline** that handles infrastructure provisioning, containerization, and deployment through Terraform and a PowerShell deployment script.

---

## 🏗️ 1. Infrastructure Setup Phase: Terraform

We use **Terraform** to define and provision all AWS infrastructure as code.

### Process:
1.  **Configuration**: Update `terraform/terraform.tfvars` with your AWS Account ID and credentials.
2.  **Provisioning**: Terraform creates VPCs, subnets, RDS instances, S3 buckets, ECR registries, and IAM roles.
3.  **Output**: Infrastructure state is managed in `terraform.tfstate`.

---

## 🐳 2. Build Phase: Docker & ECR

We use **Docker** with `uv` package manager to build optimized container images for Backend, UI, and Lambda components.

### Process:
1. **Build Images**: `uv` creates lightweight Docker images with minimal layers.
2. **Authentication**: Authenticate with AWS ECR using `aws ecr get-login-password`.
3. **Push to ECR**: Images are pushed to **Amazon ECR Repositories** for storage.

---

## 🚢 3. Release Phase: AWS App Runner

The containers are deployed to **AWS App Runner**, a managed container deployment service.

### Configuration:
*   **Memory**: `2 GB` (Required for heavy AI libraries during startup).
*   **CPU**: `1 vCPU` (Sufficient for high-speed API response).
*   **Concurrency**: `80` (Allows 80 concurrent requests per container).
*   **VPC Connector**: Routes through custom VPC to access RDS PostgreSQL and S3.

---

## 🔄 4. Continuous Updates

To update the system, the deployment script automates the entire process:
1. Builds new Docker images with `uv`.
2. Authenticates and pushes to ECR.
3. Updates App Runner service configuration.
4. App Runner performs **rolling deployments** with health checks.

**Result**: Zero downtime for your users.

---

## 🛠️ Summary Command

```powershell
# The "One-Command" to provision infrastructure and deploy
.\deploy.ps1
```

This script will:
- Initialize Terraform
- Build and push Docker images to ECR
- Provision AWS infrastructure
- Deploy to App Runner
- Output endpoint URLs for backend and UI
