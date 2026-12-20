from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.guidance.schemas import GuidanceSourceResponse, ProgressStatus


class AssistanceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent_to_external_processing: bool
    question: str | None = Field(default=None, max_length=1000)

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class PotentialExposure(BaseModel):
    key: str
    label: str
    explanation: str = Field(min_length=8, max_length=360)


class PotentialExposureSuggestion(BaseModel):
    key: str
    explanation: str = Field(min_length=8, max_length=360)


class FollowUpQuestion(BaseModel):
    question: str = Field(min_length=5, max_length=240)


class SuggestedAction(BaseModel):
    action_key: str
    reason: str = Field(min_length=8, max_length=360)


class StructuredAssistance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=8, max_length=600)
    answer: str = Field(min_length=8, max_length=1200)
    potential_exposures: list[PotentialExposureSuggestion] = Field(max_length=4)
    follow_up_questions: list[FollowUpQuestion] = Field(max_length=4)
    suggested_actions: list[SuggestedAction] = Field(max_length=5)


class AssistanceAction(BaseModel):
    key: str
    priority: int
    title: str
    status: ProgressStatus
    reason: str
    sources: list[GuidanceSourceResponse]


class AssistanceResponse(BaseModel):
    incident_id: UUID
    generated_at: datetime
    provider_label: str
    summary: str
    answer: str
    potential_exposures: list[PotentialExposure]
    follow_up_questions: list[FollowUpQuestion]
    suggested_actions: list[AssistanceAction]
    evidence_files_analyzed: bool = False


class AssistanceConfigResponse(BaseModel):
    configured: bool
    provider_label: str | None
