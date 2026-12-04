"""Small local browser inspection helper, used while developing this project."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.playwright'))
with sync_playwright() as p:
    browser=p.chromium.launch(channel="chromium")
    page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
    page.on('pageerror',lambda error:print('PAGE ERROR:',error))
    page.on('console',lambda message:print('CONSOLE:',message.type,message.text) if message.type in ['error','warning'] else None)
    page.goto((ROOT/'EU_petrol_prices.html').as_uri())
    page.wait_for_timeout(500)
    print(page.evaluate('({vega:vega.version,vegaLite:vegaLite.version,api:vl.version,ready:!!window.petrol,charts:document.querySelectorAll("#plot svg").length})'))
    page.screenshot(path=str(ROOT/'presentation/assets/dashboard-check.png'),full_page=True)
    if page.evaluate('!!window.petrol'):
        print(page.evaluate('petrol.state'))
        print(page.locator('#map path').evaluate_all('(paths)=>paths.map(p=>({label:p.getAttribute("aria-label"),d:p.getAttribute("d")?.slice(0,30)})).slice(0,8)'))
        for name in ['stack','rows','real','line','panels','weighted']:
            page.goto((ROOT/'EU_petrol_prices.html').as_uri()+'?example='+name)
            page.wait_for_timeout(100)
            page.locator('#milestone-output').screenshot(path=str(ROOT/f'presentation/assets/{name}.png'))
            print('Captured',name)
    browser.close()
