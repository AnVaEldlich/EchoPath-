from collections.abc import Awaitable, Callable

from fastapi import Request
from redis.asyncio import Redis

from echopath.core.config import get_settings
from echopath.core.errors import AppError
from echopath.core.redis import RedisDep


class FailureLimiter:
    """Counts failed attempts per key in a fixed window (e.g. logins per email + IP)."""

    def __init__(self, redis: "Redis", *, namespace: str, limit: int, window_seconds: int):
        self._redis = redis
        self._namespace = namespace
        self._limit = limit
        self._window = window_seconds

    def _key(self, key: str) -> str:
        return f"ratelimit:{self._namespace}:{key}"

    async def ensure_allowed(self, key: str) -> None:
        failures = await self._redis.get(self._key(key))
        if failures is not None and int(failures) >= self._limit:
            raise AppError("rate_limited", "Too many attempts. Try again later.", 429)

    async def record_failure(self, key: str) -> None:
        full_key = self._key(key)
        count = await self._redis.incr(full_key)
        if count == 1:
            await self._redis.expire(full_key, self._window)

    async def reset(self, key: str) -> None:
        await self._redis.delete(self._key(key))


def client_ip(forwarded_for: str | None, peer: str, *, trusted_hops: int) -> str:
    """The address of the browser, behind `trusted_hops` proxies that append to X-Forwarded-For.

    Each trusted proxy appends the address it received the request from, so the client is the
    `trusted_hops`-th value from the right. Values further left were sent by the client and can
    be forged, so they are never used.
    """
    if trusted_hops == 0 or not forwarded_for:
        return peer
    hops = [value.strip() for value in forwarded_for.split(",") if value.strip()]
    if not hops:
        return peer
    return hops[-trusted_hops] if len(hops) >= trusted_hops else hops[0]


# Requests per hour for each limited action (security.mdc). A real learner never gets close:
# a lesson sends about 10 attempts, a placement test about 12 answers.
REQUESTS_PER_HOUR: dict[str, int] = {
    "register": 10,  # per IP
    "attempts": 600,
    "lesson-complete": 120,
    "recording-uploads": 120,
    "avatar-uploads": 30,
    "placement": 300,
    "export": 10,
    "stage-reset": 10,
}
_HOUR = 3600


async def count_request(redis: "Redis", namespace: str, key: str) -> None:
    """Counts one request in a fixed one-hour window; refuses it past the action's limit."""
    full_key = f"ratelimit:{namespace}:{key}"
    count = await redis.incr(full_key)
    if count == 1:
        await redis.expire(full_key, _HOUR)
    if count > REQUESTS_PER_HOUR[namespace]:
        retry_after = await redis.ttl(full_key)
        raise AppError(
            "rate_limited",
            "Too many requests. Take a short break and try again.",
            429,
            {"retry_after_seconds": max(retry_after, 1)},
        )


def request_ip(request: Request) -> str:
    """The browser's address, behind the trusted proxies (see `client_ip`)."""
    return client_ip(
        request.headers.get("x-forwarded-for"),
        request.client.host if request.client else "unknown",
        trusted_hops=get_settings().trusted_proxy_hops,
    )


def limit_per_ip(namespace: str) -> Callable[..., Awaitable[None]]:
    """Route dependency for actions without a session (e.g. registering)."""
    if namespace not in REQUESTS_PER_HOUR:
        raise KeyError(namespace)

    async def dependency(request: Request, redis: RedisDep) -> None:
        await count_request(redis, namespace, request_ip(request))

    return dependency
