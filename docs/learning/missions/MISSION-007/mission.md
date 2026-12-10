# MISSION-007 — Authorization seam (RBAC/ABAC-ready)

- **Story:** post-#1 hardening (authz) · **Mode:** Autonome · **Date:** 2026-12-10
- **Decision:** [ADR-0011](../../../adr/0011-authorization-model.md)
- **Deliverables:** [execution](execution.md) · [decisions](decisions.md)
- **Concept:** [RBAC / ABAC & the authz seam](../../concepts/rbac-abac-authz-seam.md)

## Why
Challenge: "most tools have no authN/authZ (RBAC/ABAC) → not enterprise-grade." Correct
instinct, with two precisions: (1) #1 already has *tool-level* authZ (deny-by-default
allow-list, gates, limits, audit); (2) *identity-based* authZ has nothing to decide on a
stdio, single-caller, read-only, public-data server. The fix is not OAuth/RBAC enforcement
(theater) — it's building the **seam** so enterprise enforcement is a flip at #21, not a rewrite.

## What changed
- `security/authz.py`: `Principal` (subject/kind/scopes/roles/attributes), `Authorizer` port,
  `ScopeAuthorizer` (RBAC), `stdio_principal()`.
- `security/pipeline.py`: builds the `Principal`, **enforces** the per-tool scope via the authorizer.
- `tests/security/test_authz.py`: deny-on-missing-scope proven; stdio principal holds all read scopes.
- ADR-0011; permissions-matrix + security-policy updated.

## Result
102 tests green, ruff + mypy --strict clean. **Behaviour on stdio unchanged** (permissive);
the enforcement path now exists and is tested. Full RBAC/ABAC lands at **#21**.
