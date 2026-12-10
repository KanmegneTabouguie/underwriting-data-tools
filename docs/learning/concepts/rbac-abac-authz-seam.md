# Concept — RBAC, ABAC & the authorization seam

**AuthN** = *who are you?* **AuthZ** = *what may you do, on which resource, under which
conditions?* They're different layers; you need both, but at different boundaries.

## RBAC vs ABAC vs scopes
| Model | Decides by | Example |
|-------|-----------|---------|
| **Allow-list** (tool-level) | is this capability exposed at all? | `UNDERWRITING_ALLOWED_TOOLS` |
| **Scopes** | does the caller hold capability `X`? | `riskdata:read`, `screening:read` |
| **RBAC** | the caller's **role** → its scopes | `analyst` → `riskdata:read` |
| **ABAC** | **attributes** of caller + resource + context | "same tenant AND business hours" |

Scopes are the common currency: roles (RBAC) *grant* scopes; ABAC *conditions* them.

## Why #1 has a *seam*, not enforcement
Identity-based authZ needs **identities, roles, tenants, owned resources**. A **stdio,
single-caller, read-only, public-data** server has none → RBAC/ABAC have nothing to decide,
and bolting on OAuth would be **security theater**. But retrofitting authz later is painful,
so you build the **seam** now:
- a first-class **`Principal`** (scopes/roles/attributes),
- an **`Authorizer`** port + **`ScopeAuthorizer`**,
- each tool **declares** its required scope,
- the pipeline **calls `authorize()`** every time.

On stdio the principal holds all read scopes → permissive. At the HTTP/multi-tenant boundary
(**#21**) a real OIDC principal carries only its granted scopes → the **same call denies**.
*Enforcement becomes configuration, not a rewrite.* (This mirrors the `SCREENING_ENABLED` gate:
present, tested, off.)

## Rule of thumb
Put **authN + identity RBAC/ABAC + tenant/object-level authz at the boundary where real users
and private data enter** (HTTP, multi-tenant) — not inside a local component. But design the
seam from day one so that boundary is a flip away.

See also: [MCP security baseline], architecture §7.1, ADR-0011.
