"""A2, chokepoint part: full history of the 4 approved chokepoints (Q-A-4), all dates.
Raw pages and the combined raw CSV keep every row; the copy in data/interim/A/ is cut at the
freeze date (A-Q1, A-Q7) and the cut rows are reported. Resume-safe (skips files on disk)."""
import csv
import datetime as dt
import json

import requests

from A_common import BASE, FREEZE, INTERIM, RAW, fetch_raw, log, sha256

SCRIPT = "scripts/A05_download_chokepoints.py"
IDS = ["chokepoint6", "chokepoint4", "chokepoint1", "chokepoint7"]
URL = f"{BASE}/Daily_Chokepoints_Data/FeatureServer/0/query"
RAW_CSV = RAW / "chokepoints_daily_raw.csv"


def fetch(name, params, notes):
    return fetch_raw(RAW / name, URL, params, "Daily_Chokepoints_Data", notes, SCRIPT, retries=2)


rows, fields, failed = [], None, []
for pid in IDS:
    try:
        where = f"portid='{pid}'"
        expected = fetch(f"A2_chokepoints_{pid}_count.json",
                         {"where": where, "returnCountOnly": "true", "f": "json"}, f"{pid} count")["count"]
        got, offset, n = [], 0, 1
        while True:
            d = fetch(f"A2_chokepoints_{pid}_page_{n}.json",
                      {"where": where, "outFields": "*", "orderByFields": "date",
                       "resultOffset": offset, "resultRecordCount": 1000, "f": "json"},
                      f"{pid} page {n}, offset {offset}")
            feats = d.get("features", [])
            fields = fields or [x["name"] for x in d["fields"]]
            got += [x["attributes"] for x in feats]
            offset += len(feats)
            n += 1
            if not d.get("exceededTransferLimit") or not feats:
                break
        if len(got) != expected or len({r["ObjectId"] for r in got}) != expected:
            raise SystemExit(f"STOP: {pid} expected {expected}, got {len(got)}")
        rows += got
    except requests.RequestException as e:
        failed.append(pid)
        log(SCRIPT, pid, "-", "-", f"FAILED after 2 retries: {e}")

whole = fetch("A2_chokepoints_all_after_freeze_count.json",
              {"where": f"date > date '{FREEZE}'", "returnCountOnly": "true", "f": "json"},
              "rows after freeze, whole service")["count"]
if failed:
    raise SystemExit(f"STOP: failed {failed}; combined CSV not written")

kept = [r for r in rows if r["date"] <= FREEZE]
for path, data in ((RAW_CSV, rows), (INTERIM / "A2_chokepoints_cut.csv", kept)):
    if path == RAW_CSV and path.exists():
        continue  # data/raw is never rewritten
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
meta_path = RAW / (RAW_CSV.name + ".meta.json")
if not meta_path.exists():
    meta_path.write_text(json.dumps({
        "source": "IMF PortWatch Daily_Chokepoints_Data, combined from A2_chokepoints_*_page_*.json",
        "url": URL, "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "http_status": 200, "rows": len(rows), "sha256": sha256(RAW_CSV),
        "notes": f"4 chokepoints, all dates; rows after {FREEZE} are kept here and cut downstream"}, indent=2), encoding="utf-8")
log(SCRIPT, "A2_chokepoints_*_page_*.json", "chokepoints_daily_raw.csv + data/interim/A/A2_chokepoints_cut.csv",
    f"{len(rows)} → {len(kept)}", f"{len(rows) - len(kept)} rows after freeze {FREEZE} cut in interim copy; raw keeps all")

for pid in IDS:
    r = [x for x in rows if x["portid"] == pid]
    cut = sorted(x["date"] for x in r if x["date"] > FREEZE)
    k = [x["date"] for x in r if x["date"] <= FREEZE]
    print(pid, r[0]["portname"], "raw", len(r), "kept", len(k), len(set(k)), min(k), max(k), "cut", len(cut), cut)
print("total raw", len(rows), "kept", len(kept), "cut", len(rows) - len(kept), "| whole service after freeze", whole)

# Hormuz: compare with the A1 copy (revision check)
a1 = [x["attributes"] for p in sorted(RAW.glob("A1_chokepoints_chokepoint6_page_?.json"))
      for x in json.loads(p.read_bytes())["features"]]
a2 = [x for x in rows if x["portid"] == "chokepoint6"]
print("Hormuz A1 vs A2 identical:", a1 == a2, len(a1), len(a2))

# rows after freeze in the A1 test-port pages
a1p = [x["attributes"] for p in RAW.glob("A1_ports_port*_page_?.json") for x in json.loads(p.read_bytes())["features"]]
print("A1 test ports raw", len(a1p), "after freeze", sum(x["date"] > FREEZE for x in a1p))
