# MISSION-001 — Technical decisions

(Project-architecture decisions live in [docs/adr/](../../../adr/); these are the
mission-local implementation choices.)

## D1 — uv + src-layout (not pip + flat layout)  → formalized as [ADR-0010](../../../adr/0010-python-tooling-uv.md)
- **Requirement:** reproducible env, testable packaging, fast gates.
- **Chosen:** uv + `src/` layout + `uv.lock`.
- **Why here:** one tool for resolve/lock/venv/run; `src/` forces tests to import the
  *installed* package (catches packaging bugs early).
- **Alternative:** `pip` + `venv` + `requirements.txt`, flat layout.
- **Trade-off:** uv is newer / less ubiquitous, but reads standard `pyproject.toml` → low lock-in.
- **Prefer the alternative when:** a team mandates pip, or the environment can't install uv.

## D2 — Create the full layered tree now, empty-but-typed
- **Requirement:** later stories must drop code in the right layer (ADR-0009).
- **Chosen:** scaffold all subpackages (`mcp_server/security/application/domain/infrastructure/observability/tools`) as docstring-only `__init__.py`.
- **Why:** the structure *is* the design; empty packages cost nothing and prevent "where does this go?" later.
- **Alternative:** add folders lazily when first needed (strict YAGNI).
- **Trade-off:** a few empty files now vs. churn later; the design is already decided (ADR-0009), so pre-creating is justified.

## D3 — `telemetry.py` import-light, no-op by default
- **Requirement:** local dev works offline; scaffold type-checks without heavy SDKs *used*.
- **Chosen:** `is_telemetry_enabled()` gate + placeholder `setup_telemetry()`; no OTel import at module load.
- **Why:** keeps `mypy src` fast/clean and the entry point runnable with zero config.
- **Alternative:** wire the real OTLP exporter now.
- **Trade-off:** defers real telemetry to story 1.2/3.2 (matches the story boundary) — correct scope.

## D4 — Exclude `docs/` from ruff
- **Requirement:** `ruff check .` must be clean, but `docs/diagrams/*.py` are diagram DSL.
- **Chosen:** `extend-exclude = ["docs"]`.
- **Why:** diagram label strings legitimately exceed line-length; they aren't app code.
- **Alternative:** add `# noqa: E501` per line, or shorten labels (hurts readability).
- **Trade-off:** `docs/` python isn't linted — acceptable; it's generated-style, not shipped.
