import asyncio
import json
from pathlib import Path

import httpx
import pytest
import respx
from test_onboarding import FakeRedis

from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.geocode import GeocodeResult
from underwriting_tools.infrastructure.ban import BAN_URL
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.infrastructure.http_client import ResilientHttpClient
from underwriting_tools.tools.geocode import geocode_address

QUERY = "55 rue du Faubourg Saint-Honoré"


def test_golden_lookup_and_cached_provenance(caplog):
    async def run():
        fake = FakeRedis()
        payload = json.loads((Path(__file__).parent / "fixtures/ban_elysee.json").read_text())
        with respx.mock() as router:
            route = router.get(
                BAN_URL, params={"q": QUERY, "postcode": "75008", "index": "address", "limit": "1"}
            ).respond(json=payload)
            async with httpx.AsyncClient() as session:
                client = ResilientHttpClient(session, RedisCache(fake))
                first = await geocode_address(QUERY, "75008", http=client)
                second = await geocode_address(QUERY, "75008", http=client)
            assert first == second and isinstance(first, GeocodeResult)
            assert first.insee == "75108" and first.source == "BAN"
            assert first.lat == pytest.approx(48.87, abs=0.001)
            assert first.lon == pytest.approx(2.317, abs=0.001)
            assert first.fetched_at.utcoffset().total_seconds() == 0
            assert route.call_count == 1
            assert next(iter(fake.store)).startswith("underwriting:geocode:")

    caplog.set_level("INFO")
    asyncio.run(run())
    records = [r for r in caplog.records if r.message == "upstream.get"]
    assert [(r.tool, r.upstream, r.cache_hit) for r in records] == [
        ("geocode_address", "BAN", False),
        ("geocode_address", "BAN", True),
    ]
    assert QUERY not in caplog.text


@pytest.mark.parametrize(
    "scenario,code,count",
    [
        ("timeout", "upstream_error", 3),
        ("5xx", "upstream_error", 3),
        ("empty", "not_found", 1),
        ("malformed", "upstream_error", 1),
        ("invalid", "invalid_input", 0),
    ],
)
def test_failure_results(scenario, code, count):
    async def run():
        with respx.mock(assert_all_called=False) as router:
            route = router.get(BAN_URL)
            if scenario == "timeout":
                route.mock(side_effect=httpx.ReadTimeout)
            elif scenario == "5xx":
                route.respond(503)
            else:
                route.respond(json={"features": [] if scenario == "empty" else [{}]})
            async with httpx.AsyncClient() as session:
                client = ResilientHttpClient(session, RedisCache(FakeRedis()))
                result = await geocode_address("" if scenario == "invalid" else QUERY, http=client)
            assert isinstance(result, ToolError) and result.code == code
            if scenario == "empty":
                assert result.message == "no match for address"
            assert route.call_count == count

    asyncio.run(run())
