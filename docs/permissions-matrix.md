# Permissions Matrix — 🛡️ Underwriting Data Tool Server (#1)

- **Date:** 2026-12-06 · Companion to [threat-model.md](threat-model.md) · [security-policy.md](security-policy.md)

**Deny-by-default.** All tools are **Level 1 (read-only)** in #1 → **no approval** needed.
The *Scope* column is the **future** OAuth scope enforced once the server is exposed over
HTTP with Authentik (#21/#24); on stdio today, identity = execution context.

| Tool | Risk level | Future scope | Data sensitivity | Approval | Notes |
|------|-----------|--------------|------------------|----------|-------|
| `geocode_address` | L1 read | `riskdata:read` | **PII** (address) | No | min fields; short TTL |
| `lookup_company` | L1 read | `riskdata:read` | business (PII if sole trader) | No | — |
| `get_peril_exposure` | L1 read | `riskdata:read` | non-personal | No | — |
| `fx_convert` | L1 read | `riskdata:read` | public | No | — |
| `list_public_holidays` | L1 read | `riskdata:read` | public | No | — |
| `lookup_lei` | L1 read | `riskdata:read` | business | No | corporate hierarchy |
| `screen_adverse_media` | L1 read (signal) | `screening:read` | **sensitive** (news on a person) | No (human review ↓ #18) | signal-only; label as data |
| `screen_entity` | L1 read (alert) | `screening:read` | **sensitive** (sanctions/PEP) | No auto; adjudicate ↓ #18 | gated `SCREENING_ENABLED` (ADR-0002); audited |

**Future (not in #1):** mutating tools (create/update/approve/pay/export) are Level 2–4,
require granular scopes (`claims:write`, `payments:execute`, …), **human approval bound
to user+tool+args-hash**, and **SoD** — introduced in #18/#20 (see ROADMAP MCP-security).

**Rule:** a scope (e.g. `riskdata:read`) grants *tool access*, **not** blanket data
access — object/tenant-level authorization is additionally enforced at the data layer
once multi-tenant data exists (#21). #1 has no multi-tenant store.

**Implemented seam (ADR-0011):** the scope model + a `Principal` and `Authorizer`
(`ScopeAuthorizer`) live in `src/underwriting_tools/security/authz.py` and are enforced in
the pipeline. On stdio the local principal holds **all** read scopes (permissive). At #21 a
real OIDC principal carries only its granted scopes → the *same* check denies, with no
pipeline rewrite. RBAC via scopes/roles; ABAC via principal `attributes` + policy `context`.
The `UNDERWRITING_ALLOWED_TOOLS` env restriction is modelled as the principal's `allowed_tools`
and evaluated by the **same** authorizer — one authorization decision, not two.
