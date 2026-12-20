from pathlib import Path
from typing import BinaryIO, Protocol
from uuid import UUID
import os
import tempfile


class EvidenceStorage(Protocol):
    def save(self, key: str, content: bytes) -> None: ...

    def open(self, key: str) -> BinaryIO: ...

    def delete(self, key: str) -> None: ...


def _validated_key(key: str) -> str:
    try:
        return UUID(hex=key).hex
    except (ValueError, AttributeError) as error:
        raise ValueError("Invalid evidence storage key") from error


class LocalEvidenceStorage:
    """Private local filesystem adapter; its root must never be served as static content."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        safe_key = _validated_key(key)
        candidate = (self.root / safe_key).resolve()
        if candidate.parent != self.root:
            raise ValueError("Invalid evidence storage path")
        return candidate

    def save(self, key: str, content: bytes) -> None:
        target = self._path(key)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.root, prefix=".upload-", delete=False) as output:
                temp_path = Path(output.name)
                output.write(content)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temp_path, target)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    def open(self, key: str) -> BinaryIO:
        return self._path(key).open("rb")

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)
