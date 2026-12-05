"""Phase 2 Part 1 (profiling), Lane A: measurements only. No rule is applied to any data.
Reads data/raw, and data/clean/dim_port.csv (read only, needed for R-A3/A8/A12).
Writes evidence tables to data/interim/A/CP2_*.csv. Imported by A09 for the HTML."""
import json
import math

import numpy as np
import pandas as pd

from A_common import FREEZE, INTERIM, RAW, ROOT, log

SCRIPT = "scripts/A08_p2_analysis.py"
TYPES = ["container", "dry_bulk", "general_cargo", "roro", "tanker"]
WAR = pd.Timestamp("2026-02-28")
END = pd.Timestamp(FREEZE)
X_LIST = [150, 250, 300, 400, 600, 1100]
RUN_MIN = 14

# ---------- load ----------
raw_p = pd.read_csv(RAW / "ports_daily_raw.csv", dtype=str, keep_default_na=False)
raw_c = pd.read_csv(RAW / "chokepoints_daily_raw.csv", dtype=str, keep_default_na=False)
dim = pd.read_csv(ROOT / "data" / "clean" / "dim_port.csv", encoding="utf-8-sig")
phases = pd.read_csv(ROOT / "data" / "raw" / "events" / "crisis_phase.csv")


def typed(df):
    out = df.copy()
    for c in out.columns:
        if c not in ("date", "portid", "portname", "country", "ISO3"):
            out[c] = pd.to_numeric(out[c])
    out["date"] = pd.to_datetime(out.date, format="%Y-%m-%d")
    return out.sort_values(["portid", "date"]).reset_index(drop=True)


p = typed(raw_p)
c_all = typed(raw_c)
c = c_all[c_all.date <= END].reset_index(drop=True)   # analysis view; the cut itself is R-K10
info = dim.set_index("port_id")
name = info.port_name_std.to_dict()

# ---------- type / format checks ----------
def non_integer(df):
    cols = [x for x in df.columns if x not in ("date", "portid", "portname", "country", "ISO3")]
    return {x: int((~df[x].str.fullmatch(r"-?\d+")).sum()) for x in cols}


def date_check(df):
    ok = df.date.str.fullmatch(r"\d{4}-\d{2}-\d{2}")
    d = pd.to_datetime(df.date, format="%Y-%m-%d", errors="coerce")
    parts = (d.dt.year.astype(str) == df.year) & (d.dt.month.astype(str) == df.month) & (d.dt.day.astype(str) == df.day)
    return int((~ok | d.isna()).sum()), int((~parts).sum())


# ---------- outliers (D-06b) ----------
def robust(df, col):
    g = df.groupby(["portid", df.date.dt.year])[col]
    med = g.transform("median")
    dev = (df[col] - med).abs()
    key = [df.portid, df.date.dt.year]
    mad = dev.groupby(key).transform("median")
    meanad = dev.groupby(key).transform("mean")
    z = ((df[col] - med) / (1.4826 * mad)).where(mad > 0)
    alt = z.where(mad > 0, ((df[col] - med) / (1.253314 * meanad)).where(meanad > 0))
    return pd.DataFrame({"median": med, "mad": mad, "z": z, "z_alt": alt})


rz = robust(p, "portcalls")
p["rz_median"], p["rz_mad"], p["rz"] = rz["median"], rz["mad"], rz.z
p["outlier"] = p.rz.abs() > 4
p["outlier_alt"] = rz.z_alt.abs() > 4
out_tbl = p[p.outlier].assign(absz=lambda d: d.rz.abs()).sort_values(["absz", "portid", "date"], ascending=[False, True, True])
out_tbl = out_tbl[["portid", "date", "portcalls", "rz_median", "rz_mad", "rz"] + [f"portcalls_{t}" for t in TYPES]].copy()
out_tbl.insert(1, "port", out_tbl.portid.map(name))
out_tbl.insert(2, "zone", out_tbl.portid.map(info.zone))
n_mad0 = int(p[p.rz_mad == 0].groupby(["portid", p.date.dt.year]).ngroups)
n_portyears = int(p.groupby(["portid", p.date.dt.year]).ngroups)
ton_out = {col: int((robust(p, col).z.abs() > 4).sum()) for col in ("import", "export")}
crz = robust(c, "n_total")
c_out = c.assign(median=crz["median"], mad=crz["mad"], z=crz.z)[lambda d: d.z.abs() > 4]
c_out = c_out.assign(absz=c_out.z.abs()).sort_values("absz", ascending=False)[["portid", "portname", "date", "n_total", "median", "mad", "z"]]
c_out_alt = int((crz.z_alt.abs() > 4).sum())
c_cap_out = int((robust(c, "capacity").z.abs() > 4).sum())

