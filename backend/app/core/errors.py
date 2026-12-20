import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.headers = dict(headers or {})
        super().__init__(message)


def _error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    extra_headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    error: dict[str, str] = {"code": code, "message": message}
    if request_id:
        error["request_id"] = request_id
    headers = dict(extra_headers or {})
    if request_id:
        headers["X-Request-ID"] = request_id
    return JSONResponse(
        status_code=status_code,
        content={"error": error},
        headers=headers or None,
    )


def register_error_handlers(application: FastAPI) -> None:
    @application.exception_handler(ApiError)
    def handle_api_error(request: Request, error: ApiError) -> JSONResponse:
        return _error_response(
            request,
            status_code=error.status_code,
            code=error.code,
            message=error.message,
            extra_headers=error.headers,
        )

    @application.exception_handler(RequestValidationError)
    def handle_validation_error(request: Request, _: RequestValidationError) -> JSONResponse:
        return _error_response(
            request,
            status_code=422,
            code="invalid_request",
            message="Request validation failed.",
        )

    @application.exception_handler(StarletteHTTPException)
    def handle_http_error(request: Request, error: StarletteHTTPException) -> JSONResponse:
        known_messages = {
            401: ("unauthorized", "Authentication is required."),
            403: ("forbidden", "You are not allowed to perform this action."),
            404: ("not_found", "The requested resource was not found."),
            405: ("method_not_allowed", "This method is not allowed for the resource."),
            429: ("rate_limited", "Too many requests. Try again later."),
        }
        code, message = known_messages.get(
            error.status_code,
            ("request_failed", "The request could not be completed."),
        )
        return _error_response(
            request,
            status_code=error.status_code,
            code=code,
            message=message,
        )

    @application.exception_handler(Exception)
    def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        # Do not log exception text: database errors can contain connection details.
        logger.error(
            "unhandled application error",
            extra={"request_id": request_id, "error_type": type(error).__name__},
        )
        return _error_response(
            request,
            status_code=500,
            code="internal_error",
            message="An unexpected error occurred.",
        )
