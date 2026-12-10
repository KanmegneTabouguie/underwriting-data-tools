"""MCP transport and dependency wiring for the underwriting tools."""

import inspect
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Literal

import httpx
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError as MCPToolError
from pydantic import BaseModel

from underwriting_tools import __version__
from underwriting_tools.application.ports import Cache
from underwriting_tools.domain.adverse_media import AdverseMediaInput, AdverseMediaResult
from underwriting_tools.domain.company import CompanyLookupInput, CompanyResult
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.fx import FxInput, FxResult
from underwriting_tools.domain.geocode import GeocodeInput, GeocodeResult
from underwriting_tools.domain.holidays import Holidays, HolidaysInput
from underwriting_tools.domain.lei import LeiInput, LeiResult
from underwriting_tools.domain.peril import PerilExposure, PerilInput
from underwriting_tools.domain.screening import ScreenInput, ScreenResult
from underwriting_tools.infrastructure.cache import build_cache
from underwriting_tools.infrastructure.http_client import ResilientHttpClient
from underwriting_tools.security.pipeline import SecurityPipeline, check_public_destination
from underwriting_tools.tools.adverse_media import screen_adverse_media
from underwriting_tools.tools.company import lookup_company
from underwriting_tools.tools.fx import fx_convert
from underwriting_tools.tools.geocode import geocode_address
from underwriting_tools.tools.holidays import list_public_holidays
from underwriting_tools.tools.lei import lookup_lei
from underwriting_tools.tools.peril import get_peril_exposure
from underwriting_tools.tools.screening import screen_entity


@dataclass
class Services:
    http: ResilientHttpClient
    cache: Cache


@asynccontextmanager
async def lifespan(server: MCPServer[Services]) -> AsyncIterator[Services]:
    cache = build_cache(os.getenv("REDIS_URL"))
    async with httpx.AsyncClient(
        trust_env=False, event_hooks={"request": [check_public_destination]}
    ) as client:
        yield Services(ResilientHttpClient(client, cache), cache)


def build_server() -> MCPServer[Services]:
    pipeline = SecurityPipeline()
    server = MCPServer[Services](
        "underwriting-tools", version=__version__, lifespan=lifespan, middleware=[pipeline]
    )

    def register(
        tool: Callable[..., Awaitable[BaseModel | ToolError]],
        inputs: type[BaseModel],
        output: type[BaseModel],
        description: str,
        dependency: Literal["http", "cache"] = "http",
    ) -> None:
        pipeline.models[tool.__name__] = (inputs, output)

        async def invoke(ctx: Context[Services, Any], **arguments: Any) -> BaseModel:
            services = ctx.request_context.lifespan_context
            result = await tool(**arguments, **{dependency: getattr(services, dependency)})
            if isinstance(result, ToolError):
                raise MCPToolError(f"{result.code}: {result.message}")
            return result

        # SDK discovery inspects the callable. Publish the domain model's field
        # constraints and defaults while keeping service dependencies off the wire.
        parameters = [inspect.signature(invoke).parameters["ctx"]]
        for name, field in inputs.model_fields.items():
            parameters.append(
                inspect.Parameter(
                    name,
                    inspect.Parameter.KEYWORD_ONLY,
                    annotation=field.rebuild_annotation(),
                    default=inspect.Parameter.empty if field.is_required() else field.default,
                )
            )
        invoke.__name__ = tool.__name__
        invoke.__signature__ = inspect.Signature(parameters, return_annotation=output)  # type: ignore[attr-defined]
        server.add_tool(invoke, name=tool.__name__, description=description, structured_output=True)

    register(
        geocode_address,
        GeocodeInput,
        GeocodeResult,
        "Geocode a French address (BAN): returns the normalized label, lat/lon, the 5-digit "
        "INSEE commune code, and a 0-1 match score (higher = better).",
    )
    register(
        lookup_company,
        CompanyLookupInput,
        CompanyResult,
        "Find a French company by name, SIREN, or SIRET.",
    )
    register(
        get_peril_exposure,
        PerilInput,
        PerilExposure,
        "Summarize recent flood, storm, or heat indicators for a location.",
    )
    register(
        fx_convert,
        FxInput,
        FxResult,
        "Convert an amount at the latest or a historical rate (Frankfurter): returns "
        "amount_converted, the rate used, and its effective date.",
    )
    register(list_public_holidays, HolidaysInput, Holidays, "List holidays for a country and year.")
    register(
        screen_entity,
        ScreenInput,
        ScreenResult,
        "Screen a person or company against local sanctions/PEP lists (OpenSanctions): returns "
        "decision=review|clear and hits (match_score 0-1, source datasets, matched_fields) for "
        "human review — never an automated decision.",
        "cache",
    )
    register(
        lookup_lei,
        LeiInput,
        LeiResult,
        "Resolve an LEI or company name and its reported parent entities.",
    )
    register(
        screen_adverse_media,
        AdverseMediaInput,
        AdverseMediaResult,
        "Find adverse news signals for human review in the local GDELT index.",
        "cache",
    )
    return server
