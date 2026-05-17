# ⚠️ Known Gotchas & Architectural Decisions

When building an Enterprise-grade system on AWS, you will encounter specific platform quirks. This document tracks those "gotchas" and explains why our architecture is designed the way it is.

---

## 1. RDS PostgreSQL Connection Pooling

**The Issue:** 
When many Lambda functions or concurrent requests attempt to connect to PostgreSQL simultaneously, you might encounter:
`FATAL: too many connections`

**The Reason:**
PostgreSQL has a maximum connection limit (default 100). Without connection pooling, each request tries to create a new connection, exhausting the limit.

**The Solution (Our Architecture):**
We use `psycopg_pool` to manage connection pooling efficiently:
*   Connection pooling reduces overhead by reusing connections.
*   Configured with appropriate min/max pool sizes in RDS.
*   LangGraph checkpoint uses persistent pool connections.

When we scale horizontally, this pooling strategy ensures efficient resource utilization across AWS Lambda workers.

---

## 2. Lambda Container Startup Time

**The Issue:**
When AWS Lambda containerized functions first start, they experience initialization delays loading heavy libraries like LangChain, Bedrock clients, and ML models.

**The Reason:**
Lambda cold starts mean the container must initialize all imports and dependencies before processing the first event. This can exceed Lambda's 15-minute timeout for some complex ML setups.

**The Solution:**
We implemented a **Lazy Loading** pattern across the entire application. We do not initialize Amazon Bedrock or heavy ML models at the module level. Instead, we wrap them in "getter" functions that only trigger the first time they are actually needed.

```python
# app/services/retrieval/embedding.py
def get_embedding_model():
    global model
    if model is None:
        # Initialized ONLY on first use!
        from langchain_aws import BedrockEmbeddings
        model = BedrockEmbeddings(model_id="amazon.titan-embed-text-v2:0")
    return model
```

This ensures Lambda initialization completes in seconds, and Bedrock is only contacted when embeddings are actually needed.

---

## 3. S3 Event Notification Delays

**The Issue:**
After uploading a file to S3, the Lambda ingestion worker might not trigger immediately or might miss events entirely.

**The Reason:**
S3 event notifications are eventually consistent and depend on S3 bucket configuration and Lambda permissions. In rare cases, events can be delayed or lost.

**The Solution:**
We ensure:
*   S3 bucket has proper event notification configuration pointing to Lambda
*   Lambda IAM role grants `s3:GetObject`, `s3:GetObjectVersion` permissions
*   Dead Letter Queue (DLQ) captures failed invocations for debugging
*   Consider using SQS with S3 notifications for guaranteed delivery in critical pipelines

---

## 4. pgvector Index Performance

**The Issue:**
Vector similarity searches on large tables become slow without proper indexing.

**The Reason:**
pgvector performs cosine similarity calculations. Without an IVFFLAT or HNSW index, queries must scan all vectors, causing O(n) complexity.

**The Solution:**
Create an appropriate index on the embedding column:

```sql
CREATE INDEX idx_document_embeddings_vector 
ON document_embeddings 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

This dramatically speeds up semantic search queries for large document collections.

---

## 5. Bedrock Throttling & Rate Limits

**The Issue:**
When processing many documents concurrently, you might see:
`ThrottlingException: Rate exceeded`

**The Reason:**
Amazon Bedrock has rate limits per model. Concurrent requests from multiple Lambda workers can exceed provisioned throughput.

**The Solution:**
*   Use exponential backoff and retry logic (LangChain handles this automatically)
*   Provision on-demand throughput instead of provisioned if workload is unpredictable
*   Batch requests efficiently to maximize throughput utilization
*   Monitor CloudWatch metrics for model usage patterns
