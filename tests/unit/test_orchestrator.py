import uuid
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.agents.evolution.orchestrator import EvolutionOrchestrator
from app.agents.evolution.schemas import AgentResponse, AnalyzeResponse
from app.infrastructure.database.models import Evolution, Patient, Visit


def _make_patient(code: str = "88675") -> Patient:
    return Patient(
        id=uuid.uuid4(),
        patient_code=code,
        name="Test Patient",
        age=50,
        sex="M",
    )


def _make_visits(patient_id: uuid.UUID, count: int = 5, recent: bool = True) -> list[Visit]:
    visits = []
    now = datetime.utcnow()
    for i in range(count):
        vid = uuid.uuid4()
        days = i * 3 if recent else 60 + i * 10
        v = Visit(
            id=vid,
            patient_id=patient_id,
            visit_date=now - timedelta(days=days),
            cid_code="M54.5",
            cid_description="Dor lombar",
            cbo_description="Clínica Médica",
        )
        v.evolution = Evolution(
            id=uuid.uuid4(),
            visit_id=vid,
            patient_id=patient_id,
            text="dor intensa presente" if recent else "paciente estável",
        )
        visits.append(v)
    return visits


class TestEvolutionOrchestrator:
    @pytest.fixture
    def mock_repos(self) -> tuple[AsyncMock, AsyncMock]:
        patient_repo = AsyncMock()
        visit_repo = AsyncMock()
        return patient_repo, visit_repo

    @pytest.fixture
    def settings_mock(self) -> MagicMock:
        s = MagicMock()
        s.RECENT_WINDOW_DAYS = 30
        return s

    async def test_raises_not_found_for_unknown_patient(
        self, mock_repos: tuple[AsyncMock, AsyncMock], settings_mock: MagicMock
    ) -> None:
        from app.core.exceptions.handlers import PatientNotFoundError

        patient_repo, visit_repo = mock_repos
        patient_repo.get_by_code.return_value = None

        orchestrator = EvolutionOrchestrator(patient_repo, visit_repo, settings_mock)
        with pytest.raises(PatientNotFoundError):
            await orchestrator.analyze("UNKNOWN", "Pergunta?")

    async def test_returns_analyze_response_for_known_patient(
        self, mock_repos: tuple[AsyncMock, AsyncMock], settings_mock: MagicMock
    ) -> None:
        patient_repo, visit_repo = mock_repos
        patient = _make_patient()
        visits = _make_visits(patient.id, 5)
        patient_repo.get_by_code.return_value = patient
        visit_repo.get_with_evolutions.return_value = visits

        with patch(
            "app.agents.evolution.orchestrator.run_analysis",
            new_callable=AsyncMock,
            return_value=AgentResponse(answer="Há sinais de piora."),
        ):
            orchestrator = EvolutionOrchestrator(patient_repo, visit_repo, settings_mock)
            result = await orchestrator.analyze("88675", "Piorou?")

        assert isinstance(result, AnalyzeResponse)
        assert result.confidence >= 0.0
        assert result.confidence <= 1.0
        assert result.answer == "Há sinais de piora."

    async def test_heuristics_called_before_llm(
        self, mock_repos: tuple[AsyncMock, AsyncMock], settings_mock: MagicMock
    ) -> None:
        """Validates that heuristic_score in PatientContext is computed before LLM call."""
        patient_repo, visit_repo = mock_repos
        patient = _make_patient()
        visits = _make_visits(patient.id, 8)
        patient_repo.get_by_code.return_value = patient
        visit_repo.get_with_evolutions.return_value = visits

        captured_context = {}

        async def capture_run(ctx, **kwargs):  # type: ignore[no-untyped-def]
            captured_context["ctx"] = ctx
            return AgentResponse(answer="ok")

        with patch("app.agents.evolution.orchestrator.run_analysis", side_effect=capture_run):
            orchestrator = EvolutionOrchestrator(patient_repo, visit_repo, settings_mock)
            await orchestrator.analyze("88675", "Piorou?")

        assert "ctx" in captured_context
        # heuristic_score is already computed and passed — LLM never runs calculations
        assert 0.0 <= captured_context["ctx"].heuristic_score <= 1.0

    async def test_returns_no_data_response_when_no_visits(
        self, mock_repos: tuple[AsyncMock, AsyncMock], settings_mock: MagicMock
    ) -> None:
        patient_repo, visit_repo = mock_repos
        patient = _make_patient()
        patient_repo.get_by_code.return_value = patient
        visit_repo.get_with_evolutions.return_value = []

        orchestrator = EvolutionOrchestrator(patient_repo, visit_repo, settings_mock)
        result = await orchestrator.analyze("88675", "Piorou?")

        assert result.confidence == 0.0
        assert result.evidence.recent_visits == 0
