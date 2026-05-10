"""
db.py — Single shared SQLAlchemy engine + session factory.
All models import Base and SessionLocal from here.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings
from app.logger import logger


def _build_db_url() -> str:
    return (
        f"postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASS}"
        f"@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    )


Base = declarative_base()

try:
    engine = create_engine(
        _build_db_url(),
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )
    SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    logger.info("SQLAlchemy engine created (RDS PostgreSQL)")
except Exception as e:
    logger.error("Engine creation failed: %s", e)
    engine = None
    SessionLocal = None
