from unstructured.partition.auto import partition
from app.logger import logger


def parse_office(file_path: str) -> str:
    """
    Parses Office documents (.docx, .pptx) using the Unstructured library.
    Automatically detects format based on file extension.
    """
    try:
        elements = partition(filename=file_path)
        full_text = "\n".join([str(el) for el in elements])

        if not full_text.strip():
            logger.warning("Unstructured returned empty text for: %s", file_path)
        else:
            logger.info("Office doc parsed: %d characters from %s", len(full_text), file_path)

        return full_text

    except Exception as e:
        logger.error("Office parse failed for %s: %s", file_path, e)
        raise
