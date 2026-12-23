"""Account deletion and the personal data export (security.mdc: the voice is personal data)."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from httpx import AsyncClient
from sqlalchemy import func, select

from echopath.core.db import SessionFactory
from echopath.core.redis import redis_client
from echopath.modules.identity.account import AccountService, user_files_prefix
from echopath.modules.identity.models import RefreshToken, User
from echopath.modules.identity.service import IdentityService
from echopath.modules.speech.models import Recording
from echopath.modules.speech.service import recording_key
from tests.conftest import NEW_USER, make_client
from tests.fakes import FakeStorage
from tests.integration.test_speech import _save

ME = "/api/v1/me"
EXPORT = "/api/v1/me/export"
OTHER_USER = {**NEW_USER, "email": "luis@example.com", "display_name": "Luis"}


async def _delete(client: AsyncClient, password: str) -> int:
    response = await client.request("DELETE", ME, json={"password": password})
    return response.status_code


async def _count(model: type) -> int:
    async with SessionFactory() as session:
        return int(await session.scalar(select(func.count()).select_from(model)) or 0)


def test_recordings_live_in_the_users_folder() -> None:
    user_id, recording_id = uuid4(), uuid4()

    assert recording_key(user_id, recording_id).startswith(user_files_prefix(user_id))


async def test_deleting_the_account_removes_data_files_and_session(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    user_id = (await registered.get(ME)).json()["id"]
    await _save(registered, storage)
    storage.put(f"users/{user_id}/avatar/never-confirmed", size=10, content_type="image/png")
    async with make_client() as other:
        assert (await other.post("/api/v1/auth/register", json=OTHER_USER)).status_code == 201
        await _save(other, storage)

    assert await _delete(registered, NEW_USER["password"]) == 204

    assert (await registered.get(ME)).status_code == 401
    login = await registered.post(
        "/api/v1/auth/login",
        json={"email": NEW_USER["email"], "password": NEW_USER["password"]},
    )
    assert login.status_code == 401
    assert await _count(User) == 1
    assert await _count(Recording) == 1
    assert not any(key.startswith(f"users/{user_id}/") for key in storage.objects)
    assert len(storage.objects) == 1


async def test_deleting_needs_the_right_password(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    await _save(registered, storage)

    response = await registered.request("DELETE", ME, json={"password": "not my password"})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "wrong_password"
    assert (await registered.get(ME)).status_code == 200
    assert len(storage.objects) == 1


async def test_guessing_the_password_to_delete_is_limited(registered: AsyncClient) -> None:
    for _ in range(3):  # LOGIN_MAX_ATTEMPTS=3 in tests
        assert await _delete(registered, "wrong guess") == 400

    assert await _delete(registered, NEW_USER["password"]) == 429


async def test_deleting_and_exporting_need_a_session(client: AsyncClient) -> None:
    assert await _delete(client, "whatever") == 401
    assert (await client.get(EXPORT)).status_code == 401


async def test_the_export_has_the_learners_data_and_no_secrets(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    recording = await _save(registered, storage)
    async with make_client() as other:
        await other.post("/api/v1/auth/register", json=OTHER_USER)
        await _save(other, storage)

    response = await registered.get(EXPORT)

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["format_version"] == 1
    assert data["account"]["email"] == "ana@example.com"
    assert data["account"]["has_profile_photo"] is False
    assert "password_hash" not in data["account"]
    assert "user_id" not in str(data)
    assert data["onboarding"] == {"profile": None, "placement_tests": []}
    assert data["learning"] == {"lessons": [], "stages": [], "attempts": []}
    assert data["gamification"]["xp"] == []
    recordings = data["recordings"]["recordings"]
    assert [item["id"] for item in recordings] == [recording["id"]]
    assert "storage_key" not in recordings[0]
    assert recordings[0]["download_url"].startswith("https://storage.test/get/users/")
    assert storage.downloads[-1].filename == recordings[0]["filename"]


async def test_the_sweep_removes_files_of_deleted_accounts(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    user_id = (await registered.get(ME)).json()["id"]
    await _save(registered, storage)
    gone = uuid4()
    storage.put(f"users/{gone}/recordings/late-upload", size=10, content_type="audio/webm")
    storage.put("users/not-a-user-id/file", size=10, content_type="text/plain")

    async with SessionFactory() as session:
        removed = await AccountService(session, storage, redis_client).sweep_orphan_files()

    assert removed == 1
    left = sorted(key.split("/")[1] for key in storage.objects)
    assert left == sorted(["not-a-user-id", user_id])


async def test_expired_sessions_are_purged(registered: AsyncClient) -> None:
    async with make_client() as other:
        await other.post("/api/v1/auth/register", json=OTHER_USER)
    async with SessionFactory() as session:
        old = (await session.scalars(select(RefreshToken).order_by(RefreshToken.id))).first()
        assert old is not None
        old.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        await session.commit()

    async with SessionFactory() as session:
        removed = await IdentityService(session, redis_client).purge_expired_tokens(
            datetime.now(UTC)
        )

    assert removed == 1
    assert await _count(RefreshToken) == 1
