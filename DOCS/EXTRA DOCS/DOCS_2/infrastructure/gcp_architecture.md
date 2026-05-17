# ☁️ AWS Infrastructure & Architecture

This document explains the Amazon Web Services (AWS) services used in the **Enterprise Agentic RAG Platform**, the roles they play, and how they interact to provide a scalable, event-driven system.

---

## 🏗️ Architecture Diagram

The diagram below illustrates how each service is connected via secure networking and event triggers.

```mermaid
graph TD
    %% Users & Entry
    User([User]) -->|HTTPS| UI[Streamlit UI<br/><i>App Runner</i>]
    UI -->|Internal HTTPS| API[Backend API<br/><i>App Runner</i>]
    
    %% Storage & Events
    Admin([Admin]) -->|Upload PDF| S3_Raw[(S3 Bucket<br/><i>rag-raw</i>)]
    S3_Raw -->|S3 Event| Lambda[Ingestion Worker<br/><i>Lambda Container</i>]
    
    %% Processing & AI
    Lambda -->|Embeddings| BedrockEmbed[Amazon Bedrock<br/><i>Titan Embeddings</i>]
    Lambda -->|Index| RDS[(RDS PostgreSQL<br/>pgvector</i>]
    
    %% Backend Services
    API -->|Vector Search| RDS
    API -->|LLM| BedrockLLM[Amazon Bedrock<br/><i>Qwen3 32B</i>]
    
    %% Private Networking (VPC)
    subgraph "Secure Private VPC"
        API -->|Cache| Redis[(ElastiCache<br/>Redis</i>]
        API -->|Memory| RDS
        Lambda -->|Save Status| RDS
    end
    
    %% Security Groups
    API -.->|Security Group| Redis
    API -.->|Security Group| RDS
```

---

## 🛠️ Service Breakdown

### 1. AWS App Runner (Compute)
*   **Role:** Hosts our Backend API and UI Streamlit services.
*   **Why:** It is **fully managed**, meaning AWS handles infrastructure, scaling, and updates. It provides high availability and automatic scaling based on traffic.

### 2. AWS Lambda (Event Processing)
*   **Role:** Ingestion worker for document processing.
*   **Why:** It triggers automatically when files are uploaded to S3. It processes documents without needing a constantly running container, reducing costs.

### 3. Amazon S3 (Storage)
*   **Role:** Acts as our "Data Lake."
*   **Why:** It provides highly durable object storage with automatic replication. We use two buckets: one for **Raw** files (PDFs) and one for **Processed** metadata (JSON).

### 4. AWS RDS PostgreSQL (Database)
*   **Role:** Vector store and persistent conversation memory.
*   **Why:** RDS is a managed service providing automatic backups, replication, and high availability. The `pgvector` extension enables efficient vector similarity searches for semantic retrieval. LangGraph stores conversation checkpoints here.

### 5. Amazon ElastiCache (Redis) (Caching)
*   **Role:** Semantic Cache for frequently asked questions.
*   **Why:** To reduce LLM costs and latency, we cache common answers. Redis is an extremely fast in-memory database perfectly suited for this high-speed lookup.

### 6. Amazon Bedrock (AI Services)
*   **Role:** Embeddings generation and LLM inference.
*   **Why:** Amazon Bedrock provides serverless access to foundational models. We use Titan Embeddings for vector generation and Qwen3 32B for LLM responses. No need to manage model infrastructure.

### 7. Amazon VPC (Networking)
*   **Role:** Secure internal network for all resources.
*   **Why:** To ensure our data never leaves the private AWS network, we deploy RDS and ElastiCache in private subnets. App Runner and Lambda connect securely through VPC endpoints and security groups without exposing resources to the internet.

### 8. AWS IAM (Identity & Access Management)
*   **Role:** Secure permissions and roles.
*   **Why:** We use **Least Privilege** service roles. App Runner, Lambda, and other services only have access to the specific AWS resources they need, improving security.

---

## 🔐 IAM Roles & Permissions

To make this architecture secure, we use **Least Privilege** service accounts:

| Service | Role | Permissions |
| :--- | :--- | :--- |
| **App Runner Backend** | `enterprise-rag-app-runner-role` | S3:GetObject, Bedrock:InvokeModel, RDS access, ElastiCache access |
| **App Runner UI** | `enterprise-rag-ui-runner-role` | S3:PutObject (for uploads), Bedrock:InvokeModel, RDS access |
| **Lambda Ingestion** | `enterprise-rag-lambda-role` | S3:GetObject, Bedrock:InvokeModel, RDS write access, CloudWatch logs |

Each role uses **Trust Policies** to ensure only the corresponding service can assume the role.

---

## 📊 Data Flow

### 1. Ingestion Pipeline
1. User uploads PDF to S3 raw bucket
2. S3 sends object creation event to Lambda
3. Lambda parses the document using Unstructured + FlashRank
4. Lambda calls Amazon Bedrock to generate embeddings
5. Lambda writes vectors + metadata to RDS pgvector table
6. Document becomes searchable in the RAG system

### 2. Query Pipeline
1. User submits a question via the UI
2. UI sends request to Backend API (App Runner)
3. Backend queries Redis cache (semantic search)
4. If cache miss, Backend queries RDS pgvector for similar documents
5. Backend reranks results with FlashRank
6. Backend calls Amazon Bedrock LLM to generate answer
7. Backend caches the Q&A pair in Redis for future requests
8. Response returned to user

---

## 🛡️ Security & Resilience

### Network Security
- All RDS and Redis instances deployed in **private subnets**
- No direct internet access to databases
- App Runner and Lambda communicate via **Security Groups**
- All data in transit is encrypted (TLS)
- All data at rest is encrypted (S3 SSE, RDS encryption)

### High Availability
- **RDS Multi-AZ deployment** for automatic failover
- **ElastiCache cluster** with automatic failover
- **App Runner automatic scaling** based on traffic
- **Lambda automatic retry** with exponential backoff for failed ingestions

### Cost Optimization
- **Semantic caching** reduces expensive LLM calls
- **Lambda scales to zero** when no documents are being processed
- **App Runner scales down** during idle periods
- **S3 lifecycle policies** archive old processed data to Glacier
| :--- | :--- | :--- |
| `backend-sa` | `Cloud SQL Client` | Connect to Postgres memory. |
| `backend-sa` | `Vertex AI User` | Generate embeddings for search queries. |
| `ingestion-sa` | `Storage Object Viewer` | Read new files from GCS. |
| `ingestion-sa` | `Storage Object Creator` | Save processed JSON to the results bucket. |
| `eventarc-sa` | `Eventarc Event Receiver` | Authorized to trigger the Ingestion Worker. |

---
*Built with Security and Scalability in mind.*
