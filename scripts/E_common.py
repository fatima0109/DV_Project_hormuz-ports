"""Shared helpers for Lane E scripts."""
import datetime as dt
import hashlib
import json
import math
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "portwatch"
INTERIM = ROOT / "data" / "interim"
LOG = ROOT / "reports" / "agent_log_E.md"
BASE = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
PKT = dt.timezone(dt.timedelta(hours=5))


def log(script, inp, out, rows, notes):
    stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"| {stamp} | {script} | {inp} | {out} | {rows} | {notes} |\n")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def get(url, params, retries=2):
    """GET with a 0.5 s pause and up to `retries` retries on transport/HTTP errors."""
    for attempt in range(retries + 1):
        time.sleep(0.5)
        try:
            r = requests.get(url, params=params, timeout=120)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == retries:
                raise


def save_raw(path, response, source, rows, notes):
    """Write the response bytes unchanged plus the .meta.json sidecar."""
    path.write_bytes(response.content)
    meta = {
        "source": source,
        "url": response.url,
        "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "http_status": response.status_code,
        "rows": rows,
        "sha256": sha256(path),
        "notes": notes,
    }
    Path(str(path) + ".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371.0088 * math.asin(math.sqrt(a))
