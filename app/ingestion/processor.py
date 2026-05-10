import os
import sys
import json
import boto3

from botocore.exceptions import ClientError
from app.logger import logger

# Import local modules
from app.config import settings
from app.services.retrieval.embedding import embed_texts
from app.services.retrieval.pgvector_service import (
    ensure_table_exists,
    upsert_embeddings,
    wipe_collection,
    compute_file_hash,
    is_duplicate,
    mark_ingested,
    delete_by_file_hash,
)
from app.ingestion.loaders.pdf import parse_pdf
from app.ingestion.loaders.html import parse_html
from app.ingestion.loaders.text import parse_text
from app.ingestion.chunking.splitter import chunk_text

# Initialize S3 Client
s3_client = boto3.client("s3", region_name=settings.AWS_REGION)

# Bootstrap pgvector tables (document_embeddings + ingestion_log) on startup
ensure_table_exists()




def upload_to_s3(data, bucket_name: str, key: str, is_json: bool = False):
    """Uploads a file or JSON data to S3."""
    try:
            if is_json:
                s3_client.put_object(
                    Bucket=bucket_name,
                    Key=key,
                    Body=json.dumps(data),
                    ContentType="application/json",
                )
            else:
                s3_client.upload_file(data, bucket_name, key)
            logger.info("Uploaded to s3://%s/%s", bucket_name, key)
    except Exception as e:
            logger.error("S3 Upload Failed: %s", e)


def process_file(file_path: str, filename: str, source_type: str,
                 skip_raw_upload: bool = False, force: bool = False):
    """
    Orchestrates the parsing, chunking, embedding, and indexing of a single file.

    Deduplication logic (SHA-256 hash):
    ─────────────────────────────────────────────────────────────────────────
    1. Compute the SHA-256 hash of the file bytes BEFORE any processing.
    2. Query the ingestion_log table for this hash.
       • If found AND force=False  → SKIP  (already indexed, same content)
       • If found AND force=True   → DELETE old chunks, then re-index
       • If not found              → proceed with full ingestion
    ─────────────────────────────────────────────────────────────────────────

    Args:
        file_path:        Local path to the file
        filename:         Original name of the file
        source_type:      'true', 'noisy', etc.
        skip_raw_upload:  True when file is ALREADY in S3 (prevents infinite loops)
        force:            True to re-index even if the file already exists
    """
    logger.info("Processing file: %s (type=%s)", filename, source_type)
    try:
        # ── STEP 1: Compute SHA-256 hash ──────────────────────────────
            file_hash = compute_file_hash(file_path)
            logger.info("File hash: %s... (%s)", file_hash[:16], filename)

            # ── STEP 2: Deduplication check ───────────────────────────────
            existing = is_duplicate(file_hash)

            if existing:
                if not force:
                    logger.warning(
                        "DUPLICATE SKIPPED: '%s' already ingested on %s as '%s' (%d chunks). Use --force to re-index.",
                        filename, existing['ingested_at'], existing['filename'], existing['chunk_count']
                    )
                    return {
                        "status": "duplicate",
                        "filename": filename,
                        "original_filename": existing["filename"],
                        "ingested_at": existing["ingested_at"],
                        "chunk_count": existing["chunk_count"],
                    }
                else:
                    logger.info("FORCE RE-INDEX: Deleting %d old chunks for '%s'...", existing['chunk_count'], filename)
                    delete_by_file_hash(file_hash)

            # ── STEP 3: Upload RAW file to S3 ────────────────────────────
            raw_s3_key = f"{source_type}/{filename}"
            if not skip_raw_upload:
                upload_to_s3(file_path, settings.RAW_BUCKET, raw_s3_key)
            else:
                logger.info("Skipping RAW upload (already in S3)")

            # ── STEP 4: Extract Text based on extension ───────────────────
            ext = filename.lower().split('.')[-1]
            if ext == 'pdf':
                full_text = parse_pdf(file_path)
            elif ext in ['html', 'htm']:
                full_text = parse_html(file_path)
            elif ext == 'txt':
                full_text = parse_text(file_path)
            elif ext in ['docx', 'pptx']:
                from app.ingestion.loaders.office import parse_office
                full_text = parse_office(file_path)
            else:
                logger.warning("Skipping unsupported file type: %s", filename)
                return {"status": "unsupported", "filename": filename}

            if not full_text or not full_text.strip():
                logger.warning("No text extracted from %s", filename)
                return {"status": "empty", "filename": filename}

            # ── STEP 5: Chunk ─────────────────────────────────────────────
            chunks = chunk_text(full_text)
            if not chunks:
                return {"status": "no_chunks", "filename": filename}

            # ── STEP 6: Upload PROCESSED metadata to S3 ───────────────────
            processed_data = {
                "filename": filename,
                "chunks": chunks,
                "source_type": source_type,
                "file_hash": file_hash,
            }
            processed_s3_key = f"{source_type}/{filename}.json"
            upload_to_s3(processed_data, settings.PROCESSED_BUCKET, processed_s3_key, is_json=True)

            # ── STEP 7: Embed + Index into pgvector ───────────────────────
            # PostgreSQL does not allow null bytes in TEXT fields
            chunks = [chunk.replace("\x00", "") for chunk in chunks]
            embeddings = embed_texts(chunks)
            s3_ref = f"s3://{settings.RAW_BUCKET}/{raw_s3_key}"

            upsert_embeddings(
                chunks=chunks,
                embeddings=embeddings,
                source=filename,
                source_type=source_type,
                s3_path=s3_ref,
                file_hash=file_hash,
            )
            logger.info("Indexed %d chunks into pgvector", len(chunks))

            # ── STEP 8: Register in ingestion_log (dedup registry) ────────
            mark_ingested(
                filename=filename,
                file_hash=file_hash,
                source_type=source_type,
                chunk_count=len(chunks),
                s3_path=s3_ref,
            )

            return {
                "status": "success",
                "filename": filename,
                "chunk_count": len(chunks),
                "file_hash": file_hash[:16] + "…",
            }

    except Exception as e:
        logger.exception("Error processing %s: %s", filename, e)
        return {
                "status": "error",
                "filename": filename,
                "error": str(e),
            }



