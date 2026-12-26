'''Run from release root with the release interpreter and an absolute script path.'''
import asyncio
from pathlib import Path
import sys
import json

sys.path.insert(0,str(Path.cwd()))
from app.backend import production as app
from fastapi import HTTPException


async def probe():
    app.TIMEOUT = 0.01
    try:
        await app.run_job(json.dumps(app.demo["defaults"]))
    except HTTPException as error:
        assert error.status_code == 504
    else:
        raise AssertionError("deadline did not stop job")
    class Body:
        headers = {"content-type":"application/json"}

        async def stream(self):
            yield json.dumps(dict(app.demo["defaults"],buffer=10)).encode()

    app.busy = True
    try:
        await app.plan(Body())
    except HTTPException as error:
        assert error.status_code == 429
    else:
        raise AssertionError("busy planner accepted job")
    print("Deadline and busy guard passed")


asyncio.run(probe())
