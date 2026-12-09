# MISSION-004 — Reproduction tutorial

Add a CI pipeline that gates every push. ~10 min.

## Prerequisites
A GitHub repo with the project; gates green locally (`ruff`, `mypy src`, `pytest`).

## Steps
1. Create `.github/workflows/ci.yml`:
   ```yaml
   name: Underwriting CI
   on: [push, pull_request, merge_group]
   permissions:
     contents: read
   jobs:
     ci:
       name: lint · type-check · test
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v5
         - uses: actions/setup-python@v6
           with:
             python-version: '3.12'
         - run: python -m pip install uv==0.8.17
         - run: uv sync --locked
         - run: uv run --no-sync ruff check .
         - run: uv run --no-sync mypy src
         - run: uv run --no-sync pytest -q
   ```
2. Add CI/Security **badges** to the README (Actions tab → workflow → "Create status badge").
3. Push. Watch the run: `gh run watch <run-id> --exit-status` (or the Actions tab).

## Verify the gate actually gates
Temporarily add a bad file (unused import / untyped def), run `uv run ruff check .` and
`uv run mypy src` → both exit non-zero → delete the file. CI would fail the same way.

## Common mistakes & fixes
- **`uv sync --locked` fails in CI but not locally** → your `uv.lock` is stale; run `uv lock` and commit it.
- **Tests pass locally, fail in CI** → a test depends on local state (a DB/index/network). Make tests self-contained (mocks/fixtures).
- **Node deprecation warning** → bump `actions/checkout`/`setup-python` to versions targeting the current Node runtime.

## Recovery
Delete the workflow file; no state involved.
