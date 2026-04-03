"""
Parse kgi_sbc_trains.html → kgi_sbc_trains.csv
Run: python parse_kgi_sbc.py
"""

from bs4 import BeautifulSoup
import pandas as pd
import json

HTML_FILE = "kgi_sbc_trains.html"
OUT_FILE  = "kgi_sbc_trains.csv"

with open(HTML_FILE, "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

# Every train row has a data-train attribute with JSON
rows = soup.find_all("tr", attrs={"data-train": True})
print(f"Found {len(rows)} train rows")

trains = []
for row in rows:
    try:
        data = json.loads(row["data-train"])

        # Running days — stored as string like "1111111" (Su Mo Tu We Th Fr Sa)
        days_str = data.get("dy", "")
        day_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        running_days = ", ".join(
            label for label, bit in zip(day_labels, days_str) if bit == "1"
        )

        trains.append({
            "train_no":      data.get("num", ""),
            "train_name":    data.get("name", ""),
            "train_type":    data.get("typ", ""),
            "from_station":  data.get("s", ""),
            "dep_time":      data.get("st", ""),
            "to_station":    data.get("d", ""),
            "arr_time":      data.get("dt", ""),
            "travel_time":   data.get("tt", ""),
            "running_days":  running_days,
            "daily":         days_str == "1111111",
            "classes":       data.get("cl", ""),
        })
    except Exception as e:
        print(f"  ⚠ Skipped a row: {e}")

df = pd.DataFrame(trains)

print(f"\n{'='*60}")
print(df[["train_no", "train_name", "dep_time", "arr_time", "travel_time", "daily"]].to_string(index=False))
print(f"\nTotal: {len(df)} trains")

df.to_csv(OUT_FILE, index=False)
print(f"Saved → {OUT_FILE}")