# Learning — underwriting-tools (Project #1)

Execution-as-teaching knowledge base. Each mission builds something real **and** leaves
docs so you can reproduce, explain and extend it without an agent.

## Missions
| ID | Title | Story | Status |
|----|-------|-------|--------|
| [MISSION-001](missions/MISSION-001/mission.md) | Scaffold the Python package + tooling baseline | 1.1 | ✅ done (tests green) |
| [MISSION-002](missions/MISSION-002/mission.md) | shared-infra onboarding — Redis cache + OTel telemetry | 1.2 | ✅ done (7 tests green) |
| [MISSION-003](missions/MISSION-003/mission.md) | Resilient upstream reads (HTTP client + breaker) | 3.2 | ✅ done |
| [MISSION-004](missions/MISSION-004/mission.md) | CI pipeline (GitHub Actions) | 1.3 | ✅ done (CI green on GitHub) |
| [MISSION-005](missions/MISSION-005/mission.md) | Supply-chain CI — SCA · SAST · SBOM · secret scan | 1.5 | ✅ done (green on GitHub) |
| [MISSION-006](missions/MISSION-006/mission.md) | Golden-fixture eval gate (project closer) | 3.3 | ✅ done (98 tests green) |
| [MISSION-007](missions/MISSION-007/mission.md) | Authorization seam (RBAC/ABAC-ready) | authz | ✅ done (102 tests green) |
| [MISSION-008](missions/MISSION-008/mission.md) | Token baseline (agent-ready, Priority 1) | plan | ✅ done (measured) |
| [MISSION-009](missions/MISSION-009/mission.md) | One result representation + field descriptions (Priority 4) | plan | ✅ done (106 tests) |

## Concepts (write-once, reused across missions)
- [uv & pyproject](concepts/uv-and-pyproject.md) — dependency & env management
- [src-layout & strict tooling](concepts/src-layout-and-strict-tooling.md) — ruff · mypy · pytest · packaging
- [supply-chain security](concepts/supply-chain-security.md) — deps · lockfile · SCA/SAST · SBOM · provenance
- [graceful degradation](concepts/graceful-degradation.md) — best-effort dependencies (cache/telemetry)
- [OpenTelemetry basics](concepts/opentelemetry-basics.md) — OTLP · resource attrs · env-driven
- [CI with GitHub Actions](concepts/ci-github-actions.md) — workflows · jobs · reproducible gates
- [RBAC / ABAC & the authz seam](concepts/rbac-abac-authz-seam.md) — authN vs authZ · scopes · boundary

## Progress
See [progress.md](progress.md).
