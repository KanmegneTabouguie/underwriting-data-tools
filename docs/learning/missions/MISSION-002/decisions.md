# MISSION-002 — Technical decisions

## D1 — Best-effort cache behind a `Cache` port (not a hard dependency)
- **Requirement:** a Redis outage must not break a tool (story 1.2 / ADR-0004).
- **Chosen:** `Cache` Protocol (port) + `RedisCache` that wraps every call in `try/except`
  → degrades to a miss; `NullCache` when `REDIS_URL` is unset.
- **Why:** cache is an optimisation, not a source of truth → treat it as **best-effort**.
  The port lets use-cases depend on `Cache`, not on redis (DIP), and makes it trivially mockable.
- **Alternative:** call `redis` directly in each tool and let errors propagate.
- **Trade-off:** a thin abstraction + swallowed errors (must log, or failures hide) vs. a
  hard dependency that turns a cache blip into a tool outage. Best-effort wins here.
- **Prefer the alternative when:** the cache is authoritative (it isn't here).

## D2 — Env-driven OTel, no-op by default
- **Requirement:** project isolation + offline dev/CI with no collector.
- **Chosen:** `Resource.create()` reads `OTEL_SERVICE_NAME`/`OTEL_RESOURCE_ATTRIBUTES`;
  exporter reads `OTEL_EXPORTER_OTLP_ENDPOINT`; **no-op** when that endpoint is unset.
- **Why:** isolation (`project=underwriting`) is configuration, not code; CI needs no backend.
- **Alternative:** hard-code service/resource in code.
- **Trade-off:** env-driven = one code path for all environments; hard-coding couples code to a deployment.

## D3 — Move telemetry into `observability/`
- **Requirement:** respect the secure-layered structure (ADR-0009).
- **Chosen:** telemetry lives in `observability/telemetry.py`; `__main__` imports from there; root placeholder removed.
- **Why:** the layer *is* the design; placing it correctly now avoids a bigger move later.
- **Trade-off:** one import change now — cheap, done while the surface is tiny.

## D4 — Inject the redis client (don't construct it inside `RedisCache`)
- **Chosen:** `RedisCache(client)`; `build_cache(url)` constructs the real client (or `NullCache`).
- **Why:** dependency injection → tests pass a `FakeRedis` for round-trips and a `BrokenRedis`
  for degradation, **no live Redis** in CI.
- **Alternative:** build the client inside the cache → untestable without a running Redis.
