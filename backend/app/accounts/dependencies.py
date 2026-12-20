from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.security import (
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    secret_digest,
    verify_csrf_tokens,
    verify_request_origin,
)
from app.accounts.session_models import AuthSession
from app.core.errors import ApiError
from app.persistence.database import get_db_session


def get_current_session(
    request: Request,
    db: Annotated[Session, Depends(get_db_session)],
) -> AuthSession:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_token:
        raise ApiError(401, "authentication_required", "Authentication is required.")

    session = db.scalar(
        select(AuthSession).where(
            AuthSession.token_hash == secret_digest(raw_token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
        )
    )
    if session is None:
        raise ApiError(401, "authentication_required", "Authentication is required.")
    return session


def require_csrf(
    request: Request,
    session: Annotated[AuthSession, Depends(get_current_session)],
) -> AuthSession:
    verify_request_origin(request)
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
    header_token = request.headers.get("x-csrf-token")
    if not verify_csrf_tokens(cookie_token, header_token, session.csrf_token_hash):
        raise ApiError(403, "csrf_validation_failed", "The request could not be verified.")
    return session


CurrentSession = Annotated[AuthSession, Depends(get_current_session)]
CsrfProtectedSession = Annotated[AuthSession, Depends(require_csrf)]
