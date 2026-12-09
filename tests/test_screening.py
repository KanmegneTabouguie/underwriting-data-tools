import asyncio
import json
from datetime import date
from pathlib import Path

import httpx
import pytest
import respx
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from test_onboarding import FakeRedis

from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.screening import ScreenResult
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.tools import screening

BASE = "http://127.0.0.1:8000"
GOLDEN = json.loads((Path(__file__).parent / "fixtures/screening.json").read_text())


def catalog(version):
    return {"datasets": [{"name": "default", "index_version": version, "index_current": True}]}


def batch(rows, threshold=0.7):
    return {
        "responses": {
            "subject": {
                "status": 200,
                "total": {"value": sum(r["score"] >= threshold for r in rows)},
                "results": rows,
            }
        }
    }


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setenv("SCREENING_ENABLED", "true")
    cache = RedisCache(FakeRedis())

    def invoke(name="Fixture", entity_type="person", **kwargs):
        return asyncio.run(screening.screen_entity(name, entity_type, cache=cache, **kwargs))

    return invoke


def test_golden_screening(run, capsys):
    true_positive = false_positive = 0
    with respx.mock() as router:
        router.get(BASE + "/catalog").respond(json=catalog("v1"))
        route = router.post(BASE + "/match/default")
        for sample in GOLDEN:
            route.respond(json=batch(sample["results"]))
            dob = date.fromisoformat(sample["birth_date"]) if "birth_date" in sample else None
            result = run(sample["name"], birth_date=dob)
            assert isinstance(result, ScreenResult)
            reviewed = result.decision == "review"
            true_positive += reviewed and sample["listed"]
            false_positive += reviewed and not sample["listed"]
            if sample["listed"]:
                (hit,) = result.hits
                assert hit.match_score == 1 and hit.datasets == ["us_ofac_sdn"]
                assert hit.matched_fields == ["name", "birthDate"]
                query = json.loads(route.calls.last.request.content)["queries"]["subject"]
                assert query["properties"]["birthDate"] == [sample["birth_date"]]
    assert true_positive / sum(s["listed"] for s in GOLDEN) == 1
    assert false_positive / sum(not s["listed"] for s in GOLDEN) == 0
    audit = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    assert [a["decision"] for a in audit] == ["review", "clear", "clear"]
    assert all(len(a["args_hash"]) == 64 and a["dataset_version"] == "v1" for a in audit)
    assert all(s["name"] not in json.dumps(audit) for s in GOLDEN)


def test_threshold_boundary(run):
    with respx.mock() as router:
        router.get(BASE + "/catalog").respond(json=catalog("v1"))
        route = router.post(BASE + "/match/default").respond(json=batch(GOLDEN[2]["results"], 0.69))
        boundary = run(GOLDEN[2]["name"], threshold=0.69)
        assert boundary.decision == "review" and boundary.hits[0].matched_fields == ["name"]
        route.respond(json=batch(GOLDEN[2]["results"], 0.70))
        assert run(GOLDEN[2]["name"], threshold=0.70).decision == "clear"
        assert route.call_count == 2


def test_refresh_invalidates_clear(run, monkeypatch):
    provider = TracerProvider()
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(screening, "tracer", provider.get_tracer(__name__))
    with respx.mock() as router:
        versions = router.get(BASE + "/catalog").respond(json=catalog("v1"))
        match = router.post(BASE + "/match/default").respond(json=batch([]))
        first = run()
        assert first.decision == "clear" and run() == first and match.call_count == 1
        versions.respond(json=catalog("v2"))
        match.respond(json=batch(GOLDEN[0]["results"]))
        second = run()
        assert second.dataset_version == "v2" and second.decision == "review"
        assert match.call_count == 2
    assert [s.attributes["cache_hit"] for s in exporter.get_finished_spans()] == [
        False,
        True,
        False,
    ]


def test_gate_and_input(run, monkeypatch):
    with respx.mock() as router:
        monkeypatch.delenv("SCREENING_ENABLED")
        assert run().code == "screening_disabled"
        monkeypatch.setenv("SCREENING_ENABLED", "true")
        assert run(" ").code == "invalid_input"
        assert run(threshold=1.1).code == "invalid_input"
        assert not router.calls


@pytest.mark.parametrize("failure", ["timeout", "redirect", "refresh", "partial", "malformed"])
def test_failed_screen_never_clears(run, failure):
    with respx.mock() as router:
        versions = router.get(BASE + "/catalog").respond(json=catalog("v1"))
        route = router.post(BASE + "/match/default")
        if failure == "timeout":
            route.mock(side_effect=httpx.ReadTimeout)
        elif failure == "redirect":
            route.respond(307, headers={"Location": "https://example.com/match"})
        elif failure == "refresh":
            versions.mock(side_effect=[httpx.Response(200, json=catalog(v)) for v in ("v1", "v2")])
            route.respond(json=batch([]))
        elif failure == "partial":
            payload = batch([])
            payload["responses"]["subject"]["status"] = 503
            route.respond(json=payload)
        else:
            route.respond(json={"responses": {}})
        result = run("Fixture Company", "company", country="FR")
        assert isinstance(result, ToolError) and result.code == "upstream_error"
        query = json.loads(route.calls.last.request.content)["queries"]["subject"]
        assert query == {
            "schema": "Company",
            "properties": {"name": ["Fixture Company"], "country": ["fr"]},
        }


def test_compose_screening_endpoint(monkeypatch, run):
    monkeypatch.setenv("YENTE_LOCATION", "compose")
    with respx.mock() as router:
        router.get("http://yente:8000/catalog").respond(json=catalog("v1"))
        router.post("http://yente:8000/match/default").respond(json=batch([]))
        assert run().decision == "clear"


def test_invalid_screening_location_fails_closed(monkeypatch, run):
    monkeypatch.setenv("YENTE_LOCATION", "https://external.example")
    with respx.mock() as router:
        assert run().code == "upstream_error"
        assert not router.calls
