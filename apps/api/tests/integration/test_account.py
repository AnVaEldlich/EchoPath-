from datetime import UTC, datetime

from httpx import AsyncClient
from sqlalchemy import update

from echopath.core.db import SessionFactory
from echopath.core.redis import redis_client
from echopath.modules.identity.models import User, UserStatus
from echopath.modules.identity.service import IdentityService, next_local_midnight
from tests.conftest import NEW_USER, make_client

ME = "/api/v1/me"
LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"
CHANGE_PASSWORD = "/api/v1/auth/change-password"
NEW_PASSWORD = "a brand new passphrase"


async def _activate(email: str = "ana@example.com") -> None:
    async with SessionFactory() as session:
        await session.execute(
            update(User).where(User.email == email).values(status=UserStatus.ACTIVE)
        )
        await session.commit()


def test_next_local_midnight_uses_the_users_day() -> None:
    # 23:30 on Dec 7 in Bogotá (UTC-5) -> the next day starts at 05:00 UTC on Dec 8.
    now = datetime(2026, 12, 8, 4, 30, tzinfo=UTC)

    assert next_local_midnight("America/Bogota", now) == datetime(2026, 12, 8, 5, 0, tzinfo=UTC)


async def test_update_name_and_language(registered: AsyncClient) -> None:
    response = await registered.patch(
        ME, json={"display_name": "  Ana María ", "explanation_language": "es"}
    )

    assert response.status_code == 200
    user = response.json()
    assert user["display_name"] == "Ana María"
    assert user["explanation_language"] == "es"
    assert user["timezone"] == "America/Bogota"


async def test_update_rejects_blank_name_and_unknown_timezone(registered: AsyncClient) -> None:
    assert (await registered.patch(ME, json={"display_name": "   "})).status_code == 422
    assert (await registered.patch(ME, json={"timezone": "Mars/Base"})).status_code == 422


async def test_update_needs_a_session(client: AsyncClient) -> None:
    assert (await client.patch(ME, json={"display_name": "X"})).status_code == 401


async def test_timezone_changes_at_once_before_placement(registered: AsyncClient) -> None:
    response = await registered.patch(ME, json={"timezone": "Europe/Madrid"})

    user = response.json()
    assert user["timezone"] == "Europe/Madrid"
    assert user["pending_timezone"] is None


async def test_timezone_change_waits_for_the_next_local_day(registered: AsyncClient) -> None:
    await _activate()

    response = await registered.patch(ME, json={"timezone": "Europe/Madrid"})

    user = response.json()
    assert user["timezone"] == "America/Bogota"
    assert user["pending_timezone"] == "Europe/Madrid"
    starts = datetime.fromisoformat(user["pending_timezone_from"])
    assert starts == next_local_midnight("America/Bogota", datetime.now(UTC))


async def test_pending_timezone_applies_once_due(registered: AsyncClient) -> None:
    await _activate()
    pending = (await registered.patch(ME, json={"timezone": "Europe/Madrid"})).json()
    due = datetime.fromisoformat(pending["pending_timezone_from"])

    async with SessionFactory() as session:
        user = await IdentityService(session, redis_client).get_active_user(pending["id"], now=due)

    assert user is not None
    assert (user.timezone, user.pending_timezone) == ("Europe/Madrid", None)


async def test_choosing_the_current_timezone_cancels_the_pending_one(
    registered: AsyncClient,
) -> None:
    await _activate()
    await registered.patch(ME, json={"timezone": "Europe/Madrid"})

    response = await registered.patch(ME, json={"timezone": "America/Bogota"})

    assert response.json()["pending_timezone"] is None


async def test_change_password_rejects_wrong_current_password(registered: AsyncClient) -> None:
    response = await registered.post(
        CHANGE_PASSWORD, json={"current_password": "nope", "new_password": NEW_PASSWORD}
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "wrong_password"


async def test_change_password_keeps_this_session_and_ends_others(
    registered: AsyncClient,
) -> None:
    credentials = {"email": NEW_USER["email"], "password": NEW_USER["password"]}
    async with make_client() as other_device:
        assert (await other_device.post(LOGIN, json=credentials)).status_code == 200

        response = await registered.post(
            CHANGE_PASSWORD,
            json={"current_password": NEW_USER["password"], "new_password": NEW_PASSWORD},
        )

        assert response.status_code == 204
        assert (await other_device.post(REFRESH)).status_code == 401
    assert (await registered.post(REFRESH)).status_code == 200
    async with make_client() as fresh:
        assert (await fresh.post(LOGIN, json=credentials)).status_code == 401
        new_login = {**credentials, "password": NEW_PASSWORD}
        assert (await fresh.post(LOGIN, json=new_login)).status_code == 200
