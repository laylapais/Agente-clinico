from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.agents.evolution.schemas import AnalyzeRequest, AnalyzeResponse, EvidenceData
from app.services.analysis_service import AnalysisService


def _make_response() -> AnalyzeResponse:
    return AnalyzeResponse(
        answer="Há sinais de piora.",
        confidence=0.7,
        explanation=["frequência aumentou"],
        evidence=EvidenceData(recent_visits=5, avg_interval_days=3.0, detected_terms=["piora"]),
    )


class TestAnalysisService:
    @pytest.fixture
    def mock_orchestrator(self) -> AsyncMock:
        return AsyncMock()

    async def test_cache_miss_calls_orchestrator(self, mock_orchestrator: AsyncMock) -> None:
        response = _make_response()
        mock_orchestrator.analyze.return_value = response

        with (
            patch("app.services.analysis_service.cache.get_cached", new_callable=AsyncMock, return_value=None),
            patch("app.services.analysis_service.cache.set_cached", new_callable=AsyncMock),
        ):
            service = AnalysisService(mock_orchestrator)
            result = await service.analyze(AnalyzeRequest(patient_id="88675", question="Piorou?"))

        mock_orchestrator.analyze.assert_called_once_with("88675", "Piorou?", model="gpt-4o")
        assert result.confidence == 0.7

    async def test_cache_hit_skips_orchestrator(self, mock_orchestrator: AsyncMock) -> None:
        cached_json = _make_response().model_dump_json()

        with patch(
            "app.services.analysis_service.cache.get_cached",
            new_callable=AsyncMock,
            return_value=cached_json,
        ):
            service = AnalysisService(mock_orchestrator)
            result = await service.analyze(AnalyzeRequest(patient_id="88675", question="Piorou?"))

        mock_orchestrator.analyze.assert_not_called()
        assert result.confidence == 0.7

    async def test_patient_not_found_propagates(self, mock_orchestrator: AsyncMock) -> None:
        from app.core.exceptions.handlers import PatientNotFoundError

        mock_orchestrator.analyze.side_effect = PatientNotFoundError("NOTEXIST")

        with patch(
            "app.services.analysis_service.cache.get_cached",
            new_callable=AsyncMock,
            return_value=None,
        ):
            service = AnalysisService(mock_orchestrator)
            with pytest.raises(PatientNotFoundError):
                await service.analyze(AnalyzeRequest(patient_id="NOTEXIST", question="Piorou?"))

    async def test_result_is_cached_after_miss(self, mock_orchestrator: AsyncMock) -> None:
        response = _make_response()
        mock_orchestrator.analyze.return_value = response

        with (
            patch("app.services.analysis_service.cache.get_cached", new_callable=AsyncMock, return_value=None),
            patch("app.services.analysis_service.cache.set_cached", new_callable=AsyncMock) as mock_set,
        ):
            service = AnalysisService(mock_orchestrator)
            await service.analyze(AnalyzeRequest(patient_id="88675", question="Piorou?"))

        mock_set.assert_called_once()
