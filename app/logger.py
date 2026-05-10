"""
logger.py — Central logging configuration for the entire app.

Usage in any module:
    from app.logger import logger
    logger.info("Something happened")
    logger.error("Something broke: %s", e)
    logger.warning("Watch out")

All logs go to the console with timestamp, level, and module name.
"""

import logging
import sys


def _setup_logger() -> logging.Logger:
    logger = logging.getLogger("enterprise_rag")

    # Avoid adding duplicate handlers if this module is re-imported
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        fmt="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    # Suppress noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("boto3").setLevel(logging.WARNING)
    logging.getLogger("botocore").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    return logger


logger = _setup_logger()
