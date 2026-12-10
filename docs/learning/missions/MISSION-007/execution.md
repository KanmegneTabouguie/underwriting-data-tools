# MISSION-007 — Execution log

## Recon (integrate, don't duplicate) `[verified]`
The security boundary is a single `security/pipeline.py`. It already had `TOOL_SCOPES`
(per-tool required scope) and computed the principal inline as a string — but **never checked
the scope against the principal's grants**. So the gap was enforcement, not declaration.

## Change `[verified]`
- Added `security/authz.py` (`Principal`, `Authorizer` port, `ScopeAuthorizer`, `stdio_principal`).
- Pipeline: `caller = stdio_principal()`; after the allow-list check,
  `if not self.authorizer.authorize(caller, TOOL_SCOPES[name]): raise Denied("permission_denied")`.
- Kept the audit `principal` value identical (`stdio:uid:<uid>`) → no audit-test breakage.

## Gates `[verified]`
```
uv run --no-sync ruff check .   # All checks passed!
uv run --no-sync mypy src       # Success: no issues found in 42 source files
uv run --no-sync pytest -q      # 102 passed  (98 existing + 4 new authz tests)
```
Existing tests unchanged because the stdio principal holds all read scopes (permissive).
New tests prove `ScopeAuthorizer` **denies** a principal missing the scope.

## Pushed
Branch protection allowed the owner push (`enforce_admins=false`); the 4 required checks run on it.

## Follow-up — unify the env allow-list through the Principal `[verified]`
`UNDERWRITING_ALLOWED_TOOLS` was a *separate* pipeline check. Moved it onto
`Principal.allowed_tools` (parsed in `stdio_principal()`); `authorize(principal, tool, scope)`
now checks **tool allow-list AND scope** — one decision. Dropped `self.allowed` from the
pipeline. `test_pipeline.py` (env=`fx_convert`) still restricts; added allow-list + empty-list
tests. Gates: ruff + mypy green, **103 passed**.

## Rollback
Remove `authz.py` + the two pipeline hooks + the test; revert the doc/ADR edits.
