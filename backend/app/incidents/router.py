from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.accounts.dependencies import CsrfProtectedSession, CurrentSession
from app.incidents.schemas import IncidentCreate, IncidentResponse
from app.incidents.service import create_incident, get_incident, list_incidents, update_incident
from app.persistence.database import get_db_session

router = APIRouter(prefix="/incidents", tags=["incidents"])
DbSession = Annotated[Session, Depends(get_db_session)]


@router.post("", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
def create_incident_route(
    payload: IncidentCreate,
    session: CsrfProtectedSession,
    db: DbSession,
) -> IncidentResponse:
    return create_incident(db, session.account_id, payload)


@router.get("", response_model=list[IncidentResponse])
def list_incidents_route(
    session: CurrentSession,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[IncidentResponse]:
    return list_incidents(db, session.account_id, limit=limit, offset=offset)


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident_route(
    incident_id: UUID,
    session: CurrentSession,
    db: DbSession,
) -> IncidentResponse:
    return get_incident(db, session.account_id, incident_id)


@router.put("/{incident_id}", response_model=IncidentResponse)
def update_incident_route(
    incident_id: UUID,
    payload: IncidentCreate,
    session: CsrfProtectedSession,
    db: DbSession,
) -> IncidentResponse:
    return update_incident(db, session.account_id, incident_id, payload)
