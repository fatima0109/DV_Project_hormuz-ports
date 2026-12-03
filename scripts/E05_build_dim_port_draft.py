"""E2: candidate port draft (data/interim/dim_port_draft.csv) and the evidence tables behind CP1-E1.
Proposal only: no cutoff applied, no port excluded or approved."""
import json

import pandas as pd

import E_candidates as C
from E_common import INTERIM, RAW, log

SCRIPT = "scripts/E05_build_dim_port_draft.py"

BORDERLINE = {  # port_id -> borderline group shown as a question
    **{i: "Egypt Red Sea / Gulf of Suez" for i in ["port828", "port321", "port71", "port2130", "port2132", "port2131", "port191"]},
    "port2016": "Israel (Eilat)",
    **{i: "African Red Sea shore (Sudan, Eritrea)" for i in ["port977", "port2225", "port1172", "port751"]},
    **{i: "Gulf of Aden / Yemen south coast / N Somalia" for i in ["port27", "port2263", "port2264", "port2392", "port146", "port157"]},
    **{i: "Near the Strait" for i in ["port106", "port107", "port747", "port2486"]},
    **{i: "Outside the proposed boxes" for i in C.OUTSIDE_BORDERLINE},
}


def load_calls():
    rows = []
    for f in sorted(RAW.glob("laneE_calls_port*_page_*.json")) + sorted(RAW.glob("laneE_calls_fso*_page_*.json")):
        if not f.name.endswith(".meta.json"):
            rows += [x["attributes"] for x in json.loads(f.read_bytes())["features"]]
    d = pd.DataFrame(rows)
    d["date"] = pd.to_datetime(d.date)
    return d


def metrics(d):
    freeze = d.date.max()
    y24 = d[d.date.dt.year == 2024].groupby("portid")
    m = pd.DataFrame({
        "days_2024": y24.size(),
        "avg_calls_2024": y24.portcalls.mean(),
        "tanker_share_2024": y24.portcalls_tanker.sum() / y24.portcalls.sum(),
        "container_share_2024": y24.portcalls_container.sum() / y24.portcalls.sum(),
        "avg_tanker_calls_2024": y24.portcalls_tanker.mean(),
        "tanker_share_of_import_t_2024": y24.import_tanker.sum() / y24["import"].sum(),
        "tanker_share_of_export_t_2024": y24.export_tanker.sum() / y24["export"].sum(),
    })
    win = {}
    for y in (2024, 2025, 2026):
        w = d[(d.date >= f"{y}-03-01") & (d.date <= freeze.replace(year=y))]
        win[y] = w.groupby("portid")[["portcalls", "portcalls_tanker", "export_tanker"]].mean()
    for col, name in (("portcalls", "all"), ("portcalls_tanker", "tanker"), ("export_tanker", "tanker_export_t")):
        for base in (2024, 2025):
            m[f"{name}_vs{base}_pct"] = (win[2026][col] / win[base][col].where(win[base][col] > 0) - 1) * 100
    return m, freeze


