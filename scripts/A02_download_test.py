"""A1 download: full history of 3 test ports and the Strait of Hormuz chokepoint, with paging.
Raw pages are saved unchanged. Flat copies go to data/interim/A/, cut at the freeze date (A-Q1).
Re-runnable: pages already on disk are not downloaded again."""
import csv
import json

from A_common import BASE, FREEZE, INTERIM, RAW, ROOT, fetch_raw, log

SCRIPT = "scripts/A02_download_test.py"
PORTS = {"port543": "Karachi", "port744": "Jebel Ali", "port1201": "Singapore"}
CHOKE = {"chokepoint6": "Strait of Hormuz"}

# IDs are checked against the databases Lane E downloaded (read only)
with (ROOT / "data" / "interim" / "ports_db.csv").open(encoding="utf-8") as f:
    db = {r["portid"]: r["portname"] for r in csv.DictReader(f)}
cdb = json.loads((RAW / "chokepoints_db_page_1.json").read_bytes())
db.update({ft["attributes"]["portid"]: ft["attributes"]["portname"] for ft in cdb["features"]})
for pid, name in {**PORTS, **CHOKE}.items():
    if db.get(pid) != name:
        raise SystemExit(f"STOP: {pid} is {db.get(pid)!r} in the database, expected {name!r}")


def download(service, pid, stem):
    url = f"{BASE}/{service}/FeatureServer/0/query"
    where = f"portid='{pid}'"
    expected = fetch_raw(RAW / f"{stem}_{pid}_count.json", url,
                         {"where": where, "returnCountOnly": "true", "f": "json"},
                         f"{service} count {pid}", "row count for completeness check", SCRIPT)["count"]
    rows, fields, offset, n = [], None, 0, 1
    while True:
        data = fetch_raw(RAW / f"{stem}_{pid}_page_{n}.json", url,
                         {"where": where, "outFields": "*", "orderByFields": "date",
                          "resultOffset": offset, "resultRecordCount": 1000, "f": "json"},
                         f"{service} {pid}", f"{pid} page {n}, offset {offset}", SCRIPT)
        feats = data.get("features", [])
        fields = fields or [x["name"] for x in data.get("fields", [])]
        rows += [x["attributes"] for x in feats]
        offset += len(feats)
        n += 1
        if not data.get("exceededTransferLimit") or not feats:
            break
    ids = {r["ObjectId"] for r in rows}
    print(pid, "expected", expected, "got", len(rows), "unique ObjectId", len(ids))
    if len(rows) != expected or len(ids) != len(rows):
        log(SCRIPT, pid, "-", f"{expected} → {len(rows)}", "STOP: paging mismatch")
        raise SystemExit(f"STOP: {pid} expected {expected}, got {len(rows)} ({len(ids)} unique)")
    return fields, rows


def write_csv(name, fields, rows):
    kept = [r for r in rows if r["date"] <= FREEZE]
    INTERIM.mkdir(parents=True, exist_ok=True)
    with (INTERIM / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(kept)
    log(SCRIPT, "raw pages", f"data/interim/A/{name}", f"{len(rows)} → {len(kept)}",
        f"flatten; {len(rows) - len(kept)} rows after freeze {FREEZE} excluded (A-Q1)")
    print(name, "raw", len(rows), "kept", len(kept), "cut", len(rows) - len(kept))


port_rows, port_fields = [], None
for pid in PORTS:
    port_fields, r = download("Daily_Ports_Data", pid, "A1_ports")
    port_rows += r
write_csv("A1_ports_test.csv", port_fields, port_rows)

for pid in CHOKE:
    fields, r = download("Daily_Chokepoints_Data", pid, "A1_chokepoints")
    write_csv("A1_hormuz.csv", fields, r)
