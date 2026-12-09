# Learning — underwriting-tools (Project #1)

Execution-as-teaching knowledge base. Each mission builds something real **and** leaves
docs so you can reproduce, explain and extend it without an agent.

## Missions
| ID | Title | Story | Status |
|----|-------|-------|--------|
| [MISSION-001](missions/MISSION-001/mission.md) | Scaffold the Python package + tooling baseline | 1.1 | ✅ done (tests green) |
| [MISSION-002](missions/MISSION-002/mission.md) | shared-infra onboarding — Redis cache + OTel telemetry | 1.2 | ✅ done (7 tests green) |

## Concepts (write-once, reused across missions)
- [uv & pyproject](concepts/uv-and-pyproject.md) — dependency & env management
- [src-layout & strict tooling](concepts/src-layout-and-strict-tooling.md) — ruff · mypy · pytest · packaging
- [supply-chain security](concepts/supply-chain-security.md) — deps · lockfile · SCA/SAST · SBOM · provenance
- [graceful degradation](concepts/graceful-degradation.md) — best-effort dependencies (cache/telemetry)
- [OpenTelemetry basics](concepts/opentelemetry-basics.md) — OTLP · resource attrs · env-driven

## Progress
See [progress.md](progress.md).
