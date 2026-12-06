"""Phase 2 Part 2, Lane A: Python REFERENCE for the approved Lane A rules (used later to verify the Tableau Prep output).
Reads data/raw/portwatch (read only) and data/clean/dim_port.csv (read only). Writes only to data/interim/A/p2_reference/.
Nothing is written to data/clean.

Approved rules applied (docs/05_decisions_log.md, rules meeting block + Q-A-10 check row):
 ports: R-A1 date type, R-A2 types, R-A3 port_name_std by port_id, R-A4/A6/A9/A10 checks, R-A5 no action,
        Q-A-6 A region rule (zone Z1 or dist <= 300 km, from 28 Feb 2026), Q-A-7 A day rule (30 days BEFORE the tested day),
        Q-A-8 A + Q-A-9 B zero-runs (>= 14 days, mean >= 1/day over the 90 days before the run -> zero_run, and low_confidence),
        Q-A-10 B + Q-A-11 B outlier flag (robust z per port-year, 2026 split at 28 Feb, MAD = 0 fallback), R-A12 carry context_only.
 chokepoints: R-K1, R-K2, R-K4/K5/K6 checks, R-K10 cut after 2026-11-27, R-K8 Hormuz low_confidence from 28 Feb 2026,
        R-K7 outlier flag (same split; no chokepoint-year has MAD = 0).
 dim_date: one row per day 2019-01-01 .. 2026-11-27.
The day rule and the zero-run test are computed TWICE: directly (pandas rolling) and with the running-sum/offset method that the
Prep build sheet uses (RUNNING_SUM + LOOKUP), and the script stops if the two differ."""
import json

import numpy as np
import pandas as pd

from A_common import FREEZE, INTERIM, RAW, ROOT, log, sha256

SCRIPT = "scripts/P2_reference_A.py"
OUT = INTERIM / "p2_reference"
OUT.mkdir(parents=True, exist_ok=True)
START, END, WAR = pd.Timestamp("2019-01-01"), pd.Timestamp(FREEZE), pd.Timestamp("2026-02-28")
X_KM, RUN_MIN = 300, 14
TYPES = ["container", "dry_bulk", "general_cargo", "roro", "tanker"]
counts = {}

# ------------------------------------------------------------------ load + type (R-A1, R-A2, R-K1, R-K2)
rp = pd.read_csv(RAW / "ports_daily_raw.csv", dtype=str, keep_default_na=False)
rc = pd.read_csv(RAW / "chokepoints_daily_raw.csv", dtype=str, keep_default_na=False)
dim = pd.read_csv(ROOT / "data" / "clean" / "dim_port.csv", encoding="utf-8-sig")
counts["dim_port_sha256"] = sha256(ROOT / "data" / "clean" / "dim_port.csv")


def typed(df, floats):
    out = df.copy()
    out["date"] = pd.to_datetime(out.date, format="%Y-%m-%d")
    for c in out.columns:
        if c in ("date", "portid", "portname", "country", "ISO3"):
            continue
        out[c] = pd.to_numeric(out[c]).astype("float64" if c in floats else "int64")
    return out


p = typed(rp, [c for c in rp.columns if c.startswith(("import", "export"))])
c = typed(rc, [])
counts["ports_input_rows"], counts["chokepoints_input_rows"] = len(p), len(c)

# ------------------------------------------------------------------ R-A10 / R-K10 window
p = p[(p.date >= START) & (p.date <= END)].copy()
counts["ports_after_window"] = len(p)
counts["chokepoints_after_window"] = int(((c.date >= START) & (c.date <= END)).sum())
counts["chokepoints_cut_rows"] = len(c) - counts["chokepoints_after_window"]
c = c[(c.date >= START) & (c.date <= END)].copy()

