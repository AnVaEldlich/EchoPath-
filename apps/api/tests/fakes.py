"""In-memory stand-ins for providers (architecture: tests never reach real services)."""

from collections.abc import Sequence
from dataclasses import dataclass

from echopath.integrations.storage.port import PresignedUpload, StoredObject


@dataclass(slots=True)
class PresignCall:
    key: str
    expires_in: int
    content_type: str | None = None
    size: int | None = None
    filename: str | None = None


class FakeStorage:
    """Object storage in a dict. `put` plays the browser that uploads to the presigned URL."""

    def __init__(self) -> None:
        self.objects: dict[str, StoredObject] = {}
        self.uploads: list[PresignCall] = []
        self.downloads: list[PresignCall] = []

    def put(self, key: str, *, size: int, content_type: str) -> None:
        self.objects[key] = StoredObject(size=size, content_type=content_type)

    def presign_upload(
        self, key: str, *, content_type: str, size: int, expires_in: int
    ) -> PresignedUpload:
        self.uploads.append(PresignCall(key, expires_in, content_type=content_type, size=size))
        return PresignedUpload(
            url=f"https://storage.test/put/{key}", headers={"Content-Type": content_type}
        )

    def presign_download(
        self,
        key: str,
        *,
        expires_in: int,
        content_type: str | None = None,
        filename: str | None = None,
    ) -> str:
        self.downloads.append(PresignCall(key, expires_in, content_type, filename=filename))
        return f"https://storage.test/get/{key}"

    async def stat(self, key: str) -> StoredObject | None:
        return self.objects.get(key)

    async def delete(self, keys: Sequence[str]) -> None:
        for key in keys:
            self.objects.pop(key, None)

    async def list_folders(self, prefix: str) -> list[str]:
        return sorted(
            {key[len(prefix) :].split("/", 1)[0] for key in self.objects if key.startswith(prefix)}
        )

    async def delete_prefix(self, prefix: str) -> int:
        assert prefix.endswith("/")
        keys = [key for key in self.objects if key.startswith(prefix)]
        await self.delete(keys)
        return len(keys)
