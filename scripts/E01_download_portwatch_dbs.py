"""E1: download the PortWatch ports and chokepoints databases (raw pages), flatten ports to CSV.
Re-runnable: pages already on disk are not downloaded again."""
import csv
import json

from E_common import BASE, INTERIM, RAW, get, log, save_raw

SCRIPT = "scripts/E01_download_portwatch_dbs.py"


def download(service, prefix):
    url = f"{BASE}/{service}/FeatureServer/0/query"
    pages, offset, n = [], 0, 1
    while True:
        path = RAW / f"{prefix}_page_{n}.json"
        if path.exists():
            data = json.loads(path.read_bytes())
            status = "skipped (exists)"
        else:
            r = get(url, {"where": "1=1", "outFields": "*", "orderByFields": "ObjectId",
                          "resultOffset": offset, "resultRecordCount": 1000, "f": "json"})
            data = r.json()
            if "error" in data:
                log(SCRIPT, url, "-", "-", f"SERVICE ERROR: {data['error']}")
                raise SystemExit(f"STOP: {service} returned {data['error']}")
            save_raw(path, r, f"IMF PortWatch {service}", len(data["features"]),
                     f"page {n}, offset {offset}")
            status = f"HTTP {r.status_code}"
        rows = len(data["features"])
        pages.append(data)
        log(SCRIPT, f"{service} offset={offset}", path.name, f"{rows}", status)
        print(path.name, rows, status)
        offset += rows
        n += 1
        if not data.get("exceededTransferLimit") or rows == 0:
            return pages


ports = download("PortWatch_ports_database", "ports_db")
download("PortWatch_chokepoints_database", "chokepoints_db")

fields = [f["name"] for f in ports[0]["fields"]]
rows = [ft["attributes"] for p in ports for ft in p["features"]]
out = INTERIM / "ports_db.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
log(SCRIPT, "ports_db_page_*.json", "data/interim/ports_db.csv", f"{len(rows)} → {len(rows)}",
    f"flatten only, {len(fields)} fields, no cleaning")
print("ports_db.csv", len(rows), len(fields))
