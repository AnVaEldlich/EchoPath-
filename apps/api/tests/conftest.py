import asyncio
import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

# Tests use their own database and Redis db; set before any echopath import reads settings.
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://echopath:echopath@localhost:5432/echopath_test"
)
os.environ["REDIS_URL"] = os.environ.get("TEST_REDIS_URL", "redis://localhost:6379/15")
os.environ["LOGIN_MAX_ATTEMPTS"] = "3"

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import create_async_engine

from echopath.core.config import get_settings
from echopath.core.db import engine
from echopath.core.redis import redis_client
from echopath.db_models import Base
from echopath.integrations.storage import get_storage
from echopath.main import app
from tests.fakes import FakeStorage

API_ROOT = Path(__file__).resolve().parents[1]


def _migrate() -> None:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")


@pytest.fixture(scope="session", autouse=True)
async def database() -> AsyncIterator[None]:
    url = make_url(get_settings().database_url)
    admin = create_async_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        exists = await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
        )
        if not exists:
            await conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    await admin.dispose()
    await asyncio.to_thread(_migrate)  # Alembic's env runs its own event loop
    yield
    await engine.dispose()
    await redis_client.aclose()


@pytest.fixture(autouse=True)
async def clean_state() -> None:
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    async with engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    await redis_client.flushdb()


@pytest.fixture(autouse=True)
def storage() -> Iterator[FakeStorage]:
    """Every test talks to an in-memory storage instead of S3."""
    fake = FakeStorage()
    app.dependency_overrides[get_storage] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_storage, None)


def make_client(cookies: dict[str, str] | None = None) -> AsyncClient:
    """A separate browser: its own cookie jar."""
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test", cookies=cookies)


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with make_client() as http:
        yield http


NEW_USER = {
    "email": "Ana@Example.com",
    "password": "correct horse battery",
    "display_name": "Ana",
    "timezone": "America/Bogota",
}


@pytest.fixture
async def registered(client: AsyncClient) -> AsyncClient:
    response = await client.post("/api/v1/auth/register", json=NEW_USER)
    assert response.status_code == 201, response.text
    return client


@pytest.fixture
async def synced_content() -> None:
    """The repository's content/ loaded into the test database."""
    from echopath.core.db import SessionFactory
    from echopath.modules.curriculum.loader import load_curriculum
    from echopath.modules.curriculum.service import CurriculumService

    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(get_settings().content_dir))
