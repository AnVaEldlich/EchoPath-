from uuid import UUID

from httpx import AsyncClient

from tests.conftest import NEW_USER, make_client
from tests.fakes import FakeStorage

UPLOADS = "/api/v1/me/avatar/uploads"
AVATAR = "/api/v1/me/avatar"
ME = "/api/v1/me"
PHOTO = {"content_type": "image/webp", "size_bytes": 20_000}


async def _upload(client: AsyncClient, storage: FakeStorage, **overrides: object) -> dict:
    """Asks for the URL, 'uploads' the file to the fake storage and confirms it."""
    body = {**PHOTO, **overrides}
    started = await client.post(UPLOADS, json=body)
    assert started.status_code == 200, started.text
    upload = started.json()
    user_id = (await client.get(ME)).json()["id"]
    storage.put(
        f"users/{user_id}/avatar/{upload['upload_id']}",
        size=int(body["size_bytes"]),  # type: ignore[call-overload]
        content_type=str(body["content_type"]),
    )
    return upload


async def test_new_user_has_no_photo(registered: AsyncClient) -> None:
    assert (await registered.get(ME)).json()["avatar_url"] is None
    assert (await registered.get(AVATAR, follow_redirects=False)).status_code == 404


async def test_upload_url_is_scoped_to_the_user_and_short_lived(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    started = (await registered.post(UPLOADS, json=PHOTO)).json()

    user_id = (await registered.get(ME)).json()["id"]
    call = storage.uploads[-1]
    assert call.key == f"users/{user_id}/avatar/{started['upload_id']}"
    assert call.expires_in <= 900
    assert call.size == 20_000
    assert started["headers"] == {"Content-Type": "image/webp"}


async def test_confirming_sets_the_photo_and_redirects_to_it(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    upload = await _upload(registered, storage)

    response = await registered.put(AVATAR, json={"upload_id": upload["upload_id"]})

    assert response.status_code == 200
    avatar_url = response.json()["avatar_url"]
    assert avatar_url.startswith("/api/v1/me/avatar?v=")
    assert (await registered.get(ME)).json()["avatar_url"] == avatar_url
    redirect = await registered.get(AVATAR, follow_redirects=False)
    assert redirect.status_code == 302
    assert redirect.headers["location"].startswith("https://storage.test/get/users/")
    assert storage.downloads[-1].expires_in <= 900


async def test_replacing_the_photo_deletes_the_old_one(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    first = await _upload(registered, storage)
    await registered.put(AVATAR, json={"upload_id": first["upload_id"]})
    second = await _upload(registered, storage)

    await registered.put(AVATAR, json={"upload_id": second["upload_id"]})

    keys = list(storage.objects)
    assert len(keys) == 1
    assert keys[0].endswith(second["upload_id"])


async def test_removing_the_photo_clears_it_and_the_file(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    upload = await _upload(registered, storage)
    await registered.put(AVATAR, json={"upload_id": upload["upload_id"]})

    response = await registered.delete(AVATAR)

    assert response.status_code == 200
    assert response.json()["avatar_url"] is None
    assert storage.objects == {}


async def test_confirming_without_uploading_fails(registered: AsyncClient) -> None:
    started = (await registered.post(UPLOADS, json=PHOTO)).json()

    response = await registered.put(AVATAR, json={"upload_id": started["upload_id"]})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "upload_missing"


async def test_a_file_of_another_type_is_rejected_and_deleted(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    started = (await registered.post(UPLOADS, json=PHOTO)).json()
    user_id = (await registered.get(ME)).json()["id"]
    storage.put(
        f"users/{user_id}/avatar/{started['upload_id']}", size=20_000, content_type="text/html"
    )

    response = await registered.put(AVATAR, json={"upload_id": started["upload_id"]})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "avatar_invalid_type"
    assert storage.objects == {}


async def test_a_file_bigger_than_announced_is_rejected(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    started = (await registered.post(UPLOADS, json=PHOTO)).json()
    user_id = (await registered.get(ME)).json()["id"]
    storage.put(
        f"users/{user_id}/avatar/{started['upload_id']}",
        size=5_000_000,
        content_type="image/webp",
    )

    response = await registered.put(AVATAR, json={"upload_id": started["upload_id"]})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "avatar_too_large"


async def test_oversized_and_unsupported_requests_are_refused_upfront(
    registered: AsyncClient,
) -> None:
    too_big = await registered.post(UPLOADS, json={**PHOTO, "size_bytes": 5_000_000})
    gif = await registered.post(UPLOADS, json={**PHOTO, "content_type": "image/gif"})

    assert too_big.status_code == 422
    assert too_big.json()["error"]["code"] == "avatar_too_large"
    assert gif.status_code == 422


async def test_someone_elses_upload_cannot_be_confirmed(
    registered: AsyncClient, storage: FakeStorage
) -> None:
    upload = await _upload(registered, storage)
    async with make_client() as other:
        await other.post(
            "/api/v1/auth/register",
            json={**NEW_USER, "email": "bo@example.com", "display_name": "Bo"},
        )

        response = await other.put(AVATAR, json={"upload_id": upload["upload_id"]})

    # The key is derived from Bo's id, so Ana's object is not even looked at.
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "upload_missing"
    assert UUID(upload["upload_id"])


async def test_photo_endpoints_need_a_session(client: AsyncClient) -> None:
    assert (await client.post(UPLOADS, json=PHOTO)).status_code == 401
    assert (await client.get(AVATAR)).status_code == 401
