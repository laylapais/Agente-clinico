"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-18

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "patients",
        sa.Column("id", UUID(as_uuid=True), nullable=False),
        sa.Column("patient_code", sa.String(20), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("sex", sa.String(1), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("patient_code"),
    )
    op.create_index("idx_patient_patient_code", "patients", ["patient_code"])

    op.create_table(
        "visits",
        sa.Column("id", UUID(as_uuid=True), nullable=False),
        sa.Column("patient_id", UUID(as_uuid=True), nullable=False),
        sa.Column("visit_date", sa.DateTime(), nullable=False),
        sa.Column("cid_code", sa.String(10), nullable=False),
        sa.Column("cid_description", sa.String(255), nullable=False),
        sa.Column("cbo_description", sa.String(255), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_visit_patient_id", "visits", ["patient_id"])
    op.create_index("idx_visit_visit_date", "visits", ["visit_date"])
    op.create_index(
        "idx_visit_patient_date", "visits", ["patient_id", "visit_date"]
    )

    op.create_table(
        "evolutions",
        sa.Column("id", UUID(as_uuid=True), nullable=False),
        sa.Column("visit_id", UUID(as_uuid=True), nullable=False),
        sa.Column("patient_id", UUID(as_uuid=True), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["visit_id"], ["visits.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_evolution_visit_id", "evolutions", ["visit_id"])
    op.create_index("idx_evolution_patient_id", "evolutions", ["patient_id"])


def downgrade() -> None:
    op.drop_table("evolutions")
    op.drop_table("visits")
    op.drop_table("patients")