def run_universal_ingestion(base_dir: str, explicit_source_type: str = None,
                             wipe: bool = False, force: bool = False):
    """
    Scans a local directory and ingests all supported files.

    CLI flags:
        --wipe   Delete ALL vectors and start from scratch
        --force  Re-index files even if they were previously ingested
    """
    logger.info("Universal Ingestion Started in %s", base_dir)
    if wipe:
        logger.info("Wiping all vectors and ingestion_log...")
        wipe_collection()

    subdirs = [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]

    if not subdirs:
        source_type = explicit_source_type or "general"
        process_directory(base_dir, source_type, force=force)
    else:
        for subdir in subdirs:
            source_type = (
                "true"  if "true"  in subdir.lower() else
                "noisy" if "noisy" in subdir.lower() else
                subdir
            )
            dir_path = os.path.join(base_dir, subdir)
            process_directory(dir_path, source_type, force=force)


def process_directory(dir_path: str, source_type: str, force: bool = False):
    files = [f for f in os.listdir(dir_path) if os.path.isfile(os.path.join(dir_path, f))]
    results = {"success": 0, "duplicate": 0, "error": 0, "skipped": 0}

    for filename in files:
        file_path = os.path.join(dir_path, filename)
        result = process_file(file_path, filename, source_type,
                              skip_raw_upload=False, force=force)
        status = result.get("status", "error")
        if status == "success":
            results["success"] += 1
        elif status == "duplicate":
            results["duplicate"] += 1
        elif status == "error":
            results["error"] += 1
        else:
            results["skipped"] += 1

    logger.info(
        "Directory '%s' complete — %d indexed, %d duplicates skipped, %d errors, %d unsupported",
        dir_path, results['success'], results['duplicate'], results['error'], results['skipped']
    )


if __name__ == "__main__":
    # Usage examples:
    #   python -m app.ingestion.processor DATA/
    #   python -m app.ingestion.processor DATA/ --force
    #   python -m app.ingestion.processor DATA/ --wipe
    wipe_requested  = "--wipe"  in sys.argv
    force_requested = "--force" in sys.argv

    clean_args = [a for a in sys.argv if a not in ("--wipe", "--force")]
    target_dir   = clean_args[1] if len(clean_args) > 1 else "DATA"
    explicit_type = clean_args[2] if len(clean_args) > 2 else None

    if os.path.exists(target_dir):
        run_universal_ingestion(
            target_dir,
            explicit_source_type=explicit_type,
            wipe=wipe_requested,
            force=force_requested,
        )
        logger.info("Ingestion job completed")
    else:
        print(f"Error: Path '{target_dir}' does not exist.")
