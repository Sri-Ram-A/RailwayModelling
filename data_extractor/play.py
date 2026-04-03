from playwright.sync_api import sync_playwright
import time

URL = "https://etrain.info/train/Mys-Snsi-Express-16217/schedule"
OUT = "kgi_sbc_trains.html"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36")
    
    print(f"Fetching: {URL}")
    page.goto(URL, wait_until="domcontentloaded")
    time.sleep(3)  # let JS settle
    
    html = page.content()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"Saved {len(html)/1024:.1f} KB → {OUT}")
    browser.close()