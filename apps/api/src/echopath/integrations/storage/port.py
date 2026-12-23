"""What the API needs from object storage. Adapters: `s3.py` (SeaweedFS / R2); tests use a fake."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True, slots=True)
class PresignedUpload:
    """The browser sends a PUT to `url` with exactly these `headers` and the file as the body."""

    url: str
    headers: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class StoredObject:
    size: int
    content_type: str | None


class StoragePort(Protocol):
    def presign_upload(
        self, key: str, *, content_type: str, size: int, expires_in: int
    ) -> PresignedUpload:
        """A short-lived URL that accepts only this content type and this exact size."""
        ...

    def presign_download(
        self,
        key: str,
        *,
        expires_in: int,
        content_type: str | None = None,
        filename: str | None = None,
    ) -> str:
        """A short-lived GET URL. `filename` makes the browser save it instead of playing it."""
        ...

    async def stat(self, key: str) -> StoredObject | None:
        """Size and type of the stored object, or None when nothing was uploaded."""
        ...

    async def delete(self, keys: Sequence[str]) -> None:
        """Removes the objects; keys that do not exist are ignored."""
        ...

    async def list_folders(self, prefix: str) -> list[str]:
        """Names of the folders right under `prefix` (`users/` -> the user ids)."""
        ...

    async def delete_prefix(self, prefix: str) -> int:
        """Removes every object whose key starts with `prefix`; returns how many there were."""
        ...
