import json

from fastapi import Request

from app.core.errors import ApiError, register_error_handlers
from app.main import app


def test_api_error_uses_standard_envelope_and_request_id() -> None:
    request = Request({"type": "http", "method": "GET", "path": "/api/v1/items", "headers": []})
    request.state.request_id = "4d9f0550-3bc8-49b4-9c6a-4a9ac70828fb"
    register_error_handlers(app)
    handler = app.exception_handlers[ApiError]

    response = handler(
        request,
        ApiError(503, "service_not_ready", "The service is not ready to process requests."),
    )

    assert response.status_code == 503
    assert response.headers["X-Request-ID"] == request.state.request_id
    assert json.loads(response.body) == {
        "error": {
            "code": "service_not_ready",
            "message": "The service is not ready to process requests.",
            "request_id": request.state.request_id,
        }
    }


def test_api_error_preserves_retry_after_header() -> None:
    request = Request({"type": "http", "method": "POST", "path": "/api/v1/auth/login", "headers": []})
    register_error_handlers(app)
    handler = app.exception_handlers[ApiError]

    response = handler(
        request,
        ApiError(429, "login_rate_limited", "Wait before trying again.", headers={"Retry-After": "42"}),
    )

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "42"
