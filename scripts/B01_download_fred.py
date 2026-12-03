"""Download FRED Brent CSVs (daily + monthly) unchanged. Skips files already on disk."""
import csv
import datetime as dt
import io
import json
import time

import requests

from B_common import RAW, SERIES, URL, log, sha256

SCRIPT = "B01_download_fred.py"
RAW.mkdir(parents=True, exist_ok=True)

for sid in SERIES:
    url = URL.format(sid)
    path = RAW / f"{sid}.csv"
    if path.exists():
        log(SCRIPT, url, path.name, "-", "skipped (exists)")
        print(sid, "skipped (exists)")
        continue
    for attempt in (1, 2):
        try:
            r = requests.get(url, timeout=90)
            r.raise_for_status()
            break
        except requests.RequestException as e:
            log(SCRIPT, url, "-", "-", f"attempt {attempt} failed: {e!r}")
            print(sid, "attempt", attempt, repr(e))
            if attempt == 2:
                raise SystemExit("STOP: download failed twice")
            time.sleep(5)
    table = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    header, rows = table[0], table[1:]
    if len(header) != 2 or header[0] not in ("observation_date", "DATE") or header[1] != sid:
        log(SCRIPT, url, "-", "-", f"unexpected header {header}; nothing saved")
        raise SystemExit(f"STOP: unexpected header {header}: {r.text[:300]}")
    path.write_bytes(r.content)
    meta = {
        "source": f"FRED {sid}",
        "url": url,
        "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "http_status": r.status_code,
        "rows": len(rows),
        "sha256": sha256(path),
        "notes": "full series as served; no conversion; freeze cut (2026-11-27) not applied to raw",
    }
    (RAW / f"{sid}.csv.meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    log(SCRIPT, url, path.name, len(rows), f"HTTP {r.status_code}; header {header}")
    print(sid, r.status_code, header, len(rows), len(r.content), "bytes")
