"""Orchestrates the full clinical analysis pipeline.

Flow: repository → heuristics → NLP → PatientContext → LLM agent → AnalyzeResponse
"""

from datetime import datetime, timedelta

from app.agents.evolution.agent import run_analysis
from app.agents.evolution.heuristics import compute_heuristic_result
from app.agents.evolution.schemas import AnalyzeResponse, EvidenceData, PatientContext
from app.agents.evolution.tools import NEGATIVE_TERMS, extract_clinical_terms
from app.core.config.settings import get_settings
from app.core.exceptions.handlers import PatientNotFoundError
from app.core.logging.logger import get_logger
from app.repositories.patient_repository import PatientRepository
from app.repositories.visit_repository import VisitRepository

logger = get_logger(__name__)


class EvolutionOrchestrator:
    def __init__(
        self,
        patient_repo: PatientRepository,
        visit_repo: VisitRepository,
        settings_override: object | None = None,
    ) -> None:
        self._patient_repo = patient_repo
        self._visit_repo = visit_repo
        self._settings = settings_override or get_settings()

    async def analyze(self, patient_code: str, question: str, model: str = "") -> AnalyzeResponse:
        logger.info("orchestrator_start", patient_code=patient_code)

        patient = await self._patient_repo.get_by_code(patient_code)
        if patient is None:
            raise PatientNotFoundError(patient_code)

        all_visits = await self._visit_repo.get_with_evolutions(patient.id)
        if not all_visits:
            return AnalyzeResponse(
                answer="Não há dados clínicos suficientes para análise.",
                confidence=0.0,
                explanation=["nenhum atendimento registrado"],
                evidence=EvidenceData(
                    recent_visits=0, avg_interval_days=0.0, detected_terms=[]
                ),
            )

        recent_window = int(getattr(self._settings, "RECENT_WINDOW_DAYS", 30))
        now = datetime.utcnow()
        cutoff = now - timedelta(days=recent_window)

        recent_visits = [v for v in all_visits if v.visit_date >= cutoff]
        recent_texts = [
            v.evolution.text for v in recent_visits if v.evolution
        ]

        detected_terms = extract_clinical_terms(recent_texts, NEGATIVE_TERMS)

        heuristic = compute_heuristic_result(
            all_visits, detected_terms, recent_window, now
        )

        historical_visits = [v for v in all_visits if v.visit_date < cutoff]
        historical_dates = [v.visit_date for v in historical_visits]
        historical_avg = (
            sum(
                (historical_dates[i + 1] - historical_dates[i]).days
                for i in range(len(historical_dates) - 1)
            )
            / (len(historical_dates) - 1)
            if len(historical_dates) >= 2
            else 0.0
        )

        context = PatientContext(
            patient_id=patient_code,
            question=question,
            total_visits=len(all_visits),
            recent_visits=heuristic.recent_visits,
            avg_interval_days=heuristic.avg_interval_days,
            historical_avg_interval=round(historical_avg, 1),
            recent_frequency=round(len(recent_visits) / recent_window, 4),
            historical_frequency=round(len(historical_visits) / 90, 4),
            detected_terms=detected_terms,
            heuristic_score=heuristic.score,
            recent_evolution_texts=recent_texts[:5],
        )

        agent_response = await run_analysis(context, model=model)

        logger.info(
            "orchestrator_complete",
            patient_code=patient_code,
            confidence=heuristic.score,
            detected_terms=detected_terms,
        )

        return AnalyzeResponse(
            answer=agent_response.answer,
            confidence=heuristic.score,
            explanation=heuristic.explanations,
            evidence=EvidenceData(
                recent_visits=heuristic.recent_visits,
                avg_interval_days=heuristic.avg_interval_days,
                detected_terms=detected_terms,
            ),
        )
