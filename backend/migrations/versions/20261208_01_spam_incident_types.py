"""Allow spam call and spam message incident types.

Revision ID: 20261208_01
Revises: 20261207_03
Create Date: 2026-12-08
"""
from collections.abc import Sequence

from alembic import op

revision: str = "20261208_01"
down_revision: str | Sequence[str] | None = "20261207_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("ck_incidents_incident_type", "incidents", type_="check")
    op.create_check_constraint(
        "ck_incidents_incident_type",
        "incidents",
        "incident_type IN ('account_compromise', 'suspicious_application', 'unauthorized_transaction', 'spam_call', 'spam_message')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_incidents_incident_type", "incidents", type_="check")
    op.create_check_constraint(
        "ck_incidents_incident_type",
        "incidents",
        "incident_type IN ('account_compromise', 'suspicious_application', 'unauthorized_transaction')",
    )
