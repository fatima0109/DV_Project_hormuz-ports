"""Read-only check for the Q-A-10 B condition: the >= 1 call/day (2024) cutoff with D-06b outlier days
excluded, now with the MAD = 0 fallback (Q-A-10 B) and the 2026 split at 28 Feb (Q-A-11 B) together,
plus the combined outlier-flag counts. Prints results only; writes no data file (one agent-log line).
Cutoff pool = the ports Lane E downloaded for 2024 (laneE_calls_*, read only), as in E12 / Q-E-37."""
import json

import pandas as pd

from A_common import FREEZE, RAW, ROOT, log, sha256

SCRIPT = "scripts/A10_check_qa10_cutoff.py"
WAR = pd.Timestamp("2026-02-28")


def flags(df, col, split, fallback):
    """|z| > 4 per port-year; split = 2026 in two groups at 28 Feb; fallback = mean abs deviation where MAD = 0."""
    year = df.date.dt.year.astype(str)
    if split:
        year = year.mask((df.date.dt.year == 2026) & (df.date >= WAR), "2026b")
    key = [df.portid, year]
    med = df.groupby(key)[col].transform("median")
    dev = (df[col] - med).abs()
    mad = dev.groupby(key).transform("median")
    meanad = dev.groupby(key).transform("mean")
    z = ((df[col] - med) / (1.4826 * mad)).where(mad > 0)
    if fallback:
        z = z.where(mad > 0, ((df[col] - med) / (1.253314 * meanad)).where(meanad > 0))
    groups = pd.DataFrame({"p": df.portid, "y": year, "mad": mad, "meanad": meanad}).drop_duplicates(["p", "y"])
    return z.abs() > 4, groups


def load(name):
    d = pd.read_csv(RAW / name)
    d["date"] = pd.to_datetime(d.date)
    return d[d.date <= FREEZE].sort_values(["portid", "date"]).reset_index(drop=True)


dim = pd.read_csv(ROOT / "data" / "clean" / "dim_port.csv", encoding="utf-8-sig")
print("dim_port sha256", sha256(ROOT / "data" / "clean" / "dim_port.csv"), "rows", len(dim))

# ---------- 1. cutoff ----------
rows, files = [], 0
for f in sorted(RAW.glob("laneE_calls_port*_page_*.json")) + sorted(RAW.glob("laneE_calls_fso*_page_*.json")):
    if not f.name.endswith(".meta.json"):
        rows += [x["attributes"] for x in json.loads(f.read_bytes())["features"]]
        files += 1
e = pd.DataFrame(rows)
e["date"] = pd.to_datetime(e.date)
y = e[e.date.dt.year == 2024].reset_index(drop=True)
assert not y.duplicated(["portid", "date"]).any()
rerun = pd.read_csv(ROOT / "reports" / "checkpoints" / "CP1-E1_rerun_Q-E-37.csv").set_index("port_id")
pool = rerun.index[rerun.zone_geo.notna()]

res = pd.DataFrame({"days": y.groupby("portid").size(), "avg_all": y.groupby("portid").portcalls.mean()})
for tag, split, fb in (("approved", False, False), ("combined", True, True)):
    fl, groups = flags(y, "portcalls", split, fb)
    res[f"n_{tag}"] = fl.groupby(y.portid).sum()
    res[f"avg_{tag}"] = y[~fl].groupby("portid").portcalls.mean()
    res[f"pass_{tag}"] = res[f"avg_{tag}"] >= 1
assert len(res) == len(rerun)
# reproduce Lane E's figures
assert ((res.avg_approved - rerun.avg_excl.reindex(res.index)).abs() < 1e-9).all()
assert ((res.avg_combined - rerun.avg_excl_alt.reindex(res.index)).abs() < 1e-9).all()

