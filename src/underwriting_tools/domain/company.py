from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CompanyLookupInput(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True, extra="forbid")
    q: str = Field(min_length=1, max_length=200)


class CompanyResult(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, str_strip_whitespace=True)
    denomination: str = Field(min_length=1, max_length=512)
    siren: str = Field(pattern=r"^[0-9]{9}$")
    siret: str | None = Field(pattern=r"^[0-9]{14}$")
    naf: str | None
    status: Literal["active", "ceased"]
    address: str | None = Field(max_length=512)
    source: Literal["recherche-entreprises"] = "recherche-entreprises"
    fetched_at: datetime
