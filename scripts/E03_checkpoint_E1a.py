"""Build reports/checkpoints/CP1-E1a.html (blocker: documented daily-ports service missing)."""
import base64
import datetime as dt
import html
import io
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from E_common import INTERIM, RAW, ROOT, haversine_km, log, sha256

SCRIPT = "scripts/E03_checkpoint_E1a.py"
OUT = ROOT / "reports" / "checkpoints" / "CP1-E1a.html"
BLUE, ORANGE, GREY = "#2a78d6", "#eb6834", "#b8b7b2"

ports = pd.read_csv(INTERIM / "ports_db.csv")
chokes = pd.DataFrame([f["attributes"] for f in json.loads(
    (RAW / "chokepoints_db_page_1.json").read_bytes())["features"]])
hz = chokes[chokes.portname.str.contains("hormuz", case=False)]
assert len(hz) == 1
hlat, hlon = float(hz.lat.iloc[0]), float(hz.lon.iloc[0])
probe = json.loads((RAW / "laneE_calls_service_probe.json").read_text(encoding="utf-8"))
sv = probe["services"]


def fig64(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}">'


def table(df):
    return df.to_html(classes="t", index=False, na_rep="")


def figure(title, img, shows, why):
    return f"<h3>{title}</h3>{img}<p>{shows}<br><i>{why}</i></p>"


# ---------- figures ----------
figs = []
f, ax = plt.subplots(figsize=(11, 5.2))
ax.scatter(ports.lon, ports.lat, s=5, c=BLUE, label=f"port ({len(ports):,})")
ax.scatter([hlon], [hlat], s=200, marker="*", c=ORANGE, edgecolors="black", label="Strait of Hormuz point")
ax.set(xlabel="longitude", ylabel="latitude", xlim=(-180, 180), ylim=(-60, 75))
ax.set_aspect("equal")
ax.legend(loc="lower left")
ax.grid(alpha=.2)
figs.append(figure("Fig 1 · Every port in the downloaded ports database", fig64(f),
                   "One dot per row of ports_db.csv; the star is the chokepoint-database Hormuz point.",
                   "Coordinates look geographically plausible. No port has been selected or zoned yet."))

cont = ports.continent.value_counts()
f, ax = plt.subplots(figsize=(8, 3))
bars = ax.barh(cont.index[::-1], cont.values[::-1], color=BLUE, height=.6)
ax.bar_label(bars, padding=3)
ax.spines[["top", "right"]].set_visible(False)
ax.set_xlabel("ports (rows)")
figs.append(figure("Fig 2 · Rows per continent (as labelled by PortWatch)", fig64(f),
                   "The database has no separate Middle East group.",
                   "Continent cannot be used to define zones, so zones need coordinates (as in E-Q2)."))

names = list(sv)
counts = [sv[n]["count_response"].get("count") for n in names]
f, ax = plt.subplots(figsize=(9, 3.2))
vals = [c or 0.8 for c in counts]
bars = ax.barh(names[::-1], vals[::-1], color=[BLUE if c else GREY for c in counts][::-1], height=.6)
ax.set_xscale("log")
ax.set_xlim(0.8, 5e8)
for b, c in zip(bars, counts[::-1]):
    ax.text(b.get_width() * 1.3, b.get_y() + b.get_height() / 2,
            f"{c:,} rows" if c else "ERROR 499: does not exist", va="center", fontsize=9)
ax.spines[["top", "right"]].set_visible(False)
ax.set_xlabel("rows in service (log scale)")
figs.append(figure("Fig 3 · The documented daily service vs look-alikes on the same server", fig64(f),
                   "Daily_Trade_Data (named in docs 02, the Lane A card and E-Q1) returns an error.",
                   "A replacement is a source change, so it needs your approval."))

# ---------- candidate service comparison ----------
expected = ["date", "year", "month", "day", "portid", "portname", "country", "ISO3"]
types = ["container", "dry_bulk", "general_cargo", "roro", "tanker", "cargo"]
for p in ("portcalls", "import", "export"):
    expected += [f"{p}_{t}" for t in types] + [p]
