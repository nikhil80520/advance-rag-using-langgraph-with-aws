# 🛠️ Helper Commands Reference

A single-stop reference for all AWS diagnostic, inspection, and management commands used throughout the Enterprise Agentic RAG project.

> **Note:** All commands assume your AWS CLI is configured with appropriate credentials and your default region is `us-east-1`.
> Run `aws configure` if not already set, or `aws configure set region us-east-1` to change regions.

---

## 📦 ECR (Elastic Container Registry)

### List all repositories
```bash
aws ecr describe-repositories --region us-east-1
```

### List all images in a repository
```bash
aws ecr describe-images --repository-name enterprise-rag-backend --region us-east-1
```

### Get login token and authenticate Docker
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
```

### Push a Docker image to ECR
```bash
docker tag enterprise-rag-backend:latest <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/enterprise-rag-backend:latest
docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/enterprise-rag-backend:latest
```

---

## 🚀 AWS App Runner Services

### List all deployed App Runner services
```bash
aws apprunner list-services --region us-east-1
```

### Describe a specific service (backend)
```bash
aws apprunner describe-service --service-arn arn:aws:apprunner:us-east-1:<ACCOUNT_ID>:service/enterprise-rag-backend/<SERVICE_ID> --region us-east-1
```

### View environment variables of a service
```bash
aws apprunner describe-service --service-arn <SERVICE_ARN> --query "Service.SourceConfiguration.ImageRepository.ImageConfiguration" --region us-east-1
```

### Update environment variables
```bash
aws apprunner update-service --service-arn <SERVICE_ARN> --source-configuration ImageRepository={ImageIdentifier=<NEW_IMAGE_URI>} --region us-east-1
```

---

## 💾 RDS PostgreSQL

### List all RDS instances
```bash
aws rds describe-db-instances --region us-east-1
```

### Get endpoint of your PostgreSQL instance
```bash
aws rds describe-db-instances --db-instance-identifier enterprise-rag-db --query "DBInstances[0].Endpoint.Address" --region us-east-1
```

### Create a snapshot for backup
```bash
aws rds create-db-snapshot --db-instance-identifier enterprise-rag-db --db-snapshot-identifier enterprise-rag-backup-$(date +%Y%m%d-%H%M%S) --region us-east-1
```

### Monitor active connections via CloudWatch
```bash
aws cloudwatch get-metric-statistics --namespace AWS/RDS --metric-name DatabaseConnections --dimensions Name=DBInstanceIdentifier,Value=enterprise-rag-db --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) --end-time $(date -u +%Y-%m-%dT%H:%M:%S) --period 300 --statistics Average --region us-east-1
```

---

## 🗄️ S3 Buckets

### List all S3 buckets
```bash
aws s3 ls
```

### List contents of raw data bucket
```bash
aws s3 ls s3://enterprise-rag-raw/ --recursive
```

### Upload a file to S3
```bash
aws s3 cp your-file.pdf s3://enterprise-rag-raw/general/
```

### Download a file from S3
```bash
aws s3 cp s3://enterprise-rag-processed/metadata.json ./
```

---

## ⚡ AWS Lambda Functions

### List all Lambda functions
```bash
aws lambda list-functions --region us-east-1
```

### Get function details (memory, timeout, handler)
```bash
aws lambda get-function-configuration --function-name enterprise-rag-ingestion --region us-east-1
```

### View recent Lambda invocations (CloudWatch Logs)
```bash
aws logs tail /aws/lambda/enterprise-rag-ingestion --follow --region us-east-1
```

### Manually invoke Lambda (for testing)
```bash
aws lambda invoke --function-name enterprise-rag-ingestion --payload '{"Records":[{"s3":{"bucket":{"name":"enterprise-rag-raw"},"object":{"key":"general/test.pdf"}}}]}' response.json --region us-east-1
```

---

## 🔐 AWS IAM

### List all IAM roles
```bash
aws iam list-roles
```

### List policies attached to a role
```bash
aws iam list-attached-role-policies --role-name enterprise-rag-lambda-role
```

### Get the trust policy of a role
```bash
aws iam get-role --role-name enterprise-rag-lambda-role --query "Role.AssumeRolePolicyDocument"
```

---

## 📊 CloudWatch Logs

### View logs from App Runner backend
```bash
aws logs tail /aws/apprunner/enterprise-rag-backend/builds --follow --region us-east-1
```

### View logs from Lambda ingestion worker
```bash
aws logs tail /aws/lambda/enterprise-rag-ingestion --follow --region us-east-1
```

### Search for errors in the last hour
```bash
aws logs filter-log-events --log-group-name /aws/apprunner/enterprise-rag-backend/service --start-time $(($(date +%s) - 3600))000 --filter-pattern "ERROR" --region us-east-1
```

---

## 🌍 VPC & Security Groups

### List all security groups
```bash
aws ec2 describe-security-groups --region us-east-1
```

### List inbound rules for a security group
```bash
aws ec2 describe-security-groups --group-ids sg-xxxxxxxx --region us-east-1
```

### Add an inbound rule (allow PostgreSQL from App Runner)
```bash
aws ec2 authorize-security-group-ingress --group-id sg-xxxxxxxx --protocol tcp --port 5432 --source-group sg-apprunner-sg --region us-east-1
```

### Get the live URLs of all services
```bash
gcloud run services list --region=us-central1 --format="table(name,status.url)"
```

### View live backend logs
```bash
gcloud run services logs read enterprise-rag-backend --region=us-central1 --limit=50
```

### View live ingestion worker logs
```bash
gcloud run services logs read enterprise-rag-ingestion --region=us-central1 --limit=50
```

### Stream logs in real-time
```bash
gcloud alpha run services logs tail enterprise-rag-backend --region=us-central1
```

---

## 🗄️ Redis Memorystore

### List all Redis instances
```bash
gcloud redis instances list --region=us-central1
```

### Describe a specific Redis instance
```bash
gcloud redis instances describe rag-cache --region=us-central1
```

### Get just the Redis host IP
```bash
gcloud redis instances describe rag-cache --region=us-central1 --format="value(host)"
```

---

## 🐘 Cloud SQL (Postgres)

### List all Cloud SQL instances
```bash
gcloud sql instances list
```

### Describe the RAG Postgres instance
```bash
gcloud sql instances describe enterprise-rag-db
```

### Connect to the database (for manual inspection)
```bash
gcloud sql connect enterprise-rag-db --user=postgres --database=postgres
```

### Check databases inside the instance
```bash
gcloud sql databases list --instance=enterprise-rag-db
```

---

## 🌐 VPC & Networking

### List all VPC networks
```bash
gcloud compute networks list
```

### List all VPC Access Connectors (for Cloud Run)
```bash
gcloud compute networks vpc-access connectors list --region=us-central1
```

### Describe a specific VPC connector
```bash
gcloud compute networks vpc-access connectors describe rag-vps --region=us-central1
```

---

## ⚡ Eventarc (GCS Triggers)

### List all Eventarc triggers
```bash
gcloud eventarc triggers list --location=us-central1
```

### Describe the GCS ingestion trigger
```bash
gcloud eventarc triggers describe rag-gcs-trigger --location=us-central1
```

---

## 🪣 Cloud Storage (GCS)

### List all buckets in the project
```bash
gcloud storage buckets list
```

### List files in the raw data bucket
```bash
gcloud storage ls gs://dmtxpress-rag-raw/
```

### List files in the processed data bucket
```bash
gcloud storage ls gs://dmtxpress-rag-processed/
```

### Upload a file to the raw bucket (triggers ingestion)
```bash
gcloud storage cp ./DATA/your_file.pdf gs://dmtxpress-rag-raw/
```

---

## 🔐 IAM & Service Accounts

### List all service accounts in the project
```bash
gcloud iam service-accounts list
```

### Check roles assigned to the backend service account
```bash
gcloud projects get-iam-policy dmtxpress --flatten="bindings[].members" --filter="bindings.members:rag-backend-sa@dmtxpress.iam.gserviceaccount.com" --format="table(bindings.role)"
```

### Check roles assigned to the ingestion service account
```bash
gcloud projects get-iam-policy dmtxpress --flatten="bindings[].members" --filter="bindings.members:rag-ingestion-sa@dmtxpress.iam.gserviceaccount.com" --format="table(bindings.role)"
```

---

## 🏗️ Terraform

### Initialize Terraform (first time only)
```bash
cd terraform && terraform init
```

### Preview infrastructure changes
```bash
cd terraform && terraform plan
```

### Apply infrastructure changes
```bash
cd terraform && terraform apply -auto-approve
```

### Destroy all infrastructure (⚠️ DANGER)
```bash
cd terraform && terraform destroy
```

### Show current Terraform state
```bash
cd terraform && terraform show
```

---

## 🔍 Quick Health Check (Run All at Once)

Use these three commands for a fast sanity check of the whole stack:

```bash
# 1. Are all Cloud Run services live?
gcloud run services list --region=us-central1 --format="table(name,status.url)"

# 2. Is Redis up?
gcloud redis instances list --region=us-central1 --format="table(name,host,status)"

# 3. Is Postgres up?
gcloud sql instances list --format="table(name,state,ipAddresses[0].ipAddress)"
```

---

*Reference this document whenever you need to inspect, debug, or manage your AWS infrastructure.*