# ------------------------------------------------------------------ checks (R-A4, A5, A6, A9, K4, K5, K6)
p = p.sort_values(["portid", "date"]).reset_index(drop=True)
c = c.sort_values(["portid", "date"]).reset_index(drop=True)
num_p = [x for x in p.columns if x not in ("date", "portid", "portname", "country", "ISO3", "year", "month", "day")]
num_c = [x for x in c.columns if x not in ("date", "portid", "portname", "year", "month", "day")]
counts["R-A6_duplicate_key_groups"] = int(p.groupby(["portid", "date"]).ngroups)
counts["R-A6_max_rows_per_key"] = int(p.groupby(["portid", "date"]).size().max())
counts["R-A4_calls_sum_violations"] = int((p[[f"portcalls_{t}" for t in TYPES]].sum(axis=1) != p.portcalls).sum())
counts["R-A5_negative_cells"] = int((p[num_p] < 0).sum().sum())
counts["R-A5_calls_gt0_zero_trade_rows(no action)"] = int(((p.portcalls > 0) & (p["import"] == 0) & (p["export"] == 0)).sum())
counts["R-A9_null_import_export"] = int(p[["import", "export"]].isna().any(axis=1).sum())
counts["R-K6_duplicate_key_groups"] = int(c.groupby(["portid", "date"]).ngroups)
counts["R-K4_n_total_violations"] = int((c[[f"n_{t}" for t in TYPES]].sum(axis=1) != c.n_total).sum())
counts["R-K4_capacity_rows_differ_from_type_sum(kept)"] = int((c[[f"capacity_{t}" for t in TYPES]].sum(axis=1) != c.capacity).sum())
counts["R-K5_negative_cells"] = int((c[num_c] < 0).sum().sum())
days_per_port = p.groupby("portid").size()
counts["days_per_port_min_max"] = [int(days_per_port.min()), int(days_per_port.max())]
gap_free = all((g.date.diff().dropna() == pd.Timedelta(days=1)).all() for _, g in p.groupby("portid"))
counts["ports_gap_free_one_row_per_day"] = bool(gap_free)
assert gap_free, "running-sum method needs one row per day per port"

# ------------------------------------------------------------------ R-A3 / R-A12 join dim_port
d = dim[["port_id", "port_name_std", "zone", "dist_hormuz_km", "context_only"]]
j = p.merge(d, left_on="portid", right_on="port_id", how="left", validate="m:1")
counts["R-A3_join_rows"] = len(j)
counts["R-A3_unmatched_rows"] = int(j.port_id.isna().sum())
counts["R-A3_names_that_change"] = int((j.portname != j.port_name_std).sum())
p = j.drop(columns=["port_id"]).rename(columns={"portid": "port_id"})
counts["R-A12_context_only_rows"] = int(p.context_only.sum())

# ------------------------------------------------------------------ Q-A-6 A region rule
p["lc_region"] = ((p.zone == "Z1") | (p.dist_hormuz_km <= X_KM)) & (p.date >= WAR)
counts["Q-A-6_region_rows_X300"] = int(p.lc_region.sum())

# ------------------------------------------------------------------ Q-A-7 A day rule: direct, then Prep method
g = p.groupby("port_id").portcalls
mean30 = g.transform(lambda s: s.shift(1).rolling(30).mean())
day_direct = (p.portcalls == 0) & (mean30 >= 2)
p["row_n"] = p.groupby("port_id").cumcount() + 1
p["cum_calls"] = p.groupby("port_id").portcalls.cumsum()                       # RUNNING_SUM
p["cum_prev1"] = p.groupby("port_id").cum_calls.shift(1)                        # LOOKUP(..., -1)
p["cum_prev31"] = p.groupby("port_id").cum_calls.shift(31)                      # LOOKUP(..., -31)
p["sum30_prior"] = np.where(p.row_n >= 31, p.cum_prev1 - p.cum_prev31.fillna(0), np.nan)   # ZN(...)
p["lc_day"] = (p.portcalls == 0) & (p.sum30_prior >= 60)                       # mean >= 2  <=>  sum >= 60
assert (p.lc_day == day_direct).all(), "Prep method for the day rule differs from the direct calculation"
counts["Q-A-7_day_rule_rows"] = int(p.lc_day.sum())
counts["Q-A-7_day_rule_rows_before_28Feb2026"] = int((p.lc_day & (p.date < WAR)).sum())
counts["Q-A-7_day_rule_rows_from_28Feb2026"] = int((p.lc_day & (p.date >= WAR)).sum())
# self-join fallback: rows of the bounded self-join (30 days before)
per_port_join = sum(min(k, 30) for k in range(0, int(days_per_port.max())))
counts["day_rule_selfjoin_fallback_rows"] = int(per_port_join * p.port_id.nunique())

