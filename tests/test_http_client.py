import asyncio
import logging

import httpx
import pytest
import respx
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from test_onboarding import BrokenRedis, FakeRedis

from underwriting_tools.domain.errors import CircuitOpenError, UpstreamError
from underwriting_tools.infrastructure import http_client
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.infrastructure.http_client import ResilientHttpClient

URL = "https://data.test/lookup"


@pytest.mark.parametrize("failure, attempts", [(404, 1), (503, 3), ("timeout", 3)])
def test_upstream_errors(failure, attempts):
    async def run():
        with respx.mock() as router:
            route = router.get(URL)
            if failure == "timeout":
                route.mock(side_effect=httpx.ReadTimeout)
            else:
                route.respond(failure)
            async with httpx.AsyncClient() as session:
                client = ResilientHttpClient(session, RedisCache(BrokenRedis()))
                with pytest.raises(UpstreamError) as caught:
                    await client.get(URL, tool="geocode", timeout=1)
                assert caught.value.status_code == (None if failure == "timeout" else failure)
                assert route.call_count == attempts
                assert route.calls.last.request.extensions["timeout"]["read"] == 1

    asyncio.run(run())


def test_retry_cache_and_telemetry(caplog, monkeypatch):
    provider = TracerProvider()
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(http_client, "tracer", provider.get_tracer(__name__))
    caplog.set_level(logging.INFO)

    async def run():
        with respx.mock() as router:
            route = router.get(URL).mock(
                side_effect=[httpx.Response(502), httpx.Response(200, json={"result": 1})]
            )
            async with httpx.AsyncClient() as session:
                fake = FakeRedis()
                client = ResilientHttpClient(session, RedisCache(fake))
                for _ in range(2):
                    response = await client.get(URL, {"q": "private-address"}, tool="geo", ttl=60)
                    assert response.json() == {"result": 1}
                assert route.call_count == 2
                assert "private-address" not in repr(fake.store.keys())
                assert route.calls.last.request.headers["User-Agent"].startswith("underwriting")

    asyncio.run(run())
    spans = exporter.get_finished_spans()
    assert [s.attributes["cache_hit"] for s in spans] == [False, True]
    assert (
        spans[0].attributes.items()
        >= {"upstream": "data.test", "tool": "geo", "status": "200"}.items()
    )
    assert spans[0].attributes["latency_ms"] >= 0
    assert "private-address" not in caplog.text


def test_breaker_recovery_with_redis_down():
    async def run():
        now = 0
        with respx.mock() as router:
            route = router.get(URL).mock(
                side_effect=[
                    *[httpx.Response(503) for _ in range(4)],
                    httpx.Response(200, text="ok"),
                ]
            )
            async with httpx.AsyncClient() as session:
                client = ResilientHttpClient(
                    session, RedisCache(BrokenRedis()), threshold=1, cooldown=10, clock=lambda: now
                )

                async def fetch():
                    return await client.get(URL, tool="geo", ttl=60)

                with pytest.raises(UpstreamError):
                    await fetch()
                with pytest.raises(CircuitOpenError):
                    await fetch()
                assert route.call_count == 3
                now = 10
                with pytest.raises(UpstreamError):
                    await fetch()
                with pytest.raises(CircuitOpenError):
                    await fetch()
                now = 20
                assert (await fetch()).text == "ok"
                assert client.breakers["data.test"].opened_at is None

    asyncio.run(run())
