from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

LEI_PATTERN = r"^[A-Z0-9]{18}[0-9]{2}$"
LeiCode = Annotated[str, Field(pattern=LEI_PATTERN)]


class LeiInput(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True, extra="forbid")
    q: str = Field(min_length=1, max_length=250)


class LeiResult(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True, frozen=True)
    lei: LeiCode
    legal_name: str = Field(min_length=1)
    legal_address: str = Field(min_length=1)
    status: str = Field(min_length=1)
    registration_status: str = Field(min_length=1)
    parent_lei: LeiCode | None
    ultimate_parent_lei: LeiCode | None
    source: Literal["GLEIF"] = "GLEIF"
    fetched_at: datetime
