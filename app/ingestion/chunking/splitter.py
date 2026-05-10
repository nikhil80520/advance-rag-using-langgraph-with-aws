from typing import List
from app.logger import logger


def chunk_text(text: str, chunk_size: int = 1500) -> List[str]:
    """
    Simple semantic-ish chunker that splits by paragraphs.
    Ensures chunks do not exceed the specified size.
    """
    if not text.strip():
        return []

    paragraphs = text.split("\n\n")
    chunks = []
    current_chunk = ""

    for p in paragraphs:
        if len(p) >= chunk_size:
            # If the paragraph itself is too large, flush current and slice the large paragraph
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
                current_chunk = ""
            for i in range(0, len(p), chunk_size):
                chunks.append(p[i:i+chunk_size])
        elif len(current_chunk) + len(p) < chunk_size:
            current_chunk += p + "\n\n"
        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = p + "\n\n"

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    valid_chunks = [c for c in chunks if c.strip()]
    logger.info("Generated %d chunks from %d characters", len(valid_chunks), len(text))
    return valid_chunks
