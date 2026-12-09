import asyncio
from datetime import date
from pathlib import Path

import httpx
import pytest
import respx
from test_onboarding import FakeRedis

from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.fx import FxResult
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.infrastructure.frankfurter import API_URL
from underwriting_tools.infrastructure.http_client import ResilientHttpClient
from underwriting_tools.tools.fx import fx_convert

DAY = date(2024, 1, 2)


@pytest.fixture
def client():
    async def run(test):
        cache = FakeRedis()
        async with httpx.AsyncClient() as session:
            await test(ResilientHttpClient(session, RedisCache(cache)), cache)

    return lambda test: asyncio.run(run(test))


def test_historical_and_latest(client, caplog):
    content = (Path(__file__).parent / "fixtures/frankfurter_2024_01_02.json").read_bytes()
    params = {"base": "EUR", "symbols": "USD"}

    async def run(http, cache):
        with respx.mock() as router:
            historical = router.get(f"{API_URL}/{DAY}", params=params).respond(content=content)
            latest = router.get(f"{API_URL}/latest", params=params).respond(content=content)
            for amount in (100, 250):
                result = await fx_convert(amount, " eur ", "usd", DAY, http=http)
                assert isinstance(result, FxResult)
                assert result.date == DAY and result.rate == 1.0956
                assert result.amount_converted == pytest.approx({100: 109.56, 250: 273.90}[amount])
            assert historical.call_count == 1
            assert isinstance(await fx_convert(1, "EUR", "USD", http=http), FxResult)
            assert latest.call_count == 1
            assert len(cache.store) == 2
            assert all(k.startswith("underwriting:fx:") for k in cache.store)

    caplog.set_level("INFO")
    client(run)
    assert [r.cache_hit for r in caplog.records if getattr(r, "tool", "") == "fx_convert"] == [
        False,
        True,
        False,
    ]


def test_local_paths(client):
    async def run(http, cache):
        with respx.mock() as router:
            result = await fx_convert(13, "eur", "EUR", DAY, http=http)
            assert isinstance(result, FxResult)
            assert (result.rate, result.amount_converted, result.date) == (1, 13, DAY)
            for amount, code in [(12, "ZZZ"), (float("inf"), "EUR"), (12, "€")]:
                assert isinstance(await fx_convert(amount, code, code, http=http), ToolError)
            assert not router.calls

    client(run)


@pytest.mark.parametrize("case", ["missing", "unsupported", "negative", "base", "weekend"])
def test_rate_response(client, case):
    async def run(http, cache):
        requested = date(2024, 1, 7)
        payload = {
            "date": "2024-01-05",
            "base": "USD" if case == "base" else "EUR",
            "rates": {} if case == "missing" else {"USD": -1 if case == "negative" else 1.1},
        }
        with respx.mock() as router:
            router.get(f"{API_URL}/{requested}").respond(
                404 if case == "unsupported" else 200, json=payload
            )
            result = await fx_convert(
                10, "EUR", "ZZZ" if case == "unsupported" else "USD", requested, http=http
            )
        if case == "weekend":
            assert isinstance(result, FxResult) and result.date == date(2024, 1, 5)
        else:
            assert isinstance(result, ToolError)
            assert result.code == (
                "not_found" if case in {"missing", "unsupported"} else "upstream_error"
            )

    client(run)
