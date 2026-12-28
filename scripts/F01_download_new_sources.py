"""Lane F, Phase 1 (new design): download the datasets added by the design doc
"Global Maritime Chokepoint Shocks and Pakistan Port Spillovers".

    .venv\\Scripts\\python.exe scripts\\F01_download_new_sources.py

Downloads (resume-safe: a file already on disk is never downloaded or rewritten again):
    IMF PortWatch  portwatch_disruptions_database  -> data/raw/portwatch/F_disruptions_*.json  + disruptions_raw.csv
    IMF PortWatch  disruptions_with_ports          -> data/raw/portwatch/F_disruption_ports_*.json + disruption_ports_raw.csv
    IMF PortWatch  climate_scenarios_climate_risk  -> data/raw/portwatch/F_climate_*.json + climate_scenarios_raw.csv
    straits.live   /data/oil.csv, /data/events.csv -> data/raw/straits_live/ (bytes unchanged)
Each file gets a .meta.json sidecar (source, url, time, rows, sha256), as in the other lanes.
Nothing is cleaned here. PortWatch is down for maintenance on Tuesdays 16:00-19:00 PKT; the script refuses to run then.
"""
import csv
import datetime as dt
import hashlib
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PW = ROOT / "data" / "raw" / "portwatch"
SL = ROOT / "data" / "raw" / "straits_live"
LOG = ROOT / "reports" / "agent_log_F.md"
BASE = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
PKT = dt.timezone(dt.timedelta(hours=5))
SCRIPT = "scripts/F01_download_new_sources.py"
LAYERS = [  # (service, file prefix, combined csv, page size)
    ("portwatch_disruptions_database", "F_disruptions", "disruptions_raw.csv", 1000),
    ("disruptions_with_ports", "F_disruption_ports", "disruption_ports_raw.csv", 1000),
    ("climate_scenarios_climate_risk", "F_climate", "climate_scenarios_raw.csv", 2000),
]
STRAITS = ["oil.csv", "events.csv"]


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def log(inp, out, rows, notes):
    if not LOG.exists():
        LOG.write_text("# Agent log · Lane F\n\n| Time (PKT) | Script | Input | Output | Rows | Notes |\n"
                       "|---|---|---|---|---|---|\n", encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"| {dt.datetime.now(PKT):%Y-%m-%d %H:%M} | {SCRIPT} | {inp} | {out} | {rows} | {notes} |\n")


def meta(path, source, url, status, rows, notes):
    Path(str(path) + ".meta.json").write_text(json.dumps({
        "source": source, "url": url,
        "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "http_status": status, "rows": rows, "sha256": sha256(path), "notes": notes}, indent=2), encoding="utf-8")


def get(url, params=None):
    for attempt in range(3):
        time.sleep(0.5)
        try:
            r = requests.get(url, params=params, timeout=120)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == 2:
                raise


def fetch_json(path, url, params, source, notes):
    if path.exists():
        return json.loads(path.read_bytes())
    r = get(url, params)
    data = r.json()
    if "error" in data:
        raise SystemExit(f"STOP: {source} returned {data['error']}")
    path.write_bytes(r.content)
    meta(path, source, r.url, r.status_code, len(data.get("features", [])), notes)
    return data


def layer(service, prefix, out_csv, size):
    url = f"{BASE}/{service}/FeatureServer/0/query"
    expected = fetch_json(PW / f"{prefix}_count.json", url, {"where": "1=1", "returnCountOnly": "true", "f": "json"},
                          service, "row count")["count"]
    rows, fields, offset, n = [], None, 0, 1
    while True:
        d = fetch_json(PW / f"{prefix}_page_{n}.json", url,
                       {"where": "1=1", "outFields": "*", "orderByFields": "ObjectId", "returnGeometry": "false",
                        "resultOffset": offset, "resultRecordCount": size, "f": "json"},
                       service, f"page {n}, offset {offset}")
        feats = d.get("features", [])
        fields = fields or [x["name"] for x in d["fields"]]
        rows += [x["attributes"] for x in feats]
        offset += len(feats)
        n += 1
        if not feats or offset >= expected:
            break
    ids = {r["ObjectId"] for r in rows}
    if len(rows) != expected or len(ids) != expected:
        raise SystemExit(f"STOP: {service} expected {expected} rows, got {len(rows)} ({len(ids)} distinct)")
    path = PW / out_csv
    if not path.exists():  # data/raw is never rewritten
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        meta(path, f"IMF PortWatch {service}, combined from {prefix}_page_*.json", url, 200, len(rows),
             "all rows, all fields, no geometry; epoch-ms dates kept as published")
        log(service, f"data/raw/portwatch/{out_csv}", len(rows), f"{n - 1} pages; count check {expected} = {len(rows)}")
    print(f"{service}: {len(rows)} rows (expected {expected}), {len(fields)} fields")


def straits(name):
    path = SL / name
    if path.exists():
        print(f"straits.live {name}: already on disk")
        return
    r = get(f"https://straits.live/data/{name}")
    if "csv" not in r.headers.get("content-type", ""):
        raise SystemExit(f"STOP: straits.live {name} did not return CSV ({r.headers.get('content-type')})")
    path.write_bytes(r.content)
    rows = len(r.content.decode("utf-8").splitlines()) - 1
    meta(path, "straits.live (independent tracker)", r.url, r.status_code, rows,
         "rolling feed: the site keeps only a recent window; this is a snapshot at download time")
    log(r.url, f"data/raw/straits_live/{name}", rows, "snapshot of a rolling feed")
    print(f"straits.live {name}: {rows} rows")


def main():
    now = dt.datetime.now(PKT)
    if now.weekday() == 1 and 16 <= now.hour < 19:
        raise SystemExit("STOP: PortWatch maintenance window (Tuesday 16:00-19:00 PKT); run later")
    PW.mkdir(parents=True, exist_ok=True)
    SL.mkdir(parents=True, exist_ok=True)
    for args in LAYERS:
        layer(*args)
    for name in STRAITS:
        straits(name)


if __name__ == "__main__":
    main()
