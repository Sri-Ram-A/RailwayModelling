"""
KGI → SBC Train Data Extractor
================================
Sheet 1  : Train list (all trains KGI → SBC)
Sheet 2+ : One sheet per train — schedule at top, history below
Run      : python kgi_sbc_full.py
Output   : kgi_sbc_trains.xlsx
"""

from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import requests, re, json, time, pandas as pd
from datetime import datetime

OUT_FILE     = "kgi_sbc_trains.xlsx"
LIST_URL     = "https://etrain.info/trains/Ksr-Bangalore-Cy-Jn-SBC-to-Whitefield-WFD"
SCHEDULE_URL = "https://etrain.info/train/{slug}/schedule"
HISTORY_URL  = "https://etrain.info/train/{slug}/history"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://etrain.info/",
}

# ── Styles ────────────────────────────────────────────────────────────────────
def hdr_style(ws, row, col, value, bg="1F4E79", fg="FFFFFF", bold=True, wrap=False):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font      = Font(name="Arial", bold=bold, color=fg, size=10)
    cell.fill      = PatternFill("solid", start_color=bg)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=wrap)
    return cell

def data_style(ws, row, col, value, bg=None, bold=False, center=False):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font      = Font(name="Arial", size=9, bold=bold)
    cell.alignment = Alignment(horizontal="center" if center else "left", vertical="center")
    if bg:
        cell.fill = PatternFill("solid", start_color=bg)
    return cell

def thin_border():
    s = Side(style="thin", color="CCCCCC")
    return Border(left=s, right=s, top=s, bottom=s)

