import os
from dotenv import load_dotenv

load_dotenv()

import shutil
from fastapi import FastAPI, Response, UploadFile, File, BackgroundTasks
from app.logger import logger
from app.agents.graph import rag_agent
from app.services.retrieval.pgvector_service import list_ingested_files
from app.ingestion.processor import process_file

from pydantic import BaseModel
from typing import Optional

# Initialize FastAPI
app = FastAPI(title="Enterprise Agentic RAG API")

class QueryRequest(BaseModel):
    q: str
    thread_id: Optional[str] = "default_user"

# # Instrument FastAPI to link UI traces to backend traces in Logfire
# try:
#     logfire.instrument_fastapi(app)
#     print("✅ Logfire FastAPI instrumentation enabled.")
# except Exception as e:
#     print(f"⚠️ Logfire FastAPI instrumentation skipped: {e}")

@app.get("/")
def home():
    return {"message": "Enterprise LangGraph RAG API is live."}

@app.get("/graph")
def get_graph_image():
    """
    Returns the Mermaid image of the agent's workflow.
    """
    try:
        png_bytes = rag_agent.get_graph().draw_mermaid_png()
        return Response(content=png_bytes, media_type="image/png")
    except Exception as e:
        return {"error": f"Could not generate graph image: {e}"}


@app.get("/files")
def list_files():
    """
    Returns all documents that have been ingested into the vector store.
    Use this to check whether a file already exists before uploading.

    Response example:
    [
      {
        "filename": "kubernetes_guide.pdf",
        "source_type": "true",
        "chunk_count": 42,
        "file_hash": "a3f9c1b2d4e7…",
        "ingested_at": "2026-05-10 05:30:00+00:00"
      }
    ]
    """
    try:
        files = list_ingested_files()
        return {"total": len(files), "files": files}
    except Exception as e:
        logger.error("Failed to list ingested files: %s", e)
        return {"total": 0, "files": [], "error": str(e)}

import boto3
from app.config import settings

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Accepts a file upload and uploads it directly to the S3 Raw Bucket.
    This triggers the AWS Lambda Ingestion Worker via S3 ObjectCreated events.
    """
    try:
        s3_client = boto3.client("s3")
        s3_key = f"general/{file.filename}"
        
        # Upload directly from the FastAPI in-memory file to S3
        s3_client.upload_fileobj(
            file.file,
            settings.RAW_BUCKET,
            s3_key
        )
        
        return {
            "status": "success",
            "message": f"File '{file.filename}' uploaded to S3! The Lambda ingestion worker has been triggered."
        }
        
    except Exception as e:
        logger.exception("Upload endpoint failed: %s", e)
        return {"status": "error", "message": str(e)}

@app.post("/query")
def query(request: QueryRequest):
    """
    Executes the LangGraph RAG flow with memory using a POST request.
    """
    q = request.q
    thread_id = request.thread_id

    initial_state = {
        "messages": [{"role": "user", "content": q}],
        "current_query": q,
        "documents": [],
        "plan": ["Start"],
        "status": "Initializing Graph..."
    }

    # Configuration for Memory (Thread ID)
    config = {"configurable": {"thread_id": thread_id}}

    try:
        final_output = rag_agent.invoke(initial_state, config=config)
        answer = final_output.get("final_answer")

        return {
            "question": q,
            "answer": answer,
            "thought_process": final_output.get("plan"),
            "status": final_output.get("status"),
            "sources": final_output.get("documents", [])
        }
    except Exception as e:
        logger.error("Backend execution failed: %s", e)
        return {
            "question": q,
            "answer": "I apologize, but I encountered an internal error while processing your request. Please try again later.",
            "thought_process": ["Error encountered during execution."],
            "status": "error",
            "sources": []
        }