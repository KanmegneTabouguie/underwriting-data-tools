# MISSION-001 — Scaffold the Python package + tooling baseline

- **Story:** [1.1](../../../stories/1.1-scaffold.md) · **Mode:** Autonome · **Date:** 2026-12-08
- **Deliverables:** [execution](execution.md) · [decisions](decisions.md) · [tutorial](tutorial.md) · [exercises](exercises.md)

## Objective
Create a clean, typed, testable Python package so every later story starts from a green
lint/type/test baseline. **Scaffold only — no tool logic** (ADR-0006 read-only; tools = Epic 2).

## Acceptance criteria (from story 1.1) — all met
- [x] uv project + `pyproject.toml`; package at `src/underwriting_tools/`
- [x] dev deps: ruff, mypy, pytest, respx (+ runtime: httpx, pydantic, mcp, redis, OTel)
- [x] `ruff check .` and `mypy src` pass on the empty-but-typed skeleton
- [x] `pytest` passes (`tests/test_smoke.py`, 2 tests)
- [x] `.env.example` with `REDIS_URL`, `OTEL_*` (no API keys)
- [x] `README.md`: install · run · test
- [x] `python -m underwriting_tools` prints a banner and exits cleanly

## Scope decisions
- Created the **full hexagonal/secure-layered package tree** (ADR-0007/0009) as empty-but-typed
  subpackages, so later stories drop code into the right place (structure now, logic later).
- `telemetry.py` is a **no-op gate** (real OTLP pipeline = story 1.2/3.2).

## Evidence of knowledge transfer
Concepts documented: [uv-and-pyproject](../../concepts/uv-and-pyproject.md),
[src-layout-and-strict-tooling](../../concepts/src-layout-and-strict-tooling.md).
Reproduction: [tutorial.md](tutorial.md). Self-test: [exercises.md](exercises.md).

## Status
Mission technically complete (tests green). Learning complete when the **Beginner exercise**
is reproduced from scratch in a throwaway folder → update [progress](../../progress.md).
