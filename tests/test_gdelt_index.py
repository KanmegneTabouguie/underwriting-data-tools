import asyncio
import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

import httpx
import pytest
import respx
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from test_onboarding import FakeRedis

from underwriting_tools.domain.adverse_media import AdverseMediaResult
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.infrastructure.cache import RedisCache
from underwriting_tools.infrastructure.gdelt_index import SLOT, STAMP, NewsIndex, ingest, window
from underwriting_tools.infrastructure.gdelt_ingest import import_slot
from underwriting_tools.tools import adverse_media

# Reduced synthetic GKG record for testing the Wirecard news-coverage example.
START = datetime(2020, 6, 1, tzinfo=UTC)
NOW = datetime(2020, 7, 1, tzinfo=UTC)


def archive(slot, corrupt=False, title=b"Wirecard coverage fixture"):
    stamp = slot.strftime(STAMP)
    cols = [""] * 27
    cols[:5] = [stamp + "-1", stamp, "1", "example.org", "https://example.org/report"]
    cols[12] = "Markus Braun,22"
    cols[13] = "Wirecard"
    cols[15] = "-6.4,1,7"
    cols[26] = "<PAGE_TITLE>Wirecard coverage fixture</PAGE_TITLE>"
    output = BytesIO()
    with ZipFile(output, "w") as z:
        row = "\t".join(cols).encode().replace(b"Wirecard coverage fixture", title)
        z.writestr(stamp + ".gkg.csv", row + b"\n" + (b"bad\n" if corrupt else b""))
    output.seek(0)
    return output


def test_local_screen_people_companies_cache_and_coverage(tmp_path, monkeypatch, capsys):
    db = tmp_path / "news.sqlite"
    ingest(db, START, archive(START))
    cache = RedisCache(FakeRedis())
    index = NewsIndex(db)
    provider = TracerProvider()
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(adverse_media, "tracer", provider.get_tracer(__name__))

    def screen(name, months=None):
        with patch.object(adverse_media, "datetime", wraps=datetime) as clock:
            clock.now.return_value = NOW
            return asyncio.run(
                adverse_media.screen_adverse_media(name, months, cache=cache, index=index)
            )

    with respx.mock() as router:
        missing = screen("Wirecard")
        assert isinstance(missing, ToolError) and missing.code == "upstream_error"
        # Other slots are represented by completion markers in this reduced test index.
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.executemany(
                "INSERT INTO slots VALUES (?)",
                ((int((START + i * SLOT).timestamp()),) for i in range(1, (NOW - START) // SLOT)),
            )
        for name in ("Wirecard", "Markus Braun"):
            result = screen(name)
            assert isinstance(result, AdverseMediaResult) and result.signal == "review"
            assert result.articles[0].tone == -6.4
        assert screen("  MARKUS   BRAUN ") == result
        assert screen("Nonexistent Fixture").signal == "none"
        assert screen("Wirecard", 0).code == "invalid_input"
        assert not router.calls
    logs = capsys.readouterr().err
    assert "Braun" not in logs and "Wirecard" not in logs
    assert len([json.loads(s) for s in logs.splitlines()]) == 6
    assert [s.attributes["cache_hit"] for s in exporter.get_finished_spans()] == [
        False,
        False,
        False,
        True,
        False,
        False,
    ]


def test_atomic_import_and_resume(tmp_path):
    db = tmp_path / "db"
    with pytest.raises(ValueError):
        ingest(db, START, archive(START, True))
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("select count(*) from slots").fetchone() == (0,)
        assert conn.execute("select count(*) from articles").fetchone() == (0,)
    for _ in range(2):
        ingest(db, START, archive(START))
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("select count(*) from articles").fetchone() == (1,)


def test_bulk_download_retries_only_timestamp_url(tmp_path, monkeypatch):
    monkeypatch.setattr("underwriting_tools.infrastructure.gdelt_ingest.time.sleep", lambda _: None)
    url = "https://data.gdeltproject.org/gdeltv2/20200601000000.gkg.csv.zip"
    with respx.mock() as router, httpx.Client() as client:
        route = router.get(url).mock(
            side_effect=[
                httpx.ReadTimeout,
                httpx.Response(503),
                httpx.Response(200, content=archive(START).getvalue()),
            ]
        )
        import_slot(tmp_path / "db", START, client, None)
        assert route.call_count == 3
    assert window(datetime(2024, 3, 31).date(), 1)[0].day == 29


def test_import_mixed_encoding_preserves_utf8_and_resumes(tmp_path):
    db = tmp_path / "news.sqlite"
    slot = START + SLOT
    ingest(db, START, archive(START))
    mixed = "Café".encode() + b" en Espa\xf1a"
    for _ in range(2):
        ingest(db, slot, archive(slot, title=mixed))
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("SELECT title FROM articles ORDER BY slot").fetchall() == [
            ("Wirecard coverage fixture",),
            ("Café en España",),
        ]
        assert conn.execute("SELECT count(*) FROM slots").fetchone() == (2,)
