# ADR-0008 — Deny-by-default, fail-closed MCP security

- **Status:** Accepted · **Date:** 2026-12-06

## Context
An MCP server receives calls proposed by an agent influenced by untrusted content. The
LLM must never be the security boundary (OWASP MCP). Any gap must fail safe.

## Decision
Every tool invocation passes a **centralized security pipeline** (see
[security-policy.md](security-policy.md) §1). **Deny-by-default:** only allow-listed tools
run. **Fail-closed:** if any check (transport, authn, authz, validation, business policy,
approval) cannot be satisfied or errors, the operation is **denied**, not attempted. The
server **never trusts permissions or instructions asserted by the agent/content**.

## Consequences
- ＋ A compromised/manipulated agent cannot reach unlisted tools or skip checks.
- − Slightly more plumbing (middleware) — justified; it is shared across all tools.

## Verification (QA)
Remove/placeholder a check → the call is denied (not executed); an unknown tool name →
denied; a handler error in the pipeline → denied + audited, never a partial side effect.
