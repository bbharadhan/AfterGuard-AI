import pytest
from starlette.requests import Request

from app.accounts import security
from app.core.errors import ApiError
from app.accounts.security import (
    hash_password,
    secret_digest,
    verify_csrf_tokens,
    verify_password,
)


def test_password_hash_is_one_way_and_verifies() -> None:
    password = "a-long-local-test-password"
    password_hash = hash_password(password)

    assert password not in password_hash
    assert verify_password(password, password_hash)
    assert not verify_password("a-different-password", password_hash)


def test_session_secret_is_stored_as_a_digest() -> None:
    token = "opaque-random-session-token"

    assert secret_digest(token) != token
    assert verify_csrf_tokens("csrf", "csrf", secret_digest("csrf"))
    assert not verify_csrf_tokens("csrf", "different", secret_digest("csrf"))


def test_write_request_requires_a_matching_origin() -> None:
    request = Request({"type": "http", "method": "POST", "path": "/api/v1/incidents", "headers": []})

    with pytest.raises(ApiError) as caught:
        security.verify_request_origin(request)

    assert getattr(caught.value, "code", None) == "origin_required"
