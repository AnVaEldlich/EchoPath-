"""Hourly request limits (security.mdc): per IP without a session, per learner with one."""

import pytest
from httpx import AsyncClient

from echopath.core import rate_limit
from tests.conftest import NEW_USER, make_client

REGISTER = "/api/v1/auth/register"
UPLOADS = "/api/v1/speech/uploads"
UPLOAD = {"mime_type": "audio/webm", "size_bytes": 80_000, "duration_seconds": 12.0}


def _user(n: int) -> dict:
    return {**NEW_USER, "email": f"user{n}@example.com"}


async def test_registering_is_limited_per_address(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(rate_limit.REQUESTS_PER_HOUR, "register", 2)
    for n in range(2):
        async with make_client() as browser:
            assert (await browser.post(REGISTER, json=_user(n))).status_code == 201

    refused = await client.post(REGISTER, json=_user(9))

    assert refused.status_code == 429
    error = refused.json()["error"]
    assert error["code"] == "rate_limited"
    assert 0 < error["details"]["retry_after_seconds"] <= 3600


async def test_limits_count_each_learner_apart(
    registered: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(rate_limit.REQUESTS_PER_HOUR, "recording-uploads", 1)
    assert (await registered.post(UPLOADS, json=UPLOAD)).status_code == 201
    assert (await registered.post(UPLOADS, json=UPLOAD)).status_code == 429

    async with make_client() as other:
        await other.post(REGISTER, json=_user(1))
        assert (await other.post(UPLOADS, json=UPLOAD)).status_code == 201


async def test_a_request_without_a_session_is_refused_before_counting(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(rate_limit.REQUESTS_PER_HOUR, "recording-uploads", 1)

    assert (await client.post(UPLOADS, json=UPLOAD)).status_code == 401
    assert (await client.post(UPLOADS, json=UPLOAD)).status_code == 401
