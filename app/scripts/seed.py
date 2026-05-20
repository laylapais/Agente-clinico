"""Seed script — populates the database with mock clinical data.

Usage:
    python -m app.scripts.seed
    python -m app.scripts.seed --reset   # truncate before seeding
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Evolution, Patient, Visit
from app.infrastructure.database.session import get_session_factory
from app.scripts.factories import (
    CID_CODES,
    generate_dates_for_profile,
    make_evolution,
    make_patient,
    make_visit,
    pick_evolution_text,
)

SEED_DATA_DIR = Path(__file__).parent / "seed_data"
PATIENTS_FILE = SEED_DATA_DIR / "patients.json"


async def reset_tables(session: AsyncSession) -> None:
    await session.execute(text("TRUNCATE TABLE evolutions, visits, patients RESTART IDENTITY CASCADE"))
    await session.commit()
    print("[seed] Tables truncated.")


async def seed(session: AsyncSession) -> None:
    now = datetime.utcnow()

    with open(PATIENTS_FILE) as f:
        patient_records = json.load(f)

    total_visits = 0
    total_evolutions = 0

    for record in patient_records:
        patient_data = make_patient(record["patient_code"], record["profile"])
        patient = Patient(
            id=patient_data["id"],
            patient_code=patient_data["patient_code"],
            name=patient_data["name"],
            age=record.get("age", patient_data["age"]),
            sex=record.get("sex", patient_data["sex"]),
        )
        session.add(patient)

        visit_dates = generate_dates_for_profile(record["profile"], now)
        profile = record["profile"]

        # Chronic patients get multiple CIDs
        chronic_cids = [CID_CODES[i % len(CID_CODES)] for i in range(3)] if profile == "chronic" else None

        for idx, visit_date in enumerate(visit_dates):
            cid = chronic_cids[idx % len(chronic_cids)] if chronic_cids else None
            visit_data = make_visit(patient.id, visit_date, cid_override=cid)
            visit = Visit(
                id=visit_data["id"],
                patient_id=patient.id,
                visit_date=visit_data["visit_date"],
                cid_code=visit_data["cid_code"],
                cid_description=visit_data["cid_description"],
                cbo_description=visit_data["cbo_description"],
            )
            session.add(visit)

            evo_text = pick_evolution_text(profile, visit_date, now)
            evo_data = make_evolution(visit.id, patient.id, evo_text)
            evolution = Evolution(
                id=evo_data["id"],
                visit_id=visit.id,
                patient_id=patient.id,
                text=evo_data["text"],
            )
            session.add(evolution)
            total_evolutions += 1
            total_visits += 1

    await session.commit()
    print(f"[seed] Inserted {len(patient_records)} patients, {total_visits} visits, {total_evolutions} evolutions.")


async def main() -> None:
    reset = "--reset" in sys.argv
    factory = get_session_factory()
    async with factory() as session:
        if reset:
            await reset_tables(session)
        await seed(session)


if __name__ == "__main__":
    asyncio.run(main())