# ------------------------------------------------------------------ Q-A-8 A + Q-A-9 B zero-runs: direct, then Prep method
runs_direct = []
for pid, s in p.groupby("port_id"):
    s = s.reset_index(drop=True)
    zero = s.portcalls == 0
    for _, r in s[zero].groupby((~zero).cumsum()[zero]):
        if len(r) < RUN_MIN:
            continue
        a = r.index[0]
        before = s.iloc[max(a - 90, 0):a].portcalls
        runs_direct.append((pid, r.date.iloc[0], r.date.iloc[-1], len(r), float(before.mean()) if len(before) else np.nan))
runs_direct = pd.DataFrame(runs_direct, columns=["port_id", "start", "end", "length_days", "mean_prior_90d"])
runs_direct["qualifies"] = runs_direct.mean_prior_90d >= 1
zr_direct = pd.Series(False, index=p.index)
for r in runs_direct[runs_direct.qualifies].itertuples():
    zr_direct |= (p.port_id == r.port_id) & (p.date >= r.start) & (p.date <= r.end)

p["is_zero"] = (p.portcalls == 0).astype(int)
p["rn_zero"] = p.groupby(["port_id", "is_zero"]).cumcount() + 1                 # ROW_NUMBER partition port_id, is_zero
p["run_key"] = p.row_n - p.rn_zero
keys = ["port_id", "is_zero", "run_key"]
p["run_len"] = p.groupby(keys).date.transform("count")                          # FIXED COUNT
p["run_start_row"] = p.groupby(keys).row_n.transform("min")                     # FIXED MIN
p["cum_prev91"] = p.groupby("port_id").cum_calls.shift(91)                      # LOOKUP(..., -91)
p["sum90_prior"] = p.cum_prev1.fillna(0) - p.cum_prev91.fillna(0)               # ZN on both
p["n90"] = np.minimum(p.row_n - 1, 90)
p["active_at_row"] = ((p.n90 > 0) & (p.sum90_prior >= p.n90)).astype(int)       # mean >= 1  <=>  sum >= n
p["start_active"] = np.where(p.row_n == p.run_start_row, p.active_at_row, np.nan)
p["run_active"] = p.groupby(keys).start_active.transform("max")                 # FIXED MAX
p["zero_run"] = (p.is_zero == 1) & (p.run_len >= RUN_MIN) & (p.run_active == 1)
assert (p.zero_run == zr_direct).all(), "Prep method for zero-runs differs from the direct calculation"
long_runs = p[(p.is_zero == 1) & (p.run_len >= RUN_MIN)]
counts["Q-A-8_zero_run_days_all_runs_ge14"] = len(long_runs)
counts["Q-A-8_runs_ge14"] = int(long_runs.groupby(["port_id", "run_key"]).ngroups)
counts["Q-A-8_ports_with_run_ge14"] = int(long_runs.port_id.nunique())
q = p[p.zero_run]
counts["Q-A-9_zero_run_days"] = len(q)
counts["Q-A-9_qualifying_runs"] = int(q.groupby(["port_id", "run_key"]).ngroups)
counts["Q-A-9_qualifying_ports"] = int(q.port_id.nunique())
counts["R-A11_runs_after_90d_join_fallback_rows"] = int(sum(min(int(r.start_row) - 1, 90) for r in
    long_runs.groupby(["port_id", "run_key"]).row_n.min().reset_index(name="start_row").itertuples()))
runs_out = runs_direct.copy()
runs_out.to_csv(OUT / "zero_runs_ge14_ref.csv", index=False, encoding="utf-8")

