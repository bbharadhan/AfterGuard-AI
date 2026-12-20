from datetime import UTC

import pytest
from pydantic import TypeAdapter, ValidationError

from app.incidents.schemas import IncidentCreate

incident_adapter = TypeAdapter(IncidentCreate)


def test_account_compromise_intake_is_typed_and_normalizes_time() -> None:
    payload = incident_adapter.validate_python(
        {
            "incident_type": "account_compromise",
            "summary": "Unexpected sign-in notice",
            "occurred_at": "2026-12-07T10:15:00+05:30",
            "details": {
                "account_category": "email",
                "signs": ["unexpected_sign_in_alert", "recovery_info_changed"],
                "still_has_access": True,
                    "account_identifier": "demo@example.test",
                    "account_provider": "Example Mail",
                    "alert_message": "A new sign-in was reported.",
            },
        }
    )

    assert payload.incident_type == "account_compromise"
    assert payload.occurred_at is not None
    assert payload.occurred_at.tzinfo == UTC
    assert payload.occurred_at.hour == 4
    assert payload.occurred_at.minute == 45
    assert payload.details.account_identifier == "demo@example.test"
    assert payload.details.alert_message == "A new sign-in was reported."


def test_transaction_intake_accepts_banks_without_payment_credentials() -> None:
    payload = incident_adapter.validate_python(
        {
            "incident_type": "unauthorized_transaction",
            "summary": "Unrecognized UPI transfer",
            "details": {
                "payment_channel": "upi",
                "status": "completed",
                "sending_bank": "Example Bank A",
                "receiving_bank": "Example Bank B",
            },
        }
    )

    assert payload.details.payment_channel == "upi"
    assert payload.details.sending_bank == "Example Bank A"
    assert payload.details.receiving_bank == "Example Bank B"


@pytest.mark.parametrize("sending_bank", [None, "", "   "])
def test_transaction_intake_requires_sending_bank_or_not_sure(sending_bank: str | None) -> None:
    with pytest.raises(ValidationError, match="sending bank/provider"):
        incident_adapter.validate_python(
            {
                "incident_type": "unauthorized_transaction",
                "summary": "Unrecognized transfer",
                "details": {
                    "payment_channel": "upi",
                    "status": "unknown",
                    "sending_bank": sending_bank,
                },
            }
        )


def test_financial_intake_rejects_unneeded_payment_credentials() -> None:
    with pytest.raises(ValidationError):
        incident_adapter.validate_python(
            {
                "incident_type": "unauthorized_transaction",
                "summary": "An unrecognized transaction",
                "details": {
                    "payment_channel": "card",
                    "status": "completed",
                    "card_number": "4111111111111111",
                },
            }
        )


def test_incident_timestamp_requires_timezone() -> None:
    with pytest.raises(ValidationError):
        incident_adapter.validate_python(
            {
                "incident_type": "suspicious_application",
                "summary": "A new app appeared",
                "occurred_at": "2026-12-07T10:15:00",
                "details": {"source": "unknown"},
            }
        )


def test_spam_call_and_threatening_message_are_typed_incidents() -> None:
    call = incident_adapter.validate_python(
        {
            "incident_type": "spam_call",
            "summary": "Repeated caller claiming to be bank staff",
            "details": {
                "caller_identifier": "+910000000000",
                "caller_claim": "Caller asked for a verification code.",
                "is_threatening": True,
            },
        }
    )
    message = incident_adapter.validate_python(
        {
            "incident_type": "spam_message",
            "summary": "Threatening SMS received",
            "details": {
                "channel": "sms",
                "sender_identifier": "DEMO-SENDER",
                "message_text": "Synthetic test message only.",
                "is_threatening": True,
            },
        }
    )

    assert call.incident_type == "spam_call"
    assert call.details.is_threatening is True
    assert message.incident_type == "spam_message"
    assert message.details.message_text == "Synthetic test message only."
