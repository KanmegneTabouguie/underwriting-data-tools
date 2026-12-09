import asyncio
import hashlib
import json
import os
import sys
from datetime import UTC, date, datetime

from opentelemetry import trace
from pydantic import ValidationError

from underwriting_tools.application.ports import Cache, ScreeningPort
from underwriting_tools.domain.errors import ToolError, UpstreamError
from underwriting_tools.domain.screening import EntityType, ScreenInput, ScreenResult
from underwriting_tools.infrastructure.yente import YenteAdapter

tracer = trace.get_tracer(__name__)


async def screen_entity(
    name: str,
    entity_type: EntityType,
    birth_date: date | None = None,
    country: str | None = None,
    threshold: float | None = None,
    *,
    cache: Cache,
    engine: ScreeningPort | None = None,
) -> ScreenResult | ToolError:
    args = dict(
        name=name,
        entity_type=entity_type,
        birth_date=birth_date,
        country=country,
        threshold=threshold,
    )
    digest = hashlib.sha256(json.dumps(args, sort_keys=True, default=str).encode()).hexdigest()
    version = None
    outcome = "error"
    count = 0
    cached = False
    with tracer.start_as_current_span(
        "screen_entity", record_exception=False, set_status_on_exception=False
    ) as span:
        try:
            if os.getenv("SCREENING_ENABLED", "").lower() != "true":
                outcome = "screening_disabled"
                return ToolError(
                    "screening disabled — opt-in profile (ADR-0002)", "screening_disabled"
                )
            subject = ScreenInput(
                name=name,
                entity_type=entity_type,
                birth_date=birth_date,
                country=country,
                threshold=0.7 if threshold is None else threshold,
            )
            if entity_type == "company" and birth_date is not None:
                raise ValueError("birth date requires person")
            engine = engine or YenteAdapter()
            version = await engine.dataset_version()
            key = f"screen:{digest}:{version}"
            raw = await asyncio.to_thread(cache.get, key)
            result = None
            if raw is not None:
                try:
                    entry = ScreenResult.model_validate_json(raw)
                except ValidationError:
                    pass
                else:
                    if entry.dataset_version == version and (entry.decision == "review") == bool(
                        entry.hits
                    ):
                        result = entry
                        cached = True
            if result is None:
                hits = await engine.match(subject)
                result = ScreenResult(
                    decision="review" if hits else "clear",
                    hits=hits,
                    screened_at=datetime.now(UTC),
                    dataset_version=version,
                )
            if await engine.dataset_version() != version:
                raise UpstreamError("screening index changed during lookup")
            if not cached:
                await asyncio.to_thread(
                    cache.set, key, result.model_dump_json(by_alias=True).encode(), 60
                )
            outcome = result.decision
            count = len(result.hits)
            return result
        except (ValidationError, ValueError):
            outcome = "invalid_input"
            return ToolError("invalid screening input", "invalid_input")
        except UpstreamError as exc:
            outcome = "upstream_error"
            return ToolError(str(exc), "upstream_error")
        finally:
            span.set_attributes(
                {"tool": "screen_entity", "decision": outcome, "cache_hit": cached, "hits": count}
            )
            print(
                json.dumps(
                    {
                        "tool": "screen_entity",
                        "args_hash": digest,
                        "decision": outcome,
                        "dataset_version": version,
                        "timestamp": datetime.now(UTC).isoformat(),
                    }
                ),
                file=sys.stderr,
                flush=True,
            )
