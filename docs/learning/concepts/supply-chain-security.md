# Concept — Software supply chain (what's in it, what protects it)

**Supply chain = everything that goes into building/shipping your software that you didn't
write, plus the pipeline that assembles it.** Attackers target it because it runs *before*
your code — a tampered dependency executes with your privileges.

## What's included (for an MCP / Python project)
| Layer | In this project |
|-------|-----------------|
| Direct dependencies | `httpx`, `pydantic`, `mcp`, `redis`, `opentelemetry-*` |
| **Transitive** dependencies | everything they pull in → full tree in **`uv.lock`** |
| Dev/build tools | `ruff`, `mypy`, `pytest`, `respx`, `uv` |
| Registry / source | **PyPI** (packages), later the container registry |
| Third-party MCP servers/services | **yente + OpenSanctions** (run, not written) |
| External data / models | **OpenSanctions dataset**, fixtures (provenance!) |
| Base images | `python:3.12-slim`, OpenSearch (later) |
| CI/CD | GitHub Actions workflows, the **third-party actions** they call, runners, CI secrets |

## Threats
Malicious/compromised dep · typosquatting · dependency confusion · hijacked maintainer ·
**rug-pull** MCP server · poisoned base image · compromised CI action · **data poisoning**.

## Controls (Story 1.5 / MCP-security baseline)
- **Pin + commit lockfile** (`uv.lock`) — integrity + reproducibility (ADR-0010)
- **SCA** `pip-audit`/Trivy/Dependabot — known CVEs
- **SAST** `bandit`/`semgrep` — your code
- **Secret scanning** `gitleaks`
- **SBOM** `syft`/CycloneDX — inventory of what ships
- **Provenance/signing** — cosign images; pin image **digests**; pin GitHub Actions to a **SHA**; verify the OpenSanctions/yente source
- **Verify third-party MCP servers** before install (rug-pull / tool-poisoning)

> Rule of thumb: *if an attacker could change it before your `main()` runs, it's supply chain.*

See also: [uv & pyproject](uv-and-pyproject.md) (lockfile), [security-policy.md](../../security-policy.md) §2, [threat-model.md](../../threat-model.md).
