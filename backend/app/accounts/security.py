from datetime import UTC, datetime, timedelta
import hashlib
import ipaddress
import secrets
from typing import NamedTuple

from fastapi import Request, Response
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.accounts.session_models import AuthSession
from app.core.errors import ApiError
from app.core.settings import get_settings

PASSWORD_HASHER = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = PASSWORD_HASHER.hash(secrets.token_urlsafe(32))
SESSION_COOKIE_NAME = "afterguard_session"
CSRF_COOKIE_NAME = "afterguard_csrf"


class IssuedSession(NamedTuple):
    database_session: AuthSession
    session_token: str
    csrf_token: str


def hash_password(password: str) -> str:
    return PASSWORD_HASHER.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return PASSWORD_HASHER.verify(password, password_hash)
    except (HashVerificationError, UnknownHashError):
        return False


def secret_digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def issue_session(db: Session, account: Account) -> IssuedSession:
    now = datetime.now(UTC)
    session_token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    database_session = AuthSession(
        account_id=account.id,
        token_hash=secret_digest(session_token),
        csrf_token_hash=secret_digest(csrf_token),
        expires_at=now + timedelta(hours=get_settings().session_ttl_hours),
    )
    db.add(database_session)
    db.flush()
    return IssuedSession(database_session, session_token, csrf_token)


def set_session_cookies(response: Response, issued: IssuedSession) -> None:
    settings = get_settings()
    secure = settings.app_env == "production"
    max_age = settings.session_ttl_hours * 60 * 60
    response.set_cookie(
        SESSION_COOKIE_NAME,
        issued.session_token,
        max_age=max_age,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        CSRF_COOKIE_NAME,
        issued.csrf_token,
        max_age=max_age,
        httponly=False,
        secure=secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookies(response: Response) -> None:
    secure = get_settings().app_env == "production"
    for name, http_only in ((SESSION_COOKIE_NAME, True), (CSRF_COOKIE_NAME, False)):
        response.delete_cookie(
            name,
            path="/",
            secure=secure,
            httponly=http_only,
            samesite="lax",
        )


def verify_request_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    expected = get_settings().frontend_origin
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and not origin:
        raise ApiError(403, "origin_required", "The request origin could not be verified.")
    if origin and origin != expected:
        raise ApiError(403, "invalid_origin", "The request origin is not allowed.")
def require_loopback_request(request: Request) -> None:
    client_host = request.client.host if request.client else ""
    try:
        is_loopback = ipaddress.ip_address(client_host).is_loopback
    except ValueError:
        is_loopback = False
    if not is_loopback:
        raise ApiError(403, "local_access_required", "This action is available from the local device only.")


def verify_csrf_tokens(cookie_token: str | None, header_token: str | None, stored_hash: str) -> bool:
    if not cookie_token or not header_token:
        return False
    return (
        secrets.compare_digest(cookie_token, header_token)
        and secrets.compare_digest(secret_digest(header_token), stored_hash)
    )
