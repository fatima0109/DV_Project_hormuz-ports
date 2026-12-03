"""Download Daily_Ports_Data rows, 2024-01-01 -> freeze, for Lane E candidate ports (E-Q1, Q-E-1 = A).
Evidence for port selection only. One raw JSON per port per page; existing files are skipped."""
import json

from E_candidates import download_ids, load_ports
from E_common import BASE, RAW, get, log, save_raw

SCRIPT = "scripts/E04_download_candidate_calls.py"
URL = f"{BASE}/Daily_Ports_Data/FeatureServer/0/query"

ids = download_ids(load_ports())
new = skipped = total = 0
for i, pid in enumerate(ids, 1):
    offset, n = 0, 1
    while True:
        path = RAW / f"laneE_calls_{pid}_page_{n}.json"
        if path.exists():
            data = json.loads(path.read_bytes())
            skipped += 1
        else:
            r = get(URL, {"where": f"portid='{pid}' AND date>=date '2024-01-01'", "outFields": "*",
                          "orderByFields": "date", "resultOffset": offset, "resultRecordCount": 1000, "f": "json"})
            data = r.json()
            if "error" in data:
                log(SCRIPT, pid, "-", "-", f"SERVICE ERROR: {data['error']}")
                raise SystemExit(f"STOP: {pid}: {data['error']}")
            save_raw(path, r, "IMF PortWatch Daily_Ports_Data", len(data["features"]),
                     f"{pid} page {n}; Lane E port-selection evidence only")
            new += 1
        rows = len(data["features"])
        total += rows
        offset += rows
        n += 1
        if not data.get("exceededTransferLimit") or rows == 0:
            break
    if i % 25 == 0:
        print(i, "/", len(ids), flush=True)

log(SCRIPT, f"Daily_Ports_Data, {len(ids)} ports, date>=2024-01-01", "data/raw/portwatch/laneE_calls_*_page_*.json",
    f"{total}", f"new files {new}, skipped {skipped}")
print("ports", len(ids), "rows", total, "new", new, "skipped", skipped)
