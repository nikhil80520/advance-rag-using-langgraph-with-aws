# 🐛 Error History & Debugging Log

Building a production-grade cloud system is a battle. Here are the major roadblocks we hit during development and how we conquered them.

## 1. RDS PostgreSQL Connection Timeout on Lambda Cold Start
**The Problem:** Lambda ingestion worker would timeout when trying to connect to RDS.
**The Cause:** Cold starts mean Python needs to import all dependencies and establish database connections before processing the first event. Connection pooling wasn't active until after LangGraph initialized.
**The Fix:** Implemented lazy initialization patterns. Database connections are only established when actually needed, not at module import time.

## 2. pgvector Index Performance Degradation
**The Problem:** Semantic search queries became slow as the document embeddings table grew beyond 100K records.
**The Cause:** Without a proper vector index, pgvector performs sequential scans on all vectors for similarity search (O(n) complexity).
**The Fix:** Created an IVFFLAT index on the embedding column:
```sql
CREATE INDEX idx_document_embeddings_vector 
ON document_embeddings 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

## 3. Amazon Bedrock Rate Limiting Errors
**The Problem:** When processing multiple documents concurrently via Lambda, requests failed with `ThrottlingException: Rate exceeded`.
**The Cause:** Amazon Bedrock has rate limits per model. Multiple Lambda workers exceeded provisioned throughput.
**The Fix:** 
1. Enabled automatic exponential backoff in LangChain integrations
2. Implemented request batching to maximize throughput efficiency
3. Configured Bedrock model access for on-demand capacity instead of provisioned

## 4. The LangGraph `NotImplementedError`
**The Problem:** `500 Internal Server Error` when asking a question. The logs showed `NotImplementedError` in `aget_tuple`.
**The Cause:** We were trying to execute the agent asynchronously (`await rag_agent.ainvoke()`), but we had attached a *Synchronous* database saver (`PostgresSaver`).
**The Fix:** We switched the FastAPI endpoint to run synchronously (`rag_agent.invoke()`), properly aligning the execution flow with the database driver.

## 5. The LangGraph `UndefinedTable` Error
**The Problem:** Another `500 Internal Server Error` stating that the table "checkpoints" did not exist.
**The Cause:** When connecting to a brand new RDS PostgreSQL database, the tables required by LangGraph to store conversation memory don't exist yet.
**The Fix:** We added `checkpointer.setup()` to the initialization sequence in `graph.py`, telling LangGraph to auto-create its tables (`IF NOT EXISTS`) on startup.

## 6. The LangSmith Variable Naming Mismatch (`LANGCHAIN_` vs `LANGSMITH_`)
**The Problem:** LangSmith tracing was not working. The variables were defined in `.env` but traces were not appearing in the LangSmith dashboard.
**The Cause:** The newer LangSmith SDK uses `LANGSMITH_` prefixed variables (`LANGSMITH_API_KEY`, `LANGSMITH_TRACING`, etc.), but the codebase was using older naming conventions.
**The Fix:** Renamed all variables consistently to `LANGSMITH_` prefix across `.env`, `config.py`, and infrastructure code.

## 7. S3 Event Notification Delays to Lambda
**The Problem:** After uploading a file to S3, the Lambda ingestion worker sometimes wouldn't trigger immediately.
**The Cause:** S3 event notifications are eventually consistent. Events can be delayed by a few seconds.
**The Fix:** 
1. Verified S3 bucket has proper event notification configuration pointing to Lambda
2. Ensured Lambda IAM role has `s3:GetObject` permissions
3. Added monitoring to track event delays in CloudWatch

## 8. AWS Environment Variables Not Reaching App Runner
**The Problem:** The app was running in the cloud but behaving as if `AWS_REGION`, bucket names, and DB connection strings were `None`.
**The Cause:** Terraform modules for App Runner services were missing the `environment_variables {}` configuration blocks.
**The Fix:** Added explicit `environment_variables` blocks for all required configuration to the App Runner service definitions and applied infrastructure changes.

## 9. Bedrock Models Not Accessible
**The Problem:** Bedrock API calls failed with `Model Not Found` or `AccessDenied` errors.
**The Cause:** The specific Bedrock models (`qwen3-32b-v1:0`, `amazon.titan-embed-text-v2:0`) were not enabled in the AWS account's Bedrock console.
**The Fix:** Logged into AWS Bedrock console, navigated to "Model access", and requested access to the required models before deploying.

## 10. Docker Image Layers Not Optimized
**The Problem:** Docker builds for Lambda and App Runner were taking >5 minutes and pushing 2GB+ images to ECR.
**The Cause:** Using standard pip with pip cache layers instead of `uv` for dependency installation.
**The Fix:** Migrated all Dockerfiles to use `uv` package manager, which provides ultra-fast, reproducible builds with minimal layers and significantly reduced image size.

## 11. Lambda Timeout During Document Processing
**The Problem:** Lambda function would timeout (15 minutes) when processing large PDFs.
**The Cause:** Synchronous processing of multi-stage pipeline (parsing → chunking → embedding → storage) on a single Lambda invocation.
**The Fix:** Implemented an asynchronous pipeline where:
1. S3 trigger → Lambda starts chunking and embedding
2. Partial results stored with status flag
3. Results streamed to RDS as they complete
4. Frontend polls for completion status
