import asyncio
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest
import respx
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from test_onboarding import FakeRedis

from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.holidays import Holiday, Holidays
from underwriting_tools.infrastructure import http_client
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.infrastructure.http_client import ResilientHttpClient
from underwriting_tools.infrastructure.nager_date import HOLIDAYS_URL
from underwriting_tools.tools.holidays import list_public_holidays


def test_french_calendar_and_cache(monkeypatch):
    provider = TracerProvider()
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(http_client, "tracer", provider.get_tracer(__name__))
    fixture = (Path(__file__).parent / "fixtures/holidays_fr_2026.json").read_bytes()
    fake = FakeRedis()
    spy = Mock(wraps=fake)

    async def run():
        with respx.mock() as router:
            route = router.get(f"{HOLIDAYS_URL}/2026/FR").respond(content=fixture)
            async with httpx.AsyncClient() as session:
                client = ResilientHttpClient(session, RedisCache(spy))
                first = await list_public_holidays(2026, " fr ", http=client)
                second = await list_public_holidays(2026, "FR", http=client)
            assert isinstance(first, Holidays)
            assert first == second and route.call_count == 1
            assert (
                Holiday(date=date(2026, 7, 14), name="Bastille Day", local_name="Fête nationale")
                in first.items
            )

    asyncio.run(run())
    assert list(fake.store) == ["underwriting:holidays:2026:FR"]
    assert spy.set.call_args.kwargs["ex"] == 604800
    spans = exporter.get_finished_spans()
    assert [s.attributes["cache_hit"] for s in spans] == [False, True]
    assert all(s.attributes["tool"] == "list_public_holidays" for s in spans)


@pytest.mark.parametrize(
    "year,country,status,expected",
    [
        (2026, "France", None, "invalid_input"),
        (0, "FR", None, "invalid_input"),
        (2026, "ZZ", 404, "not_found"),
        (2026, "ZZ", 204, "not_found"),
        (2026, "FR", 200, "upstream_error"),
        (2026, "FR", 503, "upstream_error"),
    ],
)
def test_calendar_errors(year, country, status, expected):
    async def run():
        with respx.mock() as router:
            if status is not None:
                router.get(f"{HOLIDAYS_URL}/{year}/{country}").respond(status, content=b"")
            async with httpx.AsyncClient() as session:
                result = await list_public_holidays(
                    year, country, http=ResilientHttpClient(session, RedisCache(FakeRedis()))
                )
            assert isinstance(result, ToolError) and result.code == expected
            assert len(router.calls) == (3 if status == 503 else int(status is not None))

    asyncio.run(run())
