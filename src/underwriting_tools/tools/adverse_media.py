import asyncio
import json
import sqlite3
import sys
from datetime import UTC, datetime

from opentelemetry import trace
from pydantic import ValidationError

from underwriting_tools.application.ports import Cache
from underwriting_tools.domain.adverse_media import (
    AdverseMediaInput,
    AdverseMediaResult,
    evaluate_articles,
)
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.infrastructure.gdelt_index import CoverageError, NewsIndex, name_key, window

tracer = trace.get_tracer(__name__)


async def screen_adverse_media(
    name: str, months: int | None = None, *, cache: Cache, index: NewsIndex | None = None
) -> AdverseMediaResult | ToolError:
    """Search local news over complete UTC days for human review."""
    index = index or NewsIndex()
    digest = name_key(name) if isinstance(name, str) else None
    outcome = "error"
    hit = False
    now = datetime.now(UTC)
    with tracer.start_as_current_span(
        "screen_adverse_media", record_exception=False, set_status_on_exception=False
    ) as span:
        try:
            try:
                query = AdverseMediaInput(name=name, months=months)
                start, end = window(now.date(), query.months or 1)
            except (ValueError, OverflowError):
                outcome = "invalid_input"
                return ToolError("invalid name or window", "invalid_input")
            key_hash = name_key(query.name)
            generation = await asyncio.to_thread(index.coverage, start, end)
            key = f"adverse_media:{generation}:{key_hash}:{start.date()}:{end.date()}"
            cached = await asyncio.to_thread(cache.get, key)
            if cached is not None:
                try:
                    result = AdverseMediaResult.model_validate_json(cached)
                except ValidationError:
                    pass
                else:
                    hit = True
                    outcome = result.signal
                    return result
            articles = await asyncio.to_thread(index.search, key_hash, start, end)
            result = evaluate_articles(articles, now)
            await asyncio.to_thread(cache.set, key, result.model_dump_json().encode(), 60)
            outcome = result.signal
            return result
        except (CoverageError, sqlite3.Error, ValueError, OSError):
            outcome = "upstream_error"
            return ToolError(
                "local news index unavailable or incomplete for window", "upstream_error"
            )
        finally:
            span.set_attributes(
                {"tool": "screen_adverse_media", "cache_hit": hit, "signal": outcome}
            )
            _audit(digest, outcome, now)


def _audit(digest: str | None, outcome: str, now: datetime) -> None:
    print(
        json.dumps(
            {
                "tool": "screen_adverse_media",
                "name_hash": digest,
                "signal": outcome,
                "timestamp": now.isoformat(),
            }
        ),
        file=sys.stderr,
        flush=True,
    )
