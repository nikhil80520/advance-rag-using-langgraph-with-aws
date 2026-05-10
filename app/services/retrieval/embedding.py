import json
import boto3
from app.config import settings

# Amazon Bedrock Titan Embeddings v2 outputs 1024 dims (v1 = 1536 dims)
# We use v2 for a better quality/cost balance.
# ⚠️  IMPORTANT: If you previously used Vertex AI (768 dims), you MUST
#     recreate your Qdrant collection with size=1024 and re-ingest all docs.
EMBEDDING_MODEL_ID = "amazon.titan-embed-text-v2:0"
EMBEDDING_DIMS = 1024
BATCH_SIZE = 50  # Bedrock is called per-text; keep loop batching for future APIs

_bedrock_client = None


def get_bedrock_client():
    """Lazily initializes the Bedrock runtime client."""
    global _bedrock_client
    if _bedrock_client is None:
        _bedrock_client = boto3.client(
            "bedrock-runtime",
            region_name=settings.AWS_REGION,
            # If AWS_ACCESS_KEY_ID / SECRET are set in env, boto3 picks them up
            # automatically. On ECS/EC2/Lambda with an IAM Role, no keys needed.
        )
    return _bedrock_client


def _embed_single(text: str) -> list[float]:
    """Embeds a single string using Amazon Bedrock Titan."""
    client = get_bedrock_client()
    body = json.dumps({"inputText": text})
    response = client.invoke_model(
        modelId=EMBEDDING_MODEL_ID,
        body=body,
        contentType="application/json",
        accept="application/json",
    )
    result = json.loads(response["body"].read())
    return result["embedding"]


def embed_query(query: str) -> list[float]:
    """Embeds a single query string using Amazon Bedrock Titan."""
    return _embed_single(query)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embeds a list of text strings. Calls Bedrock once per text."""
    all_embeddings = []
    for text in texts:
        embedding = _embed_single(text)
        all_embeddings.append(embedding)
    return all_embeddings
