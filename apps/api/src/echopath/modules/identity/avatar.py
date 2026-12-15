"""The profile photo: a small square image the browser uploads straight to storage (ADR 0010)."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.clock import Clock
from echopath.core.config import get_settings
from echopath.core.errors import AppError
from echopath.core.ids import uuid7
from echopath.integrations.storage.port import StoragePort
from echopath.modules.identity import repository
from echopath.modules.identity.models import User
from echopath.modules.identity.schemas import AvatarUploadIn, AvatarUploadOut

_ALLOWED_TYPES = frozenset({"image/webp", "image/jpeg", "image/png"})


def avatar_key(user_id: UUID, upload_id: UUID) -> str:
    return f"users/{user_id}/avatar/{upload_id}"


class AvatarService:
    def __init__(self, session: AsyncSession, storage: StoragePort, clock: Clock) -> None:
        self._session = session
        self._storage = storage
        self._clock = clock
        self._settings = get_settings()

    def _too_big(self) -> AppError:
        limit_kb = self._settings.avatar_max_kb
        return AppError("avatar_too_large", f"The photo can be at most {limit_kb} KB.", 422)

    async def request_upload(self, user_id: UUID, data: AvatarUploadIn) -> AvatarUploadOut:
        if data.size_bytes > self._settings.avatar_max_kb * 1024:
            raise self._too_big()
        upload_id = uuid7()
        presigned = self._storage.presign_upload(
            avatar_key(user_id, upload_id),
            content_type=data.content_type,
            size=data.size_bytes,
            expires_in=self._settings.presign_seconds,
        )
        return AvatarUploadOut(
            upload_id=upload_id, upload_url=presigned.url, headers=presigned.headers
        )

    async def confirm(self, user_id: UUID, upload_id: UUID) -> User:
        user = await self._require_user(user_id)
        key = avatar_key(user_id, upload_id)
        stored = await self._storage.stat(key)
        if stored is None:
            raise AppError("upload_missing", "The photo was not uploaded. Try again.", 422)
        if stored.content_type not in _ALLOWED_TYPES:
            await self._storage.delete([key])
            raise AppError("avatar_invalid_type", "Use a WebP, JPEG or PNG image.", 422)
        if stored.size > self._settings.avatar_max_kb * 1024:
            await self._storage.delete([key])
            raise self._too_big()

        previous = user.avatar_key
        user.avatar_key = key
        user.avatar_updated_at = self._clock()
        await self._session.commit()
        if previous and previous != key:
            await self._storage.delete([previous])
        return user

    async def remove(self, user_id: UUID) -> User:
        user = await self._require_user(user_id)
        previous = user.avatar_key
        user.avatar_key = None
        user.avatar_updated_at = None
        await self._session.commit()
        if previous:
            await self._storage.delete([previous])
        return user

    async def download_url(self, user_id: UUID) -> str:
        user = await self._require_user(user_id)
        if not user.avatar_key:
            raise AppError("no_avatar", "You have not set a profile photo.", 404)
        return self._storage.presign_download(
            user.avatar_key, expires_in=self._settings.presign_seconds
        )

    async def _require_user(self, user_id: UUID) -> User:
        user = await repository.get_user_by_id(self._session, user_id)
        if user is None:
            raise AppError("not_authenticated", "Sign in to continue.", 401)
        return user


__all__ = ["AvatarService", "avatar_key"]
