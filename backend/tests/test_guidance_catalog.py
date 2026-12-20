from app.guidance.catalog import SOURCES, actions_for
from app.incidents.schemas import IncidentType


def test_each_incident_has_prioritized_source_linked_actions() -> None:
    for incident_type in IncidentType:
        actions = actions_for(incident_type.value)
        assert len(actions) >= 3
        assert [action.priority for action in actions] == sorted(action.priority for action in actions)
        for action in actions:
            assert action.source_keys
            assert all(SOURCES[key].url.startswith("https://") for key in action.source_keys)
            assert all(SOURCES[key].reviewed_on for key in action.source_keys)


def test_transaction_source_is_explicitly_jurisdiction_limited() -> None:
    source = SOURCES["rbi_transactions"]
    assert "India only" in source.scope
    assert source.publisher == "Reserve Bank of India"


def test_transaction_guidance_explains_bank_first_then_rbi_escalation() -> None:
    actions = actions_for(IncidentType.UNAUTHORIZED_TRANSACTION.value)
    assert "sending bank" in actions[0].description.lower()
    assert "receiving bank" in actions[0].description.lower()
    assert "1930" in actions[1].description
    assert "first-stage" in actions[2].description.lower() or "second-stage" in actions[2].description.lower()
    assert "30 days" in actions[2].description
    assert "rbi_cms" in actions[2].source_keys


def test_spam_guidance_distinguishes_commercial_spam_from_fraud_and_threats() -> None:
    calls = actions_for(IncidentType.SPAM_CALL.value)
    messages = actions_for(IncidentType.SPAM_MESSAGE.value)

    assert "chakshu" in calls[1].description.lower()
    assert "1909" in calls[2].description
    assert "3 days" in calls[2].description
    assert "chakshu" in messages[1].description.lower()
    assert "112" in messages[2].description
    assert "cybercrime.gov.in" in messages[2].description
