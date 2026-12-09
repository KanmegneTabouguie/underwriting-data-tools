from datetime import UTC, datetime
from datetime import date as Date
from math import isfinite

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError, UpstreamError
from underwriting_tools.domain.fx import FxInput, FxResult

API_URL = "https://api.frankfurter.dev/v1"
# Frankfurter v1 /currencies. Identity conversions validate locally to avoid any I/O.
IDENTITY_CURRENCIES = frozenset(
    "AUD BRL CAD CHF CNY CZK DKK EUR GBP HKD HUF IDR ILS INR ISK JPY KRW MXN MYR "
    "NOK NZD PHP PLN RON SEK SGD THB TRY USD ZAR".split()
)


async def convert(request: FxInput, http: HttpPort) -> FxResult | ToolError:
    now = datetime.now(UTC)
    if request.date and request.date > now.date():
        return ToolError("exchange rate date is in the future", "invalid_input")
    if request.from_ccy == request.to_ccy:
        if request.from_ccy not in IDENTITY_CURRENCIES:
            return ToolError("unsupported currency", "invalid_input")
        return FxResult(
            amount_converted=request.amount,
            rate=1.0,
            from_ccy=request.from_ccy,
            to_ccy=request.to_ccy,
            date=request.date or now.date(),
            fetched_at=now,
        )

    day = request.date.isoformat() if request.date else "latest"
    try:
        response = await http.get(
            f"{API_URL}/{day}",
            {"base": request.from_ccy, "symbols": request.to_ccy},
            tool="fx_convert",
            upstream="Frankfurter",
            cache_namespace="fx",
            ttl=3600,
        )
    except UpstreamError as exc:
        if exc.status_code in {400, 404, 422}:
            return ToolError("rate unavailable for currency pair or date", "not_found")
        return ToolError(str(exc), "upstream_error")
    try:
        payload = response.json()
        if payload["base"] != request.from_ccy:
            raise ValueError("unexpected base")
        effective = Date.fromisoformat(payload["date"])
        if effective > (request.date or now.date()):
            raise ValueError("unexpected rate date")
        rates = payload["rates"]
        if not isinstance(rates, dict):
            raise ValueError("invalid rates")
        if request.to_ccy not in rates:
            return ToolError("rate unavailable for currency pair or date", "not_found")
        rate = rates[request.to_ccy]
        if type(rate) not in (int, float) or not isfinite(rate) or rate <= 0:
            raise ValueError("invalid rate")
        amount = request.amount * rate
        if not isfinite(amount):
            return ToolError("converted amount exceeds supported range", "invalid_input")
        return FxResult(
            amount_converted=amount,
            rate=rate,
            from_ccy=request.from_ccy,
            to_ccy=request.to_ccy,
            date=effective,
            fetched_at=response.extensions.get("fetched_at", now),
        )
    except (ValueError, KeyError, TypeError, OverflowError):
        return ToolError("invalid Frankfurter response", "upstream_error")
