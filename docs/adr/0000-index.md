# Architecture Decision Records — Project #1

Code-verified decisions (MADR-lite). Status reflects intent; **the QA step of each
story verifies the code matches the ADR** (e.g. a gate actually returns its documented
error). "Reversible" = changeable without rework of other decisions.

| ADR | Decision | Status |
|-----|----------|--------|
| [0001](0001-mcp-transport-stdio.md) | MCP transport = stdio first (HTTP later) | Accepted (pre-impl) · reversible |
| [0002](0002-in-perimeter-screening-gated.md) | Self-hosted in-perimeter screening, **gated OFF by default** | Accepted · gate default OFF · reversible |
| [0003](0003-screening-alerts-human-adjudicated.md) | Screening outputs are **alerts**, human-adjudicated (SoD / oversight) | Accepted |
| [0004](0004-stateless-redis-only.md) | Stateless service; Redis cache only (no relational DB) | Accepted · reversible |
| [0005](0005-screening-cache-dataset-version.md) | Screening cache keyed by `dataset_version`; invalidate on refresh | Accepted |
| [0006](0006-read-only-scope.md) | Read-only scope for #1 (no writes/actions) | Accepted |
| [0007](0007-architecture-style.md) | Architecture style = **modular monolith + hexagonal** | Accepted · reversible |
| [0008](0008-deny-by-default-fail-closed.md) | **Deny-by-default, fail-closed** MCP security pipeline | Accepted |
| [0009](0009-secure-layered-architecture.md) | **Secure layered** structure (mcp/security/app/domain/infra/obs) | Accepted · reversible |
| [0010](0010-python-tooling-uv.md) | Python tooling = **uv + src-layout + strict gates** (not pip) | Accepted · reversible |
| [0011](0011-authorization-model.md) | **Authorization seam** (scope/Principal/Authorizer) at stdio; RBAC/ABAC at HTTP (#21) | Accepted · reversible |

Security docs: [threat-model.md](../threat-model.md) · [permissions-matrix.md](../permissions-matrix.md) · [data-classification.md](../data-classification.md) · [security-policy.md](../security-policy.md).

See also the **scope & feature-gates** diagram: [`../diagrams/scope-gates.png`](../diagrams/scope-gates.png).
