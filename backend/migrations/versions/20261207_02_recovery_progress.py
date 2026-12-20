"""Persist recovery action progress per incident.

Revision ID: 20261207_02
Revises: 20261207_01
Create Date: 2026-12-07
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20261207_02"
down_revision: str | Sequence[str] | None = "20261207_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "recovery_progress",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("action_key", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="not_started", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed', 'not_applicable')",
            name="ck_recovery_progress_status",
        ),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("incident_id", "action_key", name="uq_recovery_progress_incident_action"),
    )
    op.create_index("ix_recovery_progress_incident_id", "recovery_progress", ["incident_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_recovery_progress_incident_id", table_name="recovery_progress")
    op.drop_table("recovery_progress")