# ---------- day rule (D-06a part 2), two readings of "trailing 30-day mean" ----------
g = p.groupby("portid").portcalls
m_excl = g.transform(lambda s: s.shift(1).rolling(30).mean())
m_incl = g.transform(lambda s: s.rolling(30).mean())
p["day_excl"] = (p.portcalls == 0) & (m_excl >= 2)
p["day_incl"] = (p.portcalls == 0) & (m_incl >= 2)
p["trail30"] = m_excl

# ---------- distance table and post-war change (D-05: 1 Mar -> freeze, pooled 2022-24) ----------
md = p.date.dt.month * 100 + p.date.dt.day
inwin = (md >= 301) & (md <= END.month * 100 + END.day)
p["w_base"] = inwin & p.date.dt.year.isin([2022, 2023, 2024])
p["w_2025"] = inwin & (p.date.dt.year == 2025)
p["w_2026"] = inwin & (p.date.dt.year == 2026)


def wmean(mask, col):
    return p[mask].groupby("portid")[col].mean()


def pct(a, b):
    return (100 * (a - b) / b.where(b > 0)).round(1)


base, y25, y26 = (wmean(p[w], "portcalls") for w in ("w_base", "w_2025", "w_2026"))
tb, t26 = (wmean(p[w], "portcalls_tanker") for w in ("w_base", "w_2026"))
z26 = p[p.w_2026].groupby("portid").portcalls.apply(lambda s: 100 * (s == 0).mean())
dist = dim[["port_id", "port_name_std", "country", "zone", "lat", "lon", "dist_hormuz_km", "context_only"]].copy()
i = dist.port_id
dist["mean_base_2022_24"] = i.map(base).round(2)
dist["mean_2025"] = i.map(y25).round(2)
dist["mean_2026"] = i.map(y26).round(2)
dist["pct_vs_base"] = i.map(pct(y26, base))
dist["pct_vs_2025"] = i.map(pct(y26, y25))
dist["tanker_pct_vs_base"] = i.map(pct(t26, tb))
dist["zero_share_2026_pct"] = i.map(z26).round(1)
dist.loc[dist.context_only, ["pct_vs_base", "pct_vs_2025", "tanker_pct_vs_base"]] = np.nan   # Q-E-23: raw counts only
dist = dist.sort_values("dist_hormuz_km").reset_index(drop=True)

hz = json.loads((RAW / "chokepoints_db_page_1.json").read_bytes())
hz = next(f["attributes"] for f in hz["features"] if f["attributes"]["portid"] == "chokepoint6")


def hav(a, b):
    p1, p2 = math.radians(a), math.radians(hz["lat"])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(hz["lon"] - b) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


dist_gap = max(abs(hav(r.lat, r.lon) - r.dist_hormuz_km) for r in dist.itertuples())

# ---------- candidate X ----------
after = p.date >= WAR
z1 = set(dim.port_id[dim.zone == "Z1"])
n_days_war = int(((pd.date_range(WAR, END)).size))
xrows = []
for x in [0] + X_LIST:
    extra = dim[(dim.zone != "Z1") & (dim.dist_hormuz_km <= x)].sort_values("dist_hormuz_km")
    ids = z1 | set(extra.port_id)
    region = after & p.portid.isin(ids)
    xrows.append({"X km": "Z1 only" if x == 0 else x, "non-Z1 ports added": ", ".join(f"{r.port_name_std} ({r.dist_hormuz_km:.0f})" for r in extra.itertuples()) or "none",
                  "ports under region rule": len(ids), "region-rule rows": int(region.sum()),
                  "day-rule rows (excl. today)": int(p.day_excl.sum()), "overlap": int((region & p.day_excl).sum()),
                  "low_confidence rows (union)": int((region | p.day_excl).sum())})
