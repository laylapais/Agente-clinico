import uuid
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.agents.evolution.schemas import AgentResponse, AnalyzeResponse, EvidenceData
from app.infrastructure.database.models import Evolution, Patient, Visit
from app.main import app


def _make_patient(code: str = "88675") -> Patient:
    return Patient(
        id=uuid.uuid4(),
        patient_code=code,
        name="João Teste",
        age=50,
        sex="M",
    )


def _make_visits(patient_id: uuid.UUID) -> list[Visit]:
    visits = []
    now = datetime.utcnow()
    for i in range(5):
        vid = uuid.uuid4()
        v = Visit(
            id=vid,
            patient_id=patient_id,
            visit_date=now - timedelta(days=i * 5),
            cid_code="M54.5",
            cid_description="Dor lombar",
            cbo_description="Clínica Médica",
        )
        v.evolution = Evolution(
            id=uuid.uuid4(),
            visit_id=vid,
            patient_id=patient_id,
            text="piora observada" if i < 3 else "estável",
        )
        visits.append(v)
    return visits


@pytest.fixture
def mock_deps():  # type: ignore[no-untyped-def]
    """Patches both the DB session and litellm.acompletion."""
    patient = _make_patient()
    visits = _make_visits(patient.id)

    mock_llm_response = MagicMock()
    mock_llm_response.choices = [MagicMock()]
    mock_llm_response.choices[0].message.content = AgentResponse(
        answer="Há sinais de piora recente."
    ).model_dump_json()

    with (
        patch("app.repositories.patient_repository.PatientRepository.get_by_code", new_callable=AsyncMock, return_value=patient),
        patch("app.repositories.visit_repository.VisitRepository.get_with_evolutions", new_callable=AsyncMock, return_value=visits),
        patch("app.infrastructure.llm.client.litellm.acompletion", new_callable=AsyncMock, return_value=mock_llm_response),
        patch("app.infrastructure.cache.redis_client.get_cached", new_callable=AsyncMock, return_value=None),
        patch("app.infrastructure.cache.redis_client.set_cached", new_callable=AsyncMock),
    ):
        yield


class TestAnalyzeEndpoint:
    async def test_valid_request_returns_200(self, mock_deps: None) -> None:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/agent/analyze",
                json={"patient_id": "88675", "question": "Paciente piorou nos últimos 7 dias?"},
            )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "confidence" in data
        assert "explanation" in data
        assert "evidence" in data
        assert 0.0 <= data["confidence"] <= 1.0

    async def test_patient_not_found_returns_404(self) -> None:
        with (
            patch("app.repositories.patient_repository.PatientRepository.get_by_code", new_callable=AsyncMock, return_value=None),
            patch("app.infrastructure.cache.redis_client.get_cached", new_callable=AsyncMock, return_value=None),
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/agent/analyze",
                    json={"patient_id": "NOTEXIST", "question": "Como está?"},
                )
        assert response.status_code == 404
        assert response.json()["error"] == "patient_not_found"

    async def test_short_question_returns_422(self) -> None:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/agent/analyze",
                json={"patient_id": "88675", "question": "ok"},
            )
        assert response.status_code == 422

    async def test_missing_patient_id_returns_422(self) -> None:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/agent/analyze",
                json={"question": "Como está o paciente?"},
            )
        assert response.status_code == 422

    async def test_response_has_correlation_id_header(self, mock_deps: None) -> None:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/agent/analyze",
                json={"patient_id": "88675", "question": "Paciente piorou nos últimos 7 dias?"},
            )
        assert "x-correlation-id" in response.headers
