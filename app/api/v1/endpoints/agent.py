from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.evolution.orchestrator import EvolutionOrchestrator
from app.agents.evolution.schemas import AnalyzeRequest, AnalyzeResponse
from app.core.logging.logger import get_logger
from app.infrastructure.database.session import get_db
from app.repositories.patient_repository import PatientRepository
from app.repositories.visit_repository import VisitRepository
from app.services.analysis_service import AnalysisService

router = APIRouter()
logger = get_logger(__name__)


async def get_analysis_service(db: AsyncSession = Depends(get_db)) -> AnalysisService:
    patient_repo = PatientRepository(db)
    visit_repo = VisitRepository(db)
    orchestrator = EvolutionOrchestrator(patient_repo, visit_repo)
    return AnalysisService(orchestrator)


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_patient(
    request: AnalyzeRequest,
    service: AnalysisService = Depends(get_analysis_service),
) -> AnalyzeResponse:
    """Analyzes the clinical evolution of a patient given a natural language question."""
    logger.info("analyze_request", patient_id=request.patient_id)
    result = await service.analyze(request)
    logger.info(
        "analyze_response",
        patient_id=request.patient_id,
        confidence=result.confidence,
    )
    return result
