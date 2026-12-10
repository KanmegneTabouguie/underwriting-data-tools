"""Priority-1 token baseline for geocode / fx_convert / screen_entity.

Measures (tokenizer = tiktoken o200k_base — the GPT-4o/4.1 encoding used in our LiteLLM
stack; Claude's tokenizer differs by ~±10-20%, so treat as a proxy, not exact):
  - discovery cost  = the tool's INPUT JSON schema the host advertises
  - raw payload     = the upstream API response (reduced fixture; real payloads are larger)
  - minimized result= the tool's typed Result model (what the agent actually receives)

Run:  uv run --with tiktoken python bench/measure_tokens.py
"""

from __future__ import annotations

import json
import pathlib
from datetime import UTC
from datetime import date as Date
from datetime import datetime

import tiktoken

from underwriting_tools.domain.fx import FxInput, FxResult
from underwriting_tools.domain.geocode import GeocodeInput, GeocodeResult
from underwriting_tools.domain.screening import Hit, ScreenInput, ScreenResult

ENC = tiktoken.get_encoding("o200k_base")
FIX = pathlib.Path(__file__).resolve().parent.parent / "tests" / "fixtures"
NOW = datetime(2026, 12, 10, tzinfo=UTC)


def tk(s: str) -> int:
    return len(ENC.encode(s))


def schema_tk(model: type) -> int:
    return tk(json.dumps(model.model_json_schema()))


geo_raw = (FIX / "ban_elysee.json").read_text()
geo_out = GeocodeResult(
    label="55 Rue du Faubourg Saint-Honoré 75008 Paris",
    lat=48.8704,
    lon=2.3169,
    insee="75108",
    score=0.97,
    fetched_at=NOW,
).model_dump_json()

fx_raw = (FIX / "frankfurter_2024_01_02.json").read_text()
fx_out = FxResult(
    amount_converted=109.56,
    rate=1.0956,
    from_ccy="EUR",
    to_ccy="USD",
    date=Date(2024, 1, 2),
    fetched_at=NOW,
).model_dump_json()

scr_raw = (FIX / "screening.json").read_text()
scr_out = ScreenResult(
    decision="review",
    hits=[
        Hit.model_validate(
            {
                "caption": "Vladimir Putin",
                "schema": "Person",
                "match_score": 1.0,
                "topics": ["sanction"],
                "datasets": ["us_ofac_sdn"],
                "matched_fields": ["name", "birthDate"],
            }
        )
    ],
    screened_at=NOW,
    dataset_version="20261208125435-dtr",
).model_dump_json(by_alias=True)

ROWS = [
    ("geocode_address", GeocodeInput, geo_raw, geo_out),
    ("fx_convert", FxInput, fx_raw, fx_out),
    ("screen_entity", ScreenInput, scr_raw, scr_out),
]

lines = [
    "| tool | input-schema (discovery) | raw payload* | minimized result | result host-forwards (×2)** |",
    "|------|--------------------------|--------------|------------------|------------------------------|",
]
for name, inp, raw, out in ROWS:
    lines.append(
        f"| `{name}` | {schema_tk(inp)} | {tk(raw)} | {tk(out)} | {2 * tk(out)} |"
    )

note = (
    "\n\\* raw payloads are **reduced test fixtures** — real upstream responses are larger, so "
    "the raw→minimized reduction below is a *conservative floor*.\n"
    "\\*\\* the MCP host forwards a result as **both** `structured_content` and a text fallback → "
    "the model can receive the result **twice** unless the host is told otherwise (Priority 4).\n"
)
findings = (
    "\n## Findings\n"
    '- **The earlier "~30-token" claim was optimistic.** Measured minimized results are '
    "**60–87 tokens** (typed fields + provenance cost real tokens). Corrected.\n"
    "- **Minimization saves tokens only when the raw is verbose.** `screen_entity` 183→87 "
    "(−52%); `geocode` saves far more against the *real* BAN payload (666 B ≈ 2.3× the fixture). "
    "But `fx_convert` *grows* (37→60): Frankfurter's raw is already tiny, so the value there is "
    "**determinism + typing + provenance**, not token savings.\n"
    "- **Discovery is a real, recurring cost:** 103–213 tokens of input-schema **per tool** "
    "(~1k+ across 8 tools) before any call — keep schemas/descriptions tight.\n"
    "- **Biggest avoidable waste: the host forwards the result twice** (`structured_content` + "
    "text fallback) → ~2× result tokens. Priority 4 = forward one representation.\n"
)
report = "# Token baseline (tiktoken o200k_base — proxy)\n\n" + "\n".join(lines) + "\n" + note + findings
print(report)
(pathlib.Path(__file__).resolve().parent / "TOKENS.md").write_text(report)
