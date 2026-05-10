from app.logger import logger


def parse_text(file_path: str) -> str:
    """Parses plain text files."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        logger.info("Text file parsed: %d characters from %s", len(content), file_path)
        return content
    except Exception as e:
        logger.error("Text parse failed for %s: %s", file_path, e)
        raise
