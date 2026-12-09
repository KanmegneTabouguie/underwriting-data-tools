# MISSION-001 — Exercises

Do these in a **throwaway folder** (not the real project). Solutions at the end — don't peek first.

## Beginner — reproduce the baseline
Create a new uv project `demo-tools` with a `src/demo_tools/` package exposing
`__version__ = "0.1.0"` and a `main()` that prints `"hello"`. Add one pytest that runs `main()`.
**Acceptance:** `uv run ruff check .`, `uv run mypy src`, `uv run pytest` all pass; `uv run python -m demo_tools` prints `hello`.

## Intermediate — extend it
Add a `greet(name: str) -> str` function (typed) in a new module `demo_tools/greet.py`,
have `main()` call `greet("world")`, and add a test asserting `greet("x") == "hello, x"`.
**Acceptance:** mypy strict passes (no `Any`); the new test passes; ruff clean.

## Advanced — diagnose an injected failure
In your `demo-tools`, (a) remove `pythonpath = ["src"]` from `[tool.pytest.ini_options]` and
run `uv run pytest` — observe the failure and explain it; then fix it. (b) Add a function
`def add(a, b): return a + b` (untyped) and run `uv run mypy src` — explain which strict rule
fires, then make it pass.
**Acceptance:** you can state *why* each failed (import resolution; `disallow_untyped_defs`) and both go green.

---

## Solutions
- **Beginner:** mirror the [tutorial](tutorial.md) with names `demo_tools`/`main`.
- **Intermediate:** `def greet(name: str) -> str: return f"hello, {name}"`; `main()` prints `greet("world")`.
- **Advanced (a):** pytest can't import `demo_tools` because, without `pythonpath=["src"]`, `src/`
  isn't on `sys.path` → `ModuleNotFoundError`. Fix: restore the setting (or `pip install -e .`).
  **(b):** mypy `strict` enables `disallow_untyped_defs` → "Function is missing a type annotation".
  Fix: `def add(a: int, b: int) -> int: return a + b`.
