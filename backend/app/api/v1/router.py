from fastapi import APIRouter

from app.accounts.router import router as accounts_router
from app.api.v1.health import router as health_router
from app.incidents.router import router as incidents_router
from app.guidance.router import router as recovery_router
from app.evidence.router import router as evidence_router
from app.ai.router import router as ai_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(accounts_router)
api_router.include_router(incidents_router)
api_router.include_router(recovery_router)
api_router.include_router(evidence_router)
api_router.include_router(ai_router)
