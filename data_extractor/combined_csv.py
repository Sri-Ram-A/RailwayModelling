"""
Fetch etrain.info trains list (KGI → SBC) and save directly to CSV.
Run: python kgi_sbc_to_csv.py
Output: kgi_sbc_trains.csv
"""

from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import pandas as pd
import json
import time

URL      = "https://etrain.info/trains/Kengeri-KGI-to-Ksr-Bangalore-Cy-Jn-SBC"
OUT_FILE = "kgi_sbc_trains.csv"

def parse(html: str) -> pd.DataFrame:
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.find_all("tr", attrs={"data-train": True})
    print(f"Found {len(rows)} train rows")

    day_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    trains = []

    for row in rows:
        try:
            data = json.loads(row["data-train"])
            days_str = data.get("dy", "")
            running_days = ", ".join(
                label for label, bit in zip(day_labels, days_str) if bit == "1"
            )
            trains.append({
                "train_no":     data.get("num", ""),
                "train_name":   data.get("name", ""),
                "train_type":   data.get("typ", ""),
                "from_station": data.get("s", ""),
                "dep_time":     data.get("st", ""),
                "to_station":   data.get("d", ""),
                "arr_time":     data.get("dt", ""),
                "travel_time":  data.get("tt", ""),
                "running_days": running_days,
                "daily":        days_str == "1111111",
                "classes":      data.get("cl", ""),
            })
        except Exception as e:
            print(f"  ⚠ Skipped row: {e}")

    return pd.DataFrame(trains)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    )

    print(f"Fetching: {URL}")
    page.goto(URL, wait_until="domcontentloaded")
    time.sleep(3)

    html = page.content()
    browser.close()

df = parse(html)

print(f"\n{'='*60}")
print(df[["train_no", "train_name", "dep_time", "arr_time", "travel_time", "daily"]].to_string(index=False))
print(f"\nTotal: {len(df)} trains")

df.to_csv(OUT_FILE, index=False)
print(f"\nSaved → {OUT_FILE}")