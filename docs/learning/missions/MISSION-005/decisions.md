# MISSION-005 — Technical decisions

## D1 — Python-native scanners run via `uvx` (no extra install)
- **Chosen:** `uvx pip-audit`, `uvx bandit`, `uvx --from cyclonedx-bom cyclonedx-py`.
- **Why:** `uvx` runs a tool ephemerally from PyPI — no dev-dependency bloat, always-current
  advisory data for the scanners.
- **Alternative:** add them as dev deps / use Trivy for everything.
- **Trade-off:** scanner versions aren't pinned (fine — you *want* the latest CVE data).

## D2 — SCA against the exported **locked** requirements
- **Why:** scan exactly what will be installed (`uv.lock`), not a loose manifest → no drift.

## D3 — bandit `-ll` (fail on medium+), not all severities
- **Why:** low-severity bandit findings are often noise; gate on medium/high to keep signal.
- **Prefer stricter (`-l`)** when the code handles money/crypto/secrets directly.

## D4 — gitleaks via the official action with `fetch-depth: 0`
- **Why:** scans the **full git history**, not just the tip (a secret removed in a later commit
  still lives in history). Free for personal repos (no license).
- **Alternative:** pinned gitleaks binary — swap to it if an org license is ever required.

## D5 — Separate `supply-chain.yml` from `security.yml`
- **Why:** `security.yml` runs the **behavioural** security regression tests (story 3.5);
  supply-chain is about **dependencies/secrets/SBOM**. Separate concern, separate badge.

## D6 — Scan and sign application images at publish time
- **Chosen:** track Trivy scanning and cosign signing as a release-workflow follow-up.
- **Why:** the current CI builds no application image and publishes none to a registry, so there
  is no release artifact for a reproducible scan/sign/publish gate.
- **Boundary:** screening compose uses a versioned yente image reference; deployment hardening
  covers non-root and read-only runtime settings. Those do not substitute for signing our own image.
