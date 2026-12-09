import asyncio
import json
from pathlib import Path

import httpx
import pytest
import respx
from test_onboarding import FakeRedis

from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.lei import LeiResult
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.infrastructure.gleif import RECORDS
from underwriting_tools.infrastructure.http_client import ResilientHttpClient
from underwriting_tools.tools.lei import lookup_lei

APPLE = "HWUPKR0MPOU8FGXBT394"
SUB = "549300G81RQKP7XW2N18"


@pytest.fixture
def record():
    return json.loads((Path(__file__).parent / "fixtures/gleif_apple.json").read_text())["data"]


@pytest.fixture
def lookup():
    cache = RedisCache(FakeRedis())

    async def run(query):
        async with httpx.AsyncClient() as client:
            return await lookup_lei(query, http=ResilientHttpClient(client, cache))

    return lambda query: asyncio.run(run(query))


def test_exact_golden_and_cache(record, lookup, caplog):
    caplog.set_level("INFO")
    with respx.mock() as router:
        route = router.get(f"{RECORDS}/{APPLE}").respond(json={"data": record})
        result = lookup(APPLE.lower())
        assert isinstance(result, LeiResult)
        assert (result.lei, result.legal_name, result.status, result.registration_status) == (
            APPLE,
            "Apple Inc.",
            "ACTIVE",
            "ISSUED",
        )
        assert "Glendale" in result.legal_address
        assert result.parent_lei is result.ultimate_parent_lei is None
        assert lookup(APPLE) == result and route.call_count == 1
    assert [r.cache_hit for r in caplog.records if getattr(r, "tool", "") == "lookup_lei"] == [
        False,
        True,
    ]


def test_top_name_and_parents(record, lookup):
    record["id"] = record["attributes"]["lei"] = SUB
    record["attributes"]["entity"]["legalName"]["name"] = "APPLE OPERATIONS INTERNATIONAL LIMITED"
    record["relationships"] = {
        "direct-parent": {"data": {"type": "lei-records", "id": APPLE}},
        "ultimate-parent": {"links": {"related": "https://unused.invalid"}},
    }
    with respx.mock() as router:
        router.get(
            RECORDS, params={"filter[entity.legalName]": "Apple Operations", "page[size]": "1"}
        ).respond(json={"data": [record, {}]})
        parent = router.get(f"{RECORDS}/{SUB}/ultimate-parent").respond(
            json={"data": {"id": APPLE}}
        )
        result = lookup("Apple Operations")
        assert isinstance(result, LeiResult) and result.lei == SUB
        assert result.parent_lei == result.ultimate_parent_lei == APPLE
        assert lookup("Apple Operations") == result and parent.call_count == 1


@pytest.mark.parametrize(
    "case,expected",
    [
        ("empty", "not_found"),
        ("404", "not_found"),
        ("wrong", "not_found"),
        ("timeout", "upstream_error"),
        ("server", "upstream_error"),
        ("invalid", "invalid_input"),
    ],
)
def test_failure(case, expected, record, lookup):
    with respx.mock() as router:
        query = APPLE
        if case == "empty":
            query = "missing name"
            router.get(RECORDS).respond(json={"data": []})
        elif case == "invalid":
            query = " "
        else:
            route = router.get(f"{RECORDS}/{APPLE}")
            if case == "timeout":
                route.mock(side_effect=httpx.ReadTimeout)
            elif case == "wrong":
                record["id"] = SUB
                route.respond(json={"data": record})
            else:
                route.respond(503 if case == "server" else 404)
        result = lookup(query)
        assert isinstance(result, ToolError) and result.code == expected
        if case in {"timeout", "server"}:
            assert len(router.calls) == 3


@pytest.mark.parametrize("status", [404, 503])
def test_missing_parent_vs_upstream_outage(record, lookup, status):
    record["relationships"] = {"ultimate-parent": {"data": None}}
    with respx.mock() as router:
        router.get(f"{RECORDS}/{APPLE}").respond(json={"data": record})
        router.get(f"{RECORDS}/{APPLE}/direct-parent").respond(status)
        result = lookup(APPLE)
        if status == 404:
            assert isinstance(result, LeiResult) and result.parent_lei is None
        else:
            assert isinstance(result, ToolError) and result.code == "upstream_error"