xt = pd.DataFrame(xrows)

# ---------- zero-runs (R-A11) ----------
runs = []
for pid, s in p.groupby("portid"):
    s = s.reset_index(drop=True)
    zero = s.portcalls == 0
    for _, r in s[zero].groupby((~zero).cumsum()[zero]):
        if len(r) < RUN_MIN:
            continue
        a, b = r.index[0], r.index[-1]
        before, before_y, aft = s.iloc[max(a - 90, 0):a], s.iloc[max(a - 365, 0):a], s.iloc[b + 1:b + 91]
        start = r.date.iloc[0]
        ph = phases[(phases.start_date.isna() | (pd.to_datetime(phases.start_date) <= start)) & (pd.to_datetime(phases.end_date) >= start)].phase
        calls_y = before_y.portcalls.sum()
        runs.append({"port_id": pid, "port": name[pid], "country": info.country[pid], "zone": info.zone[pid],
                     "context_only": bool(info.context_only[pid]), "start": start.date(), "end": r.date.iloc[-1].date(),
                     "length_days": len(r), "ongoing_at_freeze": bool(r.date.iloc[-1] == END), "phase_at_start": ph.iloc[0],
                     "mean_90d_before": round(before.portcalls.mean(), 2) if len(before) else np.nan, "days_before": len(before),
                     "mean_365d_before": round(before_y.portcalls.mean(), 2) if len(before_y) else np.nan,
                     "mean_90d_after": round(aft.portcalls.mean(), 2) if len(aft) else np.nan, "days_after": len(aft),
                     "tanker_share_365d_before_pct": round(100 * before_y.portcalls_tanker.sum() / calls_y, 1) if calls_y else np.nan,
                     "day_rule_rows_in_run": int(r.day_excl.sum())})
runs = pd.DataFrame(runs).sort_values(["start", "port_id"]).reset_index(drop=True)
for t, col in ((0.5, "active_ge_0.5"), (1, "active_ge_1"), (2, "active_ge_2")):
    runs[col] = runs["mean_90d_before"] >= t


def run_mask(sel):
    m = pd.Series(False, index=p.index)
    for r in sel.itertuples():
        m |= (p.portid == r.port_id) & (p.date >= pd.Timestamp(r.start)) & (p.date <= pd.Timestamp(r.end))
    return m


active = runs[runs["active_ge_1"]]
p["in_run"] = run_mask(active)
eff = []
for pid in sorted(active.port_id.unique()):
    s = p[p.portid == pid]
    row = {"port_id": pid, "port": name[pid], "zone": info.zone[pid], "context_only": bool(info.context_only[pid]),
           "run days in 2026 window": int((s.w_2026 & s.in_run).sum()), "run days in 2022-24 window": int((s.w_base & s.in_run).sum())}
    for label, keep in (("% change, all days", ~s.in_run | s.in_run), ("% change, run days excluded", ~s.in_run)):
        b, a = s[s.w_base & keep].portcalls.mean(), s[s.w_2026 & keep].portcalls.mean()
        row[label] = round(100 * (a - b) / b, 1) if b > 0 and not info.context_only[pid] else np.nan
    eff.append(row)
eff = pd.DataFrame(eff)

