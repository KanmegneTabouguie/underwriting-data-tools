# Concept — src-layout & strict tooling (ruff · mypy · pytest)

## src-layout
Package lives under `src/underwriting_tools/` rather than at the repo root.
**Why:** tests import the **installed** package, not loose files in the CWD — this catches
"works on my machine because the file is next to me" packaging bugs. `pytest` finds it via
`[tool.pytest.ini_options] pythonpath = ["src"]`; `mypy` via `mypy_path = "src"`.

`py.typed` (an empty marker file) tells type-checkers this package ships **inline type
hints**, so consumers get typing too (PEP 561).

## The three quality gates
| Tool | Command | Catches |
|------|---------|---------|
| **ruff** | `uv run ruff check .` | lint + import order + style (fast). Config: `line-length`, `select = [E,F,I,UP,B]`. |
| **mypy** | `uv run mypy src` | type errors. `strict = true` = the full strict bundle (no untyped defs, no implicit `Any`, etc.). |
| **pytest** | `uv run pytest` | behaviour. Here: a smoke test that imports the package + runs the entry point. |

## Gotchas met in MISSION-001 (real)
- **Pyright (IDE) "could not be resolved"** on `import underwriting_tools` *before* `uv sync`
  — the IDE's global interpreter hadn't installed the editable package. Resolved by `uv sync`.
  (mypy/pytest were unaffected because they use `pythonpath=["src"]`.)
- **ruff E501 on diagram scripts** — `docs/diagrams/*.py` are mingrammer DSL with long label
  strings; they aren't application code. Fix = `extend-exclude = ["docs"]` (lint src + tests only).
- **Keep the scaffold import-light:** `telemetry.py` doesn't import the OTel SDK at module load,
  so `mypy src` passes even before heavy deps are *used* — YAGNI + fast type-checking.

See also: [uv & pyproject](uv-and-pyproject.md).