# ── Step 1: Fetch train list via Playwright ───────────────────────────────────
def fetch_train_list() -> list:
    print("Fetching train list...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent=HEADERS["User-Agent"])
        page.goto(LIST_URL, wait_until="domcontentloaded")
        time.sleep(3)
        html = page.content()
        browser.close()

    soup      = BeautifulSoup(html, "html.parser")
    rows      = soup.find_all("tr", attrs={"data-train": True})
    day_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    trains    = []

    for row in rows:
        try:
            d        = json.loads(row["data-train"])
            days_str = d.get("dy", "")
            trains.append({
                "train_no":     d.get("num", ""),
                "train_name":   d.get("name", ""),
                "train_type":   d.get("typ", ""),
                "from_station": d.get("s", ""),
                "dep_time":     d.get("st", ""),
                "to_station":   d.get("d", ""),
                "arr_time":     d.get("dt", ""),
                "travel_time":  d.get("tt", ""),
                "running_days": ", ".join(l for l, b in zip(day_labels, days_str) if b == "1"),
                "daily":        days_str == "1111111",
                "classes":      d.get("cl", ""),
                "slug":         d.get("url", "").strip("/").split("/")[-2] if d.get("url") else "",
            })
        except:
            pass

    print(f"  Found {len(trains)} trains")
    return trains

# ── Step 2: Fetch schedule via requests ───────────────────────────────────────
def fetch_schedule(slug: str, train_no: str) -> list:
    url  = SCHEDULE_URL.format(slug=slug)
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        rows = soup.find_all("tr")
        stations = []

        for row in rows:
            tds = row.find_all("td")
            if len(tds) < 5:
                continue
            first_td = tds[0]
            divs     = first_td.find_all("div")
            if not divs or not divs[0].text.strip().isdigit():
                continue

            sno          = divs[0].text.strip()
            station_code = divs[1].text.strip() if len(divs) > 1 else ""
            info_td      = tds[2]
            name_div     = info_td.find("div", class_="fixwelps")
            station_name = name_div.text.strip() if name_div else ""
            small        = info_td.find("small")
            small_text   = small.text.strip() if small else ""
            distance_km  = ""
            platform     = ""
            if "kms" in small_text:
                parts       = small_text.split("kms")
                distance_km = parts[0].strip()
                platform    = parts[1].replace("Platform:", "").strip() if len(parts) > 1 else ""

            time_td   = tds[4]
            time_divs = time_td.find_all("div", class_="nowrap")

            def clean(t):
                for d in ["(Day 1)", "(Day 2)", "(Day 3)", "(Day 4)"]:
                    t = t.replace(d, "")
                return t.strip()

            arrival   = clean(time_divs[0].text.strip()) if len(time_divs) > 0 else ""
            departure = clean(time_divs[1].text.strip()) if len(time_divs) > 1 else ""

            stations.append({
                "sno": sno, "code": station_code, "name": station_name,
                "distance_km": distance_km, "platform": platform,
                "arrival": arrival, "departure": departure,
            })

        return stations
    except Exception as e:
        print(f"    ⚠ Schedule fetch failed: {e}")
        return []

# ── Step 3: Fetch history via requests ───────────────────────────────────────
def fetch_history(slug: str, train_no: str) -> tuple:
    url = HISTORY_URL.format(slug=slug)
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        html = resp.text

        header_match = re.search(r"tooltipData\s*=\s*\[\s*(\[.*?\])\s*,", html, re.DOTALL)
        if not header_match:
            return [], []

        stations  = re.findall(r"'label'\s*:\s*'([A-Z]+)'", header_match.group(1))
        data_rows = re.findall(r",\[new Date\((\d+),(\d+),(\d+)\),([\d,null]+)\]", html)

        records = []
        for year, month, day, values_str in data_rows:
            date   = datetime(int(year), int(month) + 1, int(day)).strftime("%Y-%m-%d")
            values = [int(v) if v != "null" else None for v in values_str.split(",")]
            row    = {"date": date}
            for stn, val in zip(stations, values):
                row[stn] = val
            records.append(row)

        return stations, records
    except Exception as e:
        print(f"    ⚠ History fetch failed: {e}")
        return [], []

# ── Step 4: Build XLSX ────────────────────────────────────────────────────────
def build_xlsx(trains: list):
    wb = Workbook()

    # ── Sheet 1: Train List ──────────────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "Train List"

    headers = ["#", "Train No", "Train Name", "Type", "From", "Dep Time",
               "To", "Arr Time", "Travel Time", "Running Days", "Daily", "Classes"]
    widths  = [4, 10, 28, 14, 8, 10, 8, 10, 12, 40, 7, 20]

    ws1.row_dimensions[1].height = 30
    for col, (h, w) in enumerate(zip(headers, widths), 1):
        hdr_style(ws1, 1, col, h)
        ws1.column_dimensions[get_column_letter(col)].width = w

    for i, t in enumerate(trains, 1):
        r   = i + 1
        bg  = "EBF3FB" if i % 2 == 0 else "FFFFFF"
        vals = [i, t["train_no"], t["train_name"], t["train_type"],
                t["from_station"], t["dep_time"], t["to_station"],
                t["arr_time"], t["travel_time"], t["running_days"],
                "Yes" if t["daily"] else "No", t["classes"]]
        for col, v in enumerate(vals, 1):
            data_style(ws1, r, col, v, bg=bg, center=(col != 3))

    ws1.freeze_panes = "A2"

    # ── One sheet per train ──────────────────────────────────────────────────
    for t in trains:
        train_no   = t["train_no"]
        train_name = t["train_name"]
        slug       = t.get("slug", "")

        # Sheet name max 31 chars, no special chars
        sheet_name = f"{train_no}"
        ws = wb.create_sheet(title=sheet_name)

        print(f"  Processing {train_no} | {train_name}")

        # ── Train header ────────────────────────────────────────────────────
        ws.merge_cells("A1:G1")
        c = ws["A1"]
        c.value     = f"{train_name} ({train_no})  |  {t['from_station']} → {t['to_station']}  |  Runs: {t['running_days']}"
        c.font      = Font(name="Arial", bold=True, size=11, color="FFFFFF")
        c.fill      = PatternFill("solid", start_color="1F4E79")
        c.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[1].height = 22

        # ── Schedule section ────────────────────────────────────────────────
        ws.cell(row=2, column=1, value="SCHEDULE").font = Font(bold=True, size=10, color="1F4E79")

        sched_headers = ["Stop", "Code", "Station Name", "Distance (km)", "Platform", "Arrival", "Departure"]
        sched_widths  = [6, 8, 25, 14, 10, 12, 12]
        for col, (h, w) in enumerate(zip(sched_headers, sched_widths), 1):
            hdr_style(ws, 3, col, h, bg="2E75B6")
            ws.column_dimensions[get_column_letter(col)].width = w

        schedule = fetch_schedule(slug, train_no) if slug else []
        time.sleep(1)

        for i, s in enumerate(schedule, 1):
            r  = 3 + i
            bg = "DEEAF1" if i % 2 == 0 else "FFFFFF"
            for col, v in enumerate([s["sno"], s["code"], s["name"],
                                     s["distance_km"], s["platform"],
                                     s["arrival"], s["departure"]], 1):
                data_style(ws, r, col, v, bg=bg, center=(col != 3))

        sched_end_row = 3 + len(schedule) + 1

        # ── History section ─────────────────────────────────────────────────
        hist_start = sched_end_row + 2
        ws.cell(row=hist_start, column=1, value="RUNNING HISTORY (Delay in Minutes)").font = Font(bold=True, size=10, color="1F4E79")

        stations, records = fetch_history(slug, train_no) if slug else ([], [])
        time.sleep(1)

        if stations and records:
            # Header row: Date + station codes
            hdr_style(ws, hist_start + 1, 1, "Date", bg="C55A11", fg="FFFFFF")
            for col, stn in enumerate(stations, 2):
                hdr_style(ws, hist_start + 1, col, stn, bg="C55A11", fg="FFFFFF")
                ws.column_dimensions[get_column_letter(col)].width = 8

            ws.column_dimensions["A"].width = 14

            # Data rows
            for i, rec in enumerate(records, 1):
                r  = hist_start + 1 + i
                bg = "FFF2CC" if i % 2 == 0 else "FFFFFF"
                data_style(ws, r, 1, rec["date"], bg=bg, center=True)
                for col, stn in enumerate(stations, 2):
                    val = rec.get(stn)
                    cell = data_style(ws, r, col, val, bg=bg, center=True)
                    # Color code by delay severity
                    if val is not None:
                        if val <= 15:
                            cell.font = Font(name="Arial", size=9, color="375623")  # green
                        elif val <= 60:
                            cell.font = Font(name="Arial", size=9, color="833C00")  # orange
                        else:
                            cell.font = Font(name="Arial", size=9, color="FF0000")  # red

        else:
            ws.cell(row=hist_start + 1, column=1, value="No history data available")

        ws.freeze_panes = f"A{hist_start + 2}"

    wb.save(OUT_FILE)
    print(f"\n✓ Saved → {OUT_FILE}")

# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    trains = fetch_train_list()

    # Extract slug from schedule URLs in the list page HTML
    # slug format: train-name-NNNNN e.g. Mys-Snsi-Express-16217
    for t in trains:
        num  = t["train_no"]
        name = t["train_name"].title().replace(" ", "-")
        t["slug"] = f"{name}-{num}"

    build_xlsx(trains)