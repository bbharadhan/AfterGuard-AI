from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.accounts.dependencies import CsrfProtectedSession, CurrentSession
from app.guidance.schemas import ProgressUpdate, RecoveryPlanResponse
from app.guidance.service import recovery_plan, update_recovery_progress
from app.persistence.database import get_db_session

router = APIRouter(prefix="/incidents/{incident_id}/recovery-actions", tags=["recovery guidance"])
DbSession = Annotated[Session, Depends(get_db_session)]


@router.get("", response_model=RecoveryPlanResponse)
def get_recovery_plan_route(
    incident_id: UUID,
    session: CurrentSession,
    db: DbSession,
) -> RecoveryPlanResponse:
    return recovery_plan(db, session.account_id, incident_id)


@router.patch("/{action_key}", response_model=RecoveryPlanResponse)
def update_recovery_progress_route(
    incident_id: UUID,
    action_key: str,
    payload: ProgressUpdate,
    session: CsrfProtectedSession,
    db: DbSession,
) -> RecoveryPlanResponse:
    return update_recovery_progress(
        db, session.account_id, incident_id, action_key, payload.status
    )
