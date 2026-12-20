from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.dependencies import CsrfProtectedSession, CurrentSession
from app.accounts.models import Account
from app.accounts.schemas import AccountResponse, AuthInput
from app.accounts.security import (
    DUMMY_PASSWORD_HASH,
    clear_session_cookies,
    hash_password,
    issue_session,
    require_loopback_request,
    set_session_cookies,
    verify_password,
    verify_request_origin,
)
from app.core.errors import ApiError
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.settings import get_settings
from app.persistence.database import get_db_session

router = APIRouter(prefix="/auth", tags=["authentication"])
DbSession = Annotated[Session, Depends(get_db_session)]
LOGIN_PAIR_LIMITER = SlidingWindowRateLimiter(max_attempts=10, window_seconds=300)
LOGIN_IP_LIMITER = SlidingWindowRateLimiter(max_attempts=40, window_seconds=300)


def _account_response(account: Account) -> AccountResponse:
    return AccountResponse(id=account.id, email=account.email, created_at=account.created_at)


@router.get("/config")
def authentication_config() -> dict[str, bool]:
    settings = get_settings()
    return {
        "registration_enabled": settings.allow_self_registration and settings.app_env == "development",
    }


@router.post("/register", response_model=AccountResponse, status_code=201)
def register(
    payload: AuthInput,
    request: Request,
    response: Response,
    db: DbSession,
) -> AccountResponse:
    settings = get_settings()
    if not settings.allow_self_registration or settings.app_env != "development":
        raise ApiError(403, "registration_disabled", "Account registration is not available.")
    verify_request_origin(request)
    require_loopback_request(request)

    email = str(payload.email).strip().lower()
    account = Account(email=email, password_hash=hash_password(payload.password.get_secret_value()))
    db.add(account)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise ApiError(409, "account_unavailable", "An account could not be created.") from error

    issued = issue_session(db, account)
    db.commit()
    db.refresh(account)
    set_session_cookies(response, issued)
    return _account_response(account)


@router.post("/login", response_model=AccountResponse)
def login(
    payload: AuthInput,
    request: Request,
    response: Response,
    db: DbSession,
) -> AccountResponse:
    verify_request_origin(request)
    if get_settings().app_env == "development":
        require_loopback_request(request)
    email = str(payload.email).strip().lower()
    client_host = request.client.host if request.client else "unknown"
    pair_key = f"login-pair:{email}:{client_host}"
    retry_after = LOGIN_PAIR_LIMITER.check_and_record([pair_key])
    ip_retry_after = LOGIN_IP_LIMITER.check_and_record([f"login-ip:{client_host}"])
    if retry_after is not None or ip_retry_after is not None:
        raise ApiError(
            429,
            "login_rate_limited",
            "Too many sign-in attempts. Wait before trying again.",
            headers={"Retry-After": str(max(retry_after or 0, ip_retry_after or 0))},
        )
    account = db.scalar(select(Account).where(Account.email == email))
    entered_password = payload.password.get_secret_value()
    if account is None:
        verify_password(entered_password, DUMMY_PASSWORD_HASH)
        raise ApiError(401, "invalid_credentials", "The email or password is incorrect.")
    if not verify_password(entered_password, account.password_hash):
        raise ApiError(401, "invalid_credentials", "The email or password is incorrect.")

    issued = issue_session(db, account)
    db.commit()
    LOGIN_PAIR_LIMITER.clear([pair_key])
    set_session_cookies(response, issued)
    return _account_response(account)


@router.get("/me", response_model=AccountResponse)
def current_account(session: CurrentSession) -> AccountResponse:
    return _account_response(session.account)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    session: CsrfProtectedSession,
    db: DbSession,
) -> Response:
    session.revoked_at = datetime.now(UTC)
    db.commit()
    clear_session_cookies(response)
    response.status_code = 204
    return response
