import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import respx
from jsonschema import validate
from mcp import Client

from underwriting_tools.infrastructure.ban import BAN_URL
from underwriting_tools.infrastructure.frankfurter import API_URL
from underwriting_tools.infrastructure.gdelt_index import NewsIndex
from underwriting_tools.infrastructure.gleif import RECORDS
from underwriting_tools.infrastructure.nager_date import HOLIDAYS_URL
from underwriting_tools.infrastructure.open_meteo import ARCHIVE_URL
from underwriting_tools.infrastructure.recherche_entreprises import SEARCH_URL
from underwriting_tools.mcp_server.server import build_server


def fixture(name):
    return json.loads((Path(__file__).parent / "fixtures" / (name + ".json")).read_text())


def test_all_tools_over_mcp(monkeypatch):
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.setenv("SCREENING_ENABLED", "true")
    monkeypatch.setattr(NewsIndex, "coverage", lambda *args: "test-index")
    monkeypatch.setattr(NewsIndex, "search", lambda *args: [])
    lei = "HWUPKR0MPOU8FGXBT394"
    cases = {
        "geocode_address": ({"query": "55 rue du Faubourg Saint-Honoré"}, "insee", "75108"),
        "lookup_company": ({"q": "780129987"}, "denomination", "RENAULT SAS"),
        "get_peril_exposure": ({"lat": 48.86, "lon": 2.35, "peril": "flood"}, "value", 8.6),
        "fx_convert": (
            {"amount": 100, "from_ccy": "EUR", "to_ccy": "USD", "date": "2024-01-02"},
            "rate",
            1.0956,
        ),
        "list_public_holidays": ({"year": 2026, "country": "FR"}, "source", "Nager.Date"),
        "screen_entity": (
            {"name": "Fixture", "entity_type": "person", "birth_date": "1980-01-01"},
            "decision",
            "clear",
        ),
        "lookup_lei": ({"q": lei}, "lei", lei),
        "screen_adverse_media": ({"name": "Fixture"}, "signal", "none"),
    }

    async def run():
        with respx.mock() as router, patch("underwriting_tools.tools.peril.datetime") as clock:
            clock.now.return_value = datetime(2026, 1, 13, tzinfo=UTC)
            for url, name in [
                (BAN_URL, "ban_elysee"),
                (SEARCH_URL, "company_renault"),
                (ARCHIVE_URL, "open_meteo_paris"),
                (API_URL + "/2024-01-02", "frankfurter_2024_01_02"),
                (HOLIDAYS_URL + "/2026/FR", "holidays_fr_2026"),
                (RECORDS + "/" + lei, "gleif_apple"),
            ]:
                router.get(url).respond(json=fixture(name))
            router.get("http://127.0.0.1:8000/catalog").respond(
                json={
                    "datasets": [
                        {"name": "default", "index_version": "fixture", "index_current": True}
                    ]
                }
            )
            router.post("http://127.0.0.1:8000/match/default").respond(
                json={
                    "responses": {"subject": {"status": 200, "total": {"value": 0}, "results": []}}
                }
            )
            async with Client(build_server()) as client:
                tools = {t.name: t for t in (await client.list_tools()).tools}
                assert tools.keys() == cases.keys()
                for name, (args, field, expected) in cases.items():
                    spec = tools[name]
                    assert spec.input_schema["properties"] and spec.output_schema["properties"]
                    assert set(spec.input_schema["properties"]).isdisjoint(
                        {"ctx", "http", "cache", "index", "engine"}
                    )
                    validate(args, spec.input_schema)
                    result = await client.call_tool(name, args)
                    assert not result.is_error, result.content
                    validate(result.structured_content, spec.output_schema)
                    assert result.structured_content[field] == expected
                monkeypatch.setenv("SCREENING_ENABLED", "false")
                error = await client.call_tool("screen_entity", cases["screen_entity"][0])
                assert error.is_error and "screening_disabled" in error.content[0].text

    asyncio.run(run())
