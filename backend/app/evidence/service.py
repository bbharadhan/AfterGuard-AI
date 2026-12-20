from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import BinaryIO
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.settings import REPOSITORY_ROOT
from app.evidence.models import Evidence
from app.evidence.schemas import EvidenceCategory
from app.evidence.storage import EvidenceStorage
from app.evidence.validation import validate_upload
from app.incidents.models import Incident


def list_evidence(db: Session, account_id: UUID, incident_id: UUID) -> list[Evidence]:
    _owned_incident(db, account_id, incident_id)
    return list(db.scalars(
        select(Evidence)
        .join(Incident, Evidence.incident_id == Incident.id)
        .where(Incident.account_id == account_id, Evidence.incident_id == incident_id)
        .order_by(Evidence.created_at.desc(), Evidence.id.desc())
    ))


def add_evidence(
    db: Session,
    storage: EvidenceStorage,
    account_id: UUID,
    incident_id: UUID,
    *,
    filename: str,
    category: EvidenceCategory,
    content: bytes,
    label: str | None,
    note: str | None,
    max_bytes: int,
) -> Evidence:
    incident = _owned_incident(db, account_id, incident_id)
    if len(content) > max_bytes:
        raise ApiError(413, "evidence_too_large", "The evidence file exceeds the configured size limit.")
    validated = validate_upload(filename, content)
    storage_key = uuid4().hex
    storage.save(storage_key, content)
    evidence = Evidence(
        incident_id=incident.id,
        category=category.value,
        original_filename=validated.filename,
        label=_clean_optional_text(label, limit=120),
        note=_clean_optional_text(note, limit=400),
        media_type=validated.media_type,
        size_bytes=len(content),
        sha256=sha256(content).hexdigest(),
        storage_key=storage_key,
    )
    try:
        db.add(evidence)
        db.commit()
        db.refresh(evidence)
    except Exception:
        db.rollback()
        storage.delete(storage_key)
        raise
    return evidence


def get_evidence_download(
    db: Session,
    storage: EvidenceStorage,
    account_id: UUID,
    incident_id: UUID,
    evidence_id: UUID,
) -> tuple[Evidence, BinaryIO]:
    evidence = db.scalar(
        select(Evidence)
        .join(Incident, Evidence.incident_id == Incident.id)
        .where(
            Evidence.id == evidence_id,
            Evidence.incident_id == incident_id,
            Incident.account_id == account_id,
        )
    )
    if evidence is None:
        raise ApiError(404, "not_found", "The requested evidence was not found.")
    try:
        content = storage.open(evidence.storage_key)
    except FileNotFoundError as error:
        raise ApiError(404, "evidence_file_missing", "The evidence file is not available.")
    return evidence, content


def storage_root(configured_path: Path | None) -> Path:
    if configured_path is None:
        return REPOSITORY_ROOT / ".local" / "evidence"
    return configured_path if configured_path.is_absolute() else REPOSITORY_ROOT / configured_path


def _owned_incident(db: Session, account_id: UUID, incident_id: UUID) -> Incident:
    incident = db.scalar(
        select(Incident).where(Incident.id == incident_id, Incident.account_id == account_id)
    )
    if incident is None:
        raise ApiError(404, "not_found", "The requested incident was not found.")
    return incident


def _clean_optional_text(value: str | None, *, limit: int) -> str | None:
    if value is None:
        return None
    cleaned = "".join(char for char in value.strip() if char >= " " and char != "\x7f")
    return cleaned[:limit] or None
