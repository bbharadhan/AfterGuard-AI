from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from pydantic import SecretStr, ValidationError

from app.ai.provider import OpenAICompatibleProvider
from app.ai.service import _build_context, create_assistance
from app.core.errors import ApiError
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.settings import Settings


class FixtureProvider:
    label = "Test provider fixture"

    def __init__(self, response):
        self.response = response
        self.context = None

    def generate(self, *, system_prompt, user_context):
        self.context = user_context
        assert "password" in system_prompt.lower()
        return self.response


def fake_incident():
    return SimpleNamespace(
        id=uuid4(),
        account_id=uuid4(),
        incident_type="account_compromise",
        occurred_at=None,
        summary="User provided title that must not be sent",
        details={
            "account_category": "email",
            "signs": ["unexpected_sign_in_alert"],
            "still_has_access": True,
            "app_name": "Free-text app description that must not be sent",
            "notes": "Private note with a password-like value",
            "account_identifier": "private@example.test",
            "account_provider": "Private Platform",
            "alert_message": "Private alert body text",
        },
    )


def test_context_excludes_incident_summary_notes_and_evidence_contents() -> None:
    db = Mock()
    db.scalars.return_value = []
    incident = fake_incident()

    context, _ = _build_context(db, incident, question="What should I do next?")

    serialized = str(context)
    assert incident.summary not in serialized
    assert "Private note" not in serialized
    assert "Free-text app description" not in serialized
    assert "password-like" not in serialized
    assert "private@example.test" not in serialized
    assert "Private Platform" not in serialized
    assert "Private alert body text" not in serialized
    assert "structured_observations" in context
    assert "available_recovery_actions" in context
    assert context["user_question"] == "What should I do next?"


def test_context_accepts_a_typed_or_transcribed_user_question() -> None:
    db = Mock()
    db.scalars.return_value = []
    incident = fake_incident()
    context, _ = _build_context(db, incident, question="Should I contact my provider now?")
    assert context["user_question"] == "Should I contact my provider now?"


def test_consent_is_required_before_provider_can_be_called() -> None:
    provider = FixtureProvider({})
    with pytest.raises(ApiError) as raised:
        create_assistance(Mock(), uuid4(), uuid4(), consent=False, provider=provider)
    assert raised.value.status_code == 400
    assert provider.context is None


def test_user_query_with_obvious_credential_value_is_rejected() -> None:
    incident = fake_incident()
    db = Mock()
    db.scalar.return_value = incident
    provider = FixtureProvider({})
    with pytest.raises(ApiError) as raised:
        create_assistance(
            db,
            incident.account_id,
            incident.id,
            consent=True,
            question="My one-time code is 123456, what do I do?",
            provider=provider,
        )
    assert raised.value.code == "sensitive_query_rejected"
    assert provider.context is None


def test_normal_password_question_is_not_mistaken_for_a_credential_value() -> None:
    incident = fake_incident()
    db = Mock()
    db.scalar.return_value = incident
    db.scalars.return_value = []
    provider = FixtureProvider({
        "summary": "A report needs review.",
        "answer": "Use the provider's recovery process to update the password.",
        "potential_exposures": [],
        "follow_up_questions": [],
        "suggested_actions": [],
    })
    create_assistance(
        db,
        incident.account_id,
        incident.id,
        consent=True,
        question="Should I change my password?",
        provider=provider,
    )
    assert provider.context["user_question"] == "Should I change my password?"


def test_assistance_returns_only_catalogue_actions_and_sources() -> None:
    incident = fake_incident()
    db = Mock()
    db.scalar.return_value = incident
    db.scalars.return_value = []
    provider = FixtureProvider({
        "summary": "An unexpected sign-in alert was reported.",
        "answer": "Start with the provider recovery step and review recent access.",
        "potential_exposures": [{"key": "account_access", "explanation": "This may indicate access that should be reviewed."}],
        "follow_up_questions": [{"question": "Do you recognize the sign-in device?"}],
        "suggested_actions": [{"action_key": "account_provider_recovery", "reason": "The provider can explain its secure recovery process."}],
    })

    response = create_assistance(
        db,
        incident.account_id,
        incident.id,
        consent=True,
        question="What should I do next?",
        provider=provider,
    )

    assert incident.summary not in str(provider.context)
    assert "Private note" not in str(provider.context)
    assert response.potential_exposures[0].label == "Possible unauthorized account access"
    assert response.suggested_actions[0].key == "account_provider_recovery"
    assert response.suggested_actions[0].sources[0].url.startswith("https://")
    assert response.evidence_files_analyzed is False
    assert response.answer.startswith("Start with")
    assert provider.context["user_question"] == "What should I do next?"
    assert db.commit.call_count == 0


@pytest.mark.parametrize(
    ("incident_type", "details", "private_values"),
    [
        (
            "unauthorized_transaction",
            {"payment_channel": "upi", "sending_bank": "Origin Bank", "receiving_bank": "Target Bank"},
            ("Origin Bank", "Target Bank"),
        ),
        (
            "spam_call",
            {"is_threatening": True, "caller_identifier": "+910000000000", "caller_claim": "private caller text"},
            ("+910000000000", "private caller text"),
        ),
        (
            "spam_message",
            {"channel": "sms", "is_threatening": True, "sender_identifier": "PRIVATE-ID", "message_text": "private sms body"},
            ("PRIVATE-ID", "private sms body"),
        ),
    ],
)
def test_new_sensitive_incident_fields_are_not_sent_to_ai(incident_type, details, private_values) -> None:
    db = Mock()
    db.scalars.return_value = []
    incident = SimpleNamespace(
        id=uuid4(),
        account_id=uuid4(),
        incident_type=incident_type,
        occurred_at=None,
        summary="Synthetic incident",
        details=details,
    )

    context, _ = _build_context(db, incident)

    serialized = str(context)
    assert "structured_observations" in context
    for value in private_values:
        assert value not in serialized


def test_ai_assistance_is_rate_limited_per_account(monkeypatch) -> None:
    from app.ai import service as ai_service

    incident = fake_incident()
    db = Mock()
    db.scalar.return_value = incident
    db.scalars.return_value = []
    provider = FixtureProvider({
        "summary": "A report needs review.",
        "answer": "Review the available provider guidance for next steps.",
        "potential_exposures": [],
        "follow_up_questions": [],
        "suggested_actions": [],
    })
    monkeypatch.setattr(
        ai_service,
        "AI_ASSISTANCE_LIMITER",
        SlidingWindowRateLimiter(max_attempts=2, window_seconds=60),
    )

    for _ in range(2):
        create_assistance(db, incident.account_id, incident.id, consent=True, provider=provider)
    with pytest.raises(ApiError) as raised:
        create_assistance(db, incident.account_id, incident.id, consent=True, provider=provider)
    assert raised.value.status_code == 429


def test_invalid_action_key_from_model_is_rejected() -> None:
    incident = fake_incident()
    db = Mock()
    db.scalar.return_value = incident
    db.scalars.return_value = []
    provider = FixtureProvider({
        "summary": "A report needs review.",
        "answer": "Review the available provider guidance for next steps.",
        "potential_exposures": [],
        "follow_up_questions": [],
        "suggested_actions": [{"action_key": "invented_action", "reason": "A generated action should not be accepted."}],
    })

    with pytest.raises(ApiError) as raised:
        create_assistance(db, incident.account_id, incident.id, consent=True, provider=provider)
    assert raised.value.status_code == 502


def test_assistant_must_not_ask_user_to_share_credentials() -> None:
    incident = fake_incident()
    db = Mock()
    db.scalar.return_value = incident
    db.scalars.return_value = []
    provider = FixtureProvider({
        "summary": "A report needs review.",
        "answer": "Review the available provider guidance for next steps.",
        "potential_exposures": [],
        "follow_up_questions": [{"question": "Can you share your one-time code with the provider?"}],
        "suggested_actions": [],
    })

    with pytest.raises(ApiError) as raised:
        create_assistance(db, incident.account_id, incident.id, consent=True, provider=provider)
    assert raised.value.code == "ai_unsafe_response"


def test_assistant_must_not_invent_links_or_claims_of_verified_outcomes() -> None:
    incident = fake_incident()
    db = Mock()
    db.scalar.return_value = incident
    db.scalars.return_value = []
    provider = FixtureProvider({
        "summary": "The account is definitely compromised; see https://example.invalid.",
        "answer": "Review the available provider guidance for next steps.",
        "potential_exposures": [],
        "follow_up_questions": [],
        "suggested_actions": [],
    })

    with pytest.raises(ApiError) as raised:
        create_assistance(db, incident.account_id, incident.id, consent=True, provider=provider)
    assert raised.value.code == "ai_unsafe_response"


def test_openai_compatible_adapter_posts_json_without_exposing_provider_errors(monkeypatch) -> None:
    captured = {}
    envelope = b'{"choices":[{"message":{"content":"{\\"ok\\":true}"}}]}'

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return BytesIO(envelope)

    monkeypatch.setattr("app.ai.provider.urlopen", fake_urlopen)
    settings = Settings(
        _env_file=None,
        ai_provider="openai_compatible",
        ai_api_base_url="https://provider.example/v1",
        ai_api_key=SecretStr("test-only-key"),
        ai_model="safe-model",
    )

    result = OpenAICompatibleProvider(settings).generate(system_prompt="system", user_context={"type": "safe"})

    assert result == {"ok": True}
    assert captured["request"].full_url == "https://provider.example/v1/chat/completions"
    assert captured["request"].get_header("Authorization") == "Bearer test-only-key"
    assert captured["timeout"] == 20


def test_ai_endpoint_requires_https_except_for_loopback() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ai_api_base_url="http://provider.example/v1")


def test_blank_ai_environment_values_leave_assistance_disabled() -> None:
    settings = Settings(
        _env_file=None,
        ai_provider="",
        ai_api_base_url="",
        ai_api_key="",
        ai_model="",
    )
    assert not settings.ai_is_configured
