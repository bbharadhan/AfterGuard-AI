"""Allow unexpected credit incident type.

Revision ID: 20261209_01
Revises: 20261208_01
Create Date: 2026-12-09
"""
from collections.abc import Sequence

from alembic import op

revision: str = "20261209_01"
down_revision: str | Sequence[str] | None = "20261208_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("ck_incidents_incident_type", "incidents", type_="check")
    op.create_check_constraint(
        "ck_incidents_incident_type",
        "incidents",
        "incident_type IN ('account_compromise', 'suspicious_application', 'unauthorized_transaction', 'unexpected_credit', 'spam_call', 'spam_message')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_incidents_incident_type", "incidents", type_="check")
    op.create_check_constraint(
        "ck_incidents_incident_type",
        "incidents",
        "incident_type IN ('account_compromise', 'suspicious_application', 'unauthorized_transaction', 'spam_call', 'spam_message')",
    )
