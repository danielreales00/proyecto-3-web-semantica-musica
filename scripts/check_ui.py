"""Smoke-test the real local interface in desktop and mobile Chromium."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
    page.set_default_timeout(15000)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:18080',wait_until='networkidle')
    page.screenshot(path=str(ROOT/'evidence/interface_desktop.png'),full_page=True)
    assert page.locator('#recommend').is_disabled()
    page.locator('#search').fill('All Saints')
    page.locator('.search-option').first.wait_for()
    page.locator('.search-option').filter(has_text='All Saints').first.click()
    page.locator('#preference').fill('vocals')
    page.locator('#k').select_option('20')
    page.locator('#recommend').click()
    page.locator('.song').first.wait_for(timeout=60000)
    card=page.locator('.song').filter(has=page.locator('h3',has_text='Under The Bridge')).first
    card.locator('.explain').click()
    card.locator('.explanation').wait_for(timeout=60000)
    card.locator('summary').click()
    card.scroll_into_view_if_needed()
    page.screenshot(path=str(ROOT/'evidence/interface_recommendation.png'))
    explanation=card.locator('.explanation').inner_text()
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True)
    mobile.goto('http://127.0.0.1:18080',wait_until='networkidle')
    assert mobile.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    mobile.screenshot(path=str(ROOT/'evidence/interface_mobile.png'),full_page=True)
    browser.close()
assert not errors,errors
(ROOT/'evidence/ui_checks.json').write_text(json.dumps({'passed':True,'desktop':'1440x1000','mobile':'390x844','mobile_horizontal_overflow':False,'console_errors':errors,'live_rag_explanation':explanation},ensure_ascii=False,indent=2)+'\n')
print('Desktop, mobile, live recommendation and RAG passed.')