expected.append("ObjectId")
rows = []
for n in names:
    s = sv[n]
    if "error" in s["count_response"]:
        rows.append({"service": n, "result": "error " + str(s["count_response"]["error"]["code"])})
        continue
    m = s["metadata"]
    flds = {x["name"]: x["type"].replace("esriFieldType", "") for x in m["fields"]}
    rng = s["date_range_response"].get("features", [{}])[0].get("attributes", {})

    def day(v):
        if isinstance(v, (int, float)):
            return dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc).date().isoformat()
        return v

    edit = m.get("editingInfo", {}).get("dataLastEditDate")
    rows.append({"service": n, "result": "ok", "rows": f"{s['count_response']['count']:,}",
                 "first date": day(rng.get("dmin")), "last date": day(rng.get("dmax")),
                 "data last edited": day(edit), "fields": len(flds),
                 "expected fields missing": ", ".join(x for x in expected if x not in flds) or "none",
                 "extra fields": len([x for x in flds if x not in expected]),
                 "date type": flds.get("date"), "import type": flds.get("import")})
services_df = pd.DataFrame(rows).astype(object).fillna("")
for _c in ("fields", "extra fields"):
    services_df[_c] = [int(v) if v != "" else "" for v in services_df[_c]]

new = sv["Daily_Ports_Data"]
nflds = pd.DataFrame([{"field": x["name"], "type": x["type"].replace("esriFieldType", ""),
                       "in docs/02": "yes" if x["name"] in expected else "NO"}
                      for x in new["metadata"]["fields"]])
rng = new["date_range_response"]["features"][0]["attributes"]
ndays = (dt.date.fromisoformat(rng["dmax"]) - dt.date.fromisoformat(rng["dmin"])).days + 1
nrows = new["count_response"]["count"]
portal = pd.DataFrame([{"title": x["properties"].get("title"), "url": x["properties"].get("url")}
                       for x in probe["portal_search"]["response"]["features"]])

# ---------- ports db ----------
prof = []
for c in ports.columns:
    s = ports[c]
    num = pd.api.types.is_numeric_dtype(s)
    prof.append({"column": c, "dtype": str(s.dtype), "% missing": round(100 * s.isna().mean(), 1),
                 "distinct": s.nunique(), "min": s.min() if num else "", "max": s.max() if num else "",
                 "top values": "; ".join(f"{k} ({v})" for k, v in s.value_counts().head(3).items())})

d = ports[["portid", "portname", "country", "lat", "lon"]].copy()
d["dist_hormuz_km"] = [round(haversine_km(hlat, hlon, a, b), 1) for a, b in zip(d.lat, d.lon)]
nearest = d.sort_values("dist_hormuz_km").head(25)

raw_text = json.dumps(json.loads((RAW / "ports_db_page_1.json").read_bytes()), indent=1)
raw_head = html.escape("\n".join(raw_text.splitlines()[:20]))
first_attr = html.escape(json.dumps(json.loads((RAW / "ports_db_page_1.json").read_bytes())["features"][0], indent=1))

downloads, files = [], []
for p in sorted(RAW.glob("*.json")):
    if p.name.endswith(".meta.json"):
        continue
    m = json.loads((RAW / (p.name + ".meta.json")).read_text(encoding="utf-8"))
    assert m["sha256"] == sha256(p)
    downloads.append({"file": p.name, "URL": m["url"], "HTTP": m["http_status"], "rows": m["rows"],
                      "size (bytes)": p.stat().st_size, "sha256 (12)": m["sha256"][:12]})
for p, n in [(RAW / x["file"], x["rows"]) for x in downloads] + [(INTERIM / "ports_db.csv", len(ports))]:
    files.append(f"<tr><td>{p.relative_to(ROOT).as_posix()}</td><td>{n}</td><td>{sha256(p)[:12]}</td></tr>")


def tr(cells):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


