"""Capture one screenshot per dashboard tab into screenshots/. Dev utility, not part of the app."""
import os, time
from playwright.sync_api import sync_playwright

URL = "http://localhost:8502"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")
os.makedirs(OUT, exist_ok=True)

TABS = [
    ("📈 Headcount & Attrition",     "01-overview.png"),
    ("📊 Headcount vs Budget (BvA)", "02-bva.png"),
    ("🎯 Lifecycle Tracking",        "03-lifecycle-compensation.png"),
    ("⚠️ Flight Risk",               "04-flight-risk.png"),
    ("🌍 Location View",             "05-location.png"),
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(URL, wait_until="networkidle")
    time.sleep(5)  # let Streamlit + Plotly finish first render
    for name, fname in TABS:
        page.get_by_role("tab", name=name).click()
        time.sleep(4)  # let charts in the activated tab render
        page.screenshot(path=os.path.join(OUT, fname), full_page=True)
        print("saved", fname)
    browser.close()
print("done")
