# MISSION-005 — Execution log

## Local recon (do the scanners pass before wiring CI?) `[verified]`
```
uv export --format requirements-txt --no-emit-project -o reqs.txt
uvx pip-audit -r reqs.txt            # No known vulnerabilities found
uvx bandit -r src -ll                # No issues identified (1727 LoC)
uvx --from cyclonedx-bom cyclonedx-py requirements reqs.txt -o sbom.cdx.json   # 219,937 bytes
```
Running the scanners *before* adding them to CI avoids a red first run.

## Workflow `[verified]`
`.github/workflows/supply-chain.yml` — two jobs:
- **deps-code-sbom:** export locked reqs → `pip-audit` (SCA) → `bandit -ll` (SAST) →
  CycloneDX SBOM → upload-artifact.
- **secret-scan:** `actions/checkout` with `fetch-depth: 0` → `gitleaks/gitleaks-action@v2`.

## CI on GitHub `[operator-reported]`
The operator reported that `gh run watch --exit-status` completed with exit code 0: both jobs
passed, and the SBOM artifact was uploaded. The run ID was not recorded in this learning log.
Non-blocking annotations: `gitleaks-action@v2` and `upload-artifact@v4` target Node 20
(no Node-24 major released yet → nothing to bump).

## Rollback
Delete `supply-chain.yml`. No state involved.
