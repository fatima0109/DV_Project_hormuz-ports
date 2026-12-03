"""A1 evidence for D-07, server-side over the whole Daily_Ports_Data service (counts only):
rows with portcalls = 0, rows with portcalls NULL, and rows per port (is the grid full?).
Re-runnable (skips files on disk)."""
import json

from A_common import BASE, RAW, fetch_raw

SCRIPT = "scripts/A03_probe_zero_evidence.py"
URL = f"{BASE}/Daily_Ports_Data/FeatureServer/0/query"

for name, where in (("zero", "portcalls=0"), ("null", "portcalls IS NULL"),
                    ("after_freeze", "date > date '2026-11-27'")):
    d = fetch_raw(RAW / f"A1_ports_all_{name}_count.json", URL,
                  {"where": where, "returnCountOnly": "true", "f": "json"},
                  f"Daily_Ports_Data count where {where}", "D-07 evidence", SCRIPT)
    print(where, d["count"])

stats = json.dumps([{"statisticType": "count", "onStatisticField": "ObjectId", "outStatisticFieldName": "n"}])
rows, offset, n = [], 0, 1
while True:
    d = fetch_raw(RAW / f"A1_ports_all_rows_per_port_page_{n}.json", URL,
                  {"where": "1=1", "groupByFieldsForStatistics": "portid", "outStatistics": stats,
                   "orderByFields": "portid", "resultOffset": offset, "resultRecordCount": 1000, "f": "json"},
                  "Daily_Ports_Data rows per portid", f"page {n}, offset {offset}", SCRIPT)
    feats = d.get("features", [])
    rows += [f["attributes"] for f in feats]
    offset += len(feats)
    n += 1
    if not d.get("exceededTransferLimit") or not feats:
        break
ns = [r["n"] for r in rows]
print("ports", len(rows), "unique", len({r['portid'] for r in rows}), "min", min(ns), "max", max(ns), "sum", sum(ns))
