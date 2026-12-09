# Concept — CI with GitHub Actions

**CI (Continuous Integration)** = run your quality gates automatically on every push so a
regression can't merge unnoticed. On GitHub this is **GitHub Actions**.

## Anatomy
| Term | Meaning |
|------|---------|
| **Workflow** | a `.yml` file in `.github/workflows/` (e.g. `ci.yml`) |
| **Trigger** (`on:`) | what starts it — `push`, `pull_request`, `merge_group` |
| **Job** | runs on a fresh VM (`runs-on: ubuntu-latest`) |
| **Step** | a shell `run:` command **or** a reusable `uses:` action |
| **Action** | a prebuilt step (e.g. `actions/checkout`, `actions/setup-python`) |

## "Why is Node involved in a Python project?"
`actions/checkout` and `actions/setup-python` are **JavaScript Actions** — GitHub's CI
plumbing that clones your repo and installs Python. GitHub runs *them* on its own bundled
**Node.js**; your build steps (`uv`, `ruff`, `mypy`, `pytest`) are 100% Python. Pin these
actions to versions targeting the current Node runtime to avoid deprecation warnings.

## Reproducibility (the point)
- `uv sync --locked` installs the **exact** versions from `uv.lock` and **fails if the lock is
  stale** → the CI environment matches everyone's.
- CI must be **self-contained**: tests use mocks/fixtures, no live network/DB/secrets. If a test
  needs local state, it will pass locally and fail in CI (fresh VM).

## Rule of thumb
CI should run the **same commands your README documents** — nothing less (drift), nothing the
contributor can't reproduce locally.

See also: [uv & pyproject](uv-and-pyproject.md), [supply-chain security](supply-chain-security.md).
