from pathlib import Path
from playwright.sync_api import sync_playwright

path=Path(__file__).resolve().parents[1]/"outputs/reports/economic_optimization_dashboard.html"
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    try:
        page=browser.new_page(offline=True)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(path.as_uri())
        assert not errors,errors
        assert page.locator("#cases option").count()==29
        assert page.locator("#map circle").count()==35
        assert page.locator("#events table").count()==1
        for name in ["weekend","capacity20","Palo_Alto","poisson","central"]:
            page.select_option("#cases",name)
            page.select_option("#fleet","0")
            assert "No vehicle dispatched" in page.locator("#events").inner_text()
            page.select_option("#fleet","4")
        page.set_viewport_size({"width":375,"height":800})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors,errors
        print("Offline Chrome passed 29 scenarios, map, routes, fleet selector and mobile")
    finally:
        browser.close()
