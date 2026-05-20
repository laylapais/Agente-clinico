import uuid
from datetime import datetime, timedelta

import pytest

from app.agents.evolution.heuristics import (
    _compute_avg_interval,
    compute_frequency_score,
    compute_heuristic_result,
    compute_interval_score,
    compute_term_score,
)
from app.infrastructure.database.models import Evolution, Visit


def make_visit(days_ago: int, patient_id: uuid.UUID | None = None) -> Visit:
    pid = patient_id or uuid.uuid4()
    visit_id = uuid.uuid4()
    v = Visit(
        id=visit_id,
        patient_id=pid,
        visit_date=datetime.utcnow() - timedelta(days=days_ago),
        cid_code="M54.5",
        cid_description="Dor lombar",
        cbo_description="Clínica Médica",
    )
    v.evolution = Evolution(
        id=uuid.uuid4(), visit_id=visit_id, patient_id=pid, text="texto"
    )
    return v


class TestComputeFrequencyScore:
    def test_higher_recent_frequency_returns_positive_score(self) -> None:
        score = compute_frequency_score(recent_visits=10, historical_visits=3)
        assert score > 0.0

    def test_equal_frequency_returns_zero(self) -> None:
        score = compute_frequency_score(recent_visits=3, historical_visits=9, days_recent=30, days_historical=90)
        assert score == pytest.approx(0.0)

    def test_lower_recent_frequency_returns_zero(self) -> None:
        score = compute_frequency_score(recent_visits=1, historical_visits=20)
        assert score == 0.0

    def test_score_capped_at_0_3(self) -> None:
        score = compute_frequency_score(recent_visits=100, historical_visits=1)
        assert score <= 0.3

    def test_zero_days_returns_zero(self) -> None:
        score = compute_frequency_score(recent_visits=5, historical_visits=3, days_recent=0)
        assert score == 0.0

    def test_no_historical_visits_returns_positive(self) -> None:
        score = compute_frequency_score(recent_visits=5, historical_visits=0)
        assert score == 0.2


class TestComputeIntervalScore:
    def test_reduced_interval_returns_positive(self) -> None:
        score = compute_interval_score(recent_avg=2.0, historical_avg=15.0)
        assert score > 0.0

    def test_increased_interval_returns_zero(self) -> None:
        score = compute_interval_score(recent_avg=20.0, historical_avg=5.0)
        assert score == 0.0

    def test_equal_intervals_return_zero(self) -> None:
        score = compute_interval_score(recent_avg=7.0, historical_avg=7.0)
        assert score == 0.0

    def test_score_capped_at_0_3(self) -> None:
        score = compute_interval_score(recent_avg=0.1, historical_avg=30.0)
        assert score <= 0.3

    def test_zero_historical_returns_zero(self) -> None:
        score = compute_interval_score(recent_avg=5.0, historical_avg=0.0)
        assert score == 0.0


class TestComputeTermScore:
    def test_no_terms_returns_zero(self) -> None:
        assert compute_term_score([]) == 0.0

    def test_one_term_returns_0_1(self) -> None:
        assert compute_term_score(["piora"]) == pytest.approx(0.1)

    def test_four_terms_returns_0_4(self) -> None:
        assert compute_term_score(["piora", "edema", "dor intensa", "incapacidade"]) == pytest.approx(0.4)

    def test_many_terms_capped_at_0_4(self) -> None:
        terms = ["piora"] * 10
        assert compute_term_score(terms) == pytest.approx(0.4)


class TestComputeAvgInterval:
    def test_two_dates_returns_difference(self) -> None:
        d1 = datetime(2026, 1, 1)
        d2 = datetime(2026, 1, 11)
        assert _compute_avg_interval([d1, d2]) == 10.0

    def test_single_date_returns_zero(self) -> None:
        assert _compute_avg_interval([datetime(2026, 1, 1)]) == 0.0

    def test_empty_returns_zero(self) -> None:
        assert _compute_avg_interval([]) == 0.0


class TestComputeHeuristicResult:
    def test_worsening_patient_has_high_score(self) -> None:
        pid = uuid.uuid4()
        now = datetime.utcnow()
        # 7 recent visits + 2 historical + negative terms
        all_visits = (
            [make_visit(i * 3, pid) for i in range(7)]
            + [make_visit(60 + i * 15, pid) for i in range(2)]
        )
        result = compute_heuristic_result(
            all_visits, ["piora", "dor intensa"], recent_window_days=30, now=now
        )
        assert result.score > 0.3
        assert result.recent_visits == 7
        assert "frequência de atendimentos aumentou" in result.explanations

    def test_stable_patient_has_low_score(self) -> None:
        pid = uuid.uuid4()
        now = datetime.utcnow()
        all_visits = [make_visit(30 + i * 20, pid) for i in range(5)]
        result = compute_heuristic_result(all_visits, [], recent_window_days=30, now=now)
        assert result.score == pytest.approx(0.0)
        assert "sem sinais de agravamento detectados" in result.explanations

    def test_score_clamped_between_0_and_1(self) -> None:
        pid = uuid.uuid4()
        now = datetime.utcnow()
        all_visits = [make_visit(i, pid) for i in range(30)]
        terms = ["piora", "edema", "dor intensa", "incapacidade", "agravamento"]
        result = compute_heuristic_result(all_visits, terms, recent_window_days=30, now=now)
        assert 0.0 <= result.score <= 1.0

    def test_empty_visits_returns_zero_score(self) -> None:
        result = compute_heuristic_result([], [], recent_window_days=30)
        assert result.score == 0.0
        assert result.recent_visits == 0
