# MISSION-007 — Technical decisions

## D1 — Seam, not enforcement (ADR-0011)
- **Chosen:** build `Principal` + `Authorizer` + per-tool scope enforcement, permissive on stdio.
- **Why:** identity authZ has nothing to decide on a userless, single-tenant, read-only server;
  but retrofitting authz later is costly. The seam makes #21 a config flip.
- **Alternative:** full OAuth/RBAC now (theater) or defer entirely (retrofit pain).

## D2 — `Authorizer` as a Protocol (port) + `ScopeAuthorizer` default
- **Why:** hexagonal — the pipeline depends on the interface, not a concrete policy engine.
  At #21 you can swap in an OPA/Cedar-backed authorizer without touching the pipeline.

## D3 — Scope-based (RBAC) now, ABAC-ready via `attributes`/`context`
- **Why:** scopes are the simplest enforceable unit and already declared in `TOOL_SCOPES`.
  `Principal.attributes` + the `authorize(..., context)` arg leave room for ABAC policies later.

## D4 — Keep the audit principal string identical
- **Why:** `principal = caller.subject` still renders `stdio:uid:<uid>` → no audit-test churn,
  no change to the stderr audit contract.

## D5 — Enforce *after* the allow-list, *before* execution
- **Why:** order matches the security pipeline (authorize-tool step 3) — fail closed before any
  upstream call or side effect.
