import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid


class Base(DeclarativeBase):
    pass


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    patient_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    sex: Mapped[str] = mapped_column(String(1), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    visits: Mapped[list["Visit"]] = relationship(
        "Visit", back_populates="patient", lazy="selectin", cascade="all, delete-orphan"
    )
    evolutions: Mapped[list["Evolution"]] = relationship(
        "Evolution", back_populates="patient", lazy="selectin", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("idx_patient_patient_code", "patient_code"),)


class Visit(Base):
    __tablename__ = "visits"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    visit_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cid_code: Mapped[str] = mapped_column(String(10), nullable=False)
    cid_description: Mapped[str] = mapped_column(String(255), nullable=False)
    cbo_description: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    patient: Mapped["Patient"] = relationship("Patient", back_populates="visits")
    evolution: Mapped["Evolution | None"] = relationship(
        "Evolution", back_populates="visit", uselist=False, lazy="selectin"
    )

    __table_args__ = (
        Index("idx_visit_patient_id", "patient_id"),
        Index("idx_visit_visit_date", "visit_date"),
        Index("idx_visit_patient_date", "patient_id", "visit_date"),
    )


class Evolution(Base):
    __tablename__ = "evolutions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    visit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("visits.id"), nullable=False
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    visit: Mapped["Visit"] = relationship("Visit", back_populates="evolution")
    patient: Mapped["Patient"] = relationship("Patient", back_populates="evolutions")

    __table_args__ = (
        Index("idx_evolution_visit_id", "visit_id"),
        Index("idx_evolution_patient_id", "patient_id"),
    )
