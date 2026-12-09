from pydantic import ValidationError

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.holidays import Holidays, HolidaysInput
from underwriting_tools.infrastructure.nager_date import fetch_holidays


async def list_public_holidays(year: int, country: str, *, http: HttpPort) -> Holidays | ToolError:
    """Return Nager.Date calendar entries for a country and year, including regional holidays."""
    try:
        calendar = HolidaysInput(year=year, country=country)
    except ValidationError:
        return ToolError("invalid year or two-letter country code", "invalid_input")
    return await fetch_holidays(calendar, http)
