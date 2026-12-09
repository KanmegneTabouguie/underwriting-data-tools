# MISSION-004 — CI pipeline (GitHub Actions)

- **Story:** [1.3](../../../stories/1.3-ci.md) · **Mode:** Autonome · **Date:** 2026-12-09
- **Deliverables:** [execution](execution.md) · [decisions](decisions.md) · [tutorial](tutorial.md) · [exercises](exercises.md)

## Objective
Gate every push/PR with the same checks run locally, so a regression can't merge unnoticed.

## Acceptance criteria (story 1.3) — all met
- [x] `.github/workflows/ci.yml` on `push`/`pull_request`/`merge_group`: `uv sync --locked` → `ruff` → `mypy src` → `pytest`
- [x] No network beyond PyPI; no secrets (tests are offline / mocked)
- [x] A failing lint/type/test **fails the build** — proven locally (ruff exit 1; mypy `no-untyped-def`)
- [x] README **CI + Security badges**; local commands in `Develop / test`

## Evidence
CI ran green on GitHub in **33s** (run 48234936099): all steps ✓ — see [execution](execution.md).

## Note
`security.yml` already runs `tests/security` in CI → the basis for story 3.5's **hosted merge
gate** (which additionally needs **branch protection**, a repo setting).

## Status
Complete (CI green on GitHub). Remaining for Project #1: 1.5, 3.5 (branch protection), 3.3 (closer).
