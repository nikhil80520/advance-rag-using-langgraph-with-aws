from bs4 import BeautifulSoup
from app.logger import logger


def parse_html(file_path: str) -> str:
    """
    Parses HTML content using BeautifulSoup.
    Cleans scripts, styles, and extracts readable text for RAG.
    """
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        soup = BeautifulSoup(content, "html.parser")

        # Remove junk elements
        for tag in soup(["script", "style", "meta", "noscript"]):
            tag.decompose()

        text = soup.get_text(separator="\n")

        # Collapse whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text_clean = "\n".join(chunk for chunk in chunks if chunk)

        logger.info("HTML parsed: %d characters extracted from %s", len(text_clean), file_path)
        return text_clean

    except Exception as e:
        logger.error("HTML parse failed for %s: %s", file_path, e)
        raise
