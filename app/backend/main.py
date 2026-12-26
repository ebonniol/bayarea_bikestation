"""Single-process local API. Keep one solver active to bound CPU use."""
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from threading import BoundedSemaphore
from .contract import PlanRequest
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import model_validator
from .data import ROOT, SNAP, DEFAULT, calculate, catalog

api = FastAPI()
options = catalog()
example = json.loads(SNAP.read_text(encoding="utf8"))
worker = ThreadPoolExecutor(max_workers=1)
slots = BoundedSemaphore(5)


class Request(PlanRequest):
    @model_validator(mode="after")
    def validate_plan(self):
        return self.supported(options, DEFAULT)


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
