import time
from flashrank import Ranker, RerankRequest
from app.logger import logger

_ranker = None


def _get_ranker() -> Ranker:
    """Initializes FlashRank lazily on first use."""
    global _ranker
    if _ranker is None:
        logger.info("Initializing FlashRank model (ms-marco-MiniLM-L-6-v2)...")
        try:
            _ranker = Ranker(cache_dir="/tmp/flashrank")
        except Exception:
            _ranker = Ranker()
    return _ranker


def rerank_documents(query: str, documents: list[str], top_n: int = 5) -> list[str]:
    """
    Refines retrieval results by re-scoring documents against the query.
    Uses a Cross-Encoder (FlashRank) which is more precise than cosine similarity.
    """
    if not documents:
        return []

    start_time = time.time()
    logger.info("Sending %d docs to FlashRank Cross-Encoder...", len(documents))

    try:
        ranker = _get_ranker()
        passages = [{"id": i, "text": doc} for i, doc in enumerate(documents)]
        request = RerankRequest(query=query, passages=passages)
        results = ranker.rerank(request)

        reranked_docs = [res["text"] for res in results[:top_n]]

        duration = time.time() - start_time
        top_score = results[0]["score"] if results else "N/A"
        logger.info("Reranking done in %.2fs — top score: %s", duration, top_score)

        return reranked_docs

    except Exception as e:
        logger.error("Reranking failed: %s — falling back to original order", e)
        return documents[:top_n]
