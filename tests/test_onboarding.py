"""Story 1.2 — shared-infra onboarding: cache + telemetry gate."""

from __future__ import annotations

import pytest

from underwriting_tools.infrastructure.cache import (
    KEY_PREFIX,
    NullCache,
    RedisCache,
    build_cache,
)
from underwriting_tools.observability.telemetry import is_telemetry_enabled


class FakeRedis:
    """In-memory stand-in for a redis client (round-trip tests, no live Redis)."""

    def __init__(self) -> None:
        self.store: dict[str, bytes] = {}

    def get(self, name: str) -> bytes | None:
        return self.store.get(name)

    def set(self, name: str, value: bytes, ex: int | None = None) -> object:
        self.store[name] = value
        return True


class BrokenRedis:
    """A redis client that is 'down' — every call raises."""

    def get(self, name: str) -> bytes | None:
        raise ConnectionError("redis down")

    def set(self, name: str, value: bytes, ex: int | None = None) -> object:
        raise ConnectionError("redis down")


def test_cache_round_trip_and_prefix() -> None:
    fake = FakeRedis()
    cache = RedisCache(fake)
    cache.set("geocode:abc", b"payload", ttl=60)
    assert cache.get("geocode:abc") == b"payload"
    # key is namespaced for project isolation
    assert f"{KEY_PREFIX}geocode:abc" in fake.store


def test_cache_degrades_gracefully_when_redis_down() -> None:
    cache = RedisCache(BrokenRedis())
    # a Redis outage must NOT raise — it degrades to a miss / no-op (ADR-0004)
    assert cache.get("k") is None
    cache.set("k", b"v", ttl=60)  # must not raise


def test_null_cache_is_always_a_miss() -> None:
    cache = NullCache()
    cache.set("k", b"v", ttl=60)
    assert cache.get("k") is None


def test_build_cache_without_url_is_null_cache() -> None:
    assert isinstance(build_cache(None), NullCache)
    assert isinstance(build_cache(""), NullCache)


def test_telemetry_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    assert is_telemetry_enabled() is False
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
    assert is_telemetry_enabled() is True
