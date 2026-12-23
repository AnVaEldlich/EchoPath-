"""Background worker (arq). Run with: uv run arq echopath.worker.WorkerSettings"""

import logging
from typing import Any, ClassVar

from arq import cron
from arq.connections import RedisSettings

from echopath.core.clock import utcnow
from echopath.core.config import get_settings
from echopath.core.db import SessionFactory, engine
from echopath.core.errors import AppError
from echopath.core.logging import configure_logging
from echopath.core.redis import redis_client
from echopath.integrations.storage import StoragePort, get_storage
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.identity.account import AccountService
from echopath.modules.identity.service import IdentityService
from echopath.modules.speech.service import SpeechService

logger = logging.getLogger(__name__)


async def startup(_: dict[str, Any]) -> None:
    configure_logging()


async def shutdown(_: dict[str, Any]) -> None:
    await engine.dispose()
    await redis_client.aclose()


async def ping(_: dict[str, Any]) -> str:
    """Smoke-test job: proves the API can enqueue and the worker can run jobs."""
    return "pong"


def _storage_or_none(job: str) -> StoragePort | None:
    try:
        return get_storage()
    except AppError:
        logger.warning("%s skipped: file storage is not configured", job)
        return None


async def purge_recordings(ctx: dict[Any, Any]) -> int:
    """Hourly: deletes recordings past their retention date and uploads that never finished."""
    storage = _storage_or_none("purge_recordings")
    if storage is None:
        return 0
    async with SessionFactory() as session:
        service = SpeechService(session, storage, CurriculumService(session), utcnow)
        return await service.purge_expired()


async def sweep_orphan_files(ctx: dict[Any, Any]) -> int:
    """Daily: files left in storage by accounts that were deleted."""
    storage = _storage_or_none("sweep_orphan_files")
    if storage is None:
        return 0
    async with SessionFactory() as session:
        return await AccountService(session, storage, redis_client).sweep_orphan_files()


async def purge_refresh_tokens(ctx: dict[Any, Any]) -> int:
    """Daily: sessions that expired."""
    async with SessionFactory() as session:
        return await IdentityService(session, redis_client).purge_expired_tokens(utcnow())


class WorkerSettings:
    functions: ClassVar[list[Any]] = [
        ping,
        purge_recordings,
        sweep_orphan_files,
        purge_refresh_tokens,
    ]
    cron_jobs: ClassVar[list[Any]] = [
        cron(purge_recordings, minute=17),
        cron(sweep_orphan_files, hour=3, minute=41),
        cron(purge_refresh_tokens, hour=4, minute=13),
    ]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
