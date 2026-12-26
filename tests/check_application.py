from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    page=browser.new_page()
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    for size,name in [((1480,920),"desktop"),((390,844),"mobile")]:
        page.set_viewport_size(dict(zip(["width","height"],size)))
        page.goto("http://127.0.0.1:8765",wait_until="domcontentloaded")
        page.wait_for_timeout(3500)
        print(errors,page.inner_text("#status"),page.locator(".leaflet-tile-loaded").count())
        assert page.locator(".pin").count()==36
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        path=Path("outputs/reports/application_"+name+".png")
        tmp=path.with_suffix(".tmp")
        tmp.write_bytes(page.screenshot())
        tmp.replace(path)
        page.locator(".pin").first.dispatch_event("click")
        page.fill("#hour","19")
        assert "19:00" in page.inner_text("#detail")
    page.click("#hide")
    page.select_option("#layer","Satellite")
    page.wait_for_timeout(7500)
    print(page.eval_on_selector_all(".leaflet-tile","els=>els.map(e=>[e.src,e.naturalWidth])"))
    print("Satellite",page.locator(".leaflet-tile-loaded").count())
    page.click("#toggle")
    page.select_option("#buffer","15")
    page.click("#run")
    page.wait_for_selector("#summary:has-text('135 min')",state="attached")
    page.click("#run")
    page.wait_for_selector("#status:text('Cached')")
    page.route("**/api/plan",lambda r:r.fulfill(status=500,json={"detail":"test failure"}))
    page.click("#run")
    page.wait_for_selector("#status:text('test failure')")
    assert not errors,errors
    browser.close()
