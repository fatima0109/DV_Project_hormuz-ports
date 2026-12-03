"""Q-E-37: re-run the >= 1 call/day (2024 average) cutoff for all downloaded ports with D-06b outlier days
(|robust z| > 4, z = (x - median) / (1.4826 * MAD), per port and year) left out of the average.
Report only: dim_port.csv is not changed. Where MAD = 0, z is undefined (docs give no rule): main result flags
nothing there; a sensitivity column uses z = (x - median) / (1.253314 * mean absolute deviation) instead."""
import pandas as pd

from E05_build_dim_port_draft import load_calls
from E_candidates import load_ports
from E_common import ROOT, log

SCRIPT = "scripts/E12_cutoff_rerun.py"
OUT = ROOT / "reports" / "checkpoints" / "CP1-E1_rerun_Q-E-37.csv"


def one(x):
    med = x.median()
    mad = (x - med).abs().median()
    flag = ((x - med) / (1.4826 * mad)).abs() > 4 if mad > 0 else pd.Series(False, index=x.index)
    alt = flag
    meanad = (x - med).abs().mean()
    if mad == 0 and meanad > 0:
        alt = ((x - med) / (1.253314 * meanad)).abs() > 4
    return pd.Series({"days": len(x), "avg_all": x.mean(), "median": med, "mad": mad,
                      "days_flagged": flag.sum(), "flagged_high": (flag & (x > med)).sum(),
                      "avg_excl": x[~flag].mean(), "days_flagged_alt": alt.sum(), "avg_excl_alt": x[~alt].mean()})


calls = load_calls()
y = calls[calls.date.dt.year == 2024]
r = pd.DataFrame({p: one(g.portcalls) for p, g in y.groupby("portid")}).T
ports = load_ports().set_index("portid")
dim = pd.read_csv(ROOT / "data" / "clean" / "dim_port.csv").set_index("port_id")
r = r.join(ports[["portname", "ISO3", "zone_geo"]])


def role(i):
    if i not in dim.index:
        return "not in dim_port"
    if dim.context_only[i]:
        return "context-only"
    return "control" if dim.zone[i] == "Z6" else "zone port (passed)"


r["role_now"] = [role(i) for i in r.index]
for col, name in (("avg_excl", "status"), ("avg_excl_alt", "status_alt")):
    was, now = r.avg_all >= 1, r[col] >= 1
    r[name] = ["pass -> fail" if a and not b else "fail -> pass" if b and not a else "pass" if a else "fail"
               for a, b in zip(was, now)]
r.index.name = "port_id"
r.reset_index().to_csv(OUT, index=False, encoding="utf-8")

pool = r[r.zone_geo.notna()]
changed = pool[pool.status.str.contains("->")]
log(SCRIPT, "laneE_calls_* (2024)", "reports/checkpoints/CP1-E1_rerun_Q-E-37.csv", f"{len(r)}",
    f"zone ports pass {int((pool.avg_all >= 1).sum())} -> {int((pool.avg_excl >= 1).sum())}; {len(changed)} change; dim_port unchanged")
cols = ["portname", "ISO3", "zone_geo", "role_now", "avg_all", "avg_excl", "days_flagged", "flagged_high", "median", "mad",
        "avg_excl_alt", "status", "status_alt"]
print("ports", len(r), "zone pool", len(pool), "days/port", r.days.min(), r.days.max())
print("zone pass all-days", int((pool.avg_all >= 1).sum()), "excl", int((pool.avg_excl >= 1).sum()),
      "alt", int((pool.avg_excl_alt >= 1).sum()))
print("MAD=0 ports", int((r["mad"] == 0).sum()), "of which pass on all days", int(((r["mad"] == 0) & (r.avg_all >= 1)).sum()))
print("ports with any flagged day", int((r.days_flagged > 0).sum()), "flagged days", int(r.days_flagged.sum()),
      "high", int(r.flagged_high.sum()))
pd.set_option("display.width", 300)
print("\nCHANGED (either method)")
print(r[r.status.str.contains("->") | r.status_alt.str.contains("->")].sort_values(["zone_geo", "avg_all"])[cols].round(2).to_string())
print("\ncontrols / context-only")
print(r[r.role_now.isin(["control", "context-only"])][cols].round(2).to_string())
print("\nport105")
print(r.loc[["port105"], cols].round(2).to_string())
