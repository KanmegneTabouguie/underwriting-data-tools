# MISSION-004 — Exercises

Use a throwaway repo/branch. Solutions at the end.

## Beginner — a gating workflow
Add a CI workflow that runs `ruff` + `pytest` on push. **Acceptance:** a green run appears
in the Actions tab; a commit that breaks a test shows a red run.

## Intermediate — fail then fix
Push a commit with a `mypy` error (an untyped function under `strict`). **Acceptance:** CI
goes **red** on the mypy step; a follow-up commit adding the annotation goes **green**.

## Advanced — reproducibility + drift
Change a dependency version in `pyproject.toml` **without** updating `uv.lock`, push, and
observe `uv sync --locked` **fail**. **Acceptance:** you can explain why (lock ≠ manifest),
then fix it with `uv lock` + commit.

---

## Solutions
- **Beginner:** mirror `ci.yml` with just `ruff` + `pytest`.
- **Intermediate:** `def f(x): return x` fails `no-untyped-def`; fix: `def f(x: int) -> int`.
- **Advanced:** `--locked` refuses to proceed when the lockfile doesn't match `pyproject.toml`
  (that's the point — reproducible builds); `uv lock` regenerates it.
