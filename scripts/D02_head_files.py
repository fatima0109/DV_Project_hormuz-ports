"""D1: ask for the size and type of candidate files (HEAD only, nothing downloaded).

Usage: D02_head_files.py <url> [<url> ...]
Results are appended to data/interim/D/head_checks.csv.
"""
import csv
import datetime as dt
import sys

import requests

from D_common import INTERIM, UA, log

INTERIM.mkdir(parents=True, exist_ok=True)
path = INTERIM / "head_checks.csv"
done = set()
if path.exists():
    with path.open(encoding="utf-8") as f:
        done = {row["url"] for row in csv.DictReader(f)}
new_file = not path.exists()
with path.open("a", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    if new_file:
        w.writerow(["url", "http_status", "content_type", "bytes", "checked_utc", "error"])
    for url in sys.argv[1:]:
        if url in done:
            continue
        status = ctype = size = error = ""
        try:
            r = requests.head(url, headers=UA, timeout=60, allow_redirects=True)
            status, ctype = r.status_code, r.headers.get("Content-Type", "")
            size = r.headers.get("Content-Length", "")
        except requests.RequestException as e:
            error = f"{type(e).__name__}: {e}"[:300]
        w.writerow([url, status, ctype, size, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), error])
        log("scripts/D02_head_files.py", url, "data/interim/D/head_checks.csv", "-", f"HEAD {status} {size} bytes {error}")
        print(status, size, ctype, url, error)
