from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.accounts.dependencies import CsrfProtectedSession, CurrentSession
from app.ai.schemas import AssistanceConfigResponse, AssistanceRequest, AssistanceResponse
from app.ai.service import assistance_configuration, create_assistance
from app.persistence.database import get_db_session

router = APIRouter(tags=["AI assistance"])
DbSession = Annotated[Session, Depends(get_db_session)]


@router.get("/ai/config", response_model=AssistanceConfigResponse)
def ai_configuration_route(_: CurrentSession) -> AssistanceConfigResponse:
    return assistance_configuration()


@router.post("/incidents/{incident_id}/assistance", response_model=AssistanceResponse)
def request_assistance_route(
    incident_id: UUID,
    payload: AssistanceRequest,
    session: CsrfProtectedSession,
    db: DbSession,
) -> AssistanceResponse:
    return create_assistance(
        db,
        session.account_id,
        incident_id,
        consent=payload.consent_to_external_processing,
        question=payload.question,
    )
