from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from echopath.core.db import SessionFactory
from echopath.modules.curriculum.loader import load_curriculum
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.speech.models import Recording
from echopath.modules.speech.service import SpeechService
from tests.conftest import NEW_USER, make_client
from tests.content_factory import lesson, stage, write_content
from tests.fakes import FakeStorage

UPLOADS = "/api/v1/speech/uploads"
RECORDINGS = "/api/v1/speech/recordings"
WEBM = "audio/webm;codecs=opus"


def _body(**overrides: object) -> dict:
    return {"mime_type": WEBM, "size_bytes": 80_000, "duration_seconds": 12.3, **overrides}


async def _save(
    client: AsyncClient, storage: FakeStorage, size: int = 80_000, **overrides: object
) -> dict:
    """Announces a recording, 'uploads' it to the fake storage and confirms it."""
    started = await client.post(UPLOADS, json=_body(size_bytes=size, **overrides))
    assert started.status_code == 201, started.text
    recording_id = started.json()["recording_id"]
    key = storage.uploads[-1].key
    storage.put(key, size=size, content_type=storage.uploads[-1].content_type or "")
    done = await client.post(f"{RECORDINGS}/{recording_id}/complete")
    assert done.status_code == 200, done.text
    return done.json()


@pytest.fixture
async def with_lesson(registered: AsyncClient, tmp_path: Path) -> AsyncClient:
    root = write_content(tmp_path, stages=[stage(1)], lessons=[lesson("s1-hello", order=1)])
    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(root))
    return registered


