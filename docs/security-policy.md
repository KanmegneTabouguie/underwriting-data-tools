# Security Policy — 🛡️ Underwriting Data Tool Server (#1)

- **Date:** 2026-12-06 · OWASP MCP Top 10 · Zero-Trust · defense-in-depth · deny-by-default
- **Companions:** [threat-model.md](threat-model.md) · [permissions-matrix.md](permissions-matrix.md) · [data-classification.md](data-classification.md) · [adr/](adr/)

## 1. Secure tool-execution pipeline (every invocation)
Centralized in middleware; any failed check **fails closed** (deny).

1. **Receive** — validate MCP transport + JSON-RPC message structure.
2. **Authenticate** — stdio: execution-context principal *(HTTP later: OAuth/Authentik — validate signature/introspection, issuer, audience, expiry)*.
3. **Authorize tool** — allow-listed tool + **required scope enforced by `ScopeAuthorizer` against the caller's `Principal`** (permissive on stdio: the local principal holds all read scopes; real RBAC/ABAC at the HTTP boundary #21 — ADR-0011); deny-by-default.
4. **Validate arguments** — strict Pydantic (`extra="forbid"`), length/range/size limits.
5. **Authorize resource** — N/A in #1 (no multi-tenant store); mandatory at data layer in #21.
6. **Business policy** — screening gate (`SCREENING_ENABLED`), thresholds, quotas, risk level.
7. **Approval** — N/A in #1 (read-only); required for Level 2–4 in #18/#20 (bound to user+tool+args-hash, short-lived, single-use).
8. **Execute** — least privilege: non-root, read-only FS, **egress allowlist**, timeouts, resource caps.
9. **Validate output** — filter sensitive fields, minimize, treat upstream content as **data not instructions**.
10. **Audit** — record principal, tool, args-hash, decision, outcome, latency (allowed *and* denied).

## 2. Controls — applied vs deferred (justified)
| Control (playbook P0/P1) | #1 | Note |
|--------------------------|----|------|
| Narrow business tools (no SQL/shell/arbitrary-URL) | ✅ | all tools are explicit, read-only |
| Strict input validation (schema, limits) | ✅ | Pydantic `extra="forbid"` + bounds |
| Output filtering / minimization | ✅ | typed output models; no raw passthrough |
| Prompt-injection containment | ✅ | upstream output = data; label/minimize (full handling #23) |
| Deny-by-default · fail-closed | ✅ | ADR-0008 |
| Audit logging | ✅ | every call; hash PII |
| Rate / concurrency / resource & payload limits | ✅ | §3 |
| Egress allowlist · non-root · read-only FS | ✅ | deploy hardening (story 3.4) |
| Supply-chain (pin, lockfile, SCA, SAST, secret-scan, SBOM) | ✅ | CI (story 1.5) |
| Security regression tests | ✅ | story 3.5 |
| Secrets management | n/a | no secrets (free APIs); principle: never log |
| **Authentication / OAuth** | ⏳ | stdio local now; **mandatory at HTTP** (#21/#24) |
| **Tool/object authz, tenant isolation** | ⏳ | no multi-tenant store in #1; enforced #21 |
| **Human approval / SoD** | ⏳ | read-only now; #18/#20 for mutations |
| **Denial-of-wallet budgets** | ⏳ | free APIs now; paid budgets when LLM/paid APIs (#22) |

## 3. Availability & resource limits (starting values — tune by load test)
Per-call **timeout** 5 s · **concurrency** ≤ 5/caller · **bounded retries** ≤ 2 (safe only) ·
request/response **size caps** · upstream **pagination cap** 100 · **egress allowlist**
(BAN · recherche-entreprises · Open-Meteo · Frankfurter · Nager.Date · GLEIF · GDELT ·
local yente) · **no recursive/unbounded** tool loops. (No paid spend in #1.)

## 4. Security testing — definition of done (story 3.5)
Evidence that a control works, not just that middleware exists:
- Unexpected/extra argument → **validation error**; oversized request → **rejected early**.
- Injection-style args (SQL/command/path) → **no unintended execution** (we run none; assert handlers never shell/SQL).
- SSRF attempt (URL-looking arg) → **blocked** (no arbitrary-fetch tool; egress allowlist).
- Malicious upstream/adverse-media content → **no business action**, returned as labeled data.
- `screen_entity` with `SCREENING_ENABLED=false` → **typed "disabled" error** (ADR-0002).
- Rate/concurrency exceeded → **throttled/denied**; retries bounded.
- Output contains sensitive fields → **filtered/minimized**; logs contain **hashes not PII**.
- Auth/authz **negative tests** + **tenant isolation** → added when HTTP/multi-tenant (#21).

## 5. Governance
Owner: platform/you. Tool inventory = [permissions-matrix.md](permissions-matrix.md).
Incident/kill-switch: disable a tool via the registry / `SCREENING_ENABLED=false`;
revoke nothing (no secrets). Periodic threat-model review each release.

Changes to dependencies, CI workflows, container build files, authentication/authorization,
or tool execution policy require review before merge. Triage scanner findings promptly; target
remediation is **24 hours for critical**, **7 days for high**, **30 days for moderate**, and
**90 days for low** severity. If a fix cannot meet its target, record the owner, rationale,
mitigation, and revised date in the relevant issue. These are project policy targets; repository
branch-protection settings enforce review separately.
