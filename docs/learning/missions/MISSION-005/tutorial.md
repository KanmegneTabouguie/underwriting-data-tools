# MISSION-005 — Reproduction tutorial

Add supply-chain scanning to CI. ~15 min. Concept: [supply-chain security](../../concepts/supply-chain-security.md).

## Steps

1. **Recon locally first** (so CI isn't red on day one):
   ```bash
   uv export --format requirements-txt --no-emit-project -o reqs.txt
   uvx pip-audit -r reqs.txt            # SCA — dependency CVEs
   uvx bandit -r src -ll                # SAST — your code
   uvx --from cyclonedx-bom cyclonedx-py requirements reqs.txt -o sbom.cdx.json   # SBOM
   ```
   Fix/triage anything they find before wiring CI.

2. **Workflow** `.github/workflows/supply-chain.yml`, two jobs:
   - `deps-code-sbom`: checkout → setup-python → install uv → `uv sync --locked` →
     export reqs → `pip-audit` → `bandit -r src -ll` → CycloneDX SBOM → `upload-artifact`.
   - `secret-scan`: `checkout` with **`fetch-depth: 0`** → `gitleaks/gitleaks-action@v2`.

3. **Badge** in the README; push; `gh run watch <id> --exit-status`.

## Common mistakes & fixes
- **Red SCA** → a dependency has a CVE; bump it (`uv lock --upgrade-package <pkg>`) or document an accepted risk.
- **gitleaks finds a secret in history** → the secret is leaked *forever* in git; **rotate it**, then scrub history (BFG/filter-repo). Removing the file now isn't enough.
- **bandit false positive** → justify with `# nosec BXXX` inline (sparingly) or raise the severity gate.
- **SBOM step can't find the tool** → use `uvx --from cyclonedx-bom cyclonedx-py` (the package is `cyclonedx-bom`, the command is `cyclonedx-py`).

## Recovery
Delete the workflow; no state involved.
