"""Faker-based factories for generating realistic clinical seed data."""

import random
import uuid
from datetime import datetime, timedelta

from faker import Faker

fake = Faker("pt_BR")

CID_CODES = [
    ("M54.5", "Dor lombar"),
    ("M79.3", "Paniculite"),
    ("G43.0", "Enxaqueca sem aura"),
    ("J45.0", "Asma predominantemente alérgica"),
    ("E11.9", "Diabetes mellitus tipo 2"),
    ("I10", "Hipertensão essencial"),
    ("F32.1", "Episódio depressivo moderado"),
    ("M05.9", "Artrite reumatoide"),
    ("K21.0", "DRGE com esofagite"),
    ("J06.9", "Infecção aguda das vias aéreas superiores"),
]

CBO_DESCRIPTIONS = [
    "Clínica Médica",
    "Fisioterapia",
    "Neurologia",
    "Ortopedia",
    "Cardiologia",
    "Endocrinologia",
    "Psiquiatria",
    "Reumatologia",
    "Gastroenterologia",
]

NEGATIVE_TEXTS = [
    "Paciente relata piora do quadro clínico nas últimas semanas.",
    "Apresenta dor intensa que limita a deambulação.",
    "Edema persistente nos membros inferiores, sem melhora com medicação.",
    "Limitação funcional importante, dificultando atividades diárias.",
    "Incapacidade para realizar tarefas básicas devido à dor.",
    "Agravamento dos sintomas, com necessidade de ajuste terapêutico.",
    "Piora funcional progressiva, afetando qualidade de vida.",
    "Relata dor severa durante a noite, com distúrbio do sono.",
    "Deterioração clínica observada em comparação à consulta anterior.",
    "Edema em membros, piora em relação ao retorno anterior.",
    "Exacerbação dos sintomas, dor intensa e limitação de movimentos.",
    "Recidiva dos sintomas após período de estabilidade.",
]

POSITIVE_TEXTS = [
    "Paciente apresenta melhora significativa do quadro clínico.",
    "Evolução satisfatória, redução da dor relatada pelo paciente.",
    "Paciente estável, sem novas queixas relevantes.",
    "Melhora funcional observada, retomando atividades cotidianas.",
    "Sem queixas de dor intensa, paciente refere bem-estar.",
    "Remissão dos sintomas, alta programada para próxima consulta.",
    "Recuperação dentro do esperado, paciente assintomático.",
    "Redução da dor com o tratamento instituído, boa resposta terapêutica.",
    "Estabilidade clínica mantida, manutenção do tratamento atual.",
    "Melhora funcional progressiva, paciente retornando às atividades.",
]

NEUTRAL_TEXTS = [
    "Paciente em acompanhamento regular, sem intercorrências.",
    "Retorno de rotina, exames dentro dos parâmetros normais.",
    "Consulta de rotina, mantida conduta anterior.",
    "Acompanhamento clínico sem alterações significativas.",
    "Paciente aderente ao tratamento, aguardando resultado de exames.",
]


def make_patient(patient_code: str, profile: str) -> dict:  # type: ignore[type-arg]
    sex = random.choice(["M", "F"])
    age = random.randint(25, 80)
    name = fake.name_male() if sex == "M" else fake.name_female()
    return {
        "id": uuid.uuid4(),
        "patient_code": patient_code,
        "name": name,
        "age": age,
        "sex": sex,
        "profile": profile,
    }


def make_visit(
    patient_id: uuid.UUID,
    visit_date: datetime,
    cid_override: tuple[str, str] | None = None,
    cbo_override: str | None = None,
) -> dict:  # type: ignore[type-arg]
    cid = cid_override or random.choice(CID_CODES)
    cbo = cbo_override or random.choice(CBO_DESCRIPTIONS)
    return {
        "id": uuid.uuid4(),
        "patient_id": patient_id,
        "visit_date": visit_date,
        "cid_code": cid[0],
        "cid_description": cid[1],
        "cbo_description": cbo,
    }


def make_evolution(
    visit_id: uuid.UUID, patient_id: uuid.UUID, text: str
) -> dict:  # type: ignore[type-arg]
    return {
        "id": uuid.uuid4(),
        "visit_id": visit_id,
        "patient_id": patient_id,
        "text": text,
    }


def generate_dates_for_profile(
    profile: str, now: datetime
) -> list[datetime]:
    """Generates a list of visit dates according to the patient profile."""
    if profile == "stable":
        # 4-8 visits, long intervals (15-30 days), spread over 6 months
        count = random.randint(4, 8)
        start = now - timedelta(days=180)
        interval = timedelta(days=random.randint(15, 30))
        return [start + interval * i for i in range(count)]

    elif profile == "worsening":
        # Historical: 3-5 visits with long intervals; Recent: 6-12 visits with short intervals
        historical_count = random.randint(3, 5)
        recent_count = random.randint(6, 12)
        historical_start = now - timedelta(days=180)
        historical_dates = [
            historical_start + timedelta(days=random.randint(0, 90))
            for _ in range(historical_count)
        ]
        recent_start = now - timedelta(days=28)
        recent_dates = [
            recent_start + timedelta(days=i * random.randint(1, 3))
            for i in range(recent_count)
        ]
        return sorted(historical_dates + recent_dates)

    elif profile == "chronic":
        # High recurrence: 15-25 visits spread over 12 months
        count = random.randint(15, 25)
        start = now - timedelta(days=365)
        all_dates = [
            start + timedelta(days=random.randint(0, 355))
            for _ in range(count)
        ]
        return sorted(all_dates)

    elif profile == "recovered":
        # Frequent at start, then decreasing — alta clínica simulada
        historical_count = random.randint(8, 15)
        recent_count = random.randint(1, 3)
        historical_start = now - timedelta(days=180)
        historical_dates = [
            historical_start + timedelta(days=i * random.randint(3, 10))
            for i in range(historical_count)
        ]
        recent_start = now - timedelta(days=20)
        recent_dates = [
            recent_start + timedelta(days=i * random.randint(7, 14))
            for i in range(recent_count)
        ]
        return sorted(historical_dates + recent_dates)

    return []


def pick_evolution_text(profile: str, visit_date: datetime, now: datetime) -> str:
    """Picks appropriate evolution text based on profile and how recent the visit is."""
    days_ago = (now - visit_date).days

    if profile == "stable":
        return random.choice(POSITIVE_TEXTS + NEUTRAL_TEXTS)

    elif profile == "worsening":
        # Recent visits (last 30 days): negative; older: neutral/positive
        if days_ago <= 30:
            return random.choice(NEGATIVE_TEXTS)
        return random.choice(NEUTRAL_TEXTS + POSITIVE_TEXTS)

    elif profile == "chronic":
        # Mix of negative and neutral
        return random.choice(NEGATIVE_TEXTS + NEUTRAL_TEXTS)

    elif profile == "recovered":
        # Older visits: negative; recent: positive
        if days_ago > 30:
            return random.choice(NEGATIVE_TEXTS + NEUTRAL_TEXTS)
        return random.choice(POSITIVE_TEXTS)

    return random.choice(NEUTRAL_TEXTS)