# ------------------------------------------------------------------ low_confidence (D-06a + Q-A-9 B)
p["low_confidence"] = p.lc_region | p.lc_day | p.zero_run
counts["low_confidence_region_or_day"] = int((p.lc_region | p.lc_day).sum())
counts["low_confidence_zero_run_only_extra"] = int((p.zero_run & ~(p.lc_region | p.lc_day)).sum())
counts["low_confidence_total"] = int(p.low_confidence.sum())


# ------------------------------------------------------------------ outlier flag (D-06b, Q-A-10 B, Q-A-11 B)
def outlier(df, key, col, fallback, med_how="mid"):
    yr = df.date.dt.year.astype(str).mask((df.date.dt.year == 2026) & (df.date >= WAR), "2026b")
    k = [df[key], yr]

    def med(s):
        return s.median() if med_how == "mid" else s.quantile(0.5, interpolation=med_how)
    m = df.groupby(k)[col].transform(med)
    dev = (df[col] - m).abs()
    mad = dev.groupby(k).transform(med)
    meanad = dev.groupby(k).transform("mean")
    z = ((df[col] - m) / (1.4826 * mad)).where(mad > 0)
    if fallback:
        z = z.where(mad > 0, ((df[col] - m) / (1.253314 * meanad)).where(meanad > 0))
    grp = pd.DataFrame({"k": df[key], "y": yr, "mad": mad, "meanad": meanad}).drop_duplicates(["k", "y"])
    return z, (z.abs() > 4), grp


p["z_portcalls"], p["outlier_flag"], gp = outlier(p, "port_id", "portcalls", True)
counts["Q-A-10-11_port_year_groups"] = len(gp)
counts["Q-A-10-11_groups_MAD0"] = int((gp["mad"] == 0).sum())
counts["Q-A-10-11_groups_MAD0_and_meanad0"] = int(((gp["mad"] == 0) & (gp.meanad == 0)).sum())
counts["Q-A-10-11_ports_outlier_flags"] = int(p.outlier_flag.sum())
counts["Q-A-10-11_ports_flags_before_28Feb2026"] = int((p.outlier_flag & (p.date >= "2026-01-01") & (p.date < WAR)).sum())
counts["Q-A-10-11_ports_flags_from_28Feb2026"] = int((p.outlier_flag & (p.date >= WAR)).sum())
# sensitivity: what if Prep's MEDIAN of an even number of values returns a middle value instead of the average of the two
sens = {}
for how in ("lower", "higher"):
    _, f, _ = outlier(p, "port_id", "portcalls", True, how)
    sens[how] = {"flags": int(f.sum()), "rows_that_differ_from_reference": int((f != p.outlier_flag).sum())}
counts["median_convention_sensitivity_ports"] = sens

c["low_confidence"] = (c.portid == "chokepoint6") & (c.date >= WAR)
counts["R-K8_hormuz_low_confidence_days"] = int(c.low_confidence.sum())
c["z_n_total"], c["outlier_flag"], gc = outlier(c, "portid", "n_total", False)
_, cf_fb, _ = outlier(c, "portid", "n_total", True)
counts["R-K7_choke_year_groups"] = len(gc)
counts["R-K7_groups_MAD0"] = int((gc["mad"] == 0).sum())
counts["R-K7_outlier_flags"] = int(c.outlier_flag.sum())
counts["R-K7_flags_same_with_fallback"] = bool((cf_fb == c.outlier_flag).all())
counts["R-K7_flags_before_28Feb2026"] = int((c.outlier_flag & (c.date >= "2026-01-01") & (c.date < WAR)).sum())
counts["R-K7_flags_from_28Feb2026"] = int((c.outlier_flag & (c.date >= WAR)).sum())
sc = {}
for how in ("lower", "higher"):
    _, f, _ = outlier(c, "portid", "n_total", False, how)
    sc[how] = {"flags": int(f.sum()), "rows_that_differ_from_reference": int((f != c.outlier_flag).sum())}
counts["median_convention_sensitivity_chokepoints"] = sc

