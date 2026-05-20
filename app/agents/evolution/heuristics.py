"""Deterministic clinical heuristics. All logic here — the LLM never performs calculations."""

from datetime import datetime, timedelta

from app.agents.evolution.schemas import HeuristicResult
from app.infrastructure.database.models import Visit


def compute_frequency_score(
    recent_visits: int,
    historical_visits: int,
    days_recent: int = 30,
    days_historical: int = 90,
) -> float:
    """Returns a score [0, 0.3] based on how much visit frequency increased."""
    if days_recent <= 0 or days_historical <= 0:
        return 0.0
    recent_rate = recent_visits / days_recent
    historical_rate = historical_visits / days_historical if historical_visits > 0 else 0.0
    if historical_rate == 0.0:
        return 0.2 if recent_visits > 0 else 0.0
    ratio = recent_rate / historical_rate
    return min(0.3, max(0.0, (ratio - 1.0) * 0.15))


def compute_interval_score(recent_avg: float, historical_avg: float) -> float:
    """Returns a score [0, 0.3] based on interval reduction between visits."""
    if historical_avg <= 0.0 or recent_avg <= 0.0:
        return 0.0
    reduction_ratio = (historical_avg - recent_avg) / historical_avg
    return min(0.3, max(0.0, reduction_ratio * 0.3))


def compute_term_score(detected_terms: list[str]) -> float:
    """Returns a score [0, 0.4] based on number of detected negative clinical terms."""
    if not detected_terms:
        return 0.0
    return min(0.4, len(detected_terms) * 0.1)


def _compute_avg_interval(dates: list[datetime]) -> float:
    """Computes average interval in days from a list of visit dates."""
    if len(dates) < 2:
        return 0.0
    sorted_dates = sorted(dates)
    intervals = [
        (sorted_dates[i + 1] - sorted_dates[i]).days
        for i in range(len(sorted_dates) - 1)
    ]
    return sum(intervals) / len(intervals)


def compute_heuristic_result(
    all_visits: list[Visit],
    detected_terms: list[str],
    recent_window_days: int = 30,
    now: datetime | None = None,
) -> HeuristicResult:
    """Computes the full heuristic result from patient visit data.

    Args:
        all_visits: All visits for the patient, ordered or unordered.
        detected_terms: Negative clinical terms extracted from recent evolutions.
        recent_window_days: Days to consider as "recent" window.
        now: Reference datetime (defaults to utcnow; injectable for testing).
    """
    if now is None:
        now = datetime.utcnow()

    cutoff = now - timedelta(days=recent_window_days)
    recent = [v for v in all_visits if v.visit_date >= cutoff]
    historical = [v for v in all_visits if v.visit_date < cutoff]

    recent_count = len(recent)
    historical_count = len(historical)

    recent_dates = [v.visit_date for v in recent]
    historical_dates = [v.visit_date for v in historical]

    recent_avg = _compute_avg_interval(recent_dates)
    historical_avg = _compute_avg_interval(historical_dates)

    freq_score = compute_frequency_score(
        recent_count, historical_count, recent_window_days, 90
    )
    interval_score = compute_interval_score(recent_avg, historical_avg)
    term_score = compute_term_score(detected_terms)

    total_score = min(1.0, freq_score + interval_score + term_score)

    explanations: list[str] = []
    if freq_score > 0:
        explanations.append("frequência de atendimentos aumentou")
    if interval_score > 0:
        explanations.append("intervalo médio reduziu")
    if term_score > 0:
        explanations.append("evoluções recentes possuem termos negativos")
    if not explanations:
        explanations.append("sem sinais de agravamento detectados")

    effective_avg = recent_avg if recent_avg > 0 else historical_avg

    return HeuristicResult(
        score=round(total_score, 4),
        explanations=explanations,
        recent_visits=recent_count,
        avg_interval_days=round(effective_avg, 1),
    )
