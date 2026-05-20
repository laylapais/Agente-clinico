import pytest

from app.agents.evolution.prompts import build_user_prompt
from app.agents.evolution.schemas import PatientContext


@pytest.fixture
def sample_context() -> PatientContext:
    return PatientContext(
        patient_id="88675",
        question="Paciente piorou nos últimos 7 dias?",
        total_visits=10,
        recent_visits=7,
        avg_interval_days=3.0,
        historical_avg_interval=20.0,
        recent_frequency=0.2333,
        historical_frequency=0.0333,
        detected_terms=["dor intensa", "piora funcional"],
        heuristic_score=0.7,
        recent_evolution_texts=["Paciente com dor intensa", "Piora funcional observada"],
    )


class TestBuildUserPrompt:
    def test_contains_patient_id(self, sample_context: PatientContext) -> None:
        prompt = build_user_prompt(sample_context)
        assert "88675" in prompt

    def test_contains_question(self, sample_context: PatientContext) -> None:
        prompt = build_user_prompt(sample_context)
        assert "piorou nos últimos 7 dias" in prompt

    def test_contains_total_visits(self, sample_context: PatientContext) -> None:
        prompt = build_user_prompt(sample_context)
        assert "10" in prompt

    def test_contains_heuristic_score(self, sample_context: PatientContext) -> None:
        prompt = build_user_prompt(sample_context)
        assert "0.70" in prompt

    def test_contains_detected_terms(self, sample_context: PatientContext) -> None:
        prompt = build_user_prompt(sample_context)
        assert "dor intensa" in prompt
        assert "piora funcional" in prompt

    def test_contains_recent_texts(self, sample_context: PatientContext) -> None:
        prompt = build_user_prompt(sample_context)
        assert "Paciente com dor intensa" in prompt

    def test_empty_terms_shows_nenhum(self) -> None:
        ctx = PatientContext(
            patient_id="1001",
            question="Como está o paciente?",
            total_visits=3,
            recent_visits=0,
            avg_interval_days=0.0,
            historical_avg_interval=15.0,
            recent_frequency=0.0,
            historical_frequency=0.033,
            detected_terms=[],
            heuristic_score=0.0,
            recent_evolution_texts=[],
        )
        prompt = build_user_prompt(ctx)
        assert "nenhum" in prompt

    def test_returns_string(self, sample_context: PatientContext) -> None:
        assert isinstance(build_user_prompt(sample_context), str)
