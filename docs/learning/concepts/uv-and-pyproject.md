# Concept — uv & pyproject.toml

**uv** is a fast Python package/project manager (resolver + venv + runner). `pyproject.toml`
(PEP 621) is the single declarative project file.

## What each piece does (as used in this project)
| Field | Purpose |
|-------|---------|
| `[project]` name/version/requires-python | project identity + Python floor (`>=3.12`) |
| `[project].dependencies` | **runtime** deps (httpx, pydantic, mcp, redis, otel) |
| `[project.scripts]` | console entry point → `underwriting-tools = "underwriting_tools.__main__:main"` |
| `[dependency-groups].dev` (PEP 735) | **dev-only** deps (ruff, mypy, pytest, respx) — installed by `uv sync`, excluded from the published package |
| `[build-system]` hatchling | how the package is built so it can be installed **editable** |
| `[tool.hatch.build...] packages` | tells the builder the package lives at `src/underwriting_tools` |

## Key commands
```bash
uv sync                 # resolve + create .venv + install (runtime + dev) + editable self-install
uv run <cmd>            # run a command inside the project venv (no manual activate)
uv add <pkg>            # add a dependency and update uv.lock
```

## uv.lock
`uv sync` writes **`uv.lock`** — the exact resolved versions of every (transitive) dependency.
**Commit it.** It makes builds reproducible and is the basis for supply-chain scanning
(story 1.5: `pip-audit`/Trivy read the locked versions).

## Why uv here (vs pip + venv + requirements.txt)
One tool for resolve/lock/venv/run, much faster, deterministic lockfile, PEP 735 dev groups.
Trade-off: a newer tool; but it reads standard `pyproject.toml`, so you're not locked in.

See also: [src-layout & strict tooling](src-layout-and-strict-tooling.md).
