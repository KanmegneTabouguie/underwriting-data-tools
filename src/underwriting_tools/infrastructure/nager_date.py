from datetime import UTC, date, datetime

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError, UpstreamError
from underwriting_tools.domain.holidays import Holiday, Holidays, HolidaysInput

HOLIDAYS_URL = "https://date.nager.at/api/v3/PublicHolidays"
CACHE_TTL = 7 * 24 * 60 * 60


async def fetch_holidays(calendar: HolidaysInput, http: HttpPort) -> Holidays | ToolError:
    country = calendar.country.upper()
    try:
        response = await http.get(
            f"{HOLIDAYS_URL}/{calendar.year}/{country}",
            tool="list_public_holidays",
            upstream="Nager.Date",
            cache_namespace="holidays",
            public_cache_id=f"{calendar.year}:{country}",
            ttl=CACHE_TTL,
        )
    except UpstreamError as exc:
        if exc.status_code in {400, 404, 422}:
            return ToolError("holiday calendar unavailable for country or year", "not_found")
        return ToolError(str(exc), "upstream_error")
    if response.status_code == 204:
        return ToolError("holiday calendar unavailable for country or year", "not_found")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("invalid holiday list")
        items = []
        for row in rows:
            day = date.fromisoformat(row["date"])
            if day.year != calendar.year or row["countryCode"] != country:
                raise ValueError("unexpected holiday calendar")
            items.append(Holiday(date=day, local_name=row["localName"], name=row["name"]))
        return Holidays(
            items=items, fetched_at=response.extensions.get("fetched_at", datetime.now(UTC))
        )
    except (KeyError, TypeError, ValueError):
        return ToolError("invalid Nager.Date response", "upstream_error")
