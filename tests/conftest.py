import uuid
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.agents.evolution.schemas import AgentResponse, AnalyzeResponse, EvidenceData
from app.infrastructure.database.models import Evolution, Patient, Visit


@pytest.fixture
def sample_patient() -> Patient:
    return Patient(
        id=uuid.uuid4(),
        patient_code="88675",
        name="João Pedro Nascimento",
        age=53,
        sex="M",
    )


@pytest.fixture
def sample_visits(sample_patient: Patient) -> list[Visit]:
    """10 visits: 7 recent (last 30 days) + 3 historical, all with evolutions."""
    visits = []
    now = datetime.utcnow()

    for i in range(7):
        visit_id = uuid.uuid4()
        visit = Visit(
            id=visit_id,
            patient_id=sample_patient.id,
            visit_date=now - timedelta(days=i * 3),
            cid_code="M54.5",
            cid_description="Dor lombar",
            cbo_description="Fisioterapia",
        )
        evo = Evolution(
            id=uuid.uuid4(),
            visit_id=visit_id,
            patient_id=sample_patient.id,
            text="Paciente com dor intensa e piora funcional",
        )
        visit.evolution = evo
        visits.append(visit)

    for i in range(3):
        visit_id = uuid.uuid4()
        visit = Visit(
            id=visit_id,
            patient_id=sample_patient.id,
            visit_date=now - timedelta(days=60 + i * 15),
            cid_code="M54.5",
            cid_description="Dor lombar",
            cbo_description="Clínica Médica",
        )
        evo = Evolution(
            id=uuid.uuid4(),
            visit_id=visit_id,
            patient_id=sample_patient.id,
            text="Paciente estável, sem queixas relevantes",
        )
        visit.evolution = evo
        visits.append(visit)

    return visits


@pytest.fixture
def mock_agent_response() -> AgentResponse:
    return AgentResponse(answer="Há sinais de piora recente baseados nos dados clínicos.")


@pytest.fixture
def mock_analyze_response() -> AnalyzeResponse:
    return AnalyzeResponse(
        answer="Há sinais de piora recente.",
        confidence=0.7,
        explanation=["frequência de atendimentos aumentou", "evoluções recentes possuem termos negativos"],
        evidence=EvidenceData(
            recent_visits=7,
            avg_interval_days=3.0,
            detected_terms=["dor intensa", "piora funcional"],
        ),
    )


@pytest.fixture
def async_client():  # type: ignore[no-untyped-def]
    """HTTP client with mocked LLM and DB dependencies."""
    from app.main import app

    with patch("app.agents.evolution.agent.get_agent") as mock_get_agent:
        mock_agent_inst = MagicMock()
        mock_result = MagicMock()
        mock_result.output = AgentResponse(answer="Há sinais de piora recente.")
        mock_agent_inst.run = AsyncMock(return_value=mock_result)
        mock_get_agent.return_value = mock_agent_inst

        async def _client():  # type: ignore[no-untyped-def]
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                yield client

        return _client
