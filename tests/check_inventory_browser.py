"""Optional offline UI regression check. Requires Playwright and local Chrome."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright


def verify(file):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True)
        try:
            page=browser.new_page(offline=True,viewport={"width":1280,"height":920})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(file.resolve().as_uri())
            page.wait_for_function("document.body.dataset.ready==='true' || document.querySelector('#note').textContent.includes('undefined')")
            assert page.locator(".js-plotly-plot").count()==7,errors
            for field in ["model","city","station","scenario","day"]:
                page.select_option("#"+field,index=page.locator("#"+field+" option").count()-1)
                assert page.locator("#path").evaluate("e=>e.data[2].y.length")==24
                assert page.locator("#loss").evaluate("e=>e.data[0].x.length")>0
                assert "undefined" not in page.inner_text("#note")
            page.locator("#map").evaluate("e=>e.emit('plotly_click',{points:[{pointIndex:0}]})")
            page.set_viewport_size({"width":390,"height":845})
            page.wait_for_timeout(400)
            assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2")
            for link in page.locator("a").all():
                ref=link.get_attribute("href")
                if ref.startswith("#"):
                    assert page.locator(ref).count()==1
                else:
                    assert (file.parent/ref).exists()
            assert not errors,errors
            print("Passed offline Chrome: seven plots, five selectors, map, mobile width and links")
        finally:
            browser.close()


if __name__=="__main__":
    verify(Path(sys.argv[1] if len(sys.argv)>1 else "outputs/reports/inventory_simulation_dashboard.html"))