# C1: the ports listed in CP1-A2
late = p[p.date >= "2026-09-01"].groupby("portid").portcalls.apply(lambda s: (s == 0).mean())
prior = p[p.date.dt.year == 2025].groupby("portid").portcalls.apply(lambda s: (s == 0).mean())
c1_ids = [d for d in dim.port_id if late[d] >= 0.8 and prior[d] < 0.5]
c1 = []
for pid in c1_ids:
    s = p[p.portid == pid]
    sep = s[s.date >= "2026-09-01"]
    r = runs[(runs.port_id == pid) & (pd.to_datetime(runs.end) >= "2026-09-01")]
    c1.append({"port_id": pid, "port": name[pid], "country": info.country[pid], "zone": info.zone[pid],
               "km from Hormuz": info.dist_hormuz_km[pid], "zero days % (2025)": round(100 * prior[pid], 1),
               "zero days % (1 Sep-27 Nov 2026)": round(100 * late[pid], 1), "calls/day 2025": round(s[s.date.dt.year == 2025].portcalls.mean(), 2),
               "calls/day since 1 Sep 2026": round(sep.portcalls.mean(), 2),
               "tanker share 2025 %": round(100 * s[s.date.dt.year == 2025].portcalls_tanker.sum() / s[s.date.dt.year == 2025].portcalls.sum(), 1),
               "export t/day 2025": int(s[s.date.dt.year == 2025]["export"].mean()), "export t/day since 1 Sep": int(sep["export"].mean()),
               "runs >= 14 d reaching Sep or later": "; ".join(f"{x.start} ({x.length_days} d{', ongoing' if x.ongoing_at_freeze else ''})" for x in r.itertuples()) or "none",
               "day-rule rows since 1 Sep": int(sep.day_excl.sum())})
c1 = pd.DataFrame(c1)


def save():
    INTERIM.mkdir(parents=True, exist_ok=True)
    for fname, df in (("CP2_zero_runs.csv", runs), ("CP2_distance_table.csv", dist), ("CP2_x_candidates.csv", xt),
                      ("CP2_outliers_ports.csv", out_tbl), ("CP2_outliers_chokepoints.csv", c_out),
                      ("CP2_zero_run_pct_effect.csv", eff), ("CP2_c1_ports.csv", c1)):
        df.to_csv(INTERIM / fname, index=False, encoding="utf-8")
        log(SCRIPT, "ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only)", f"data/interim/A/{fname}",
            f"{len(p)} + {len(c_all)} → {len(df)}", "profiling evidence; no rule applied")


if __name__ == "__main__":
    save()
    print("non-int", sum(non_integer(raw_p).values()), sum(non_integer(raw_c).values()), "date", date_check(raw_p), date_check(raw_c))
    print("port-years", n_portyears, "MAD0", n_mad0, "outliers", int(p.outlier.sum()), "alt", int(p.outlier_alt.sum()), "ton", ton_out,
          "low", int((p.outlier & (p.rz < 0)).sum()))
    print("choke outliers", len(c_out), c_out_alt, c_cap_out)
    print("day rule excl", int(p.day_excl.sum()), "incl", int(p.day_incl.sum()), "zeros", int((p.portcalls == 0).sum()),
          "excl after war", int((p.day_excl & after).sum()), "incl after", int((p.day_incl & after).sum()))
    print("dist gap", dist_gap, "z1", len(z1), "war days", n_days_war)
    pd.set_option("display.width", 250)
    print(xt.to_string(index=False))
    print(dist[["port_id", "port_name_std", "zone", "dist_hormuz_km", "mean_base_2022_24", "mean_2026", "pct_vs_base", "pct_vs_2025"]].head(40).to_string(index=False))
    print(dist.groupby("zone")[["pct_vs_base", "pct_vs_2025"]].median())
    print("runs", len(runs), {k: int(runs[k].sum()) for k in ("active_ge_0.5", "active_ge_1", "active_ge_2")},
          "days", {k: int(runs[runs[k]].length_days.sum()) for k in ("active_ge_0.5", "active_ge_1", "active_ge_2")})
    print(active[["port", "zone", "start", "length_days", "ongoing_at_freeze", "mean_90d_before", "mean_90d_after", "day_rule_rows_in_run"]].to_string(index=False))
    print(c1.to_string(index=False))
    print(eff.to_string(index=False))
    print(out_tbl.head(20).to_string(index=False))
    print(c_out.head(10).to_string(index=False))
