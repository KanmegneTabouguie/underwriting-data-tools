"""Resolve a legal entity and its reported accounting parents in GLEIF."""

import re
from datetime import UTC, datetime

import httpx
from pydantic import BaseModel, ConfigDict

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError, UpstreamError
from underwriting_tools.domain.lei import LEI_PATTERN, LeiCode, LeiResult

RECORDS = "https://api.gleif.org/api/v1/lei-records"


class LegalAddress(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True)
    addressLines: list[str]
    city: str
    region: str | None = None
    postalCode: str | None = None
    country: str


class RecordId(BaseModel):
    model_config = ConfigDict(strict=True)
    id: LeiCode


class Relationship(BaseModel):
    data: RecordId | None = None


async def _get(http: HttpPort, url: str, params: dict[str, str] | None = None) -> httpx.Response:
    return await http.get(
        url, params, tool="lookup_lei", upstream="GLEIF", cache_namespace="lei", ttl=300
    )


async def _parent(http: HttpPort, lei: str, relations: dict[str, object], kind: str) -> str | None:
    if kind in relations:
        link = Relationship.model_validate(relations[kind])
        if "data" in link.model_fields_set:
            return link.data.id if link.data else None
    elif f"{kind}-reporting-exception" in relations:
        return None
    # Link-only records require another GET. Build the route on the fixed GLEIF host.
    try:
        response = await _get(http, f"{RECORDS}/{lei}/{kind}")
    except UpstreamError as exc:
        if exc.status_code == 404:
            return None
        raise
    data = response.json()["data"]
    return RecordId.model_validate(data).id if data is not None else None


async def resolve_lei(query: str, http: HttpPort) -> LeiResult | ToolError:
    code = query.upper()
    exact = re.fullmatch(LEI_PATTERN, code) is not None
    try:
        if exact:
            response = await _get(http, f"{RECORDS}/{code}")
        else:
            response = await _get(
                http, RECORDS, {"filter[entity.legalName]": query, "page[size]": "1"}
            )
    except UpstreamError as exc:
        if exc.status_code == 404:
            return ToolError("no matching LEI", "not_found")
        return ToolError(str(exc), "upstream_error")
    try:
        data = response.json()["data"]
        if not exact:
            if not isinstance(data, list):
                raise ValueError("invalid search results")
            if not data:
                return ToolError("no matching LEI", "not_found")
            data = data[0]
        lei = RecordId.model_validate(data).id
        if exact and lei != code:
            return ToolError("no matching LEI", "not_found")
        attrs = data["attributes"]
        if attrs["lei"] != lei:
            raise ValueError("inconsistent LEI")
        entity = attrs["entity"]
        address = LegalAddress.model_validate(entity["legalAddress"])
        parts = [
            *address.addressLines,
            address.city,
            address.region,
            address.postalCode,
            address.country,
        ]
        relations = data.get("relationships", {})
        if not isinstance(relations, dict):
            raise ValueError("invalid relationships")
        return LeiResult(
            lei=lei,
            legal_name=entity["legalName"]["name"],
            legal_address=", ".join(part for part in parts if part),
            status=entity["status"],
            registration_status=attrs["registration"]["status"],
            parent_lei=await _parent(http, lei, relations, "direct-parent"),
            ultimate_parent_lei=await _parent(http, lei, relations, "ultimate-parent"),
            fetched_at=response.extensions.get("fetched_at", datetime.now(UTC)),
        )
    except UpstreamError as exc:
        return ToolError(str(exc), "upstream_error")
    except (ValueError, KeyError, TypeError):
        return ToolError("invalid GLEIF response", "upstream_error")
