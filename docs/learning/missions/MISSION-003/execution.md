# Verification

From the project directory run `ruff check .`, `mypy src`, and `pytest -q`.
The HTTP tests use respx, an in-memory span exporter, a fake clock for
cooldowns, and working and broken Redis doubles. They exercise the public
GET operation without external services.
