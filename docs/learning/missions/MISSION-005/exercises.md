# MISSION-005 — Exercises

Throwaway branch. Solutions at the end.

## Beginner — run the three scanners
On any Python project: `uvx pip-audit -r <reqs>`, `uvx bandit -r src`, and generate a
CycloneDX SBOM. **Acceptance:** you can state what each one checks and read its output.

## Intermediate — make SCA fail, then fix
Pin a dependency to a known-vulnerable old version (e.g. an old `requests`), export, run
`pip-audit`. **Acceptance:** it reports the CVE (exit non-zero); upgrading clears it.

## Advanced — secrets live in history
Commit a fake secret (`API_KEY=sk-test-123`) in one commit, then delete it in the next.
Run `gitleaks detect` (or the action with `fetch-depth: 0`). **Acceptance:** gitleaks **still
finds it** (it's in history) — and you can explain why "just delete the file" is insufficient
(rotate + scrub history).

---

## Solutions
- **Beginner:** see the [tutorial](tutorial.md) commands.
- **Intermediate:** `uv add 'requests==2.19.0'` → `pip-audit` flags CVEs → `uv lock --upgrade-package requests`.
- **Advanced:** gitleaks scans all reachable commits, so a secret removed at the tip is still
  in a parent commit's blob → it remains compromised until rotated and history is rewritten.
