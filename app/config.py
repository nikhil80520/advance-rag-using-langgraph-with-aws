import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Settings:
    # --- AWS CONFIG ---
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")

    # --- S3 BUCKETS ---
    RAW_BUCKET = os.getenv("AWS_RAW_BUCKET", "rag-data-raw")
    PROCESSED_BUCKET = os.getenv("AWS_PROCESSED_BUCKET", "rag-data-processed")

    # --- VECTOR STORE: pgvector in RDS (replaces Qdrant) ---
    # Table name used for storing document embeddings
    VECTOR_TABLE = os.getenv("VECTOR_TABLE", "document_embeddings")
    # Number of dimensions for Amazon Bedrock Titan Embed v2
    EMBEDDING_DIMS = 1024

    # --- LLM: Amazon Bedrock — Qwen3 32B (replaces Groq) ---
    # Model ID for Qwen3 32B on Amazon Bedrock.
    # Enable this model in the Bedrock console under "Model Access" first.
    BEDROCK_LLM_MODEL = os.getenv("BEDROCK_LLM_MODEL", "qwen.qwen3-32b-v1:0")

    # --- DATABASE (RDS PostgreSQL + pgvector) ---
    DB_USER = os.getenv("DB_USER", "rag_admin")
    DB_PASS = os.getenv("DB_PASS")
    DB_NAME = os.getenv("DB_NAME", "rag_memory")
    DB_HOST = os.getenv("DB_HOST")       # RDS endpoint e.g. xxx.rds.amazonaws.com
    DB_PORT = os.getenv("DB_PORT", "5432")

    # --- ENVIRONMENT MODE ---
    LOCAL_MODE = os.getenv("LOCAL_MODE", "false").lower() == "true"

    # --- OBSERVABILITY ---
    LOGFIRE_TOKEN = os.getenv("LOGFIRE_TOKEN")
    LANGSMITH_TRACING = os.getenv("LANGSMITH_TRACING", "true")
    LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY")
    LANGSMITH_PROJECT = os.getenv("LANGSMITH_PROJECT", "entreprise_rag")
    LANGSMITH_ENDPOINT = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")

# Apply LangChain environment variables for automatic tracing
os.environ["LANGCHAIN_TRACING_V2"] = os.getenv("LANGSMITH_TRACING", "true")
os.environ["LANGCHAIN_API_KEY"] = os.getenv("LANGSMITH_API_KEY", "")
os.environ["LANGCHAIN_PROJECT"] = os.getenv("LANGSMITH_PROJECT", "rag_scale_test")
os.environ["LANGCHAIN_ENDPOINT"] = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")

settings = Settings()
