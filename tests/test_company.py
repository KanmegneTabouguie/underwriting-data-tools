import asyncio
import json
from pathlib import Path

import httpx
import pytest
import respx
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from test_onboarding import FakeRedis

from underwriting_tools.domain.company import CompanyResult
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.infrastructure import http_client
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.infrastructure.recherche_entreprises import SEARCH_URL
from underwriting_tools.tools.company import lookup_company


@pytest.fixture
def payload():
    return json.loads((Path(__file__).parent / "fixtures/company_renault.json").read_text())


async def lookup(q, cache):
    async with httpx.AsyncClient() as session:
        return await lookup_company(
            q, http=http_client.ResilientHttpClient(session, RedisCache(cache))
        )


@pytest.mark.parametrize("q", ["Renault", "780129987", "780 129 987 01074"])
def test_golden_company(q, payload, monkeypatch, caplog):
    cache = FakeRedis()
    provider = TracerProvider()
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(http_client, "tracer", provider.get_tracer(__name__))
    caplog.set_level("INFO")
    with respx.mock() as router:
        route = router.get(SEARCH_URL).respond(json=payload)
        result = asyncio.run(lookup(q, cache))
        assert isinstance(result, CompanyResult)
        assert result.denomination == "RENAULT SAS" and result.status == "active"
        assert result.siren == "780129987" and result.naf == "29.10Z"
        if len(q) > 9:
            assert result.siret == "78012998701074" and result.address.endswith("LE MANS")
        assert asyncio.run(lookup(q, cache)) == result
        assert route.call_count == 1
        assert route.calls.last.request.url.params["q"] == q.replace(" ", "")
    assert next(iter(cache.store)).startswith("underwriting:company:")
    spans = exporter.get_finished_spans()
    assert [s.attributes["cache_hit"] for s in spans] == [False, True]
    assert all(s.attributes["tool"] == "lookup_company" for s in spans)
    assert q not in caplog.text


@pytest.mark.parametrize("q", ["880129987", "78012998701075", "88012998701074"])
def test_near_match_rejected(q, payload):
    with respx.mock() as router:
        router.get(SEARCH_URL).respond(json=payload)
        result = asyncio.run(lookup(q, FakeRedis()))
        assert isinstance(result, ToolError) and result.code == "not_found"


@pytest.mark.parametrize(
    "case,code,calls",
    [
        ("empty", "not_found", 1),
        ("unknown_status", "upstream_error", 1),
        ("timeout", "upstream_error", 3),
        ("5xx", "upstream_error", 3),
        ("invalid", "invalid_input", 0),
    ],
)
def test_failure(case, code, calls, payload):
    with respx.mock(assert_all_called=False) as router:
        route = router.get(SEARCH_URL)
        if case == "timeout":
            route.mock(side_effect=httpx.ReadTimeout)
        elif case == "5xx":
            route.respond(503)
        elif case == "unknown_status":
            del payload["results"][0]["etat_administratif"]
            route.respond(json=payload)
        else:
            route.respond(json={"results": []})
        result = asyncio.run(lookup(" " if case == "invalid" else "Renault", FakeRedis()))
        assert isinstance(result, ToolError) and result.code == code
        assert route.call_count == calls


def test_ceased_entity_with_missing_naf_and_head_office(payload):
    row = payload["results"][0]
    row.update(
        etat_administratif="C",
        activite_principale=None,
        siege={"siret": "78012998701074", "adresse": "Test address"},
    )
    with respx.mock() as router:
        router.get(SEARCH_URL).respond(json=payload)
        result = asyncio.run(lookup("780129987", FakeRedis()))
        assert isinstance(result, CompanyResult) and result.status == "ceased"
        assert result.naf is None and result.address == "Test address"
