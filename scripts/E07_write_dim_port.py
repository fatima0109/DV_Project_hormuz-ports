"""Write data/clean/dim_port.csv exactly as approved at CP1-E1 (decisions Q-E-3 .. Q-E-23, E-P1, E-P2).
Stops without writing if the counts differ from the approved 56 + 2 context-only + 13 controls = 71."""
import pandas as pd

from E05_build_dim_port_draft import build
from E_common import ROOT, log, sha256

SCRIPT = "scripts/E07_write_dim_port.py"
OUT = ROOT / "data" / "clean" / "dim_port.csv"
CUTOFF = 1.0  # Q-E-18 = A
CONTEXT_ONLY = ["port107", "port431"]  # Q-E-23: Bandar Abbas, Gwadar (Munazza approved)
CONTROLS = ["port1114", "port57", "port31", "port118", "port1265", "port311", "port960",
            "port474", "port664", "port815", "port1160", "port218", "port174"]  # Q-E-19
CONTROL_NAMES = ["Rotterdam", "Antwerp", "Algeciras", "Barcelona", "Tangier-Mediterranean", "Durban", "Port Klang",
                 "Hong Kong", "Los Angeles-Long Beach", "New York-New Jersey", "Santos", "Cartagena", "Brisbane"]
LABELS = {
    "port1203": "Bahrain traffic captured under Sitrah",
    "port776": "Mumbai-JNPT (combined)",
    "port664": "Los Angeles-Long Beach (combined)",
    "port107": "Context only: below 1 call/day in 2024; raw counts only; on the Strait (D-02)",
    "port431": "Context only: below 1 call/day in 2024; raw counts only (Q-E-23)",  # Q-E-38 A, Q-E-39 A (5 Dec 2026)
}

p, d, m, freeze, matches, extras, controls, pool, draft = build()
passing = [i for i in pool if m.avg_calls_2024[i] >= CUTOFF]
idx = draft.set_index("port_id")
assert list(idx.portname_raw[CONTROLS]) == CONTROL_NAMES
assert not set(CONTEXT_ONLY) & set(passing) and set(CONTEXT_ONLY) <= set(pool)
assert not set(CONTROLS) & set(pool)
ids = passing + CONTEXT_ONLY + CONTROLS
counts = (len(passing), len(CONTEXT_ONLY), len(CONTROLS), len(set(ids)))
print("passing, context, controls, total:", counts)
if counts != (56, 2, 13, 71):
    raise SystemExit("STOP: counts differ from the approved 56 + 2 + 13 = 71; nothing written")

rows = []
for i in ids:
    r = idx.loc[i]
    zone = "Z6" if i in CONTROLS else r.proposed_zone
    rows.append({"port_id": i, "portname_raw": r.portname_raw, "port_name_std": r.portname_raw,
                 "country": r.country, "ISO3": r.ISO3, "lat": r.lat, "lon": r.lon, "zone": zone,
                 "inside_hormuz": zone == "Z1", "control_group": i in CONTROLS,
                 "context_only": i in CONTEXT_ONLY, "label_note": LABELS.get(i, ""),
                 "dist_hormuz_km": r.dist_hormuz_km})
out = pd.DataFrame(rows).sort_values(["zone", "port_id"])
assert out.port_id.is_unique and out.zone.str.match("Z[1-6]$").all()
out.to_csv(OUT, index=False, encoding="utf-8")
log(SCRIPT, "dim_port_draft logic + laneE_calls_* + CP1-E1 answers", "data/clean/dim_port.csv",
    f"{len(draft)} → {len(out)}", f"approved list: 56 passing + 2 context-only + 13 controls; sha256 {sha256(OUT)[:12]}")
print(out.zone.value_counts().sort_index().to_dict())
print(out[["port_id", "portname_raw", "zone", "context_only", "label_note"]].to_string(index=False))
