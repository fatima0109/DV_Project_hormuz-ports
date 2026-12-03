"""Shared helpers for Lane A scripts."""
import datetime as dt
import hashlib
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "portwatch"
INTERIM = ROOT / "data" / "interim" / "A"
LOG = ROOT / "reports" / "agent_log_A.md"
BASE = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
PKT = dt.timezone(dt.timedelta(hours=5))
FREEZE = "2026-11-27"  # D-09 amended (decision A-Q1)


def log(script, inp, out, rows, notes):
    stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"| {stamp} | {script} | {inp} | {out} | {rows} | {notes} |\n")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def get(url, params, retries=1):
    """GET with a 0.5 s pause and `retries` retries, then raise."""
    for attempt in range(retries + 1):
        time.sleep(0.5)
        try:
            r = requests.get(url, params=params, timeout=120)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == retries:
                raise


def fetch_raw(path, url, params, source, notes, script, retries=1):
    """Download once, save response bytes unchanged plus .meta.json. Skips files already on disk."""
    if path.exists():
        log(script, source, path.name, "-", "skipped (exists)")
        return json.loads(path.read_bytes())
    r = get(url, params, retries)
    data = r.json()
    if "error" in data:
        log(script, r.url, "-", "-", f"SERVICE ERROR: {data['error']}")
        raise SystemExit(f"STOP: {source} returned {data['error']}")
    rows = len(data.get("features", []))
    path.write_bytes(r.content)
    meta = {
        "source": source,
        "url": r.url,
        "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "http_status": r.status_code,
        "rows": rows,
        "sha256": sha256(path),
        "notes": notes,
    }
    Path(str(path) + ".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    log(script, source, path.name, rows, f"HTTP {r.status_code}; {notes}")
    return data
