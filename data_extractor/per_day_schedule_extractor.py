"""
Extract running history for train 16217 from etrain.info
No Playwright needed — data is embedded in page JS.
Run: python extract_history.py
Output: 16217_history.csv
"""

import requests
import re
import json
import pandas as pd
from datetime import datetime

TRAIN_NO   = "16217"
TRAIN_SLUG = "Mys-Snsi-Express-16217"
PERIOD     = "m"   # w=last week, m=this month, 3=last 3 months, 6=last 6 months, y=last year
URL        = f"https://etrain.info/train/{TRAIN_SLUG}/history"
OUT_FILE   = f"{TRAIN_NO}_history.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://etrain.info/",
}

print(f"Fetching: {URL}")
resp = requests.get(URL, headers=HEADERS, timeout=15)
resp.raise_for_status()
html = resp.text
print(f"Got {len(html)//1024} KB")

# ── Extract station list from tooltipData header row ──────────────────────────
# Looks like: ['Date',{'type':'number','label':'MYS'},{'type':'number','label':'MYA'},...]
header_match = re.search(
    r"tooltipData\s*=\s*\[\s*(\[.*?\])\s*,",
    html, re.DOTALL
)
if not header_match:
    print("ERROR: Could not find tooltipData header")
    exit(1)

header_raw = header_match.group(1)
# Extract all label values
stations = re.findall(r"'label'\s*:\s*'([A-Z]+)'", header_raw)
print(f"Stations found: {stations}")

# ── Extract data rows ─────────────────────────────────────────────────────────
# Looks like: ,[new Date(2026,2,02),0,8,32,29,...]
data_rows = re.findall(
    r",\[new Date\((\d+),(\d+),(\d+)\),([\d,null]+)\]",
    html
)
print(f"Data rows found: {len(data_rows)}")

records = []
for year, month, day, values_str in data_rows:
    # JS months are 0-indexed — add 1
    date = datetime(int(year), int(month) + 1, int(day)).strftime("%Y-%m-%d")
    values = [int(v) if v != "null" else None for v in values_str.split(",")]

    row = {"date": date}
    for stn, val in zip(stations, values):
        row[stn] = val
    records.append(row)

df = pd.DataFrame(records)

print(f"\n{'='*60}")
print(f"Train {TRAIN_NO} — Running History")
print(f"{'='*60}")
print(df.to_string(index=False))

# Focus on corridor stations
corridor = ["KGI", "SBC", "YPR", "TK"]
corridor_cols = ["date"] + [s for s in corridor if s in df.columns]
print(f"\n── Corridor stations only (KGI→SBC→YPR→TK) ──")
print(df[corridor_cols].to_string(index=False))

df.to_csv(OUT_FILE, index=False)
print(f"\nSaved → {OUT_FILE}")