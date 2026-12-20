from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from urllib.parse import unquote

from app.accounts.dependencies import CsrfProtectedSession, CurrentSession
from app.core.errors import ApiError
from app.core.settings import get_settings
from app.evidence.schemas import EvidenceCategory, EvidenceResponse
from app.evidence.service import add_evidence, get_evidence_download, list_evidence, storage_root
from app.evidence.storage import LocalEvidenceStorage
from app.persistence.database import get_db_session

router = APIRouter(prefix="/incidents/{incident_id}/evidence", tags=["evidence"])
DbSession = Annotated[Session, Depends(get_db_session)]


@router.get("", response_model=list[EvidenceResponse])
def list_evidence_route(
    incident_id: UUID,
    session: CurrentSession,
    db: DbSession,
) -> list[EvidenceResponse]:
    return list_evidence(db, session.account_id, incident_id)


@router.post("", response_model=EvidenceResponse, status_code=status.HTTP_201_CREATED)
async def upload_evidence_route(
    incident_id: UUID,
    request: Request,
    response: Response,
    session: CsrfProtectedSession,
    db: DbSession,
    filename_header: Annotated[str, Header(alias="X-Evidence-Filename", min_length=1, max_length=540)],
    category: Annotated[EvidenceCategory, Header(alias="X-Evidence-Category")],
    label_header: Annotated[str | None, Header(alias="X-Evidence-Label", max_length=360)] = None,
    note_header: Annotated[str | None, Header(alias="X-Evidence-Note", max_length=1200)] = None,
) -> EvidenceResponse:
    settings = get_settings()
    declared_length = request.headers.get("content-length")
    if declared_length and declared_length.isdecimal() and int(declared_length) > settings.evidence_max_bytes:
        raise ApiError(413, "evidence_too_large", "The evidence file exceeds the configured size limit.")
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > settings.evidence_max_bytes:
            raise ApiError(413, "evidence_too_large", "The evidence file exceeds the configured size limit.")
        content.extend(chunk)
    evidence = add_evidence(
        db,
        LocalEvidenceStorage(storage_root(settings.evidence_storage_path)),
        session.account_id,
        incident_id,
        filename=unquote(filename_header),
        category=category,
        content=bytes(content),
        label=unquote(label_header) if label_header is not None else None,
        note=unquote(note_header) if note_header is not None else None,
        max_bytes=settings.evidence_max_bytes,
    )
    response.headers["Cache-Control"] = "private, no-store"
    return EvidenceResponse.model_validate(evidence)


@router.get("/{evidence_id}/download")
def download_evidence_route(
    incident_id: UUID,
    evidence_id: UUID,
    session: CurrentSession,
    db: DbSession,
) -> StreamingResponse:
    settings = get_settings()
    storage = LocalEvidenceStorage(storage_root(settings.evidence_storage_path))
    evidence, content = get_evidence_download(db, storage, session.account_id, incident_id, evidence_id)

    def chunks():
        try:
            while chunk := content.read(64 * 1024):
                yield chunk
        finally:
            content.close()

    from urllib.parse import quote

    disposition = f"attachment; filename=\"evidence\"; filename*=UTF-8''{quote(evidence.original_filename)}"
    return StreamingResponse(
        chunks(),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": disposition,
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )
