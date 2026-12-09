# Threat Model — 🛡️ Underwriting Data Tool Server (#1)

- **Date:** 2026-12-06 · **Owner:** BMAD Architect · **Method:** STRIDE + OWASP MCP Top 10
- **Companions:** [security-policy.md](security-policy.md) · [permissions-matrix.md](permissions-matrix.md) · [data-classification.md](data-classification.md) · [adr/](adr/)

**Core principle:** *the LLM/agent may propose a tool call; deterministic software
decides if it is authorized, safe and executable.* **Deny-by-default · fail-closed.**

## 1. Assets & sensitive data
- Client **addresses** and **names** (PII, RGPD), **sanctions/PEP status** & **adverse-media** (sensitive).
- The **tool definitions** (names/descriptions/schemas) and the **OpenSanctions index**.
- Upstream **availability/quota** (free-API rate limits) and local **compute** (OpenSearch RAM).

## 2. Trust boundaries
| Boundary | Trust |
|----------|-------|
| Downstream agent (#2) ↔ MCP server (stdio) | agent calls are **influenced by untrusted content** → treat tool *requests* as untrusted intent |
| MCP server ↔ external free APIs | upstream **responses are untrusted data** → validate + minimize |
| MCP server ↔ local yente/OpenSearch | in-perimeter; still validate I/O |
| Host / OS | stdio identity = execution context (no remote auth in #1 — ADR-0001) |

## 3. STRIDE
| Threat | Vector here | Mitigation |
|--------|-------------|------------|
| **Spoofing** | no remote auth (stdio local) | local execution-context principal; **OAuth/Authentik mandatory when HTTP** (#21/#24) |
| **Tampering** | altered tool definitions (tool poisoning / rug pull) | versioned, reviewed tool registry; definitions in code + CI review |
| **Repudiation** | untraceable tool use | **audit** every call (tool, args-hash, decision, outcome, latency) |
| **Information disclosure** | PII/sensitive leakage; secrets in logs | data minimization, field filtering, hash PII in logs, no secrets (free APIs) |
| **Denial of service / wallet** | agent loops; upstream hammering | rate/concurrency limits, timeouts, bounded retries, caps; free APIs (no paid spend in #1) |
| **Elevation of privilege** | chained calls; arbitrary execution | **narrow business tools only** (no SQL/shell/arbitrary-URL); deny-by-default |

## 4. MCP-specific attack vectors (OWASP MCP Top 10)
| Attack | Applies to #1? | Mitigation |
|--------|----------------|------------|
| Tool poisoning / rug pull | yes (defs) | reviewed, versioned registry; CI diff on tool definitions |
| Prompt injection (direct/indirect) | yes (upstream content, adverse-media titles) | treat all upstream output as **data, not instructions**; minimize/label; validate |
| Tool shadowing | low (fixed set) | stable tool identities/namespacing |
| Confused deputy / token passthrough | N/A now (no downstream auth/token) | becomes relevant at HTTP (#21) — audience validation, separate creds |
| Context poisoning | yes | provenance (`source`/`fetched_at`), schema validation |
| Data exfiltration | yes | output filtering + **outbound egress allowlist** (only the known APIs + yente) |
| State hijacking | N/A (stateless, ADR-0004) | — |
| Excessive agency | yes | **read-only** (ADR-0006), least privilege, deterministic policy |
| Supply-chain compromise | yes | pinned deps + lockfile, SCA, SBOM, verify yente/OpenSanctions provenance |
| Resource exhaustion | yes | quotas, deadlines, concurrency, caps |

## 5. Tool risk classification
All #1 tools are **Level 1 — read-only** (see [permissions-matrix.md](permissions-matrix.md)).
Sensitivity still varies: `screen_entity` and `screen_adverse_media` are read-only but
process **sensitive** data → extra audit + minimization. **No Level 2–4 (mutating) tools
exist in #1** (ADR-0006); those arrive in #18/#20 with approval + SoD.

## 6. Residual risks (accepted)
- No remote authn/authz (stdio local) — acceptable for #1; **blocked for HTTP** until OAuth/Authentik (#21/#24).
- Free-API availability/licence (OpenSanctions commercial) — tracked (RAID).
- Adverse-media false positives — signal-only, human-reviewed downstream.
