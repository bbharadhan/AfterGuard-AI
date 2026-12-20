from fastapi import APIRouter

from app.core.errors import ApiError
from app.persistence.database import check_database

router = APIRouter(tags=["system"])


@router.get("/health", summary="Process health")
def health_check() -> dict[str, str]:
    """Liveness endpoint; reports whether the API process is responding."""
    return {"status": "ok"}


@router.get("/ready", summary="Service readiness")
def readiness_check() -> dict[str, str]:
    """Readiness endpoint; reports whether required database access is available."""
    if not check_database():
        raise ApiError(
            status_code=503,
            code="service_not_ready",
            message="The service is not ready to process requests.",
        )
    return {"status": "ready"}
