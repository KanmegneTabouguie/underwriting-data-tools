# ADR-0009 — Secure layered structure (MCP · security · application · domain · infra · observability)

- **Status:** Accepted · reversible · **Date:** 2026-12-06 · extends [ADR-0007](0007-architecture-style.md)

## Context
The OWASP MCP playbook recommends separating protocol, **security policies**, business
logic and infrastructure (Clean Architecture). Our hexagonal choice (ADR-0007) already
isolates the domain; we make the **security layer explicit and centralized**.

## Decision
Lay out `src/underwriting_tools/` as: **`mcp_server/`** (transport, middleware, registry),
**`security/`** (authN context, authZ, input validation, output filtering, rate limiter,
policies, audit, secrets), **`application/`** (use-cases + port interfaces), **`domain/`**
(entities, rules), **`infrastructure/`** (external-API adapters, cache, yente),
**`observability/`** (audit, metrics, tracing). MCP is just a **delivery mechanism**;
business logic does not live in tool handlers. Security is **middleware**, not per-tool code.

## Consequences
- ＋ Security controls are centralized + testable; tools stay thin; matches hexagonal ports.
- − More folders than a flat module (appropriate for a security-sensitive service).

## Verification (QA)
Tool handlers contain no auth/validation/audit logic inline (all via `security/` middleware);
`domain/` imports no I/O; the security pipeline is exercised by `tests/security/`.