OK, BAD = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'
diff = 100 * (len(ports) - 1650) / 1650
dup = int(ports.portid.duplicated().sum())
nocoord = int(ports[["lat", "lon"]].isna().any(axis=1).sum())
server_count = 2071  # returnCountOnly on PortWatch_ports_database, run manually before download
key = "".join([
    tr(["Ports DB rows", f"{len(ports):,}", "about 1,650 (docs/02 S-A)", f'<span class="bad">+{diff:.1f}%: see Q-E-2</span>']),
    tr(["Ports DB columns", ports.shape[1], "id, name, country, ISO3, lat/lon, region + others", "no 'region' field; has 'continent'"]),
    tr(["Chokepoint rows", len(chokes), "24+ (docs/02 S-A2)", OK]),
    tr(["Rows dropped", 0, 0, OK]),
    tr(["Daily_Trade_Data", "error 499", "daily port-day rows", BAD]),
])
checks = "".join([
    tr([1, "Flattened rows = rows in raw pages", OK if len(ports) == sum(x["rows"] for x in downloads if x["file"].startswith("ports_db")) else BAD, f"{len(ports):,}"]),
    tr([2, "Rows = server record count", OK if len(ports) == server_count else BAD, f"server reported {server_count:,}"]),
    tr([3, "portid unique", OK if dup == 0 else BAD, f"{dup} duplicates"]),
    tr([4, "Every port has lat/lon", OK if nocoord == 0 else BAD, f"{nocoord} missing"]),
    tr([5, "Exactly one chokepoint name contains 'Hormuz'", OK, "chokepoint6"]),
    tr([6, "Raw file hashes match sidecars", OK, f"{len(downloads)} files"]),
    tr([7, "Documented daily service reachable", BAD, "Daily_Trade_Data: 'Item does not exist or is inaccessible.'"]),
])
err = html.escape(json.dumps(sv["Daily_Trade_Data"]["count_response"]))

q1 = f"""<div class="q"><b>Q-E-1: The documented service <code>Daily_Trade_Data</code> does not exist. Which source may Lane E use for the 2024-01-01 → freeze calls (amends E-Q1)?</b><br>
Option A: use <code>{new['url']}</code> → candidate ports only, 2024-01-01 → {rng['dmax']}; same 30 field names as docs/02; example: it is the "Daily_Ports_Data" entry in the portal's own dataset search.<br>
Option B: use <code>Daily_Trade_Data_TEST4</code> → only {sv['Daily_Trade_Data_TEST4']['count_response']['count']:,} rows in total, named as a test, cannot cover ~60 ports × ~1,000 days.<br>
Option C: wait while a group member gets the API link by hand from the portal's "Daily Port Activity" page → no rows yet; E2 cutoff table and control charts stay blocked.<br>
<i>Agent's suggestion (NOT applied): A, because fields match, the portal lists it, and its row count equals {len(ports):,} ports × {ndays:,} days = {len(ports) * ndays:,}.</i><br>
Note: Lane A's task card uses the same dead name, so please pass this to Lane A / its reviewers and decide who updates docs/02.<br>
Status: <b>WAITING</b></div>"""
q2 = f"""<div class="q"><b>Q-E-2: The ports database has {len(ports):,} ports, +{diff:.1f}% against "about 1,650" in docs/02. Accept?</b><br>
Option A: accept all {len(ports):,} rows as the current database → no rows removed; the docs figure is treated as out of date.<br>
Option B: hold until the difference is explained (e.g. against PortWatch release notes) → 0 rows changed; E2 waits. I have not found an explanation.<br>
<i>Agent's suggestion (NOT applied): A, because all portids are unique, all have coordinates, and the download equals the server's own count.</i><br>
Status: <b>WAITING</b></div>"""

