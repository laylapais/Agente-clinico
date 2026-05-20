from app.agents.evolution.orchestrator import EvolutionOrchestrator
from app.agents.evolution.schemas import AnalyzeRequest, AnalyzeResponse
from app.core.logging.logger import get_logger
from app.infrastructure.cache import redis_client as cache

logger = get_logger(__name__)


class AnalysisService:
    def __init__(self, orchestrator: EvolutionOrchestrator) -> None:
        self._orchestrator = orchestrator

    async def analyze(self, request: AnalyzeRequest) -> AnalyzeResponse:
        cache_key = cache.make_key("analysis", request.patient_id, request.question, request.model or "default")

        cached = await cache.get_cached(cache_key)
        if cached:
            logger.info("cache_hit", patient_id=request.patient_id)
            return AnalyzeResponse.model_validate_json(cached)

        logger.info("cache_miss", patient_id=request.patient_id)
        response = await self._orchestrator.analyze(request.patient_id, request.question, model=request.model)

        await cache.set_cached(cache_key, response.model_dump_json())

        return response
