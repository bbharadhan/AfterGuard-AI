from dataclasses import dataclass
from pathlib import PurePosixPath
import re

from app.core.errors import ApiError

MAX_FILENAME_LENGTH = 180
_SAFE_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


@dataclass(frozen=True)
class ValidatedUpload:
    filename: str
    media_type: str


def validate_upload(filename: str, content: bytes) -> ValidatedUpload:
    safe_name = PurePosixPath(filename.replace("\\", "/")).name
    safe_name = _SAFE_CONTROL_CHARS.sub("", safe_name).strip().strip(".")
    if not safe_name or len(safe_name) > MAX_FILENAME_LENGTH:
        raise ApiError(422, "invalid_evidence_filename", "Use a filename up to 180 characters.")
    if not content:
        raise ApiError(422, "empty_evidence_file", "The evidence file is empty.")

    extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if extension in {"png"} and content.startswith(b"\x89PNG\r\n\x1a\n"):
        media_type = "image/png"
    elif extension in {"jpg", "jpeg"} and content.startswith(b"\xff\xd8\xff"):
        media_type = "image/jpeg"
    elif extension == "webp" and content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        media_type = "image/webp"
    elif extension == "pdf" and content.startswith(b"%PDF-"):
        media_type = "application/pdf"
    elif extension in {"txt", "csv", "eml"}:
        if b"\x00" in content:
            raise ApiError(422, "unsupported_evidence_file", "This file type is not supported.")
        try:
            content.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise ApiError(422, "unsupported_evidence_file", "This file type is not supported.") from error
        media_type = {"txt": "text/plain", "csv": "text/csv", "eml": "message/rfc822"}[extension]
    else:
        raise ApiError(422, "unsupported_evidence_file", "Use a supported image, PDF, text, CSV, or email file.")
    return ValidatedUpload(filename=safe_name, media_type=media_type)