async def test_a_saved_recording_appears_in_the_list(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    saved = await _save(registered, storage)

    page = (await registered.get(RECORDINGS)).json()

    assert [item["id"] for item in page["items"]] == [saved["id"]]
    item = page["items"][0]
    assert item["mime_type"] == "audio/webm"  # the codecs suffix is dropped
    assert item["duration_seconds"] == 12.3
    assert item["title"] == "Practice recording"
    assert page["next_cursor"] is None


async def test_upload_key_belongs_to_the_user_and_the_url_is_short_lived(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    started = (await registered.post(UPLOADS, json=_body())).json()

    user_id = (await registered.get("/api/v1/me")).json()["id"]
    call = storage.uploads[-1]
    assert call.key == f"users/{user_id}/recordings/{started['recording_id']}"
    assert call.expires_in <= 900
    assert call.size == 80_000
    assert started["headers"] == {"Content-Type": "audio/webm"}


async def test_a_recording_remembers_the_exercise_it_came_from(
    with_lesson: AsyncClient, storage: FakeStorage
) -> None:
    saved = await _save(with_lesson, storage, exercise_id="s1-hello--2")

    assert saved["title"] == "Hello"
    assert saved["exercise_type"] == "speak_prompt"
    assert saved["prompt"] == "Introduce yourself."


async def test_an_unknown_exercise_is_refused(registered: AsyncClient) -> None:
    response = await registered.post(UPLOADS, json=_body(exercise_id="nope--1"))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "exercise_not_found"


async def test_unfinished_uploads_are_not_listed(registered: AsyncClient) -> None:
    await registered.post(UPLOADS, json=_body())

    assert (await registered.get(RECORDINGS)).json()["items"] == []


async def test_completing_without_a_file_fails(registered: AsyncClient) -> None:
    started = (await registered.post(UPLOADS, json=_body())).json()

    response = await registered.post(f"{RECORDINGS}/{started['recording_id']}/complete")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "upload_missing"


async def test_a_file_that_differs_from_the_announcement_is_discarded(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    started = (await registered.post(UPLOADS, json=_body())).json()
    storage.put(storage.uploads[-1].key, size=9_999_999, content_type="audio/webm")

    response = await registered.post(f"{RECORDINGS}/{started['recording_id']}/complete")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "upload_mismatch"
    assert storage.objects == {}
    assert (await registered.get(RECORDINGS)).json()["items"] == []


async def test_completing_twice_is_harmless(registered: AsyncClient, storage: FakeStorage) -> None:
    saved = await _save(registered, storage)

    again = await registered.post(f"{RECORDINGS}/{saved['id']}/complete")

    assert again.status_code == 200
    assert again.json()["id"] == saved["id"]


@pytest.mark.parametrize(
    ("overrides", "code"),
    [
        ({"mime_type": "video/mp4"}, "unsupported_audio"),
        ({"size_bytes": 50 * 1024 * 1024}, "recording_too_large"),
        ({"duration_seconds": 3600}, "recording_too_long"),
    ],
)
async def test_invalid_recordings_are_refused_upfront(
    registered: AsyncClient, overrides: dict, code: str
) -> None:
    response = await registered.post(UPLOADS, json=_body(**overrides))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == code


async def test_the_quota_stops_new_recordings(
    registered: AsyncClient, storage: FakeStorage, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AUDIO_QUOTA_MB", "1")
    from echopath.core.config import get_settings

    get_settings.cache_clear()
    try:
        await _save(registered, storage, size=700_000)

        response = await registered.post(UPLOADS, json=_body(size_bytes=700_000))

        assert response.status_code == 409
        assert response.json()["error"]["code"] == "storage_full"
    finally:
        monkeypatch.delenv("AUDIO_QUOTA_MB")
        get_settings.cache_clear()


async def test_list_is_newest_first_and_paged(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    saved = [await _save(registered, storage) for _ in range(3)]

    first = (await registered.get(RECORDINGS, params={"limit": 2})).json()
    second = (
        await registered.get(RECORDINGS, params={"limit": 2, "cursor": first["next_cursor"]})
    ).json()

    assert [item["id"] for item in first["items"]] == [saved[2]["id"], saved[1]["id"]]
    assert first["next_cursor"] is not None
    assert [item["id"] for item in second["items"]] == [saved[0]["id"]]
    assert second["next_cursor"] is None


async def test_url_plays_or_downloads(registered: AsyncClient, storage: FakeStorage) -> None:
    saved = await _save(registered, storage)

    play = (await registered.get(f"{RECORDINGS}/{saved['id']}/url")).json()
    download = (await registered.get(f"{RECORDINGS}/{saved['id']}/url?download=true")).json()

    assert play["url"].startswith("https://storage.test/get/users/")
    assert play["expires_in"] <= 900
    assert storage.downloads[0].filename is None
    assert storage.downloads[1].filename == download["filename"]
    assert download["filename"].startswith("echopath-")
    assert download["filename"].endswith("-practice-recording.webm")


async def test_deleting_removes_the_file_and_the_row(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    saved = await _save(registered, storage)

    response = await registered.delete(f"{RECORDINGS}/{saved['id']}")

    assert response.status_code == 204
    assert storage.objects == {}
    assert (await registered.get(RECORDINGS)).json()["items"] == []
    assert (await registered.delete(f"{RECORDINGS}/{saved['id']}")).status_code == 404


async def test_nobody_can_reach_someone_elses_recordings(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    saved = await _save(registered, storage)
    async with make_client() as other:
        await other.post(
            "/api/v1/auth/register",
            json={**NEW_USER, "email": "bo@example.com", "display_name": "Bo"},
        )

        assert (await other.get(RECORDINGS)).json()["items"] == []
        assert (await other.get(f"{RECORDINGS}/{saved['id']}/url")).status_code == 404
        assert (await other.delete(f"{RECORDINGS}/{saved['id']}")).status_code == 404
        assert (await other.post(f"{RECORDINGS}/{saved['id']}/complete")).status_code == 404

    assert len(storage.objects) == 1  # Ana's audio is untouched


async def test_endpoints_need_a_session(client: AsyncClient) -> None:
    assert (await client.get(RECORDINGS)).status_code == 401
    assert (await client.post(UPLOADS, json=_body())).status_code == 401


async def test_retention_sets_the_deletion_date(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    saved = await _save(registered, storage)

    retain_until = datetime.fromisoformat(saved["retain_until"])
    assert timedelta(days=29) < retain_until - datetime.now(UTC) <= timedelta(days=30)


async def test_the_purge_removes_expired_and_abandoned_recordings(
    registered: AsyncClient, storage: FakeStorage, with_lesson: AsyncClient
) -> None:
    expired = await _save(registered, storage)
    kept = await _save(registered, storage)
    abandoned = (await registered.post(UPLOADS, json=_body())).json()
    async with SessionFactory() as session:
        await session.execute(
            update(Recording)
            .where(Recording.id == expired["id"])
            .values(retain_until=datetime.now(UTC) - timedelta(minutes=1))
        )
        await session.execute(
            update(Recording)
            .where(Recording.id == abandoned["recording_id"])
            .values(created_at=datetime.now(UTC) - timedelta(hours=2))
        )
        await session.commit()

    async with SessionFactory() as session:
        removed = await SpeechService(
            session, storage, CurriculumService(session), lambda: datetime.now(UTC)
        ).purge_expired()

    assert removed == 2
    async with SessionFactory() as session:
        left = (await session.execute(select(Recording.id))).scalars().all()
    assert [str(row) for row in left] == [kept["id"]]
    assert len(storage.objects) == 1


async def test_the_purge_works_in_batches(
    registered: AsyncClient, storage: FakeStorage, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("echopath.modules.speech.service._PURGE_BATCH", 2)
    for _ in range(5):
        await _save(registered, storage)
    async with SessionFactory() as session:
        await session.execute(
            update(Recording).values(retain_until=datetime.now(UTC) - timedelta(minutes=1))
        )
        await session.commit()

    async with SessionFactory() as session:
        removed = await SpeechService(
            session, storage, CurriculumService(session), lambda: datetime.now(UTC)
        ).purge_expired()

    assert removed == 5
    assert storage.objects == {}
