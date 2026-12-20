from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.settings import get_settings
from app.persistence.database import dispose_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    dispose_engine()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    application = FastAPI(
        title="AfterGuard AI API",
        description="Personal digital incident response planning API.",
        version="0.1.0",
        lifespan=lifespan,
    )
    register_error_handlers(application)
    application.include_router(api_router, prefix="/api/v1")

    if settings.frontend_origin:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=[settings.frontend_origin],
            allow_credentials=True,
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=[
                "Content-Type",
                "Authorization",
                "X-Request-ID",
                "X-CSRF-Token",
                "X-Evidence-Filename",
                "X-Evidence-Category",
                "X-Evidence-Label",
                "X-Evidence-Note",
            ],
        )

    @application.middleware("http")
    async def add_request_id(request: Request, call_next):
        raw_request_id = request.headers.get("x-request-id")
        try:
            request_id = str(UUID(raw_request_id)) if raw_request_id else str(uuid4())
        except (ValueError, TypeError, AttributeError):
            request_id = str(uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    logger.info("application initialized", extra={"environment": settings.app_env})
    return application


app = create_app()
