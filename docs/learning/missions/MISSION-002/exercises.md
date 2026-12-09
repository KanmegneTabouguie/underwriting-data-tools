# MISSION-002 — Exercises

Throwaway folder. Solutions at the end.

## Beginner — a best-effort cache
Write a `Cache` Protocol and a `DictCache` (in-memory) with `get`/`set(ttl)` and a
`underwriting:` key prefix. **Acceptance:** a round-trip test passes; the stored key is prefixed.

## Intermediate — make it fail-safe
Write a `RedisCache(client)` that wraps the client; inject a fake client whose `get`/`set`
**raise**. **Acceptance:** `get` returns `None` and `set` does not raise (prove with a test);
a warning is logged.

## Advanced — telemetry gate + isolation
Write `is_telemetry_enabled()` (checks `OTEL_EXPORTER_OTLP_ENDPOINT`) and a `setup_telemetry()`
that is a **no-op** when unset and idempotent when called twice. **Acceptance:** with the env
unset, calling it twice does nothing and raises nothing; with it set + `OTEL_SERVICE_NAME`
and `OTEL_RESOURCE_ATTRIBUTES`, the resource carries `service.name` + your attributes. (Inspect
via `trace.get_tracer_provider().resource.attributes`.)

---

## Solutions
- **Beginner:** `DictCache` backed by a `dict`; `_key = f"underwriting:{key}"`.
- **Intermediate:** mirror `infrastructure/cache.py` `RedisCache` — `try/except Exception` →
  log + return `None` / no-op. Fake: `class Broken: def get(self,n): raise ConnectionError(...)`.
- **Advanced:** guard on the endpoint env; use a module `_configured` flag for idempotency;
  `Resource.create()` auto-reads `OTEL_SERVICE_NAME` + `OTEL_RESOURCE_ATTRIBUTES`.
