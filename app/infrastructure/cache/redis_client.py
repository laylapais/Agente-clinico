import hashlib

import redis.asyncio as aioredis

from app.core.config.settings import get_settings
from app.core.logging.logger import get_logger

logger = get_logger(__name__)

_redis_client: aioredis.Redis | None = None  # type: ignore[type-arg]


def get_redis_client() -> "aioredis.Redis[str]":
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client  # type: ignore[return-value]


async def close_redis() -> None:
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


def make_key(*parts: str) -> str:
    combined = ":".join(parts)
    return f"clinical:{hashlib.sha256(combined.encode()).hexdigest()[:32]}"


async def get_cached(key: str) -> str | None:
    try:
        return await get_redis_client().get(key)
    except Exception as exc:
        logger.warning("redis_get_failed", key=key, error=str(exc))
        return None


async def set_cached(key: str, value: str, ttl: int | None = None) -> None:
    settings = get_settings()
    effective_ttl = ttl if ttl is not None else settings.CACHE_TTL
    try:
        await get_redis_client().setex(key, effective_ttl, value)
    except Exception as exc:
        logger.warning("redis_set_failed", key=key, error=str(exc))
