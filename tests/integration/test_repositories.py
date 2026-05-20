"""Repository integration tests using mocked AsyncSession."""

import uuid
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.infrastructure.database.models import Patient, Visit
from app.repositories.patient_repository import PatientRepository
from app.repositories.visit_repository import VisitRepository


def _mock_session() -> MagicMock:
    return MagicMock()


class TestPatientRepository:
    async def test_get_by_code_found(self) -> None:
        patient = Patient(
            id=uuid.uuid4(),
            patient_code="88675",
            name="Test",
            age=50,
            sex="M",
        )
        session = _mock_session()
        result_mock = MagicMock()
        result_mock.scalar_one_or_none.return_value = patient
        session.execute = AsyncMock(return_value=result_mock)

        repo = PatientRepository(session)
        found = await repo.get_by_code("88675")

        assert found is not None
        assert found.patient_code == "88675"

    async def test_get_by_code_not_found(self) -> None:
        session = _mock_session()
        result_mock = MagicMock()
        result_mock.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=result_mock)

        repo = PatientRepository(session)
        found = await repo.get_by_code("NOTEXIST")

        assert found is None

    async def test_list_all_returns_list(self) -> None:
        patients = [
            Patient(id=uuid.uuid4(), patient_code=f"P{i}", name=f"P{i}", age=30, sex="M")
            for i in range(3)
        ]
        session = _mock_session()
        result_mock = MagicMock()
        result_mock.scalars.return_value.all.return_value = patients
        session.execute = AsyncMock(return_value=result_mock)

        repo = PatientRepository(session)
        result = await repo.list_all()

        assert len(result) == 3


class TestVisitRepository:
    async def test_get_with_evolutions_returns_list(self) -> None:
        pid = uuid.uuid4()
        now = datetime.utcnow()
        visits = [
            Visit(
                id=uuid.uuid4(),
                patient_id=pid,
                visit_date=now - timedelta(days=i * 5),
                cid_code="M54.5",
                cid_description="Test",
                cbo_description="Test",
            )
            for i in range(5)
        ]
        session = _mock_session()
        result_mock = MagicMock()
        result_mock.scalars.return_value.all.return_value = visits
        session.execute = AsyncMock(return_value=result_mock)

        repo = VisitRepository(session)
        result = await repo.get_with_evolutions(pid)

        assert len(result) == 5

    async def test_get_by_patient_returns_empty_for_unknown(self) -> None:
        session = _mock_session()
        result_mock = MagicMock()
        result_mock.scalars.return_value.all.return_value = []
        session.execute = AsyncMock(return_value=result_mock)

        repo = VisitRepository(session)
        result = await repo.get_by_patient(uuid.uuid4())

        assert result == []
