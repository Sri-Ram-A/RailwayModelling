"""
Parse 16217_schedule.html → 16217_schedule.csv
Run: python parse_schedule.py
"""

from bs4 import BeautifulSoup
import pandas as pd

HTML_FILE = "16217_schedule.html"
OUT_FILE  = "16217_schedule.csv"

with open(HTML_FILE, "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

stations = []

# Each station is a <tr> containing the station code, name, distance, platform, arrival, departure
rows = soup.find_all("tr")

for row in rows:
    tds = row.find_all("td")
    if len(tds) < 5:
        continue

    # Station number + code cell: contains sno div and station code div
    first_td = tds[0]
    divs = first_td.find_all("div")
    if not divs or not divs[0].text.strip().isdigit():
        continue

    sno          = divs[0].text.strip()
    station_code = divs[1].text.strip() if len(divs) > 1 else ""

    # Station name + distance + platform
    info_td      = tds[2]
    name_div     = info_td.find("div", class_="fixwelps")
    station_name = name_div.text.strip() if name_div else ""

    small        = info_td.find("small")
    small_text   = small.text.strip() if small else ""
    # small_text looks like "0 kmsPlatform: 5"
    distance_km  = ""
    platform     = ""
    if "kms" in small_text:
        parts       = small_text.split("kms")
        distance_km = parts[0].strip().replace("\n", "")
        platform    = parts[1].replace("Platform:", "").strip() if len(parts) > 1 else ""

    # Arrival + Departure times cell
    time_td   = tds[4]
    time_divs = time_td.find_all("div", class_="nowrap")
    arrival   = time_divs[0].text.strip() if len(time_divs) > 0 else ""
    departure = time_divs[1].text.strip() if len(time_divs) > 1 else ""

    # Clean up — remove "(Day 1)" etc
    def clean_time(t):
        return t.replace("(Day 1)", "").replace("(Day 2)", "").replace("(Day 3)", "").strip()

    arrival   = clean_time(arrival)
    departure = clean_time(departure)

    stations.append({
        "sno":          sno,
        "station_code": station_code,
        "station_name": station_name,
        "distance_km":  distance_km,
        "platform":     platform,
        "arrival":      arrival,
        "departure":    departure,
    })

df = pd.DataFrame(stations)

print(f"{'='*60}")
print(f"Train 16217 — MYS SNSI EXPRESS — {len(df)} stations")
print(f"{'='*60}")
print(df.to_string(index=False))

df.to_csv(OUT_FILE, index=False)
print(f"\nSaved → {OUT_FILE}")