# Progress tracker

Levels change **only** when evidence justifies it (a passed exercise/assessment), not by
reading a solution.

| Skill | Level | Evidence |
|-------|-------|----------|
| Python packaging (uv, pyproject, src-layout) | Exposed | Saw MISSION-001 built; **not yet** self-reproduced |
| Strict tooling (ruff, mypy --strict, pytest) | Exposed | Ran green in MISSION-001; **not yet** set up from scratch alone |
| Hexagonal/secure-layered structure | Exposed | Scaffolded; ports (`Cache`) + adapters (`RedisCache`) started in MISSION-002 |
| Best-effort deps / graceful degradation | Exposed | Built + runtime-proven in MISSION-002; **not yet** self-reproduced |
| OpenTelemetry (OTLP, env-driven) | Exposed | Wired in MISSION-002; **not yet** inspected a live trace |
| CI (GitHub Actions, reproducible gates) | Exposed | Built + green on GitHub in MISSION-004; **not yet** authored a workflow unaided |
| Supply-chain security (SCA/SAST/SBOM/secret scan) | Exposed | Wired + green in MISSION-005; **not yet** triaged a real finding |

**Next proof point:** complete the [MISSION-001](missions/MISSION-001/exercises.md) and
[MISSION-002](missions/MISSION-002/exercises.md) Beginner exercises in a throwaway folder to
move "Exposed → Practised".
