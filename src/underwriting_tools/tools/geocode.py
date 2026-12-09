from pydantic import ValidationError

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.geocode import GeocodeInput, GeocodeResult
from underwriting_tools.infrastructure.ban import lookup_address


async def geocode_address(
    query: str, postcode: str | None = None, *, http: HttpPort
) -> GeocodeResult | ToolError:
    try:
        address = GeocodeInput(query=query, postcode=postcode)
    except ValidationError:
        return ToolError("invalid address query or postcode", "invalid_input")
    return await lookup_address(address, http)
