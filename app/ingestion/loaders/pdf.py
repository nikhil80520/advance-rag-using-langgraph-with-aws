import io
from pypdf import PdfReader, PdfWriter
from app.logger import logger


def parse_pdf(file_path: str) -> str:
    """
    Parses a PDF file locally using pypdf.
    Automatically handles multi-page PDFs by reading all pages.
    No external API needed — runs fully offline.
    """
    try:
        reader = PdfReader(file_path)
        total_pages = len(reader.pages)
        logger.info("Parsing PDF: %s (%d pages)", file_path, total_pages)

        full_text = ""
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            full_text += page_text + "\n"

        if not full_text.strip():
            logger.warning("pypdf returned empty text for: %s", file_path)
        else:
            logger.info("PDF parsed successfully: %d characters extracted", len(full_text))

        return full_text

    except Exception as e:
        logger.error("PDF parse failed for %s: %s", file_path, e)
        raise
