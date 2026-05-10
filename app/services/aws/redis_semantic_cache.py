import logfire
from redisvl.extensions.llmcache import SemanticCache
from app.config import settings
from app.services.retrieval.embedding import embed_texts
from app.logger import logger


_cache = None


def init_cache():
    """Initializes the Redis Semantic Cache using Amazon ElastiCache."""
    global _cache

    if settings.LOCAL_MODE or not settings.REDIS_HOST:
        logger.warning("Redis cache disabled (LOCAL_MODE or missing REDIS_HOST)")
        return None

    try:
        redis_url = f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}"

        _cache = SemanticCache(
            name="rag_cache",
            prefix="semantic",
            redis_url=redis_url,
            distance_threshold=0.15,
        )

        try:
            _cache.index.create(dims=1024, overwrite=False)
            logger.info("Redis semantic cache initialized at %s (ElastiCache)", settings.REDIS_HOST)
        except Exception as e:
            logger.warning("Redis index error: %s — semantic caching disabled", e)
            _cache = None

        return _cache

    except Exception as e:
        logger.error("Redis cache connection failed: %s", e)
        _cache = None
        return None


def check_cache(query: str):
    """Checks if a semantically similar query exists in Redis."""
    if not _cache:
        return None
    try:
        vector = embed_texts([query])[0]
        results = _cache.check(vector=vector)
        if results:
            logger.info("Cache HIT — serving from Redis")
            return results[0]["response"]
        return None
    except Exception as e:
        logger.error("Cache check error: %s", e)
        return None


def update_cache(query: str, response: str):
    """Stores a new query-response pair in the semantic cache."""
    if not _cache:
        return
    try:
        vector = embed_texts([query])[0]
        _cache.store(prompt=query, response=response, vector=vector)
        logger.info("Cache updated with new response")
    except Exception as e:
        logger.error("Cache update error: %s", e)


init_cache()
