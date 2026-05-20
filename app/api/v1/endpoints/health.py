from fastapi import APIRouter
from sqlalchemy import text

from app.core.config.settings import get_settings
from app.core.logging.logger import get_logger
from app.infrastructure.cache.redis_client import get_redis_client
from app.infrastructure.database.session import get_engine

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Returns the health status of the application and its dependencies."""
    settings = get_settings()
    status: dict[str, str] = {"status": "healthy", "version": settings.APP_VERSION}

    # Database check
    try:
        async with get_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
        status["database"] = "connected"
    except Exception as exc:
        logger.warning("health_db_failed", error=str(exc))
        status["database"] = "unavailable"
        status["status"] = "degraded"

    # Redis check
    try:
        await get_redis_client().ping()
        status["cache"] = "connected"
    except Exception as exc:
        logger.warning("health_redis_failed", error=str(exc))
        status["cache"] = "unavailable"
        status["status"] = "degraded"

    return status
