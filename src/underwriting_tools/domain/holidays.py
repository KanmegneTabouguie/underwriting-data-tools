from datetime import date as Date
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HolidaysInput(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True, extra="forbid")
    year: int = Field(ge=1, le=9999)
    country: str = Field(pattern=r"^[a-zA-Z]{2}$")


class Holiday(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, str_strip_whitespace=True)
    date: Date
    local_name: str = Field(min_length=1)
    name: str = Field(min_length=1)


class Holidays(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)
    items: list[Holiday]
    source: Literal["Nager.Date"] = "Nager.Date"
    fetched_at: datetime
