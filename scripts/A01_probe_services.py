"""A1 probe: (1) portal dataset search to confirm the current service names,
(2) service metadata (field names and types), one sample record, total count and date range
for the daily ports and daily chokepoints services. Re-runnable (skips files on disk)."""
from A_common import BASE, RAW, fetch_raw
import json

SCRIPT = "scripts/A01_probe_services.py"
PORTAL = "https://portwatch.imf.org/api/search/v1/collections/dataset/items"

for q in ("chokepoint", "daily"):
    d = fetch_raw(RAW / f"A1_portal_search_{q}.json", PORTAL, {"q": q, "limit": 50},
                  f"PortWatch portal dataset search q={q}", "service-name check", SCRIPT)
    print(f"--- portal search q={q}: {len(d.get('features', []))} items")
    for f in d.get("features", []):
        p = f["properties"]
        print("  ", p.get("title") or p.get("name"), "|", p.get("type"), "|", p.get("url"))

stats = json.dumps([{"statisticType": t, "onStatisticField": "date", "outStatisticFieldName": f"d{t}"}
                    for t in ("min", "max")])
for key, service in (("ports", "Daily_Ports_Data"), ("chokepoints", "Daily_Chokepoints_Data")):
    layer = f"{BASE}/{service}/FeatureServer/0"
    meta = fetch_raw(RAW / f"A1_{key}_service_metadata.json", layer, {"f": "json"},
                     f"{service} layer metadata", "field list and types", SCRIPT)
    sample = fetch_raw(RAW / f"A1_{key}_sample_record.json", layer + "/query",
                       {"where": "1=1", "resultRecordCount": 1, "outFields": "*", "f": "json"},
                       f"{service} one record", "probe", SCRIPT)
    count = fetch_raw(RAW / f"A1_{key}_count.json", layer + "/query",
                      {"where": "1=1", "returnCountOnly": "true", "f": "json"},
                      f"{service} total count", "probe", SCRIPT)
    rng = fetch_raw(RAW / f"A1_{key}_daterange.json", layer + "/query",
                    {"where": "1=1", "outStatistics": stats, "f": "json"},
                    f"{service} min/max date", "probe", SCRIPT)
    print(f"=== {service}: name={meta.get('name')} maxRecordCount={meta.get('maxRecordCount')}")
    for f in meta["fields"]:
        print("  ", f["name"], f["type"])
    print("sample:", sample["features"][0]["attributes"])
    print("count:", count, "range:", rng["features"][0]["attributes"])
