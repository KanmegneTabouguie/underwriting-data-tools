# ADR-0010 — Python tooling: uv + src-layout + strict gates (not pip)

- **Status:** Accepted · reversible · **Date:** 2026-12-08

## Context
The project (and the wider roadmap) needs: a **reproducible** environment, **fast CI
gates** on every push, clean **dev vs runtime** dependency separation, and a committed
**lockfile** for supply-chain scanning (story 1.5 + the MCP-security baseline: *"pin
dependencies and commit the lockfile"*). This repeats across ~24 Python projects.

## Decision
Use **uv** as the project/dependency manager with a **`src/` layout** and strict gates:
- `uv sync` (resolve + venv + install + editable self-install) → commit **`uv.lock`**.
- Runtime deps in `[project.dependencies]`; dev tools in `[dependency-groups].dev` (PEP 735).
- Gates via `uv run`: **ruff** (lint), **mypy `strict=true`** (types), **pytest** (tests).

## Consequences
- ＋ One tool for the whole lifecycle; **deterministic, hashed lockfile**; fast; `uv run`
  gives identical commands in docs + CI; dev deps excluded from the package.
- − uv is newer / not always pre-installed.
- Reversible: it reads standard `pyproject.toml` (PEP 621), so falling back to pip +
  `pip-tools` is low-cost.

## Alternatives
- **pip + venv + requirements.txt** (+ `pip-compile` for a real lock) — more moving parts,
  no first-class dev groups, slower. **Prefer it when** a team/org mandates pip or the
  environment cannot install uv.
- Poetry/PDM — capable, but uv is faster and the lockfile feeds supply-chain CI cleanly.

## Verification (QA)
`uv sync` reproduces the env from `uv.lock`; `uv run ruff check .`, `uv run mypy src`,
`uv run pytest` all pass; `python -m underwriting_tools` runs from the editable install.
