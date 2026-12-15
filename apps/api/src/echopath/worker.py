"""Background worker (arq). Run with: uv run arq echopath.worker.WorkerSettings"""

from typing import Any, ClassVar

from arq.connections import RedisSettings

from echopath.core.config import get_settings
from echopath.core.logging import configure_logging


async def startup(_: dict[str, Any]) -> None:
    configure_logging()


async def ping(_: dict[str, Any]) -> str:
    """Smoke-test job: proves the API can enqueue and the worker can run jobs."""
    return "pong"


class WorkerSettings:
    functions: ClassVar[list[Any]] = [ping]
    on_startup = startup
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
