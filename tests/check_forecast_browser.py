"""Optional UI verification with Playwright and installed Chrome, no server."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright


def check(path):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True)
        try:
            page=browser.new_page(viewport={"width":1350,"height":920},offline=True)
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(path.resolve().as_uri())
            page.wait_for_selector("body[data-ready=true]")
            assert page.locator(".js-plotly-plot").count()==10
            for city in page.locator("#city option").all_text_contents():
                page.select_option("#city",city)
                assert page.locator("#station option").count()
                page.select_option("#station",index=page.locator("#station option").count()-1)
            page.fill("#date","2015-08-31")
            page.dispatch_event("#date","change")
            for model in page.locator("#model option").all_text_contents():
                page.select_option("#model",model)
                for target in ("arrivals","departures","net"):
                    page.select_option("#target",target)
                    assert page.locator("#trace").evaluate("(e)=>e.data.at(-1).y.length") == 24
                    assert page.locator("#trace").evaluate("(e)=>e.data.length")==(
                        6 if target!="net" and model==page.locator("#model option").first.inner_text() else 2)
            page.locator("#uplift").fill("45")
            assert page.inner_text("#pct")=="45%"
            page.locator("#map").evaluate("e=>e.emit('plotly_click',{points:[{pointIndex:0}]})")
            page.wait_for_timeout(300)
            assert page.evaluate("location.hash")=="#day",(page.url,errors)
            for a in page.locator("a").all():
                href=a.get_attribute("href")
                if href.startswith("#"):
                    assert page.locator(href).count()
                else:
                    assert (path.parent/href).is_file()
            assert not errors,errors
            print("Passed offline Chrome: ten plots, city, station, date, model, target, stress, links and map handler")
        finally:
            browser.close()


if __name__=="__main__":
    check(Path(sys.argv[1] if len(sys.argv)>1 else "outputs/reports/forecasting_dashboard.html"))
