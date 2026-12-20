from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.incidents.models import Incident
from app.incidents.schemas import IncidentCreate, IncidentResponse

INCIDENT_RESPONSE_ADAPTER = TypeAdapter(IncidentResponse)


def _as_response(incident: Incident) -> IncidentResponse:
    return INCIDENT_RESPONSE_ADAPTER.validate_python(
        {
            "id": incident.id,
            "incident_type": incident.incident_type,
            "summary": incident.summary,
            "occurred_at": incident.occurred_at,
            "details": incident.details,
            "created_at": incident.created_at,
            "updated_at": incident.updated_at,
        }
    )


def create_incident(db: Session, account_id: UUID, payload: IncidentCreate) -> IncidentResponse:
    incident = Incident(
        account_id=account_id,
        incident_type=payload.incident_type,
        summary=payload.summary,
        occurred_at=payload.occurred_at,
        details=payload.details.model_dump(mode="json"),
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return _as_response(incident)


def list_incidents(db: Session, account_id: UUID, *, limit: int, offset: int) -> list[IncidentResponse]:
    rows = db.scalars(
        select(Incident)
        .where(Incident.account_id == account_id)
        .order_by(Incident.created_at.desc(), Incident.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [_as_response(row) for row in rows]


def get_incident(db: Session, account_id: UUID, incident_id: UUID) -> IncidentResponse:
    incident = _owned_incident(db, account_id, incident_id)
    return _as_response(incident)


def update_incident(
    db: Session,
    account_id: UUID,
    incident_id: UUID,
    payload: IncidentCreate,
) -> IncidentResponse:
    incident = _owned_incident(db, account_id, incident_id)
    incident.incident_type = payload.incident_type
    incident.summary = payload.summary
    incident.occurred_at = payload.occurred_at
    incident.details = payload.details.model_dump(mode="json")
    incident.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(incident)
    return _as_response(incident)


def _owned_incident(db: Session, account_id: UUID, incident_id: UUID) -> Incident:
    incident = db.scalar(
        select(Incident).where(
            Incident.id == incident_id,
            Incident.account_id == account_id,
        )
    )
    if incident is None:
        raise ApiError(404, "not_found", "The requested incident was not found.")
    return incident
