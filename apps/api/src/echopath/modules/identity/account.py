"""The learner's rights over their account: download their data and delete everything."""

import logging
from typing import Any
from uuid import UUID

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.config import get_settings
from echopath.core.errors import AppError
from echopath.core.export import columns
from echopath.core.rate_limit import FailureLimiter
from echopath.core.security import verify_password
from echopath.integrations.storage.port import StoragePort
from echopath.modules.identity import repository
from echopath.modules.identity.models import User

logger = logging.getLogger(__name__)

# Everything that is only this user's: never exported, or replaced by something readable.
_HIDDEN = frozenset({"password_hash", "avatar_key", "pending_timezone", "pending_timezone_from"})


def user_files_prefix(user_id: UUID) -> str:
    """Every file of a user (recordings, photos) lives under this folder in storage."""
    return f"users/{user_id}/"


class AccountService:
    def __init__(self, session: AsyncSession, storage: StoragePort, redis: Redis) -> None:
        self._session = session
        self._storage = storage
        settings = get_settings()
        # Same counter as changing the password: both guess the same secret.
        self._password_limiter = FailureLimiter(
            redis,
            namespace="password",
            limit=settings.login_max_attempts,
            window_seconds=settings.login_window_seconds,
        )

    async def export(self, user_id: UUID) -> dict[str, Any]:
        user = await self._require_user(user_id)
        return {**columns(user, hide=_HIDDEN), "has_profile_photo": user.avatar_key is not None}

    async def delete(self, user_id: UUID, password: str) -> None:
        """Deletes the files first: if storage fails, the account stays and the learner retries.

        Every other table points at `users` with ON DELETE CASCADE, so removing the user removes
        the profile, progress, attempts, streak, XP, recordings and sessions in one statement.
        """
        user = await self._require_user(user_id)
        limiter_key = str(user_id)
        await self._password_limiter.ensure_allowed(limiter_key)
        if not await verify_password(user.password_hash, password):
            await self._password_limiter.record_failure(limiter_key)
            raise AppError(
                "wrong_password", "Your password is incorrect.", 400, {"field": "password"}
            )
        await self._password_limiter.reset(limiter_key)

        files = await self._storage.delete_prefix(user_files_prefix(user_id))
        await repository.delete_user(self._session, user_id)
        await self._session.commit()
        logger.info("account deleted", extra={"fields": {"files": files}})

    async def sweep_orphan_files(self) -> int:
        """Worker job: folders of users that no longer exist.

        Catches an upload whose presigned URL was issued before the account was deleted and
        used after it (the URL lives up to 15 minutes).
        """
        folders = await self._storage.list_folders("users/")
        ids: list[UUID] = []
        for name in folders:
            try:
                ids.append(UUID(name))
            except ValueError:
                continue
        existing = await repository.existing_user_ids(self._session, ids)
        removed = 0
        for user_id in ids:
            if user_id not in existing:
                removed += await self._storage.delete_prefix(user_files_prefix(user_id))
        if removed:
            logger.info("swept orphan files", extra={"fields": {"count": removed}})
        return removed

    async def _require_user(self, user_id: UUID) -> User:
        user = await repository.get_user_by_id(self._session, user_id)
        if user is None:
            raise AppError("not_authenticated", "Sign in to continue.", 401)
        return user


__all__ = ["AccountService", "user_files_prefix"]
