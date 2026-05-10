"""
pgvector_service.py
====================
All vector store operations using SQLAlchemy ORM + pgvector extension.

ORM Models:
    DocumentEmbedding  — stores text chunks + their vector embeddings
    IngestionLog       — deduplication registry (one row per unique file)

Everything uses the shared engine from app.services.aws.db so there
is only ONE connection pool for the entire application.
"""

import uuid
import hashlib

from datetime import datetime
from sqlalchemy import Column, Text, Integer, DateTime, event, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Session
from pgvector.sqlalchemy import Vector

from app.config import settings
from app.services.aws.db import Base, SessionLocal, engine
from app.services.retrieval.embedding import embed_query
from app.logger import logger


# ─────────────────────────────────────────────────────────────────────────────
# ORM Models
# ─────────────────────────────────────────────────────────────────────────────

class DocumentEmbedding(Base):
    """
    One row = one text chunk from an ingested document.
    The `embedding` column is a pgvector VECTOR type — stored and
    searched natively inside PostgreSQL.
    """
    __tablename__ = settings.VECTOR_TABLE

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content     = Column(Text,     nullable=False)   # raw chunk text
    source      = Column(Text)                        # original filename
    source_type = Column(Text)                        # 'true', 'noisy', 'general'
    s3_path     = Column(Text)                        # s3://bucket/key
    file_hash   = Column(Text,     index=True)        # SHA-256 of original file
    embedding   = Column(Vector(settings.EMBEDDING_DIMS))  # 1024-dim Bedrock Titan v2
    created_at  = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<DocumentEmbedding source={self.source!r} id={self.id}>"


class IngestionLog(Base):
    """
    Deduplication registry — one row per unique file (identified by SHA-256 hash).
    The UNIQUE constraint on file_hash ensures a file can never be registered twice.
    """
    __tablename__ = "ingestion_log"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename    = Column(Text,     nullable=False)
    file_hash   = Column(Text,     nullable=False, unique=True, index=True)
    source_type = Column(Text)
    chunk_count = Column(Integer,  default=0)
    s3_path     = Column(Text)
    ingested_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<IngestionLog filename={self.filename!r} hash={self.file_hash[:12]}…>"


# ─────────────────────────────────────────────────────────────────────────────
# Schema bootstrap — idempotent, safe to call on every startup
# ─────────────────────────────────────────────────────────────────────────────

def ensure_table_exists():
    """
    1. Enables the pgvector extension (requires RDS parameter group — done in Terraform).
    2. Creates DocumentEmbedding and IngestionLog tables via ORM metadata.
    3. Creates the IVFFlat vector index for fast ANN search.

    Safe to call multiple times — all operations use IF NOT EXISTS.
    """
    if not engine:
        logfire.error("❌ No DB engine available — skipping table bootstrap")
        return

    with engine.connect() as conn:
        # pgvector extension must exist before the VECTOR column type works
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        conn.commit()

    # SQLAlchemy creates all tables that don't exist yet (reads __tablename__)
    Base.metadata.create_all(bind=engine, tables=[
        DocumentEmbedding.__table__,
        IngestionLog.__table__,
    ])

    # IVFFlat index — created separately because SQLAlchemy doesn't support
    # custom index methods (ivfflat) through the standard Index() API.
    with engine.connect() as conn:
        conn.execute(text(f"""
            CREATE INDEX IF NOT EXISTS {settings.VECTOR_TABLE}_embedding_idx
            ON {settings.VECTOR_TABLE}
            USING ivfflat (embedding vector_cosine_ops)
            WITH (lists = 100);
        """))
        conn.commit()

    logger.info("ORM tables ready: '%s' + 'ingestion_log'", settings.VECTOR_TABLE)


# ─────────────────────────────────────────────────────────────────────────────
# Hashing utility
# ─────────────────────────────────────────────────────────────────────────────

def compute_file_hash(file_path: str) -> str:
    """
    Computes SHA-256 hash of a file's raw bytes in 64 KB chunks.
    Returns a 64-character hex string that uniquely identifies the file CONTENT
    (not its name).
    """
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


# ─────────────────────────────────────────────────────────────────────────────
# Deduplication — check / register / delete
# ─────────────────────────────────────────────────────────────────────────────

def is_duplicate(file_hash: str) -> dict | None:
    """
    Checks whether a file with this SHA-256 hash was already ingested.

    Uses ORM: Session.query(IngestionLog).filter_by(file_hash=...).first()

    Returns:
        None  — file is NEW, proceed with ingestion.
        dict  — file already exists; contains filename, chunk_count, ingested_at.
    """
    db: Session = SessionLocal()
    try:
        record = (
            db.query(IngestionLog)
            .filter(IngestionLog.file_hash == file_hash)
            .first()                             # ← ORM equivalent of WHERE file_hash = %s LIMIT 1
        )
        if record is None:
            return None
        return {
            "filename":    record.filename,
            "source_type": record.source_type,
            "chunk_count": record.chunk_count,
            "ingested_at": str(record.ingested_at),
        }
    finally:
        db.close()


