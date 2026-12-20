from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.guidance.catalog import SOURCES, actions_for
from app.guidance.models import RecoveryProgress
from app.guidance.schemas import (
    GuidanceSourceResponse,
    ProgressStatus,
    RecoveryActionResponse,
    RecoveryPlanResponse,
)
from app.incidents.models import Incident


def recovery_plan(db: Session, account_id: UUID, incident_id: UUID) -> RecoveryPlanResponse:
    incident = _owned_incident(db, account_id, incident_id)
    templates = actions_for(incident.incident_type)
    progress_rows = db.scalars(
        select(RecoveryProgress).where(
            RecoveryProgress.incident_id == incident_id,
            RecoveryProgress.action_key.in_([item.key for item in templates]),
        )
    )
    progress = {row.action_key: row for row in progress_rows}
    actions = [
        RecoveryActionResponse(
            key=template.key,
            priority=template.priority,
            title=template.title,
            description=template.description,
            rationale=template.rationale,
            sources=[GuidanceSourceResponse.model_validate(SOURCES[key]) for key in template.source_keys],
            status=progress[template.key].status if template.key in progress else ProgressStatus.NOT_STARTED,
            updated_at=progress[template.key].updated_at if template.key in progress else None,
            completed_at=progress[template.key].completed_at if template.key in progress else None,
        )
        for template in templates
    ]
    return RecoveryPlanResponse(
        incident_id=incident.id,
        incident_type=incident.incident_type,
        actions=actions,
    )


def update_recovery_progress(
    db: Session,
    account_id: UUID,
    incident_id: UUID,
    action_key: str,
    status: ProgressStatus,
) -> RecoveryPlanResponse:
    incident = _owned_incident(db, account_id, incident_id)
    valid_actions = {action.key for action in actions_for(incident.incident_type)}
    if action_key not in valid_actions:
        raise ApiError(404, "not_found", "The requested recovery action was not found.")

    row = db.scalar(
        select(RecoveryProgress).where(
            RecoveryProgress.incident_id == incident_id,
            RecoveryProgress.action_key == action_key,
        )
    )
    now = datetime.now(UTC)
    if row is None:
        row = RecoveryProgress(incident_id=incident_id, action_key=action_key, status=status.value)
        db.add(row)
    else:
        row.status = status.value
        row.updated_at = now
    row.completed_at = now if status == ProgressStatus.COMPLETED else None
    db.commit()
    return recovery_plan(db, account_id, incident_id)


def _owned_incident(db: Session, account_id: UUID, incident_id: UUID) -> Incident:
    incident = db.scalar(
        select(Incident).where(Incident.id == incident_id, Incident.account_id == account_id)
    )
    if incident is None:
        raise ApiError(404, "not_found", "The requested incident was not found.")
    return incident