def build():
    p = C.load_ports()
    d = load_calls()
    m, freeze = metrics(d)
    matches = C.name_matches(p)
    extras = C.extra_controls(p)
    controls = list(C.PRIORITY) + list(C.TO_CHECK) + list(extras.portid) + list(C.FLAGGED_EXPORTERS)
    pool = list(p[p.zone_geo.notna()].portid)
    match_ids = [i for i in matches.port_id if i]
    ids = pool + controls + list(C.OUTSIDE_BORDERLINE)
    ids += [i for i in dict.fromkeys(match_ids) if i not in ids]

    rows = []
    idx = p.set_index("portid")
    for i in ids:
        r = idx.loc[i]
        mm = matches[matches.port_id == i]
        order = ["ambiguous", "partial", "exact"]
        conf = next((c for c in order if c in set(mm.confidence)), "n/a")
        notes = []
        if len(mm):
            notes.append("name match for: " + "; ".join(mm.candidate))
        elif i in pool:
            notes.append("added by proposed geography rule")
        if i in C.PRIORITY:
            notes.append("control: priority")
        elif i in C.TO_CHECK:
            notes.append("control: to check (D-02)")
        elif i in C.FLAGGED_EXPORTERS:
            notes.append("control: comparator, oil exporter named in E-Q4")
        elif i in set(extras.portid):
            notes.append("control: extra proposed by screen")
        if i in BORDERLINE:
            notes.append("borderline: " + BORDERLINE[i])
        if i in C.OUTSIDE_BORDERLINE:
            notes.append(C.OUTSIDE_BORDERLINE[i])
        if i.startswith("fso"):
            notes.append("offshore terminal")
        if i in m.index:
            notes.append(f"2024 avg {m.avg_calls_2024[i]:.2f} calls/day")
        else:
            notes.append("calls not downloaded")
        zone = r.zone_geo if i in pool else ("Z6" if i in controls else "")
        rows.append({"port_id": i, "portname_raw": r.portname, "country": r.country, "ISO3": r.ISO3,
                     "lat": r.lat, "lon": r.lon, "dist_hormuz_km": r.dist_hormuz_km,
                     "proposed_zone": zone, "match_confidence": conf, "note": " | ".join(notes)})
    draft = pd.DataFrame(rows)
    return p, d, m, freeze, matches, extras, controls, pool, draft


if __name__ == "__main__":
    p, d, m, freeze, matches, extras, controls, pool, draft = build()
    out = INTERIM / "dim_port_draft.csv"
    draft.to_csv(out, index=False, encoding="utf-8")
    log(SCRIPT, "ports_db.csv, chokepoints_db_page_1.json, laneE_calls_*", "data/interim/dim_port_draft.csv",
        f"{len(p)} → {len(draft)}", "candidate draft; subset for review, nothing approved or removed from data")

    pd.set_option("display.width", 250)
    print("calls", d.shape, "ports", d.portid.nunique(), "dates", d.date.min().date(), freeze.date())
    print("rows per port", d.groupby("portid").size().agg(["min", "max"]).to_dict(),
          "dup keys", int(d.duplicated(["portid", "date"]).sum()), "zero rows", int((d.portcalls == 0).sum()))
    t = ["portcalls_container", "portcalls_dry_bulk", "portcalls_general_cargo", "portcalls_roro", "portcalls_tanker"]
    print("sum violations", int((d[t].sum(axis=1) != d.portcalls).sum()), "nulls", int(d.isna().sum().sum()))
    z = draft[draft.port_id.isin(pool)].join(m.avg_calls_2024, on="port_id")
    for c in (1, 1.5, 2):
        print(c, z[z.avg_calls_2024 >= c].proposed_zone.value_counts().sort_index().to_dict(), (z.avg_calls_2024 >= c).sum())
    print(z.sort_values(["proposed_zone", "avg_calls_2024"], ascending=[True, False])
          [["proposed_zone", "port_id", "portname_raw", "ISO3", "avg_calls_2024"]].round(2).to_string(index=False))
    other = draft[~draft.port_id.isin(pool + controls)].join(m.avg_calls_2024, on="port_id")
    print(other[["port_id", "portname_raw", "avg_calls_2024"]].round(2).to_string(index=False))
    cm = m.loc[controls].join(p.set_index("portid").portname)
    cols = ["portname", "avg_calls_2024", "tanker_share_2024", "container_share_2024", "tanker_share_of_import_t_2024",
            "tanker_share_of_export_t_2024", "all_vs2024_pct", "all_vs2025_pct", "tanker_vs2024_pct", "tanker_vs2025_pct",
            "tanker_export_t_vs2025_pct"]
    print(cm[cols].round(2).to_string())
    print("priority median", cm.loc[list(C.PRIORITY), cols[1:]].median().round(2).to_dict())
