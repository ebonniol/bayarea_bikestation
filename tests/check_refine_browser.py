"""Network-free precomputed experiment checks."""
from pathlib import Path
from playwright.sync_api import sync_playwright
path=Path(__file__).resolve().parents[1]/"outputs/reports/optimization_refinement_dashboard.html"
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    try:
        page=browser.new_page(offline=True)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(path.as_uri())
        assert not errors,errors
        assert page.locator("option").count()==27
        assert page.locator("#map circle").count()==35
        assert page.locator("#loads svg").count()==2
        for value in ["road_25","0","fleet4","capacity16","30","25"]:
            page.select_option("#case",value,timeout=3000)
            assert page.locator("#plans tr.win").count()==1
        assert page.locator("#history tr").count()==5
        page.set_viewport_size({"width":375,"height":812})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors,errors
        print("Offline Chrome passed 27 options, two load plots, solver history and mobile width")
    finally:
        browser.close()