def mark_ingested(filename: str, file_hash: str, source_type: str,
                  chunk_count: int, s3_path: str):
    """
    Registers a successfully ingested file in the deduplication registry.

    Uses ORM merge() — inserts if the hash is new, updates if it already
    exists (handles --force re-indexing gracefully).
    """
    db: Session = SessionLocal()
    try:
        # Check if a record already exists (for --force re-index update)
        record = (
            db.query(IngestionLog)
            .filter(IngestionLog.file_hash == file_hash)
            .first()
        )
        if record:
            # Update existing row
            record.filename    = filename
            record.source_type = source_type
            record.chunk_count = chunk_count
            record.s3_path     = s3_path
            record.ingested_at = datetime.utcnow()
        else:
            # Insert new row
            record = IngestionLog(
                filename=filename,
                file_hash=file_hash,
                source_type=source_type,
                chunk_count=chunk_count,
                s3_path=s3_path,
            )
            db.add(record)

        db.commit()
        logger.info("Registered '%s' in IngestionLog (hash=%s…)", filename, file_hash[:12])
    except Exception as e:
        db.rollback()
        logger.error("mark_ingested failed: %s", e)
    finally:
        db.close()


def delete_by_file_hash(file_hash: str) -> int:
    """
    Deletes all DocumentEmbedding rows for a given file hash, then removes
    the IngestionLog record so mark_ingested() writes a fresh entry.

    Used when --force re-indexing an already-ingested file.
    Returns the count of deleted embedding rows.
    """
    db: Session = SessionLocal()
    try:
        # Delete all chunks belonging to this file
        deleted = (
            db.query(DocumentEmbedding)
            .filter(DocumentEmbedding.file_hash == file_hash)
            .delete(synchronize_session="fetch")   # ← ORM bulk delete
        )

        # Remove the registry entry
        db.query(IngestionLog)\
          .filter(IngestionLog.file_hash == file_hash)\
          .delete(synchronize_session="fetch")

        db.commit()
        logger.info("Deleted %d old chunks for hash=%s…", deleted, file_hash[:12])
        return deleted
    except Exception as e:
        db.rollback()
        logger.error("delete_by_file_hash failed: %s", e)
        return 0
    finally:
        db.close()


def list_ingested_files() -> list[dict]:
    """
    Returns all ingested files ordered by most recently ingested first.
    Used by the GET /files API endpoint.
    """
    db: Session = SessionLocal()
    try:
        records = (
            db.query(IngestionLog)
            .order_by(IngestionLog.ingested_at.desc())   # ← ORM ordering
            .all()
        )
        return [
            {
                "filename":    r.filename,
                "source_type": r.source_type,
                "chunk_count": r.chunk_count,
                "file_hash":   r.file_hash[:12] + "…",
                "ingested_at": str(r.ingested_at),
            }
            for r in records
        ]
    finally:
        db.close()


# ─────────────────────────────────────────────────────────────────────────────
# Write — insert document chunks with their embeddings
# ─────────────────────────────────────────────────────────────────────────────

def upsert_embeddings(chunks: list[str], embeddings: list[list[float]],
                      source: str, source_type: str,
                      s3_path: str, file_hash: str = None):
    """
    Bulk-inserts chunk/embedding pairs as DocumentEmbedding ORM objects.
    Uses db.add_all() for a single round-trip to the database.
    """
    db: Session = SessionLocal()
    try:
        objects = [
            DocumentEmbedding(
                content=chunk,
                source=source,
                source_type=source_type,
                s3_path=s3_path,
                file_hash=file_hash,
                embedding=vector,         # ← pgvector accepts a plain Python list
            )
            for chunk, vector in zip(chunks, embeddings)
        ]
        db.add_all(objects)               # ← single ORM bulk insert
        db.commit()
        logger.info("Inserted %d DocumentEmbedding rows via ORM", len(objects))
    except Exception as e:
        db.rollback()
        logger.error("upsert_embeddings failed: %s", e)
    finally:
        db.close()


# ─────────────────────────────────────────────────────────────────────────────
# Read — cosine similarity search
# ─────────────────────────────────────────────────────────────────────────────

def search_enterprise_knowledge(query: str, limit: int = 8) -> list[dict]:
    """
    Performs cosine-similarity search using pgvector's <=> operator.

    SQLAlchemy doesn't have a built-in cosine_distance() function, so we
    use .op("<=>") to emit the pgvector operator directly inside an ORM query.
    This keeps everything inside SQLAlchemy while using pgvector natively.
    """
    try:
        query_vector = embed_query(query)   # list[float] of length 1024

        db: Session = SessionLocal()
        try:
            results = (
                db.query(
                    DocumentEmbedding.content,
                    DocumentEmbedding.source,
                    DocumentEmbedding.source_type,
                    # cosine DISTANCE (0 = identical, 2 = opposite)
                    DocumentEmbedding.embedding.cosine_distance(query_vector).label("distance"),
                )
                .order_by(
                    DocumentEmbedding.embedding.cosine_distance(query_vector)  # ASC = most similar first
                )
                .limit(limit)
                .all()
            )

            return [
                {
                    "content": row.content,
                    "source":  row.source,
                    "score":   round(1 - row.distance, 4),   # convert distance → similarity
                }
                for row in results
            ]
        finally:
            db.close()

    except Exception as e:
        logger.exception("pgvector ORM search failed: %s", e)
        return []


# ─────────────────────────────────────────────────────────────────────────────
# Maintenance
# ─────────────────────────────────────────────────────────────────────────────

def wipe_collection():
    """Deletes ALL rows from both tables (full re-index mode)."""
    db: Session = SessionLocal()
    try:
        deleted_embeddings = db.query(DocumentEmbedding).delete()
        deleted_logs       = db.query(IngestionLog).delete()
        db.commit()
        logger.info("Wiped %d embeddings + %d ingestion_log rows", deleted_embeddings, deleted_logs)
    except Exception as e:
        db.rollback()
        logger.error("wipe_collection failed: %s", e)
    finally:
        db.close()
