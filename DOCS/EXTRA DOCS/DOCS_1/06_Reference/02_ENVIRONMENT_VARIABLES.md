# Environment Variables Guide

This document details every environment variable used in the Enterprise Agentic RAG system.

## 🌍 AWS Configuration

| Variable | Description | Example |
| :--- | :--- | :--- |
| **`AWS_REGION`** | AWS region for your resources. | `us-east-1` |
| **`AWS_ACCESS_KEY_ID`** | AWS Access Key ID. | `AKIAIOSFODNN7EXAMPLE` |
| **`AWS_SECRET_ACCESS_KEY`** | AWS Secret Access Key. | `wJalrXUtnFEMI/...` |

## 🧠 AI & Vector DB

| Variable | Description | Source |
| :--- | :--- | :--- |
| **`BEDROCK_LLM_MODEL`** | Amazon Bedrock LLM Model ID. | `qwen.qwen3-32b-v1:0` |

## 📥 Data Pipeline

| Variable | Description | Default |
| :--- | :--- | :--- |
| **`AWS_RAW_BUCKET`** | S3 Bucket for raw PDFs. | `enterprise-rag-raw` |
| **`AWS_PROCESSED_BUCKET`** | S3 Bucket for processed JSON. | `enterprise-rag-processed` |

## 🗄️ Database & Vector Store

| Variable | Description | Note |
| :--- | :--- | :--- |
| **`DB_HOST`** | RDS PostgreSQL endpoint. | `xxx.rds.amazonaws.com` |
| **`DB_PORT`** | PostgreSQL port. | Default: `5432` |
| **`DB_NAME`** | Database name for RAG memory. | `rag_memory` |
| **`DB_USER`** | Database user. | `rag_admin` |
| **`DB_PASS`** | Database password. | Use AWS Secrets Manager |
| **`VECTOR_TABLE`** | pgvector table name for embeddings. | `document_embeddings` |

## 🕵️ Observability

| Variable | Description | Source |
| :--- | :--- | :--- |
| **`LANGSMITH_API_KEY`** | API key for LangChain tracing. | [LangSmith](https://smith.langchain.com/) |
| **`LANGSMITH_TRACING`** | Set to `true` to enable tracing. | `true` |
| **`LANGSMITH_PROJECT`** | Name of the project in LangSmith. | `entreprise_rag` |

---

## 💡 Best Practices
*   **Security**: Never commit your `.env` file to version control.
*   **AWS App Runner**: For production, set these variables in the service configuration.
*   **Secrets Manager**: Use AWS Secrets Manager for sensitive data like `DB_PASS`.