changed = res[res.pass_approved != res.pass_combined]
z = res.loc[pool]
print(f"laneE pages {files}; ports {len(res)}; zone pool {len(pool)}; days/port {res.days.min()}-{res.days.max()}")
print(f"zone pool pass: all days {int((z.avg_all >= 1).sum())}, approved method {int(z.pass_approved.sum())}, combined {int(z.pass_combined.sum())}")
print(f"all downloaded pass: approved {int(res.pass_approved.sum())}, combined {int(res.pass_combined.sum())}")
print("ports changing status (approved -> combined):", len(changed))
if len(changed):
    print(changed.join(rerun[["portname", "zone_geo", "role_now"]]).to_string())
print(f"2024 flagged days (all downloaded): approved {int(res.n_approved.sum())}, combined {int(res.n_combined.sum())}")
d = res.reindex(dim.port_id)
ctx = dim.set_index("port_id").context_only
zone6 = dim.set_index("port_id").zone
d["kind"] = ["context" if ctx[i] else "control" if zone6[i] == "Z6" else "zone" for i in d.index]
print("dim_port ports by kind:", d.kind.value_counts().to_dict())
print("dim_port pass under combined by kind:", d.groupby("kind").pass_combined.sum().astype(int).to_dict())
print(f"dim_port 2024 flagged days: approved {int(d.n_approved.sum())}, combined {int(d.n_combined.sum())}")
core = d[d.kind != "context"].join(rerun.portname).sort_values("avg_combined")
print("lowest passing dim_port ports (combined):")
print(core.head(4)[["portname", "avg_all", "avg_approved", "avg_combined"]].round(3).to_string())
near = res.loc[pool][~res.loc[pool].pass_combined].join(rerun.portname).sort_values("avg_combined", ascending=False)
print("highest failing zone-pool ports (combined):")
print(near.head(4)[["portname", "avg_all", "avg_approved", "avg_combined"]].round(3).to_string())

# ---------- 2. combined flag counts ----------
p, c = load("ports_daily_raw.csv"), load("chokepoints_daily_raw.csv")

# Lane A's own 2024 values for the dim_port ports equal the laneE values used above
m = p[p.date.dt.year == 2024].merge(y[["portid", "date", "portcalls"]], on=["portid", "date"], suffixes=("", "_e"))
print(f"2024 rows compared Lane A vs laneE {len(m)}; differing portcalls {int((m.portcalls != m.portcalls_e).sum())}")

for label, df, col in (("ports", p, "portcalls"), ("chokepoints", c, "n_total")):
    print(f"\n== {label}: {len(df)} rows, column {col}")
    base = None
    for tag, split, fb in (("per year, no fallback", False, False), ("fallback only", False, True),
                           ("split only", True, False), ("COMBINED", True, True)):
        fl, groups = flags(df, col, split, fb)
        pre = int((fl & (df.date >= "2026-01-01") & (df.date < WAR)).sum())
        post = int((fl & (df.date >= WAR)).sum())
        print(f"{tag:24s} flags {int(fl.sum()):5d} | 2019-25 {int((fl & (df.date < '2026-01-01')).sum()):4d} "
              f"| 2026 pre-28Feb {pre:3d} | from 28 Feb {post:3d} | groups {len(groups)}, MAD=0 {int((groups['mad'] == 0).sum())}, "
              f"of which all-equal {int((groups.meanad == 0).sum())}")
        if tag == "per year, no fallback":
            base = fl
        if tag == "COMBINED":
            print(f"combined vs per-year/no-fallback: newly flagged {int((fl & ~base).sum())}, no longer flagged {int((~fl & base).sum())}")
            if label == "ports":
                ids = dim.port_id[dim.port_name_std.str.contains("Juaymah")]
                jj = df[(df.date == "2026-03-12") & df.portid.isin(ids)]
                print("Juaymah 2026-03-12 (calls, flagged):", [(int(r.portcalls), bool(fl[i])) for i, r in jj.iterrows()])

log(SCRIPT, "laneE_calls_* (read only), ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv", "(printed only)",
    f"{len(res)} ports", f"Q-A-10 B check: {len(changed)} ports change cutoff status; no data file written")
