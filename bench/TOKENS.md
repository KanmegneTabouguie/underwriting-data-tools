# Token baseline (tiktoken o200k_base — proxy)

| tool | input-schema (discovery) | raw payload* | minimized result | result host-forwards (×2)** |
|------|--------------------------|--------------|------------------|------------------------------|
| `geocode_address` | 103 | 94 | 66 | 132 |
| `fx_convert` | 183 | 37 | 60 | 120 |
| `screen_entity` | 213 | 183 | 87 | 174 |

\* raw payloads are **reduced test fixtures** — real upstream responses are larger, so the raw→minimized reduction below is a *conservative floor*.
\*\* the MCP host forwards a result as **both** `structured_content` and a text fallback → the model can receive the result **twice** unless the host is told otherwise (Priority 4).

## Findings
- **The earlier "~30-token" claim was optimistic.** Measured minimized results are **60–87 tokens** (typed fields + provenance cost real tokens). Corrected.
- **Minimization saves tokens only when the raw is verbose.** `screen_entity` 183→87 (−52%); `geocode` saves far more against the *real* BAN payload (666 B ≈ 2.3× the fixture). But `fx_convert` *grows* (37→60): Frankfurter's raw is already tiny, so the value there is **determinism + typing + provenance**, not token savings.
- **Discovery is a real, recurring cost:** 103–213 tokens of input-schema **per tool** (~1k+ across 8 tools) before any call — keep schemas/descriptions tight.
- **Biggest avoidable waste: the host forwards the result twice** (`structured_content` + text fallback) → ~2× result tokens. Priority 4 = forward one representation.
