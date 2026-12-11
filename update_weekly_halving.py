"""Auto-update Pine Seeds WEEKLY_HALVING.csv from ForexFactory USD High-Impact calendar."""
import csv
import datetime as dt
import json
import os
import urllib.request

CAL_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "WEEKLY_HALVING.csv")


def fetch_usd_red_days():
    req = urllib.request.Request(CAL_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        events = json.loads(resp.read().decode("utf-8"))
    # Collect weekdays (0=Mon..4=Fri) with USD High-Impact news
    red_days = set()
    monday = None
    for ev in events:
        if ev.get("country") != "USD" or ev.get("impact") != "High":
            continue
        date_str = ev.get("date", "")[:10]
        if not date_str:
            continue
        d = dt.date.fromisoformat(date_str)
        if d.weekday() < 5:
            red_days.add(d.weekday())
            if monday is None:
                monday = d - dt.timedelta(days=d.weekday())
    return monday, red_days


def compute_split(red_days):
    # 2|3 if Mon-Tue (0,1) has >=2 red days and Wed (2) is a major pivot; otherwise 3|2 (Mon-Wed | Thu-Fri)
    early = sum(1 for wd in (0, 1) if wd in red_days)
    late = sum(1 for wd in (2, 3, 4) if wd in red_days)
    return 23 if (early >= 1 and 2 in red_days and late >= 2) else 32


def main():
    monday, red_days = fetch_usd_red_days()
    if monday is None:
        today = dt.date.today()
        monday = today - dt.timedelta(days=today.weekday())
    val = compute_split(red_days)
    key = monday.strftime("%Y%m%dT")
    rows = []
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, "r", newline="") as f:
            rows = [r for r in csv.reader(f) if r and r[0] != key]
    rows.append([key, str(val), str(val), str(val), str(val), "0"])
    rows.sort(key=lambda r: r[0])
    with open(CSV_PATH, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    print(f"Updated {key} -> {val} (red_days={sorted(red_days)})")


if __name__ == "__main__":
    main()
