# MISSION-006 — Golden-fixture eval gate (project closer)

- **Story:** [3.3](../../../stories/3.3-golden-fixtures-eval-gate.md) · **Mode:** Autonome · **Date:** 2026-12-10
- **Deliverables:** [execution](execution.md)

## Objective
Confirm and document the project's quality gate: **deterministic golden-fixture contract
tests** per tool, gated in CI. This is the story that closes Project #1.

## Acceptance criteria (story 3.3)
- [x] `tests/fixtures/` holds recorded real upstream responses (BAN, Renault, Frankfurter, GLEIF, Open-Meteo, holidays, screening)
- [x] One contract test per tool asserting schema + known-value accuracy (`tests/test_*.py`) — **98 pass, no live network**
- [x] README **Evaluation** section documents the gate
- [x] CI green incl. **security** + **supply-chain** gates
- [x] Project #1 ticked done in the roadmap

## Evidence
See [execution](execution.md). The per-tool tools + fixtures were implemented across earlier
sessions; this mission verifies the eval gate holds end-to-end and documents it.

## Status
Complete. The only remaining Project-#1 item is **branch-protection enforcement** (story 3.5 —
a repository setting), not a code/eval gap.
