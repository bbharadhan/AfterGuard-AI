"""Add private evidence metadata.

Revision ID: 20261207_03
Revises: 20261207_02
Create Date: 2026-12-07
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20261207_03"
down_revision: str | Sequence[str] | None = "20261207_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("original_filename", sa.String(length=180), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=True),
        sa.Column("note", sa.String(length=400), nullable=True),
        sa.Column("media_type", sa.String(length=80), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_key", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "category IN ('screenshot', 'email', 'transaction_record', 'device_record', 'other')",
            name="ck_evidence_category",
        ),
        sa.CheckConstraint("size_bytes > 0", name="ck_evidence_size_positive"),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )
    op.create_index("ix_evidence_incident_id", "evidence", ["incident_id"], unique=False)
    op.create_index("ix_evidence_incident_created", "evidence", ["incident_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_evidence_incident_created", table_name="evidence")
    op.drop_index("ix_evidence_incident_id", table_name="evidence")
    op.drop_table("evidence")
