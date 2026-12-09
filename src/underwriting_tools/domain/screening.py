from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

type EntityType = Literal["person", "company"]


class ScreenInput(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True, allow_inf_nan=False)
    name: str = Field(min_length=1, max_length=250)
    entity_type: EntityType
    birth_date: date | None = None
    country: str | None = Field(default=None, pattern=r"^[a-zA-Z]{2}$")
    threshold: float = Field(default=0.7, ge=0, le=1)


class Hit(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, serialize_by_alias=True)
    caption: str = Field(min_length=1)
    entity_schema: str = Field(alias="schema", min_length=1)
    match_score: float = Field(ge=0, le=1)
    topics: list[str]
    datasets: list[str] = Field(min_length=1)
    matched_fields: list[str]


class ScreenResult(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)
    decision: Literal["clear", "review"]
    hits: list[Hit]
    screened_at: datetime
    dataset_version: str
    source: Literal["OpenSanctions/yente"] = "OpenSanctions/yente"
