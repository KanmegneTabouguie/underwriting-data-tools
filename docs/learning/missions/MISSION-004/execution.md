# MISSION-004 — Execution log

## Pre-flight (gates green on the full codebase) `[verified]`
```
uv run --no-sync ruff check .   # All checks passed!
uv run --no-sync mypy src       # Success: no issues found in 41 source files
uv run --no-sync pytest -q      # 98 passed
```

## Failure proof (the gate must reject bad code) `[verified]`
Added a throwaway `_ci_demo.py` with an unused import + untyped def:
```
ruff → I001 (import sort) + F401 (os unused)            exit=1
mypy → error: Function is missing a type annotation [no-untyped-def]
```
Removed the file → `ruff check .` clean again. ⇒ ruff/mypy fail the build on bad code.

## Workflow `[verified]`
`.github/workflows/ci.yml` matches the `security.yml` house style (pinned `uv==0.8.17`,
`uv sync --locked`, `uv run --no-sync`): checkout → setup-python 3.12 → install uv → sync
(locked) → ruff → mypy src → pytest.

## CI on GitHub `[verified]`
```
gh run watch 48234936099 --exit-status
# ✓ lint · type-check · test in 33s
#   ✓ uv sync --locked  ✓ ruff  ✓ mypy src  ✓ pytest   → watch exit=0
```
Non-blocking annotation: checkout@v4 / setup-python@v5 target Node 20 (auto-run on Node 24).

## Rollback
Delete `.github/workflows/ci.yml`. No infra/state involved.
