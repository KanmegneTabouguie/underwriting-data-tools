# MISSION-002 — shared-infra onboarding (Redis cache + OTel telemetry)

- **Story:** [1.2](../../../stories/1.2-shared-infra-onboarding.md) · **Mode:** Autonome · **Date:** 2026-12-08
- **Deliverables:** [execution](execution.md) · [decisions](decisions.md) · [tutorial](tutorial.md) · [exercises](exercises.md)

## Objective
Wire the project to the shared platform (Redis cache + OTel telemetry) with correct
per-project isolation, and record the capabilities we deliberately do **not** use.

## Acceptance criteria (story 1.2) — all met
- [x] `observability/telemetry.py` reads `OTEL_SERVICE_NAME` + `OTEL_RESOURCE_ATTRIBUTES`, exports OTLP; **no-op** when `OTEL_EXPORTER_OTLP_ENDPOINT` unset
- [x] Redis from `REDIS_URL`; keys prefixed `underwriting:`; tiny `get`/`set(ttl)` helper
- [x] cache **degrades gracefully** (Redis down → miss, tools still work — verified at runtime)
- [x] `.env.example` documents `REDIS_URL` + `OTEL_*`
- [x] README records the negative decisions: **no Postgres · no LiteLLM · no Vaultwarden**

## What changed
- New `application/ports.py` (`Cache` Protocol — hexagonal port), `infrastructure/cache.py`
  (`RedisCache` best-effort, `NullCache`, `build_cache`), `observability/telemetry.py` (real OTel).
- **Moved** telemetry from the package root into `observability/` (its ADR-0009 home); updated `__main__` import.
- `tests/test_onboarding.py` (5 tests). README "shared-infra onboarding" section.

## Status
Technically complete (12 mypy files, 7 tests green; runtime degradation demo passed).
Learning complete when the **Beginner exercise** (best-effort cache from scratch) is reproduced.
