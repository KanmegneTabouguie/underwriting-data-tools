import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
import respx
from test_onboarding import FakeRedis

from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.peril import PerilExposure
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.infrastructure.http_client import ResilientHttpClient
from underwriting_tools.infrastructure.open_meteo import ARCHIVE_URL
from underwriting_tools.tools.peril import get_peril_exposure


@pytest.fixture
def payload():
    return json.loads((Path(__file__).parent / "fixtures/open_meteo_paris.json").read_text())


@pytest.fixture(autouse=True)
def fixed_clock():
    with patch("underwriting_tools.tools.peril.datetime") as clock:
        clock.now.return_value = datetime(2026, 1, 13, tzinfo=UTC)
        yield


async def lookup(peril, cache, lat=48.86, lon=2.35):
    async with httpx.AsyncClient() as session:
        http = ResilientHttpClient(session, RedisCache(cache))
        return await get_peril_exposure(lat, lon, peril, http=http)


@pytest.mark.parametrize(
    "peril,metric,expected,unit",
    [
        ("flood", "precipitation_sum", 8.6, "mm"),
        ("storm", "wind_gusts_10m_max", 42.8, "km/h"),
        ("heat", "temperature_2m_max", -0.5, "°C"),
    ],
)
def test_golden_and_cache(peril, metric, expected, unit, payload, caplog):
    cache = FakeRedis()
    caplog.set_level("INFO")
    with respx.mock() as router:
        route = router.get(
            ARCHIVE_URL,
            params={
                "daily": metric,
                "latitude": "48.86",
                "longitude": "2.35",
                "start_date": "2026-01-01",
                "end_date": "2026-01-07",
                "timezone": "GMT",
            },
        ).respond(json=payload)
        result = asyncio.run(lookup(peril, cache))
        assert isinstance(result, PerilExposure)
        assert result.value == pytest.approx(expected)
        assert (result.peril, result.metric, result.unit) == (peril, metric, unit)
        assert result.window == "2026-01-01/2026-01-07"
        assert asyncio.run(lookup(peril, cache)) == result
        assert route.call_count == 1
    assert next(iter(cache.store)).startswith("underwriting:peril:")
    assert [
        r.cache_hit for r in caplog.records if getattr(r, "tool", "") == "get_peril_exposure"
    ] == [False, True]


@pytest.mark.parametrize(
    "peril,lat,lon",
    [("heat", 91, 0), ("storm", 0, -181), ("fire", 0, 0), ("heat", float("nan"), 1)],
)
def test_invalid_input(peril, lat, lon):
    with respx.mock() as router:
        result = asyncio.run(lookup(peril, FakeRedis(), lat, lon))
        assert isinstance(result, ToolError) and result.code == "invalid_input"
        assert not router.calls


@pytest.mark.parametrize("failure", ["timeout", "503", "null", "wrong_unit", "wrong_date"])
def test_upstream_failures(failure, payload):
    with respx.mock() as router:
        route = router.get(ARCHIVE_URL)
        if failure == "timeout":
            route.mock(side_effect=httpx.ReadTimeout)
        elif failure == "503":
            route.respond(503)
        else:
            if failure == "null":
                payload["daily"]["precipitation_sum"][0] = None
            elif failure == "wrong_unit":
                payload["daily_units"]["precipitation_sum"] = "inch"
            else:
                payload["daily"]["time"].reverse()
            route.respond(json=payload)
        result = asyncio.run(lookup("flood", FakeRedis()))
        assert isinstance(result, ToolError)
        assert result.code == ("not_found" if failure == "null" else "upstream_error")
        assert route.call_count == (3 if failure in {"timeout", "503"} else 1)
