from datetime import UTC, datetime, timedelta

from pydantic import ValidationError

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.peril import Peril, PerilExposure, PerilInput
from underwriting_tools.infrastructure.open_meteo import fetch_exposure


async def get_peril_exposure(
    lat: float, lon: float, peril: Peril, *, http: HttpPort
) -> PerilExposure | ToolError:
    """Summarize recent weather as a rough exposure indicator."""
    try:
        location = PerilInput(lat=lat, lon=lon, peril=peril)
    except ValidationError:
        return ToolError("invalid coordinates or peril", "invalid_input")
    # Leave six days for the archive to publish complete UTC days.
    end = datetime.now(UTC).date() - timedelta(days=6)
    return await fetch_exposure(location, end, http)
