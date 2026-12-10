# MISSION-005 — Supply-chain CI (SCA · SAST · SBOM · secret scan)

- **Story:** [1.5](../../../stories/1.5-supply-chain-ci.md) · **Mode:** Autonome · **Date:** 2026-12-09
- **Deliverables:** [execution](execution.md) · [decisions](decisions.md) · [tutorial](tutorial.md) · [exercises](exercises.md)
- **Concept (reused):** [supply-chain security](../../concepts/supply-chain-security.md)

## Objective
Automate the supply-chain controls so a vulnerable dependency, insecure code pattern, or
leaked secret is caught before merge — and ship an SBOM.

## Acceptance criteria (story 1.5) — met
- [x] **Pin deps + commit `uv.lock`**; CI uses `uv sync --locked`
- [x] **SCA** — `pip-audit` on the exported locked requirements (fail on known CVE)
- [x] **SAST** — `bandit -r src -ll` (fail on medium+)
- [x] **Secret scan** — `gitleaks` over repo + full history
- [x] **SBOM** — CycloneDX (`cyclonedx-py`), uploaded as a build artifact
- [x] Pin yente/OpenSanctions to a versioned compose image reference (`5.5.0`); digest/signature verification is not claimed
- [x] Container runs **non-root** with a **read-only filesystem** (deployment hardening, Story 3.4)
- [ ] Scan + **cosign-sign a published application image** — follow-up when a registry publish/release workflow exists
- [x] Security-sensitive changes require review; remediation targets recorded in [security-policy.md](../../../security-policy.md) §5

## Evidence
Local recon: **0 CVEs** (pip-audit), **0 issues** (bandit, 1727 LoC), SBOM about 220 KB. The
operator reported both GitHub jobs green and the SBOM artifact uploaded. See [execution](execution.md).

## Status
Complete for the implemented CI controls. Application image scanning/signing remains a release
workflow follow-up; branch-protection enforcement is a repository setting, not verified here.
