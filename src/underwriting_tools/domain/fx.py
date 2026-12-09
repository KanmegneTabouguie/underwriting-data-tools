from datetime import date as Date
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Currency = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_upper=True, min_length=3, max_length=3, pattern=r"^[a-zA-Z]{3}$"
    ),
]


class FxInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)
    amount: float
    from_ccy: Currency
    to_ccy: Currency
    date: Date | None = None


class FxResult(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, allow_inf_nan=False)
    amount_converted: float
    rate: float = Field(gt=0)
    from_ccy: Currency
    to_ccy: Currency
    date: Date
    source: Literal["Frankfurter"] = "Frankfurter"
    fetched_at: datetime
