import pytest

from app.api.v1.health import health_check
from app.api.v1 import health
from app.core.errors import ApiError
from app.main import app


def test_health_check_returns_ok() -> None:
    assert health_check() == {"status": "ok"}
    assert "/api/v1/health" in app.openapi()["paths"]
    assert "/api/v1/ready" in app.openapi()["paths"]


def test_readiness_returns_ready_when_database_probe_succeeds(monkeypatch) -> None:
    monkeypatch.setattr(health, "check_database", lambda: True)

    assert health.readiness_check() == {"status": "ready"}


def test_readiness_returns_service_error_when_database_is_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(health, "check_database", lambda: False)

    with pytest.raises(ApiError) as caught:
        health.readiness_check()
    assert caught.value.status_code == 503
    assert caught.value.code == "service_not_ready"
