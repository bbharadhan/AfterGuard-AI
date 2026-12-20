from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProgressStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    NOT_APPLICABLE = "not_applicable"


class ProgressUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ProgressStatus


class GuidanceSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    title: str
    publisher: str
    url: str
    scope: str
    reviewed_on: date


class RecoveryActionResponse(BaseModel):
    key: str
    priority: int = Field(ge=1, le=3)
    title: str
    description: str
    rationale: str
    sources: list[GuidanceSourceResponse]
    status: ProgressStatus
    updated_at: datetime | None = None
    completed_at: datetime | None = None


class RecoveryPlanResponse(BaseModel):
    incident_id: UUID
    incident_type: str
    actions: list[RecoveryActionResponse]
