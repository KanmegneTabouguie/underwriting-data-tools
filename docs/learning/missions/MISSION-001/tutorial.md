# MISSION-001 — Reproduction tutorial

Reproduce the scaffold from scratch, without an agent. ~10 min.

## Prerequisites
- Python ≥ 3.12 · [uv](https://docs.astral.sh/uv/) installed (`uv --version`).

## Steps

1. **Create the project skeleton**
   ```bash
   mkdir underwriting-tools && cd underwriting-tools
   mkdir -p src/underwriting_tools tests
   ```

2. **Write `pyproject.toml`** — `[project]` (name, `requires-python=">=3.12"`, runtime deps),
   `[project.scripts]`, `[dependency-groups].dev` (ruff, mypy, pytest, respx),
   `[build-system]` = hatchling with `packages=["src/underwriting_tools"]`, and
   `[tool.ruff]` (`line-length=100`, `extend-exclude=["docs"]`), `[tool.mypy]`
   (`strict=true`, `mypy_path="src"`), `[tool.pytest.ini_options]` (`pythonpath=["src"]`).
   *(Copy from this project's `pyproject.toml`.)*

3. **Minimal package**
   ```bash
   printf '__version__ = "0.1.0"\n' > src/underwriting_tools/__init__.py
   touch src/underwriting_tools/py.typed
   ```
   Add `telemetry.py` (a `setup_telemetry()` that returns early unless
   `OTEL_EXPORTER_OTLP_ENDPOINT` is set) and `__main__.py` (`main()` prints a banner).

4. **Smoke test** — `tests/test_smoke.py`: assert `__version__`, run `main()`, assert the
   banner is in captured stdout (use `capsys: pytest.CaptureFixture[str]`).

5. **Install & verify**
   ```bash
   uv sync
   uv run ruff check .      # expect: All checks passed!
   uv run mypy src          # expect: Success: no issues found
   uv run pytest -q         # expect: 2 passed
   uv run python -m underwriting_tools   # expect: banner + "telemetry: off..."
   ```

## Expected final state
`ruff` + `mypy --strict` + `pytest` all green; the entry point prints a banner and exits 0;
`uv.lock` written.

## Common mistakes & fixes
- **`ModuleNotFoundError: underwriting_tools` in tests** → missing `pythonpath=["src"]` (pytest) / `mypy_path="src"` (mypy).
- **IDE "import could not be resolved"** → run `uv sync` so the editable package is installed; point the IDE at `.venv`.
- **ruff E501 on long lines** → shorten, or `extend-exclude` non-app files.
- **mypy strict complains about a fixture** → annotate it, e.g. `capsys: pytest.CaptureFixture[str]`.

## Recovery
Nothing persistent is created outside the folder. `rm -rf .venv .*_cache` then `uv sync` to rebuild.
