'''Public entry point. Run one asynchronous server process per instance.'''
import asyncio
from collections import OrderedDict, deque
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from .contract import PlanRequest

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT/"app/frontend"
demo = json.loads((WEB/"demo.json").read_bytes())
options = set(map(tuple, demo["options"]))
api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
cache = OrderedDict()
starts = deque()
requests = deque()
busy = False
TIMEOUT = 90


def origins(name):
    values = os.getenv(name, "").split()
    for value in values:
        if not re.fullmatch(r"https://[a-zA-Z0-9.-]+(:[0-9]+)?", value):
            raise ValueError("Expected explicit HTTPS origins")
    return values


allowed = origins("WEB_ORIGINS")
frames = " ".join(origins("FRAME_ORIGINS")) or "'none'"
api.add_middleware(CORSMiddleware, allow_origins=allowed, allow_methods=["POST","GET"],
                   allow_headers=["Content-Type"])


def admit(queue, limit):
    now = monotonic()
    while queue and queue[0] <= now-60:
        queue.popleft()
    if len(queue) >= limit:
        return False
    queue.append(now)
    return True


@api.middleware("http")
async def headers(request, next_call):
    response = await next_call(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data: https://tile.openstreetmap.org "
        "https://gibs.earthdata.nasa.gov; frame-ancestors "+frames+"; connect-src 'self' "+demo["api"]).rstrip()
    return response


@api.get("/healthz")
def health():
    return {"status":"ok", "scenarios":len(options)}


@api.get("/api/catalog")
def catalog():
    return {"options":demo["options"],"defaults":demo["defaults"]}


async def run_job(key):
    env = dict(os.environ, NUMBA_DISABLE_JIT="1", OMP_NUM_THREADS="1",
               OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "app.backend.job", cwd=ROOT, env=env,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE)
    try:
        out, _ = await asyncio.wait_for(process.communicate(key.encode()), TIMEOUT)
    except asyncio.TimeoutError:
        raise HTTPException(504, "Planning deadline exceeded. Try fast search.")
    finally:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.wait()
    if process.returncode:
        raise HTTPException(503, "Planner unavailable. Try again later.")
    return json.loads(out)


@api.post("/api/plan")
async def plan(request: Request):
    global busy
    origin = request.headers.get("origin")
    if origin and origin not in allowed and origin not in (
        "https://"+request.headers["host"], str(request.base_url).rstrip("/")):
        raise HTTPException(403, "Origin not allowed")
    if not admit(requests, 90):
        raise HTTPException(429, "Request limit reached. Retry in one minute.")
    if request.headers.get("content-type","").split(";")[0].strip() != "application/json":
        raise HTTPException(415, "JSON required")
    body = bytearray()
    try:
        async with asyncio.timeout(5):
            async for chunk in request.stream():
                if len(body)+len(chunk)>4096:
                    raise HTTPException(413,"Request too large")
                body.extend(chunk)
        params = PlanRequest.model_validate_json(body).supported(options,demo["defaults"]).model_dump()
    except TimeoutError:
        raise HTTPException(408, "Body timeout")
    except ValueError:
        raise HTTPException(422,"Invalid scenario")
    if params == demo["defaults"]:
        return JSONResponse(dict(source="Precomputed",result=demo["result"]))
    key = json.dumps(params,sort_keys=True)
    if key in cache:
        cache.move_to_end(key)
        return JSONResponse(dict(source="Cached",result=cache[key]))
    if busy or not admit(starts, 6):
        raise HTTPException(429,"Planner busy or rate limited. Retry in one minute.")
    busy = True
    try:
        result = await run_job(key)
        cache[key] = result
        if len(cache)>32:
            cache.popitem(last=False)
        return JSONResponse(dict(source="Recalculated",result=result))
    finally:
        busy = False


api.mount("/",StaticFiles(directory=WEB,html=True))
