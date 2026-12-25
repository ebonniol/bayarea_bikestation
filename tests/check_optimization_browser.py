"""Exercise the local precomputed optimization report without network access."""
from pathlib import Path
from playwright.sync_api import sync_playwright
path=Path(__file__).resolve().parents[1]/"outputs/reports/redistribution_optimization_dashboard.html"
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    try:
        page=browser.new_page(offline=True)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(path.as_uri())
        assert not errors,errors
        assert page.locator("select").count()==6
        assert page.locator("#map circle").count()==36
        assert page.locator("#ledger tbody tr").count()>2
        for key,value in [("vehicle","1"),("policy","joint"),("profile","zero"),("date","2015-07-04"),
                          ("model","poisson_history"),("city","Redwood City"),("policy","sequential")]:
            page.select_option("#"+key,value,timeout=3000)
        page.set_viewport_size({"width":375,"height":810})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors,errors
        print("Offline Chrome passed selectors, geography, ledger and mobile width")
    finally:
        browser.close()
