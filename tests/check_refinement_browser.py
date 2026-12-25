"""Offline desktop and mobile checks of static Phase 5.1 analysis."""
from pathlib import Path
from playwright.sync_api import sync_playwright

page_path=Path(__file__).resolve().parents[1]/"outputs/reports/inventory_optimization_readiness.html"
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    try:
        page=browser.new_page(offline=True)
        for width in (1300,375):
            page.set_viewport_size(dict(width=width,height=820))
            page.goto(page_path.as_uri())
            assert page.locator("svg").count()==9
            assert page.locator("polyline").count()==23
            assert page.locator("table").count()==2
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert "San Francisco" in page.locator("body").inner_text()
        print("Offline analysis passed at desktop and mobile widths")
    finally:
        browser.close()
