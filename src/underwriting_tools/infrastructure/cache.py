"""Cache adapters (infrastructure).

- `RedisCache` — best-effort Redis cache keyed `underwriting:*`; a Redis outage degrades
  to a miss and never raises (ADR-0004 / story 1.2 graceful-degradation requirement).
- `NullCache` — used when `REDIS_URL` is unset (local offline dev).

The full resilient client (TTL policy per tool, OTel span, dataset-version keys) lands in
story 3.2; this is the tiny onboarding helper.
"""

from __future__ import annotations

import logging
from typing import Protocol, cast

log = logging.getLogger("underwriting_tools.cache")

KEY_PREFIX = "underwriting:"


class RedisLike(Protocol):
    """The minimal slice of a redis client we use."""

    def get(self, name: str) -> bytes | None: ...

    def set(self, name: str, value: bytes, ex: int | None = None) -> object: ...


class RedisCache:
    """Best-effort Redis cache. Never raises on a backend failure (degrades to a miss)."""

    def __init__(self, client: RedisLike, prefix: str = KEY_PREFIX) -> None:
        self._client = client
        self._prefix = prefix

    def _key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def get(self, key: str) -> bytes | None:
        try:
            return self._client.get(self._key(key))
        except Exception:  # noqa: BLE001 — best-effort: cache must never break a tool call
            log.warning("cache get failed; degrading to miss")
            return None

    def set(self, key: str, value: bytes, ttl: int) -> None:
        try:
            self._client.set(self._key(key), value, ex=ttl)
        except Exception:  # noqa: BLE001 — best-effort: a cache write failure is non-fatal
            log.warning("cache set failed; ignored")


class NullCache:
    """No-op cache (used when REDIS_URL is unset). Always a miss."""

    def get(self, key: str) -> bytes | None:
        return None

    def set(self, key: str, value: bytes, ttl: int) -> None:
        return None


def build_cache(redis_url: str | None) -> RedisCache | NullCache:
    """Build a cache from REDIS_URL. Unset → NullCache (offline dev)."""
    if not redis_url:
        return NullCache()
    import redis  # lazy: only needed when a URL is configured

    client = cast(RedisLike, redis.Redis.from_url(redis_url))
    return RedisCache(client)