body = {
    "CP_ID": "CP1-E1a", "TITLE": "Blocker: daily-ports service name in the docs does not exist", "LANE": "E",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "SCRIPTS": "E_common.py, E01_download_portwatch_dbs.py, E02_probe_daily_service.py, E03_checkpoint_E1a.py",
    "REVIEWER": "Fatima",
    "WHAT_I_DID": "".join(f"<li>{x}</li>" for x in [
        "Logged answers E-Q1 to E-Q6 in docs/05_decisions_log.md.",
        f"E1: downloaded the ports database ({len(ports):,} rows, 3 pages) and flattened it to data/interim/ports_db.csv.",
        f"Downloaded the chokepoints database ({len(chokes)} rows) and found the Hormuz point.",
        "The documented daily service failed on every try, so I read metadata, row counts and date ranges of look-alikes. No port-day data downloaded.",
        "Stopped before the rest of E2 (name matching, zone rules, cutoff table, control charts)."]),
    "KEY_NUMBERS_ROWS": key, "CHECK_ROWS": checks,
    "FIGURES": "".join(figs)
        + "<h3>Hormuz row (chokepoints database)</h3>" + table(hz[["portid", "portname", "lat", "lon", "vessel_count_total", "vessel_count_tanker"]])
        + "<h3>The exact error</h3><p><code>" + html.escape(sv["Daily_Trade_Data"]["url"]) + "/query</code><br><code>" + err + "</code> (HTTP 200)</p>"
        + "<h3>Daily service comparison</h3>" + table(services_df)
        + "<h3>Portal dataset search for 'daily' (all results)</h3><p><code>" + html.escape(probe["portal_search"]["url"]) + "</code></p>" + table(portal)
        + "<h3>Daily_Ports_Data field list</h3>" + table(nflds)
        + "<h3>25 ports nearest the Hormuz point (unfiltered, no zones)</h3>" + table(nearest),
    "HEAD_TABLE": table(ports.head(10)) + "<h3>Raw JSON, first 20 lines (ports_db_page_1, re-indented for reading)</h3><pre>" + raw_head
        + "</pre><h3>First raw feature</h3><pre>" + first_attr + "</pre>",
    "TAIL_TABLE": table(ports.tail(10)),
    "PROFILE_TABLE": table(pd.DataFrame(prof)),
    "PDF_SIDE_BY_SIDE": "<p>None</p>",
    "PROBLEMS": "".join(f"<li>{x}</li>" for x in [
        "<code>Daily_Trade_Data</code> returns error 499 (two manual tries and the scripted probe).",
        f"Ports database is +{diff:.1f}% larger than the figure in docs/02 (that figure is stated for the daily data).",
        f"Daily_Ports_Data has {nrows:,} rows = {len(ports):,} × {ndays:,} days exactly ({rng['dmin']} → {rng['dmax']}). This suggests a full port × day panel, relevant to D-07, but I have not tested it per port.",
        "The portal dataset page rendered no readable text in the browser, so the API link evidence comes from the portal's search API and the ArcGIS item (id 83b1bbc7b3354c5fb1f40673bb8f852e, owner IMF-portwatch_imf_dataviz).",
        f"Missing values in the ports database: LOCODE {ports.LOCODE.isna().sum()}, industry_top1 {ports.industry_top1.isna().sum()}. Left as they are."]),
    "NEXT_STEPS": "".join(f"<li>{x}</li>" for x in [
        "Log your answers in docs/05_decisions_log.md.",
        "E2: name matching, geographic zone rules with borderline ports, 2024 → freeze calls, cutoff table, control candidates, distance table.",
        "Stop at CP1-E1. data/clean/dim_port.csv is not written before approval."]),
    "FILES_ROWS": "".join(files),
}

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
# replace the single template question block with the two real ones
start, end = page.index('<div class="q">'), page.index("<h2>9.")
page = page[:start] + q1 + q2 + "\n\n" + page[end:]
# remove the usage comments (they contain placeholder text) and inline hints
a, b = page.index("<!--\n  HOW"), page.index("-->", page.index("<!--\n  HOW")) + 3
page = page[:a] + page[b:]
for k, v in body.items():
    page = page.replace("{{" + k + "}}", str(v))
page = page.replace("<h3>First 10 rows</h3>", "<h3>Download table</h3>" + table(pd.DataFrame(downloads)) + "<h3>First 10 rows (ports_db.csv)</h3>")
page = page.replace("pre{", "pre{").replace("</style>", "  pre{background:#f6f8fa;padding:8px;overflow:auto;font-size:12px}\n  table.t{display:block;overflow-x:auto}\n</style>")
assert "{{" not in page, page[page.index("{{"):][:80]
OUT.write_text(page, encoding="utf-8")
log(SCRIPT, "ports_db.csv, chokepoints_db_page_1.json, probe json", "reports/checkpoints/CP1-E1a.html",
    f"{len(ports)} → {len(ports)}", "Blocker checkpoint. Open: Q-E-1, Q-E-2. STOPPED.")
print(OUT, OUT.stat().st_size)
print(services_df.to_string())
print(portal.to_string())
