from hashlib import sha256
from uuid import uuid4

import pytest

from app.core.errors import ApiError
from app.evidence.storage import LocalEvidenceStorage
from app.evidence.validation import validate_upload


def test_local_storage_uses_private_generated_keys_and_round_trips(tmp_path) -> None:
    storage = LocalEvidenceStorage(tmp_path / "private")
    key = uuid4().hex
    payload = b"AfterGuard evidence fixture; not real personal data."

    storage.save(key, payload)

    with storage.open(key) as stored:
        assert stored.read() == payload
    assert sha256(payload).hexdigest() == sha256((tmp_path / "private" / key).read_bytes()).hexdigest()
    storage.delete(key)
    assert not (tmp_path / "private" / key).exists()


def test_storage_rejects_path_traversal_keys(tmp_path) -> None:
    storage = LocalEvidenceStorage(tmp_path)
    with pytest.raises(ValueError):
        storage.open("..\\outside")


@pytest.mark.parametrize(
    ("filename", "content", "expected_type"),
    [
        ("notice.pdf", b"%PDF-1.7\nfixture", "application/pdf"),
        ("screen.png", b"\x89PNG\r\n\x1a\nfixture", "image/png"),
        ("message.eml", b"Subject: Fixture\r\n\r\nNo personal data", "message/rfc822"),
    ],
)
def test_upload_validates_allowlisted_types(filename, content, expected_type) -> None:
    validated = validate_upload(filename, content)
    assert validated.media_type == expected_type


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("installer.apk", b"PK\x03\x04fixture"),
        ("notice.pdf", b"<html>not a PDF</html>"),
        ("script.svg", b"<svg onload=alert(1) />"),
        ("message.txt", b"\xff\xfe\x00"),
    ],
)
def test_upload_rejects_untrusted_or_mismatched_types(filename, content) -> None:
    with pytest.raises(ApiError) as raised:
        validate_upload(filename, content)
    assert raised.value.status_code == 422


def test_filename_is_reduced_to_a_safe_basename() -> None:
    upload = validate_upload(r"C:\private\capture.txt", b"safe text")
    assert upload.filename == "capture.txt"
