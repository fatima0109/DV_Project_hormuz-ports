"""D2: KPT tonnage-report queries (Q-D-2 A).

  D07_kpt_tonnage.py test     one April 2026 try (at most two more tries are allowed by Q-D-2)
  D07_kpt_tonnage.py months   one request per month Jan 2024 - Nov 2026, only after a good test

A page counts as data only if it echoes exactly the requested date range.
Answers that are not data are logged and kept in data/interim/D/, never in data/raw/.
"""
import calendar
import csv
import datetime as dt
import html
import re
import sys
import time

from D_common import INTERIM, PKT, RAW, fetch, log, save_raw, sha256

BASE = "https://kpt.gov.pk/pages/86/tonnage-report"
OUT = RAW / "kpt_tonnage"
TRIES = INTERIM / "kpt_april_tries.csv"


def url_for(y, m):
    last = calendar.monthrange(y, m)[1]
    return f"{BASE}?dtStart={m:02d}%2F01%2F{y}&dtEnd={m:02d}%2F{last}%2F{y}"


def classify(body, y, m):
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())
    last = calendar.monthrange(y, m)[1]
    mon = calendar.month_abbr[m]
    if "Shipping Information Data is updating" in text:
        return "data is updating", ""
    echo = re.search(r"From : (\S+) to (\S+)", text)
    if not echo:
        return "no 'From : ... to ...' line", ""
    got = f"{echo.group(1)} to {echo.group(2)}"
    if got != f"{mon}-01-{y} to {mon}-{last:02d}-{y}":
        return "wrong date range echoed", got
    return "data", got


def one(y, m):
    """Request one month once (transport errors retried once). Returns the status word."""
    url = url_for(y, m)
    path = OUT / f"kpt_tonnage_{y}-{m:02d}.html"
    if path.exists():
        return "data"
    r, errors = fetch(url, attempts=2)
    if r is None:
        status, got = "request failed: " + " ;; ".join(errors), ""
    else:
        status, got = classify(r.text, y, m)
    if status == "data":
        OUT.mkdir(parents=True, exist_ok=True)
        save_raw(path, r, "KPT tonnage report query (Q-D-2)", None, "echoed range: " + got)
        log("scripts/D07_kpt_tonnage.py", url, f"data/raw/pakistan_official/kpt_tonnage/{path.name}", "-", f"data, {got}, sha256 {sha256(path)[:12]}")
    else:
        log("scripts/D07_kpt_tonnage.py", url, "-", "-", f"NOT data: {status} {got}")
    return status


if sys.argv[1] == "test":
    status = one(2026, 4)
    INTERIM.mkdir(parents=True, exist_ok=True)
    new = not TRIES.exists()
    with TRIES.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time_pkt", "status"])
            w.writerow(["2026-12-03 about 16:46 (CP1-D1, two requests)", "data is updating"])
        w.writerow([dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M"), status])
    print("April 2026:", status)
else:
    if not (OUT / "kpt_tonnage_2026-04.html").exists():
        sys.exit("April 2026 test has not succeeded; monthly queries are not allowed (Q-D-2).")
    bad = []
    for y in (2024, 2025, 2026):
        for m in range(1, 13):
            if (y, m) > (2026, 11):
                break
            status = one(y, m)
            print(f"{y}-{m:02d}", status, flush=True)
            bad = bad + [(f"{y}-{m:02d}", status)] if status != "data" else bad
            if len(bad) >= 2 and status != "data":
                sys.exit(f"stopping after two months without data: {bad}")
            time.sleep(4)
    print("months without data:", bad)
