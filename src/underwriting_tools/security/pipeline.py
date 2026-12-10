"""Security boundary for the local stdio server."""

import asyncio
import hashlib
import json
import os
import sys
import time
from collections import deque
from datetime import UTC, datetime
from typing import Any

import httpx
from mcp import types
from mcp.server.context import CallNext, HandlerResult, ServerRequestContext
from pydantic import BaseModel, ValidationError

from underwriting_tools.security.authz import Authorizer, ScopeAuthorizer, stdio_principal

PUBLIC_HOSTS = frozenset(
    {
        "data.geopf.fr",
        "recherche-entreprises.api.gouv.fr",
        "archive-api.open-meteo.com",
        "api.frankfurter.dev",
        "date.nager.at",
        "api.gleif.org",
    }
)


async def check_public_destination(request: httpx.Request) -> None:
    url = request.url
    if (
        url.scheme != "https"
        or url.host not in PUBLIC_HOSTS
        or url.port is not None
        or url.userinfo
    ):
        raise httpx.RequestError("destination denied", request=request)


TOOL_SCOPES = {
    "geocode_address": "riskdata:read",
    "lookup_company": "riskdata:read",
    "get_peril_exposure": "riskdata:read",
    "fx_convert": "riskdata:read",
    "list_public_holidays": "riskdata:read",
    "lookup_lei": "riskdata:read",
    "screen_entity": "screening:read",
    "screen_adverse_media": "screening:read",
}


class Denied(Exception):
    pass


def error(code: str) -> types.CallToolResult:
    return types.CallToolResult(is_error=True, content=[types.TextContent(type="text", text=code)])


class SecurityPipeline:
    def __init__(self) -> None:
        self.models: dict[str, tuple[type[BaseModel], type[BaseModel]]] = {}
        self.authorizer: Authorizer = ScopeAuthorizer()
        # Priority 4: which result representation the server forwards.
        # "both" (default, host-compat) sends structured_content AND a text fallback;
        # "structured"/"text" send a single channel (~halves result tokens).
        self.channel = os.getenv("UNDERWRITING_RESULT_CHANNEL", "both")
        # One stdio server process represents one local execution-context principal.
        self.recent: deque[float] = deque()
        self.active = 0

    def admit(self, now: float) -> None:
        while self.recent and self.recent[0] <= now - 60:
            self.recent.popleft()
        if self.active >= 5 or len(self.recent) >= 60:
            raise Denied("rate_limited")
        self.recent.append(now)
        self.active += 1

    def render(self, obj: Any, text: str) -> types.CallToolResult:
        """Forward one useful representation per `self.channel` (Priority 4)."""
        if self.channel == "structured":
            return types.CallToolResult(structured_content=obj, content=[])
        if self.channel == "text":
            return types.CallToolResult(content=[types.TextContent(type="text", text=text)])
        return types.CallToolResult(
            structured_content=obj,
            content=[types.TextContent(type="text", text=text)],
        )

    async def __call__(
        self, ctx: ServerRequestContext[Any, Any], call_next: CallNext
    ) -> HandlerResult:
        if ctx.method != "tools/call":
            return await call_next(ctx)
        started = time.monotonic()
        principal = "unknown"
        tool = "unregistered"
        digest = None
        decision, outcome = "deny", "security_error"
        admitted = False
        try:
            caller = stdio_principal()
            principal = caller.subject
            params = ctx.params or {}
            name = params.get("name")
            args = params.get("arguments", {})
            raw = json.dumps(args, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
            digest = hashlib.sha256(raw).hexdigest()
            if not isinstance(name, str) or name not in self.models or name not in TOOL_SCOPES:
                raise Denied("permission_denied")
            tool = name
            if ctx.request is not None:
                raise Denied("permission_denied")
            # One authorization decision (ADR-0011): the Principal carries its allowed tools
            # (from UNDERWRITING_ALLOWED_TOOLS) + scopes; the authorizer checks both. On stdio
            # this is permissive; a real OIDC principal at #21 carries a subset and gets denied.
            if not self.authorizer.authorize(caller, name, TOOL_SCOPES[name]):
                raise Denied("permission_denied")
            inputs, output = self.models[name]
            if len(raw) > 16384 or not isinstance(args, dict):
                raise Denied("invalid_input")
            try:
                inputs.model_validate_json(raw, strict=True, extra="forbid")
            except ValidationError:
                raise Denied("invalid_input") from None
            # Free-text lookup fields describe entities or addresses, never destinations.
            if any(
                isinstance(value, str) and value.strip().lower().startswith(("http://", "https://"))
                for value in args.values()
            ):
                raise Denied("invalid_input")
            if name == "screen_entity" and os.getenv("SCREENING_ENABLED", "").lower() != "true":
                raise Denied("screening_disabled: screening disabled — opt-in profile (ADR-0002)")
            self.admit(started)
            admitted = True
            decision = "allow"
            async with asyncio.timeout(5):
                result = await call_next(ctx)
            if isinstance(result, dict):
                result = types.CallToolResult.model_validate(result)
            if not isinstance(result, types.CallToolResult):
                raise Denied("invalid_output")
            if result.is_error:
                outcome = "tool_error"
                return result
            if result.structured_content is None:
                raise Denied("invalid_output")
            # Rebuild both MCP output channels from the declared result fields.
            filtered = output.model_validate_json(json.dumps(result.structured_content))
            text = filtered.model_dump_json(by_alias=True)
            if len(text.encode()) > 1024 * 1024:
                raise Denied("response_too_large")
            outcome = "success"
            return self.render(json.loads(text), text)
        except Denied as exc:
            decision, outcome = "deny", str(exc)
            return error(outcome)
        except TimeoutError:
            outcome = "timeout"
            return error(outcome)
        except Exception:
            decision, outcome = "deny", "security_error"
            return error(outcome)
        finally:
            if admitted:
                self.active -= 1
            print(
                json.dumps(
                    {
                        "principal": principal,
                        "tool": tool,
                        "args_hash": digest,
                        "decision": decision,
                        "outcome": outcome,
                        "latency_ms": (time.monotonic() - started) * 1000,
                        "timestamp": datetime.now(UTC).isoformat(),
                    }
                ),
                file=sys.stderr,
                flush=True,
            )
