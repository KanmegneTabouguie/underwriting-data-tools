# ADR-0011 — Authorization model: scope seam at stdio, identity RBAC/ABAC at the HTTP boundary

- **Status:** Accepted · reversible · **Date:** 2026-12-10

## Context
#1 is a **stdio, single-caller, read-only** server over **public** data. There are no user
identities, no tenants, and no tenant-owned resources — so OAuth authN, RBAC/ABAC, object-
level and tenant-isolation checks have nothing to decide here. The MCP spec and OWASP MCP
guidance treat local-stdio authN as the **execution-environment's** job. *But* retrofitting
authorization after the fact is painful (OWASP MCP), so the model must be **designed in now**.

## Decision
Build the authorization **seam**, enforced **permissively** on stdio — not full enforcement:
- **`Principal`** (`subject`, `kind`, `scopes`, `roles`, `attributes`, `allowed_tools`) — on
  stdio: the OS execution-context identity, granted **all read scopes**.
  `UNDERWRITING_ALLOWED_TOOLS` becomes the principal's `allowed_tools`, so the env restriction
  and the scope check are **one authorization decision**, not two scattered checks.
- **`Authorizer`** port + **`ScopeAuthorizer`** (RBAC): a tool's required scope must be held
  by the principal. Per-tool required scope is declared in `TOOL_SCOPES`.
- The security pipeline **calls `authorize()` on every tool call**.

**Do NOT** add OAuth/RBAC *enforcement* in #1 (no users to authenticate — that would be
security theater). Full identity-based authN + **RBAC/ABAC** + tenant isolation + object-level
authz are built at the **HTTP / multi-tenant boundary** — **#21** (marketplace) and **#24**
(gateway + Authentik).

## Consequences
- ＋ **Enterprise-ready:** at #21 a real OIDC principal simply carries a *subset* of scopes
  (from roles/claims) → the *same* `authorize()` call starts denying. Enforcement is a
  **config flip, not a rewrite**. ABAC-ready via `attributes`/`context`.
- ＋ Testable: `ScopeAuthorizer` denies a principal missing the scope (proven); stdio stays permissive.
- − A thin layer that doesn't restrict on stdio today — justified: it's the seam, not theater.

## Alternatives
- **Full OAuth/RBAC now** → security theater on a userless stdio server.
- **Defer entirely** → painful retrofit later. We chose the seam.

## Verification (QA)
`ScopeAuthorizer.authorize` returns `False` for a principal lacking the scope and `True`
when held; the pipeline invokes it per tool; `stdio_principal()` holds all read scopes.
