from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Patient


class PatientRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_code(self, patient_code: str) -> Patient | None:
        result = await self.session.execute(
            select(Patient).where(Patient.patient_code == patient_code)
        )
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Patient]:
        result = await self.session.execute(select(Patient))
        return list(result.scalars().all())
