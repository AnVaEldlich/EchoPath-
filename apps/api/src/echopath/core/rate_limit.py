from redis.asyncio import Redis

from echopath.core.errors import AppError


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
