import asyncio

import pytest
from httpx import AsyncClient

from echopath.core.config import get_settings
from tests.conftest import NEW_USER, make_client

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/me"


async def test_register_starts_a_session(client: AsyncClient) -> None:
    response = await client.post(REGISTER, json=NEW_USER)

    assert response.status_code == 201
    user = response.json()["user"]
    assert user["email"] == "ana@example.com"
    assert user["status"] == "pending_placement"
    assert user["timezone"] == "America/Bogota"
    assert "password" not in str(response.json())
    assert client.cookies.get("ep_access")
    assert client.cookies.get("ep_refresh")
    assert client.cookies.get("ep_session") == "1"


async def test_register_rejects_duplicate_email(registered: AsyncClient) -> None:
    response = await registered.post(REGISTER, json={**NEW_USER, "email": "ana@EXAMPLE.com"})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


async def test_register_rejects_unknown_timezone(client: AsyncClient) -> None:
    response = await client.post(REGISTER, json={**NEW_USER, "timezone": "Mars/Olympus"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


async def test_register_rejects_short_password(client: AsyncClient) -> None:
    response = await client.post(REGISTER, json={**NEW_USER, "password": "short"})

    assert response.status_code == 422


async def test_me_requires_a_session(client: AsyncClient) -> None:
    response = await client.get(ME)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


async def test_me_returns_the_signed_in_user(registered: AsyncClient) -> None:
    response = await registered.get(ME)

    assert response.status_code == 200
    assert response.json()["display_name"] == "Ana"


async def test_me_accepts_bearer_token(registered: AsyncClient) -> None:
    token = registered.cookies["ep_access"]

    async with make_client() as api_client:
        response = await api_client.get(ME, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200


async def test_login_with_correct_password(registered: AsyncClient) -> None:
    registered.cookies.clear()

    response = await registered.post(
        LOGIN, json={"email": "ANA@example.com", "password": NEW_USER["password"]}
    )

    assert response.status_code == 200
    assert (await registered.get(ME)).status_code == 200


async def test_login_with_wrong_password_is_rejected(registered: AsyncClient) -> None:
    registered.cookies.clear()

    response = await registered.post(LOGIN, json={"email": NEW_USER["email"], "password": "nope"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


async def test_login_for_missing_account_looks_the_same(client: AsyncClient) -> None:
    response = await client.post(LOGIN, json={"email": "ghost@example.com", "password": "x"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


async def test_login_is_rate_limited_after_repeated_failures(registered: AsyncClient) -> None:
    registered.cookies.clear()
    wrong = {"email": NEW_USER["email"], "password": "wrong-password"}
    for _ in range(3):  # LOGIN_MAX_ATTEMPTS=3 in tests
        assert (await registered.post(LOGIN, json=wrong)).status_code == 401

    blocked = await registered.post(LOGIN, json={**wrong, "password": NEW_USER["password"]})

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"


async def test_refresh_rotates_tokens(registered: AsyncClient) -> None:
    old_refresh = registered.cookies["ep_refresh"]

    response = await registered.post(REFRESH)

    assert response.status_code == 200
    assert registered.cookies["ep_refresh"] != old_refresh


async def test_reusing_a_rotated_refresh_token_ends_the_session(
    registered: AsyncClient,
) -> None:
    stolen = registered.cookies["ep_refresh"]
    assert (await registered.post(REFRESH)).status_code == 200

    async with make_client({"ep_refresh": stolen}) as attacker:
        reuse = await attacker.post(REFRESH)
    after = await registered.post(REFRESH)

    assert reuse.status_code == 401
    assert after.status_code == 401  # the whole token family was revoked


async def test_refresh_without_cookie_is_rejected(client: AsyncClient) -> None:
    response = await client.post(REFRESH)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_session"


async def test_failed_refresh_clears_session_cookies(registered: AsyncClient) -> None:
    registered.cookies.set("ep_refresh", "not-a-real-token", path="/api/v1/auth")

    response = await registered.post(REFRESH)

    assert response.status_code == 401
    assert 'ep_refresh=""' in response.headers.get("set-cookie", "")


async def test_logout_ends_the_session(registered: AsyncClient) -> None:
    refresh = registered.cookies["ep_refresh"]

    response = await registered.post(LOGOUT)

    assert response.status_code == 204
    assert "ep_access" not in registered.cookies
    assert "ep_session" not in registered.cookies
    async with make_client({"ep_refresh": refresh}) as same_browser_before_logout:
        assert (await same_browser_before_logout.post(REFRESH)).status_code == 401


async def test_registering_the_same_email_twice_at_once_gives_409() -> None:
    async with make_client() as first, make_client() as second:
        responses = await asyncio.gather(
            first.post(REGISTER, json=NEW_USER), second.post(REGISTER, json=NEW_USER)
        )

    assert sorted(response.status_code for response in responses) == [201, 409]
    assert {response.json().get("error", {}).get("code") for response in responses} >= {
        "email_taken"
    }


@pytest.fixture
def behind_one_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "trusted_proxy_hops", 1)


@pytest.mark.usefixtures("behind_one_proxy")
async def test_failed_logins_from_one_ip_do_not_lock_out_another(registered: AsyncClient) -> None:
    registered.cookies.clear()
    wrong = {"email": NEW_USER["email"], "password": "wrong-password"}
    for _ in range(3):  # LOGIN_MAX_ATTEMPTS=3 in tests
        attacker = await registered.post(LOGIN, json=wrong, headers={"x-forwarded-for": "1.1.1.1"})
        assert attacker.status_code == 401

    owner = await registered.post(
        LOGIN,
        json={**wrong, "password": NEW_USER["password"]},
        headers={"x-forwarded-for": "2.2.2.2"},
    )

    assert owner.status_code == 200


@pytest.mark.usefixtures("behind_one_proxy")
async def test_one_ip_trying_many_accounts_is_rate_limited(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "login_ip_max_attempts", 4)
    headers = {"x-forwarded-for": "3.3.3.3"}
    for n in range(4):
        body = {"email": f"user{n}@example.com", "password": "guess"}
        assert (await client.post(LOGIN, json=body, headers=headers)).status_code == 401

    blocked = await client.post(
        LOGIN, json={"email": "user9@example.com", "password": "guess"}, headers=headers
    )

    assert blocked.status_code == 429
