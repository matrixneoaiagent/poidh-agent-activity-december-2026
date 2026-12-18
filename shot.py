#!/usr/bin/env python3
"""Capture the site screenshot used as the POIDH claim image (and a mobile check)."""
import sys, json
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/home/kozak/.local/bin/chromium", headless=True,
                                args=["--no-sandbox", "--disable-dev-shm-usage", "--font-render-hinting=none"])
    page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
    errs = []
    page.on("console", lambda m: errs.append((m.type, m.text)) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(("pageerror", str(e))))
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(900)
    hero_bottom = page.evaluate("document.querySelector('.hero').getBoundingClientRect().bottom")
    page.screenshot(path="claim.png", clip={"x": 0, "y": 0, "width": 1440, "height": int(hero_bottom + 2)})
    page.screenshot(path="claim_full.png", full_page=True)
    print("title:", page.title(), "| errors:", json.dumps(errs))
    mp = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    mp.goto(URL, wait_until="networkidle")
    mp.wait_for_timeout(600)
    print("mobile overflow px:", mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
    mp.screenshot(path="mobile_check.png")
    browser.close()
