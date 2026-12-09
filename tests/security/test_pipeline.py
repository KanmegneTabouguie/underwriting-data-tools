import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
import respx
from mcp import Client, types

from underwriting_tools.domain.fx import FxInput, FxResult
from underwriting_tools.mcp_server.server import build_server
from underwriting_tools.security.pipeline import SecurityPipeline, check_public_destination


def test_authorization_and_private_audit(monkeypatch, capsys):
    monkeypatch.setenv("UNDERWRITING_ALLOWED_TOOLS", "fx_convert")
    monkeypatch.delenv("REDIS_URL", raising=False)

    async def run():
        with respx.mock() as upstream:
            async with Client(build_server()) as client:
                for tool, args, expected in [
                    ("geocode_address", {"query": "private address"}, "permission_denied"),
                    ("unregistered", {}, "permission_denied"),
                    (
                        "fx_convert",
                        {"amount": "3", "from_ccy": "EUR", "to_ccy": "USD"},
                        "invalid_input",
                    ),
                    (
                        "fx_convert",
                        {"amount": 3, "from_ccy": "EUR", "to_ccy": "USD", "extra": True},
                        "invalid_input",
                    ),
                    ("fx_convert", {"amount": 3, "from_ccy": "EUR", "to_ccy": "EUR"}, None),
                ]:
                    result = await client.call_tool(tool, args)
                    assert result.is_error == bool(expected)
                    if expected:
                        assert expected in result.content[0].text
            assert not upstream.calls

    asyncio.run(run())
    stderr = capsys.readouterr().err
    assert "private address" not in stderr
    audit = [json.loads(line) for line in stderr.splitlines() if line.startswith('{"principal"')]
    assert [a["decision"] for a in audit] == ["deny"] * 4 + ["allow"]
    assert all(len(a["args_hash"]) == 64 and a["latency_ms"] >= 0 for a in audit)


def test_failed_check_and_limits(monkeypatch, capsys):
    pipe = SecurityPipeline()
    pipe.models["fx_convert"] = (FxInput, FxResult)
    ctx = SimpleNamespace(
        method="tools/call",
        request=None,
        params={
            "name": "fx_convert",
            "arguments": {"amount": 1, "from_ccy": "EUR", "to_ccy": "EUR"},
        },
    )
    handler = AsyncMock()

    def fail(_):
        raise RuntimeError("internal detail")

    with monkeypatch.context() as m:
        m.setattr(pipe, "admit", fail)
        assert asyncio.run(pipe(ctx, handler)).content[0].text == "security_error"
    pipe.active = 5
    assert asyncio.run(pipe(ctx, handler)).content[0].text == "rate_limited"
    pipe.active = 0
    import time

    pipe.recent.extend([time.monotonic()] * 60)
    assert asyncio.run(pipe(ctx, handler)).content[0].text == "rate_limited"
    handler.assert_not_awaited()
    audit = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    assert [(a["decision"], a["outcome"]) for a in audit] == [
        ("deny", "security_error"),
        ("deny", "rate_limited"),
        ("deny", "rate_limited"),
    ]


def test_filter_both_output_channels():
    pipe = SecurityPipeline()
    pipe.models["fx_convert"] = (FxInput, FxResult)
    args = {"amount": 5, "from_ccy": "EUR", "to_ccy": "EUR"}
    ctx = SimpleNamespace(
        method="tools/call", request=None, params={"name": "fx_convert", "arguments": args}
    )
    payload = {
        "amount_converted": 5,
        "rate": 1,
        "from_ccy": "EUR",
        "to_ccy": "EUR",
        "date": "2024-01-02",
        "fetched_at": "2024-01-02T00:00:00Z",
        "private_field": "private value",
    }
    result = asyncio.run(
        pipe(
            ctx,
            AsyncMock(
                return_value=types.CallToolResult(
                    structured_content=payload,
                    content=[types.TextContent(type="text", text="private value")],
                )
            ),
        )
    )
    assert not result.is_error and "private" not in result.model_dump_json()


@pytest.mark.parametrize(
    "url",
    [
        "http://api.gleif.org",
        "https://api.gleif.org:444/",
        "https://unlisted.example",
        "https://someone@api.gleif.org",
    ],
)
def test_public_destination_denied(url):
    with pytest.raises(httpx.RequestError):
        asyncio.run(check_public_destination(httpx.Request("GET", url)))
