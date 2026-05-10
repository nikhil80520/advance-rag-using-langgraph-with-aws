# 🤖 Enterprise AWS Agentic RAG

An enterprise-grade, event-driven Retrieval-Augmented Generation (RAG) system built entirely on **AWS** using **Terraform**. This project demonstrates a highly scalable, production-ready microservices architecture leveraging **LangGraph**, **Amazon Bedrock**, and **AWS RDS PostgreSQL (pgvector)**. 

It acts as an intelligent agent capable of cyclic reasoning, distinguishing between high-value technical context and noisy data using local Cross-Encoder reranking.

---

## 🚀 Key Features

*   **100% Infrastructure as Code (IaC)**: Fully provisioned using **Terraform** including custom VPCs, private subnets, security groups, RDS instances, S3 buckets, and IAM roles.
*   **Event-Driven Data Pipeline**: Document uploads to S3 automatically trigger an **AWS Lambda** container which chunks, embeds, and vectorizes data asynchronously.
*   **Agentic Intelligence**: Powered by **LangGraph** for multi-step reasoning, dynamic tool selection, and conversational memory tracking.
*   **Advanced Retrieval**: Utilizes **Amazon Titan** embeddings stored in **AWS RDS pgvector**, followed by precision semantic reranking using **FlashRank** (`ms-marco-MiniLM-L-6-v2`).
*   **Microservices Architecture**: Dockerized components (FastAPI Backend, Streamlit UI, Lambda Worker) utilizing **uv** for ultra-fast, optimized builds pushed to **Amazon ECR**.
*   **Enterprise Observability**: Native integration with **LangSmith** and **Logfire** for tracing LLM execution graphs and performance bottlenecks.

---

## 🔄 Cloud Architecture & Data Flow

```mermaid
graph TD
    User((User)) --> UI[Streamlit UI (App Runner)]
    UI --> API[FastAPI Backend (App Runner)]
    
    subgraph Data Ingestion
        API -- "Uploads PDF" --> S3[AWS S3 Raw Bucket]
        S3 -- "s3:ObjectCreated" --> Event[S3 Event Notification]
        Event --> Lambda[AWS Lambda Docker Container]
        Lambda -- "Parse & Chunk" --> BedrockEmbed[Amazon Bedrock: Titan Embeddings]
        BedrockEmbed --> DB[(AWS RDS PostgreSQL + pgvector)]
    End
    
    subgraph Agentic Retrieval
        API --> Planner{LangGraph Planner Node}
        Planner -->|Casual| Responder[Responder Node]
        Planner -->|Technical| Retriever[Retriever Node]
        Retriever -- "Cosine Similarity" --> DB
        DB --> Reranker[FlashRank Local Reranker]
        Reranker --> BedrockLLM[Amazon Bedrock: Qwen3 32B]
        BedrockLLM --> Responder
    End
```

---

## 📂 Project Structure

```text
├── app/
│   ├── agents/          # LangGraph Nodes, State management, and AI routing
│   ├── ingestion/       # AWS Lambda handler, Document Loaders, and Text Splitters
│   ├── services/        # AWS Bedrock clients, pgvector ORM, FlashRank integration
│   └── main.py          # FastAPI application entrypoint
├── docker/              # Optimized uv-powered Dockerfiles (UI, Backend, Lambda)
├── terraform/           # Complete IaC (VPC, RDS, ECR, S3, Lambda, App Runner, IAM)
├── ui/                  # Streamlit interface with chat history and source citations
├── deploy.ps1           # CI/CD automation script for Terraform and ECR deployments
└── docker-compose.yml   # Local development stack
```

---

## 🏗️ Production Tech Stack

| Category | Technology Used |
| :--- | :--- |
| **Cloud Provider** | Amazon Web Services (AWS) |
| **Infrastructure as Code** | Terraform |
| **Compute & Orchestration** | AWS App Runner, AWS Lambda (Containerized), Amazon ECR |
| **Database & Storage** | AWS RDS (PostgreSQL 15), `pgvector` extension, AWS S3 |
| **LLMs & Embeddings** | Amazon Bedrock (`qwen3-32b-v1:0`, `amazon.titan-embed-text-v2:0`) |
| **AI Framework** | LangGraph, LangChain |
| **Cross-Encoder Ranking**| FlashRank (`ms-marco-MiniLM-L-6-v2`) |
| **Backend & UI** | FastAPI, Streamlit, Docker, `uv` package manager |

---

## 🛠️ Automated AWS Deployment

This project uses a fully automated CI/CD PowerShell script to handle the "chicken-and-egg" deployment challenge of cloud infrastructure.

1.  **Configure Environment**:
    Update `terraform/terraform.tfvars` with your AWS Account ID and Database Password.

2.  **Run Deployment**:
    ```powershell
    .\deploy.ps1
    ```

**What the automation script does:**
1. Initializes Terraform and creates Amazon ECR Registries.
2. Uses `uv` to build highly optimized Docker images for the UI, Backend, and Lambda.
3. Authenticates and pushes images to AWS ECR.
4. Provisions the custom VPC, Subnets, and Security Groups.
5. Deploys the RDS PostgreSQL database in a private subnet.
6. Sets up S3 buckets and configures IAM permissions.
7. Deploys the AWS Lambda function and attaches the S3 Event Trigger.
8. Deploys the Backend and UI to AWS App Runner via VPC Connectors.

---
*Built to demonstrate scalable, event-driven, enterprise AI architectures on AWS.*
