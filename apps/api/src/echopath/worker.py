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
from echopath.integrations.storage import get_storage
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.speech.service import SpeechService

logger = logging.getLogger(__name__)


async def startup(_: dict[str, Any]) -> None:
    configure_logging()


async def shutdown(_: dict[str, Any]) -> None:
    await engine.dispose()


async def ping(_: dict[str, Any]) -> str:
    """Smoke-test job: proves the API can enqueue and the worker can run jobs."""
    return "pong"


async def purge_recordings(ctx: dict[Any, Any]) -> int:
    """Hourly: deletes recordings past their retention date and uploads that never finished."""
    try:
        storage = get_storage()
    except AppError:
        logger.warning("purge_recordings skipped: file storage is not configured")
        return 0
    async with SessionFactory() as session:
        service = SpeechService(session, storage, CurriculumService(session), utcnow)
        return await service.purge_expired()


class WorkerSettings:
    functions: ClassVar[list[Any]] = [ping, purge_recordings]
    cron_jobs: ClassVar[list[Any]] = [cron(purge_recordings, minute=17)]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
