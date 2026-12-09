"""Read daily reanalysis data from Open-Meteo's Historical Weather API."""

from datetime import UTC, date, datetime, timedelta
from math import isfinite

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError, UpstreamError
from underwriting_tools.domain.peril import PerilExposure, PerilInput

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY_METRICS = {
    "flood": ("precipitation_sum", "mm"),
    "storm": ("wind_gusts_10m_max", "km/h"),
    "heat": ("temperature_2m_max", "°C"),
}


async def fetch_exposure(
    location: PerilInput, end: date, http: HttpPort
) -> PerilExposure | ToolError:
    days = [(end - timedelta(days=offset)).isoformat() for offset in range(6, -1, -1)]
    metric, unit = DAILY_METRICS[location.peril]
    try:
        response = await http.get(
            ARCHIVE_URL,
            {
                "latitude": str(location.lat),
                "longitude": str(location.lon),
                "daily": metric,
                "start_date": days[0],
                "end_date": days[-1],
                "timezone": "GMT",
            },
            tool="get_peril_exposure",
            upstream="Open-Meteo",
            cache_namespace="peril",
            ttl=3600,
        )
    except UpstreamError as exc:
        return ToolError(str(exc), "upstream_error")
    try:
        payload = response.json()
        daily = payload["daily"]
        values = daily[metric]
        if daily["time"] != days or payload["daily_units"][metric] != unit:
            raise ValueError("unexpected dates or units")
        if not isinstance(values, list) or len(values) != len(days):
            raise ValueError("incomplete daily series")
        for value in values:
            if value is None:
                return ToolError("weather data unavailable for the full window", "not_found")
            if type(value) not in (int, float) or not isfinite(value):
                raise ValueError("invalid daily value")
        return PerilExposure(
            peril=location.peril,
            metric=metric,
            value=max(values),
            unit=unit,
            window=f"{days[0]}/{days[-1]}",
            fetched_at=response.extensions.get("fetched_at", datetime.now(UTC)),
        )
    except (ValueError, KeyError, TypeError, OverflowError):
        return ToolError("invalid Open-Meteo response", "upstream_error")
