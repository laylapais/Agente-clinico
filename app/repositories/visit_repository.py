import uuid
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.database.models import Visit


class VisitRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_patient(self, patient_id: uuid.UUID) -> list[Visit]:
        result = await self.session.execute(
            select(Visit)
            .where(Visit.patient_id == patient_id)
            .order_by(Visit.visit_date.desc())
        )
        return list(result.scalars().all())

    async def get_recent(self, patient_id: uuid.UUID, days: int) -> list[Visit]:
        cutoff = datetime.utcnow() - timedelta(days=days)
        result = await self.session.execute(
            select(Visit)
            .where(Visit.patient_id == patient_id, Visit.visit_date >= cutoff)
            .order_by(Visit.visit_date.desc())
        )
        return list(result.scalars().all())

    async def get_with_evolutions(self, patient_id: uuid.UUID) -> list[Visit]:
        result = await self.session.execute(
            select(Visit)
            .options(selectinload(Visit.evolution))
            .where(Visit.patient_id == patient_id)
            .order_by(Visit.visit_date.desc())
        )
        return list(result.scalars().all())