# ------------------------------------------------------------------ outputs
cols_p = (["date", "port_id", "port_name_std", "country", "ISO3"] + [f"portcalls_{t}" for t in TYPES + ["cargo"]] + ["portcalls"]
          + [f"import_{t}" for t in TYPES + ["cargo"]] + ["import"] + [f"export_{t}" for t in TYPES + ["cargo"]] + ["export"]
          + ["zone", "dist_hormuz_km", "context_only", "lc_region", "lc_day", "zero_run", "low_confidence", "outlier_flag"])
out_p = p[cols_p].sort_values(["port_id", "date"])
out_p.to_csv(OUT / "ports_clean_ref.csv", index=False, encoding="utf-8", date_format="%Y-%m-%d")
cc = c.rename(columns={"portid": "choke_id", "portname": "choke_name"})
cols_c = (["date", "choke_id", "choke_name"] + [f"n_{t}" for t in TYPES + ["cargo"]] + ["n_total"]
          + [f"capacity_{t}" for t in TYPES + ["cargo"]] + ["capacity", "low_confidence", "outlier_flag"])
cc[cols_c].sort_values(["choke_id", "date"]).to_csv(OUT / "chokepoints_clean_ref.csv", index=False, encoding="utf-8", date_format="%Y-%m-%d")
counts["ports_output_rows"], counts["ports_output_columns"] = len(out_p), len(cols_p)
counts["chokepoints_output_rows"], counts["chokepoints_output_columns"] = len(cc), len(cols_c)

# dim_date: built the way Prep does it (distinct dates of the ports file), then checked against a generated calendar
dates = pd.DataFrame({"date": sorted(pd.to_datetime(rp.date).unique())})
dates = dates[(dates.date >= START) & (dates.date <= END)]
assert (dates.date == pd.date_range(START, END)).all(), "ports file does not hold every calendar day"
dd = dates.copy()
dd["year"], dd["month"], dd["day"] = dd.date.dt.year, dd.date.dt.month, dd.date.dt.day
dd["year_month"] = dd.date.dt.strftime("%Y-%m")
dd["month_start"] = dd.date.dt.to_period("M").dt.start_time
dd["weekday_name"] = dd.date.dt.day_name()
dd["is_weekend"] = dd.weekday_name.isin(["Saturday", "Sunday"])
dd.to_csv(OUT / "dim_date_ref.csv", index=False, encoding="utf-8", date_format="%Y-%m-%d")
counts["dim_date_rows"] = len(dd)
counts["dim_date_weekend_days"] = int(dd.is_weekend.sum())
counts["dim_date_months"] = int(dd.year_month.nunique())
counts["dim_date_first_last"] = [str(dd.date.min().date()), str(dd.date.max().date())]

counts["helper_zero_port_days"] = int(p.is_zero.sum())
counts["helper_nulls_cum_prev1"] = int(p.cum_prev1.isna().sum())
counts["helper_nulls_cum_prev31"] = int(p.cum_prev31.isna().sum())
counts["helper_nulls_sum30_prior"] = int(p.sum30_prior.isna().sum())
counts["helper_nulls_cum_prev91"] = int(p.cum_prev91.isna().sum())
counts["helper_n90_zero_rows"] = int((p.n90 == 0).sum())
counts["helper_runs_zero_state_groups"] = int(p[p.is_zero == 1].groupby(["port_id", "run_key"]).ngroups)
counts["helper_outlier_flags_2019_2025"] = int((p.outlier_flag & (p.date < "2026-01-01")).sum())
counts["helper_choke_flags_2019_2025"] = int((c.outlier_flag & (c.date < "2026-01-01")).sum())
counts["helper_choke_capacity_check_true"] = counts["R-K4_capacity_rows_differ_from_type_sum(kept)"]
counts["helper_context_only_ports"] = int(p[p.context_only].port_id.nunique())
(OUT / "P2_expected_counts_A.json").write_text(json.dumps(counts, indent=1, default=str), encoding="utf-8")
print(json.dumps(counts, indent=1, default=str))
log(SCRIPT, "ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only)", "data/interim/A/p2_reference/*",
    f"{len(out_p)} + {len(cc)} + {len(dd)}", "Python reference for approved Lane A rules; Prep-method (running sum / LOOKUP) cross-checked; nothing written to data/clean")
