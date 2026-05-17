# 🔑 Environment Variables & Configuration

The project uses a `.env` file for local development and **AWS Secrets Manager/Parameter Store** for production. All configuration is managed via **Pydantic Settings** for strict type safety.

---

## 🏛️ AWS Configuration
| Variable | Description | Example |
| :--- | :--- | :--- |
| `AWS_REGION` | AWS Region for resources | `us-east-1` |
| `AWS_ACCESS_KEY_ID` | AWS Access Key | `AKIAIOSFODNN7EXAMPLE` |
| `AWS_SECRET_ACCESS_KEY` | AWS Secret Key | `wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY` |

## 🧠 AI & LLM (The Brain)
| Variable | Description | Example |
| :--- | :--- | :--- |
| `BEDROCK_LLM_MODEL` | Amazon Bedrock LLM Model ID | `qwen.qwen3-32b-v1:0` |

## 📥 Ingestion & Storage
| Variable | Description | Example |
| :--- | :--- | :--- |
| `AWS_RAW_BUCKET` | S3 bucket for raw documents | `enterprise-rag-raw` |
| `AWS_PROCESSED_BUCKET` | S3 bucket for processed data | `enterprise-rag-processed` |

## 🗄️ Persistence (The Memory)
| Variable | Description | Example |
| :--- | :--- | :--- |
| `DB_HOST` | RDS PostgreSQL endpoint | `xxx.rds.amazonaws.com` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_NAME` | Database name | `rag_memory` |
| `DB_USER` | Database user | `rag_admin` |
| `DB_PASS` | Database password | (from AWS Secrets) |
| `VECTOR_TABLE` | pgvector table name | `document_embeddings` |

## 🕵️ Observability (The Vision)
| Variable | Description | Example |
| :--- | :--- | :--- |
| `LANGSMITH_API_KEY` | Token for agent logic tracing | `lsv2_...` |
| `LANGSMITH_PROJECT` | LangSmith project name | `entreprise_rag` |
| `LANGSMITH_TRACING` | Enable LangSmith tracing | `true` |

---

## 🔒 Security Best Practices
1.  **Never** commit your `.env` file to Git.
2.  In **AWS App Runner**, use the "Environment variables" section to inject these values at runtime.
3.  For sensitive data, use **AWS Secrets Manager** or **AWS Parameter Store**.
4.  Use `.env.example` as a template when setting up a new developer environment.
