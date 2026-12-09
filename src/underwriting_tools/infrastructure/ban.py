"""Resolve a French address using the BAN address index on the Géoplateforme."""

from datetime import UTC, datetime

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError, UpstreamError
from underwriting_tools.domain.geocode import GeocodeInput, GeocodeResult

BAN_URL = "https://data.geopf.fr/geocodage/search"


async def lookup_address(address: GeocodeInput, http: HttpPort) -> GeocodeResult | ToolError:
    params = {"q": address.query, "index": "address", "limit": "1"}
    if address.postcode:
        params["postcode"] = address.postcode
    try:
        response = await http.get(
            BAN_URL,
            params,
            tool="geocode_address",
            upstream="BAN",
            cache_namespace="geocode",
            ttl=300,
        )
    except UpstreamError as exc:
        return ToolError(str(exc), "upstream_error")
    try:
        features = response.json()["features"]
        if not isinstance(features, list):
            raise ValueError("invalid features")
        if not features:
            return ToolError("no match for address", "not_found")
        feature = features[0]
        geometry = feature["geometry"]
        if geometry["type"] != "Point" or not isinstance(geometry["coordinates"], list):
            raise ValueError("invalid point")
        lon, lat = geometry["coordinates"]
        props = feature["properties"]
        return GeocodeResult(
            label=props["label"],
            lon=lon,
            lat=lat,
            insee=props["citycode"],
            score=props["score"],
            fetched_at=response.extensions.get("fetched_at", datetime.now(UTC)),
        )
    except (ValueError, KeyError, TypeError):
        return ToolError("invalid BAN response", "upstream_error")
