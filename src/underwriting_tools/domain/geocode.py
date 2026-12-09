from datetime import datetime
from typing import Literal
from unicodedata import category

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GeocodeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", strict=True)
    query: str = Field(min_length=3, max_length=200)
    postcode: str | None = Field(default=None, pattern=r"^[0-9]{5}$")


class GeocodeResult(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, str_strip_whitespace=True)
    label: str = Field(min_length=1, max_length=256)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    insee: str = Field(pattern=r"^(?:[0-9]{5}|2[AB][0-9]{3})$")
    score: float = Field(ge=0, le=1)
    source: Literal["BAN"] = "BAN"
    fetched_at: datetime

    @field_validator("label")
    @classmethod
    def validate_label(cls, value: str) -> str:
        # Keep Unicode category validation on the server for JSON Schema clients.
        for char in value:
            kind = category(char)
            if kind[0] not in "LMN" and kind != "Zs" and char not in ".,'’()/-":
                raise ValueError("invalid address label")
        return value
