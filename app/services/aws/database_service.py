"""
database_service.py — Audit logging of RAG queries into query_logs table.
"""

from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, JSON, Float

from app.services.aws.db import Base, SessionLocal, engine
from app.logger import logger


class QueryLog(Base):
    __tablename__ = "query_logs"

    id            = Column(String,   primary_key=True)
    query         = Column(Text)
    response      = Column(Text)
    latency       = Column(Float)
    timestamp     = Column(DateTime, default=datetime.utcnow)
    metadata_info = Column(JSON)


def init_query_log_table():
    """Creates the query_logs table if it doesn't exist."""
    try:
        if engine:
            Base.metadata.create_all(bind=engine, tables=[QueryLog.__table__])
            logger.info("query_logs table ready")
    except Exception as e:
        logger.error("query_logs table creation failed: %s", e)


def log_query_to_db(query_id: str, query: str, response: str,
                    latency: float, metadata: dict = None):
    """Appends one row to query_logs for audit trail."""
    if not SessionLocal:
        return
    db = SessionLocal()
    try:
        entry = QueryLog(
            id=query_id,
            query=query,
            response=response,
            latency=latency,
            metadata_info=metadata,
        )
        db.add(entry)
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error("DB logging failed: %s", e)
    finally:
        db.close()
