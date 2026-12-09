# MISSION-002 — Reproduction tutorial

Add a best-effort cache + env-driven telemetry to the scaffold. ~15 min.

## Prerequisites
MISSION-001 scaffold green (`uv sync` done).

## Steps

1. **Define the port** — `application/ports.py`: a `Cache` Protocol with
   `get(key) -> bytes | None` and `set(key, value, ttl) -> None`.

2. **Implement the adapter** — `infrastructure/cache.py`:
   - `RedisLike` Protocol (just `get`/`set`), so the client is injectable + mockable.
   - `RedisCache(client, prefix="underwriting:")`: `_key()` namespaces; `get`/`set` wrap the
     client in `try/except Exception` → on failure, **log a warning and return a miss / no-op**.
   - `NullCache` (always a miss) for when `REDIS_URL` is unset.
   - `build_cache(url)`: `NullCache` if no url, else `cast(RedisLike, redis.Redis.from_url(url))`.

3. **Telemetry** — `observability/telemetry.py`: `is_telemetry_enabled()` (checks
   `OTEL_EXPORTER_OTLP_ENDPOINT`); `setup_telemetry()` builds a `TracerProvider` with
   `Resource.create()` + `BatchSpanProcessor(OTLPSpanExporter())`, **returns early if disabled**,
   idempotent. Point `__main__` at this module.

4. **Tests** — `tests/test_onboarding.py`: `FakeRedis` (dict-backed) for a **round-trip** +
   prefix assertion; `BrokenRedis` (raises) to prove **graceful degradation**; `NullCache` miss;
   `build_cache(None)` → `NullCache`; telemetry gate via `monkeypatch`.

5. **Verify**
   ```bash
   uv run ruff check . && uv run mypy src && uv run pytest -q
   uv run python -m underwriting_tools          # telemetry: off
   ```

## Common mistakes & fixes
- **Cache error crashes a tool** → you didn't wrap the client call in `try/except` (best-effort).
- **mypy: redis structural-typing errors** → type the client as a small `RedisLike` Protocol and `cast()` the real client in the factory.
- **Telemetry tries to connect in CI** → guard on `OTEL_EXPORTER_OTLP_ENDPOINT`; no-op when unset.
- **Can't test without Redis** → inject the client; use a fake for round-trip and a raising fake for degradation.

## Recovery
No external state. `rm -rf .*_cache && uv run pytest`.
