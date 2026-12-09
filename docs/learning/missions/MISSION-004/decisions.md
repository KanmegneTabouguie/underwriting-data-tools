# MISSION-004 — Technical decisions

## D1 — Mirror the local gates exactly in CI
- **Chosen:** CI runs `ruff` → `mypy src` → `pytest`, the *same* commands the README documents.
- **Why:** "green locally" must mean "green in CI" — no drift, no surprise failures.
- **Alternative:** a richer CI (coverage, multi-Python matrix).
- **Trade-off:** keep it minimal + fast now; add coverage/matrix when there's a reason.

## D2 — `uv sync --locked` + pinned `uv==0.8.17`
- **Why:** reproducible builds from `uv.lock` (fails if the lock is stale); pinning uv keeps
  the runner deterministic. Matches `security.yml`.
- **Alternative:** `uv sync` (unlocked) — would silently drift from the committed lock.

## D3 — `uv run --no-sync` per gate
- **Why:** `uv sync` already installed everything; `--no-sync` stops each step re-resolving (faster, deterministic).

## D4 — Prove failure locally, not with a red CI run
- **Chosen:** demonstrate ruff/mypy rejecting a throwaway bad file locally, then delete it.
- **Why:** satisfies the AC with evidence, without pushing a red commit.

## D5 — Two workflows (CI + Security), and pin action versions to the current Node runtime
- **Why:** separation of concerns + two badges; `security.yml` is the hosted gate for story 3.5.
- Bumped `actions/checkout@v4→v5` and `setup-python@v5→v6` so the actions target the current
  Node runtime (the previous versions were forced onto Node 24 with a deprecation warning).
  *(These Node-based actions are GitHub's CI plumbing — our build is 100% Python.)*
