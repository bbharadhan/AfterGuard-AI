from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EvidenceCategory(StrEnum):
    SCREENSHOT = "screenshot"
    EMAIL = "email"
    TRANSACTION_RECORD = "transaction_record"
    DEVICE_RECORD = "device_record"
    OTHER = "other"


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    incident_id: UUID
    category: EvidenceCategory
    original_filename: str
    label: str | None
    note: str | None
    media_type: str
    size_bytes: int = Field(gt=0)
    sha256: str
    created_at: datetime
