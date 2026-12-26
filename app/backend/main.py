"""Single-process local API. Keep one solver active to bound CPU use."""
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from threading import BoundedSemaphore
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .data import ROOT, SNAP, DEFAULT, calculate, catalog

api = FastAPI()
options = catalog()
example = json.loads(SNAP.read_text(encoding="utf8"))
worker = ThreadPoolExecutor(max_workers=1)
slots = BoundedSemaphore(5)


class Request(BaseModel):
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

    @model_validator(mode="after")
    def supported(self):
        if (self.city,self.model,self.date) not in options or self.min_fleet>self.max_fleet:
            raise ValueError("Select an eligible opening and ordered fleet range")
        if self.buffer not in (0,10,15) or self.rates.keys()!=DEFAULT["rates"].keys() or any(
                not 0<=v<=10000 for v in self.rates.values()):
            raise ValueError("Invalid buffer or rates")
        return self


@api.get("/api/catalog")
def settings():
    return dict(options=options,defaults=DEFAULT)


@lru_cache(32)
def solve(key):
    return calculate(json.loads(key))


def run(key):
    hits = solve.cache_info().hits
    result = solve(key)
    return dict(source="Cached" if solve.cache_info().hits>hits else "Recalculated",result=result)


@api.post("/api/plan")
async def compute(body: Request):
    import asyncio
    params = body.model_dump()
    if params==example["params"]:
        return dict(source="Precomputed",result=example["result"])
    if not slots.acquire(False):
        raise HTTPException(429,"Planner busy. Retry shortly.")
    try:
        future = worker.submit(run,json.dumps(params,sort_keys=True))
        future.add_done_callback(lambda _: slots.release())
        return await asyncio.wrap_future(future)
    except Exception:
        logging.exception("Planning failed")
        raise HTTPException(500,"Planning failed. Check local inputs and server log.")


api.mount("/",StaticFiles(directory=ROOT/"app/frontend",html=True))
