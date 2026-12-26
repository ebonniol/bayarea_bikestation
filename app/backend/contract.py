from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    city: str
    date: str
    model: Literal["hurdle","poisson_history"]
    travel: Literal["road","geodesic"]
    mode: Literal["fast","standard","thorough"]
    min_fleet: int = Field(ge=0, le=4)
    max_fleet: int = Field(ge=0, le=4)
    Q: int = Field(ge=1, le=40)
    stock: int = Field(ge=0, le=40)
    buffer: int
    service_target: float = Field(ge=0,le=1)
    rates: dict[str,float]


    def supported(self, options, defaults):
        if (self.city,self.model,self.date) not in options or self.min_fleet>self.max_fleet:
            raise ValueError("Select an eligible opening and ordered fleet range")
        if self.buffer not in (0,10,15) or self.rates.keys()!=defaults["rates"].keys() or any(
                not 0<=v<=10000 for v in self.rates.values()):
            raise ValueError("Invalid buffer or rates")
        return self
