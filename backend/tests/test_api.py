import asyncio
from types import SimpleNamespace

import httpx

from app.accounts import router as accounts_router
from app.api.v1 import health
from app.main import app


def call_api(path: str, *, method: str = "GET", headers: dict[str, str] | None = None, target_app=app) -> httpx.Response:
    async def send_request() -> httpx.Response:
        transport = httpx.ASGITransport(app=target_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await client.request(method, path, headers=headers)

    return asyncio.run(send_request())


def test_health_endpoint_returns_liveness_and_request_id() -> None:
    response = call_api("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers.get("x-request-id")


def test_authentication_config_does_not_enable_registration_by_default(monkeypatch) -> None:
    monkeypatch.setattr(
        accounts_router,
        "get_settings",
        lambda: SimpleNamespace(allow_self_registration=False, app_env="development"),
    )
    response = call_api("/api/v1/auth/config")

    assert response.status_code == 200
    assert response.json() == {"registration_enabled": False}


def test_unavailable_readiness_uses_standard_error_response(monkeypatch) -> None:
    monkeypatch.setattr(health, "check_database", lambda: False)

    response = call_api("/api/v1/ready")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_not_ready"
    assert response.json()["error"]["request_id"] == response.headers["x-request-id"]


def test_unknown_route_uses_standard_not_found_response() -> None:
    response = call_api("/api/v1/not-found")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_cors_preflight_allows_csrf_header(monkeypatch) -> None:
    from types import SimpleNamespace

    from app import main

    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: SimpleNamespace(
            log_level="INFO",
            app_env="development",
            frontend_origin="http://localhost:5173",
        ),
    )
    cors_app = main.create_app()
    response = call_api(
        "/api/v1/incidents",
        method="OPTIONS",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-csrf-token",
        },
        target_app=cors_app,
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "x-csrf-token" in response.headers["access-control-allow-headers"].lower()
    assert "x-evidence-filename" in response.headers["access-control-allow-headers"].lower()
