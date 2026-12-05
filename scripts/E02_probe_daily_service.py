"""Record the failure of the documented daily-ports service and metadata of look-alike services.
Evidence only: no port-day data is downloaded. Re-runnable (skips if the probe file exists)."""
import datetime as dt
import json

from E_common import BASE, RAW, get, log, sha256

SCRIPT = "scripts/E02_probe_daily_service.py"
OUT = RAW / "laneE_calls_service_probe.json"
SERVICES = ["Daily_Trade_Data", "Daily_Ports_Data", "Daily_Trade_Data_TEST4",
            "Daily_Trade_Data_REG", "Daily_Trade_Data_WLD"]

if OUT.exists():
    print(f"{OUT.name} exists, skipping")
    raise SystemExit(0)

probe = {"probe_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "services": {}}
for s in SERVICES:
    url = f"{BASE}/{s}/FeatureServer/0"
    r = get(url + "/query", {"where": "1=1", "returnCountOnly": "true", "f": "json"})
    entry = {"url": url, "http_status": r.status_code, "count_response": r.json()}
    entry["metadata"] = get(url, {"f": "json"}).json()
    if "error" not in entry["count_response"]:
        stats = [{"statisticType": t, "onStatisticField": "date", "outStatisticFieldName": f"d{t}"}
                 for t in ("min", "max")]
        entry["date_range_response"] = get(url + "/query", {
            "where": "1=1", "outStatistics": json.dumps(stats), "f": "json"}).json()
    probe["services"][s] = entry
    print(s, entry["count_response"])

# portal's own dataset search (the "API link" check required by E1 step 1)
r = get("https://portwatch.imf.org/api/search/v1/collections/dataset/items", {"q": "daily", "limit": 20})
probe["portal_search"] = {"url": r.url, "http_status": r.status_code, "response": r.json()}

OUT.write_text(json.dumps(probe, indent=1), encoding="utf-8")
meta = {"source": "IMF PortWatch / ArcGIS service metadata probe", "url": BASE,
        "download_utc": probe["probe_utc"], "http_status": 200, "rows": len(SERVICES),
        "sha256": sha256(OUT), "notes": "metadata, counts and date ranges only; no port-day rows"}
(RAW / (OUT.name + ".meta.json")).write_text(json.dumps(meta, indent=2), encoding="utf-8")
log(SCRIPT, "5 service endpoints + portal dataset search", "data/raw/portwatch/" + OUT.name, "-",
    "Daily_Trade_Data: error 499 'Item does not exist or is inaccessible' (also failed on 2 earlier manual tries). STOP.")
