from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

type Peril = Literal["flood", "storm", "heat"]


class PerilInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    peril: Peril


class PerilExposure(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, allow_inf_nan=False)
    peril: Peril
    metric: str
    value: float
    unit: str
    window: str
    source: Literal["Open-Meteo"] = "Open-Meteo"
    fetched_at: datetime
