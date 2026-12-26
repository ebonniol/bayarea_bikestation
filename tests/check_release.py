'''Validate an isolated release using a fresh production venv, from the repository root.'''
import json
from pathlib import Path
import subprocess
import sys
import threading
import time
import os
import httpx
import psutil

root = Path(__file__).resolve().parents[1]
release = root/"dist"/sys.argv[1]
python = root/".venv-deploy"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
url = "http://127.0.0.1:8791"
peak = 0


def sample(process):
    global peak
    while process.poll() is None:
        try:
            parent = psutil.Process(process.pid)
            total = sum(x.memory_info().rss for x in [parent]+parent.children(recursive=True))
            peak = max(peak,total)
        except psutil.Error:
            pass
        time.sleep(.08)


def verify(client):
    start = time.perf_counter()
    for _ in range(150):
        try:
            health = client.get("/healthz")
            assert health.json()["scenarios"]==610
            break
        except httpx.ConnectError:
            time.sleep(.1)
    else:
        raise AssertionError("Server unavailable")
    print("ready seconds",time.perf_counter()-start,flush=True)
    assert "frame-ancestors 'none'" in health.headers["content-security-policy"]
    for path in ("/docs","/openapi.json","/outputs/forecasts/actuals.parquet","/app/backend/data.py"):
        assert client.get(path).status_code==404
    demo = client.get("/demo.json").json()
    default = demo["defaults"]
    endpoint = "/api/plan"
    assert client.post(endpoint,json=default).json()["source"]=="Precomputed"
    assert client.post(endpoint,json={**default,"Q":41}).status_code==422
    assert client.post(endpoint,json=default,headers={"Origin":"https://invalid.example"}).status_code==403
    assert client.post(endpoint,json={"invalid":"x"*4100}).status_code==413
    assert client.post(endpoint,content=b"x").status_code==415
    for changes in [dict(buffer=15),dict(city="Palo Alto",model="poisson_history",
                    travel="geodesic",mode="standard",max_fleet=1)]:
        t = time.perf_counter()
        response = client.post(endpoint,json={**default,**changes})
        print(response.status_code, response.text[:125],flush=True)
        response.raise_for_status()
        data = response.json()
        assert data["source"]=="Recalculated"
        r = data["result"]
        b = r["physical_and_costs"]
        assert b["validated"] and abs(r["total"]-b["operator"]-b["service"]-b["depot_penalty"])<1e-6
        assert b["station_start"]+r["stock"]==b["station_end"]+b["depot_end"]
        assert all(len(s["hours"])==24 for s in r["stations"])
        assert abs(sum(s["after"][0] for s in r["stations"])-b["R"])<1e-6
        print("live seconds",time.perf_counter()-t,"planner",r["runtime"],"total",r["total"],flush=True)
        assert client.post(endpoint,json={**default,**changes}).json()["source"]=="Cached"
    if "--browser" in sys.argv:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome",headless=True)
            page = browser.new_page(viewport={"width":1480,"height":920})
            errors = []
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.route("**/api/**", lambda route:route.abort())
            page.goto(url,wait_until="domcontentloaded")
            page.wait_for_selector(".pin")
            assert "Precomputed" in page.inner_text("#status")
            page.select_option("#objective", index=1)
            page.click("#run")
            page.wait_for_selector("#status:has-text('Previous plan retained')")
            assert "Precomputed" in page.inner_text("#plan")
            page.unroute("**/api/**")
            page.click("#run")
            page.wait_for_selector("#plan:has-text('Recalculated')",timeout=100000)
            page.wait_for_timeout(1400)
            def capture(name):
                p = root/"portfolio"/(name+".png")
                p.parent.mkdir(exist_ok=True)
                tmp = p.with_suffix(".tmp")
                tmp.write_bytes(page.screenshot())
                tmp.replace(p)
            capture("service")
            page.locator("#tabs button").nth(1).click()
            capture("routes")
            page.locator("#view button").nth(1).click()
            page.fill("#hour","17")
            page.fill("#search","Powell")
            page.locator("#matches button").first.click()
            page.wait_for_selector(".plot")
            capture("inventory")
            assert not errors,errors
            browser.close()
    for _ in range(91):
        response = client.post(endpoint,json=default)
        if response.status_code==429:
            break
    assert response.status_code==429


if __name__=="__main__":
    server = subprocess.Popen([str(python),"-m","uvicorn","app.backend.production:api",
        "--port","8791","--no-proxy-headers","--limit-concurrency","32","--log-level","warning"],
        cwd=release)
    meter = threading.Thread(target=sample,args=(server,),daemon=True)
    meter.start()
    try:
        with httpx.Client(base_url=url,timeout=105,trust_env=False) as client:
            verify(client)
    finally:
        print("peak sampled MiB",peak/2**20)
        for child in psutil.Process(server.pid).children(recursive=True) if server.poll() is None else []:
            child.terminate()
        server.terminate()
        server.wait(timeout=10)
