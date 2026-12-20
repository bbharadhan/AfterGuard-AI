from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class IncidentType(StrEnum):
    ACCOUNT_COMPROMISE = "account_compromise"
    SUSPICIOUS_APPLICATION = "suspicious_application"
    UNAUTHORIZED_TRANSACTION = "unauthorized_transaction"
    UNEXPECTED_CREDIT = "unexpected_credit"
    SPAM_CALL = "spam_call"
    SPAM_MESSAGE = "spam_message"


class AccountCategory(StrEnum):
    EMAIL = "email"
    SOCIAL_MEDIA = "social_media"
    CLOUD = "cloud"
    FINANCIAL = "financial"
    OTHER = "other"


class AccountSignal(StrEnum):
    UNEXPECTED_SIGN_IN_ALERT = "unexpected_sign_in_alert"
    PASSWORD_RESET_NOTICE = "password_reset_notice"
    RECOVERY_INFO_CHANGED = "recovery_info_changed"
    UNRECOGNIZED_ACTIVITY = "unrecognized_activity"
    ACCOUNT_ACCESS_LOST = "account_access_lost"
    OTHER = "other"


class ApplicationSource(StrEnum):
    OFFICIAL_APP_STORE = "official_app_store"
    DIRECT_DOWNLOAD = "direct_download"
    MESSAGE_LINK = "message_link"
    UNKNOWN = "unknown"


class PaymentChannel(StrEnum):
    CARD = "card"
    BANK_TRANSFER = "bank_transfer"
    UPI = "upi"
    DIGITAL_WALLET = "digital_wallet"
    OTHER = "other"


class TransactionStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    UNKNOWN = "unknown"


class MessageChannel(StrEnum):
    SMS = "sms"
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    SOCIAL_MEDIA = "social_media"
    OTHER = "other"


class IntakeDetails(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    notes: str | None = Field(default=None, max_length=1000)


class AccountCompromiseDetails(IntakeDetails):
    account_category: AccountCategory
    signs: list[AccountSignal] = Field(min_length=1, max_length=6)
    still_has_access: bool | None = None
    account_identifier: str | None = Field(default=None, max_length=254)
    account_provider: str | None = Field(default=None, max_length=120)
    alert_message: str | None = Field(default=None, max_length=4000)

    @field_validator("signs")
    @classmethod
    def signs_must_be_unique(cls, value: list[AccountSignal]) -> list[AccountSignal]:
        if len(set(value)) != len(value):
            raise ValueError("Select each observed sign only once.")
        return value


class SuspiciousApplicationDetails(IntakeDetails):
    source: ApplicationSource
    app_name: str | None = Field(default=None, max_length=120)
    still_installed: bool | None = None
    granted_sms_or_accessibility_access: bool | None = None


class UnauthorizedTransactionDetails(IntakeDetails):
    payment_channel: PaymentChannel
    status: TransactionStatus
    contacted_financial_provider: bool | None = None
    sending_bank: str | None = Field(default=None, max_length=120)
    receiving_bank: str | None = Field(default=None, max_length=120)


class UnexpectedCreditDetails(IntakeDetails):
    payment_channel: PaymentChannel
    receiving_bank: str | None = Field(default=None, max_length=120)
    sender_details: str | None = Field(default=None, max_length=254)


class SpamCallDetails(IntakeDetails):
    caller_identifier: str | None = Field(default=None, max_length=80)
    caller_claim: str | None = Field(default=None, max_length=2000)
    is_threatening: bool | None = None


class SpamMessageDetails(IntakeDetails):
    channel: MessageChannel
    sender_identifier: str | None = Field(default=None, max_length=254)
    message_text: str | None = Field(default=None, max_length=4000)
    is_threatening: bool | None = None


class IncidentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(min_length=3, max_length=160)
    occurred_at: datetime | None = None

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Incident timestamps must include a timezone.")
        return value.astimezone(UTC)


class AccountCompromiseCreate(IncidentInput):
    incident_type: Literal["account_compromise"]
    details: AccountCompromiseDetails


class SuspiciousApplicationCreate(IncidentInput):
    incident_type: Literal["suspicious_application"]
    details: SuspiciousApplicationDetails


class UnauthorizedTransactionCreate(IncidentInput):
    incident_type: Literal["unauthorized_transaction"]
    details: UnauthorizedTransactionDetails

    @model_validator(mode="after")
    def require_sending_bank(self) -> "UnauthorizedTransactionCreate":
        if not self.details.sending_bank:
            raise ValueError("Enter the sending bank/provider, or enter 'Not sure'.")
        return self


class UnexpectedCreditCreate(IncidentInput):
    incident_type: Literal["unexpected_credit"]
    details: UnexpectedCreditDetails

    @model_validator(mode="after")
    def require_receiving_bank(self) -> "UnexpectedCreditCreate":
        if not self.details.receiving_bank:
            raise ValueError("Enter the bank/provider where the unexpected credit appeared.")
        return self


class SpamCallCreate(IncidentInput):
    incident_type: Literal["spam_call"]
    details: SpamCallDetails


class SpamMessageCreate(IncidentInput):
    incident_type: Literal["spam_message"]
    details: SpamMessageDetails


IncidentCreate = Annotated[
    Union[
        AccountCompromiseCreate,
        SuspiciousApplicationCreate,
        UnauthorizedTransactionCreate,
        UnexpectedCreditCreate,
        SpamCallCreate,
        SpamMessageCreate,
    ],
    Field(discriminator="incident_type"),
]


class IncidentResponseBase(BaseModel):
    id: UUID
    summary: str
    occurred_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AccountCompromiseResponse(IncidentResponseBase):
    incident_type: Literal["account_compromise"]
    details: AccountCompromiseDetails


class SuspiciousApplicationResponse(IncidentResponseBase):
    incident_type: Literal["suspicious_application"]
    details: SuspiciousApplicationDetails


class UnauthorizedTransactionResponse(IncidentResponseBase):
    incident_type: Literal["unauthorized_transaction"]
    details: UnauthorizedTransactionDetails


class UnexpectedCreditResponse(IncidentResponseBase):
    incident_type: Literal["unexpected_credit"]
    details: UnexpectedCreditDetails


class SpamCallResponse(IncidentResponseBase):
    incident_type: Literal["spam_call"]
    details: SpamCallDetails


class SpamMessageResponse(IncidentResponseBase):
    incident_type: Literal["spam_message"]
    details: SpamMessageDetails


IncidentResponse = Annotated[
    Union[
        AccountCompromiseResponse,
        SuspiciousApplicationResponse,
        UnauthorizedTransactionResponse,
        UnexpectedCreditResponse,
        SpamCallResponse,
        SpamMessageResponse,
    ],
    Field(discriminator="incident_type"),
]
