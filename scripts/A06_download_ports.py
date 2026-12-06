"""A2, ports: full history of every port in data/clean/dim_port.csv from Daily_Ports_Data.
One raw JSON per port per page. The combined raw CSV keeps every downloaded row as text; the copy in
data/interim/A/ is cut at the freeze date (A-Q1, A-Q7). Resume-safe (skips files on disk), 0.5 s pause,
2 retries, then log and continue with the next port."""
import csv
import datetime as dt
import json

import requests

from A_common import BASE, FREEZE, INTERIM, RAW, ROOT, fetch_raw, log, sha256

SCRIPT = "scripts/A06_download_ports.py"
URL = f"{BASE}/Daily_Ports_Data/FeatureServer/0/query"
DIM = ROOT / "data" / "clean" / "dim_port.csv"
DIM_SHA = "74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446"
RAW_CSV = RAW / "ports_daily_raw.csv"

if sha256(DIM) != DIM_SHA:
    raise SystemExit("STOP: dim_port.csv sha256 differs from the approved file")
with DIM.open(encoding="utf-8-sig") as f:
    IDS = [r["port_id"] for r in csv.DictReader(f)]
if len(IDS) != 70 or len(set(IDS)) != 70 or "port105" in IDS:
    raise SystemExit(f"STOP: unexpected port list ({len(IDS)} ids)")


def fetch(name, params, notes):
    return fetch_raw(RAW / name, URL, params, "Daily_Ports_Data", notes, SCRIPT, retries=2)


rows, fields, failed = [], None, {}
for i, pid in enumerate(IDS, 1):
    try:
        where = f"portid='{pid}'"
        expected = fetch(f"A2_ports_{pid}_count.json",
                         {"where": where, "returnCountOnly": "true", "f": "json"}, f"{pid} count")["count"]
        got, offset, n = [], 0, 1
        while True:
            d = fetch(f"A2_ports_{pid}_page_{n}.json",
                      {"where": where, "outFields": "*", "orderByFields": "date",
                       "resultOffset": offset, "resultRecordCount": 1000, "f": "json"},
                      f"{pid} page {n}, offset {offset}")
            feats = d.get("features", [])
            if feats:
                names = [x["name"] for x in d["fields"]]
                if fields and names != fields:
                    raise ValueError("field list differs between pages")
                fields = names
            got += [x["attributes"] for x in feats]
            offset += len(feats)
            n += 1
            if not d.get("exceededTransferLimit") or not feats:
                break
        if not got or len(got) != expected or len({r["ObjectId"] for r in got}) != expected:
            raise ValueError(f"expected {expected} rows, got {len(got)}")
        rows += got
        print(i, pid, len(got), flush=True)
    except (requests.RequestException, ValueError, SystemExit) as e:
        failed[pid] = str(e)
        log(SCRIPT, pid, "-", "-", f"FAILED: {e}")
        print(i, pid, "FAILED", e, flush=True)

if failed:
    raise SystemExit(f"STOP: {len(failed)} port(s) failed, combined files not written: {failed}")

kept = [r for r in rows if r["date"] <= FREEZE]
for path, data in ((RAW_CSV, rows), (INTERIM / "A2_ports_cut.csv", kept)):
    if path == RAW_CSV and path.exists():
        continue  # data/raw is never rewritten
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
meta_path = RAW / (RAW_CSV.name + ".meta.json")
if not meta_path.exists():
    meta_path.write_text(json.dumps({
        "source": "IMF PortWatch Daily_Ports_Data, combined from A2_ports_*_page_*.json",
        "url": URL, "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "http_status": 200, "rows": len(rows), "sha256": sha256(RAW_CSV),
        "notes": f"{len(IDS)} ports of dim_port.csv (sha256 {DIM_SHA}); all dates, cut at {FREEZE} downstream"},
        indent=2), encoding="utf-8")
log(SCRIPT, "A2_ports_*_page_*.json", "ports_daily_raw.csv + data/interim/A/A2_ports_cut.csv",
    f"{len(rows)} → {len(kept)}", f"{len(IDS)} ports; {len(rows) - len(kept)} rows after freeze {FREEZE} cut")
print("total raw", len(rows), "kept", len(kept), "cut", len(rows) - len(kept),
      "max date downloaded", max(r["date"] for r in rows))
