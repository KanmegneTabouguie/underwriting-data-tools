from datetime import date as Date

from pydantic import ValidationError

from underwriting_tools.application.ports import HttpPort
from underwriting_tools.domain.errors import ToolError
from underwriting_tools.domain.fx import FxInput, FxResult
from underwriting_tools.infrastructure.frankfurter import convert


async def fx_convert(
    amount: float, from_ccy: str, to_ccy: str, date: Date | None = None, *, http: HttpPort
) -> FxResult | ToolError:
    """Convert an amount at the published rate and return its effective date."""
    try:
        request = FxInput(amount=amount, from_ccy=from_ccy, to_ccy=to_ccy, date=date)
    except ValidationError:
        return ToolError("invalid amount, currency code or date", "invalid_input")
    return await convert(request, http)
