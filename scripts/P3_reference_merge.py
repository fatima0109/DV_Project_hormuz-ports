"""P3 reference merge (Lane M): the Python twin of prep/build_sheet_merge.md.

    .venv\\Scripts\\python.exe scripts\\P3_reference_merge.py

Until the Prep outputs exist in data/clean/, the Phase 2 Python reference outputs stand in for them:
    ports_clean        <- data/interim/A/p2_reference/ports_clean_ref.csv        (202,160 rows)
    chokepoints_clean  <- data/interim/A/p2_reference/chokepoints_clean_ref.csv  (11,552)
    dim_date           <- data/interim/A/p2_reference/dim_date_ref.csv           (2,888)
    dim_port_typed     <- data/interim/E/p2_reference/dim_port_typed.csv         (70)
    crisis_phase_typed <- data/interim/E/p2_reference/crisis_phase_typed.csv     (5)
    events_typed       <- data/interim/E/p2_reference/events_typed.csv           (17, checks only)
    brent_filled       <- data/interim/B/p2_reference/brent_filled.csv           (2,888)
    incidents_clean    <- data/interim/jmic_ukmto/p2_reference/incidents_typed.csv (213)
    validation_periods <- data/interim/D/p2_reference/validation_periods.csv     (19)
For the port-year reconciliation it also reads data/raw/portwatch/ports_daily_raw.csv (read-only).
Pass --clean to read the Prep outputs from data/clean/ instead (Phase 3 verify step; names as in the build sheet).

Writes ONLY to data/interim/M/p3_reference/ (Lane M's folder):
    port_day_master_ref.csv, chokepoint_day_ref.csv, validation_v12_ref.csv, calendar_ref.csv,
    step_counts.csv (one row per build-sheet step), checks.csv (integrity checks, PASS/FAIL),
    wrong_join_demo.csv, undated_ship_call_rows.csv, P3_expected_counts.json
Nothing is written to data/clean/. Every step ID (C1, P2, V4 ...) is the step number in prep/build_sheet_merge.md.

Decisions applied (type R, 7 Dec 2026): Q-M-1 A (master keeps inside_hormuz etc., 50 fields); Q-M-2 B (chokepoint_day gets
incidents_day); Q-M-3 (last_trading_date in chokepoint_day only, 31 fields); Q-M-4 (match_status no_dates -> outside_ais ->
no_ais -> both; outside_ais keeps its partial ais_calls; only "both" plotted); Q-M-5 (the two undated PQA press figures 107
and 122 added as one row each, n_sources = 2, match_status no_dates: 21 rows); Q-M-6 B (Prep reads .hyper; this script
compares the CSVs); Q-M-7 B (Desktop items in tableau/desktop_items.md)."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "interim" / "M" / "p3_reference"
FREEZE = pd.Timestamp("2026-11-27")
START = pd.Timestamp("2019-01-01")
JMIC_START = pd.Timestamp("2026-03-01")  # incidents_day: NULL before, 0 if none on or after

REF = {
    "ports_clean": ROOT / "data/interim/A/p2_reference/ports_clean_ref.csv",
    "chokepoints_clean": ROOT / "data/interim/A/p2_reference/chokepoints_clean_ref.csv",
    "dim_date": ROOT / "data/interim/A/p2_reference/dim_date_ref.csv",
    "dim_port_typed": ROOT / "data/interim/E/p2_reference/dim_port_typed.csv",
    "crisis_phase_typed": ROOT / "data/interim/E/p2_reference/crisis_phase_typed.csv",
    "events_typed": ROOT / "data/interim/E/p2_reference/events_typed.csv",
    "brent_filled": ROOT / "data/interim/B/p2_reference/brent_filled.csv",
    "incidents_clean": ROOT / "data/interim/jmic_ukmto/p2_reference/incidents_typed.csv",
    "validation_periods": ROOT / "data/interim/D/p2_reference/validation_periods.csv",
    "official_clean": ROOT / "data/interim/D/p2_reference/official_clean.csv",
}
if "--clean" in sys.argv:
    REF = {k: ROOT / "data" / "clean" / f"{k}.csv" for k in REF}
RAW_PORTS = ROOT / "data/raw/portwatch/ports_daily_raw.csv"

steps, checks = [], []


def step(sid, name, df, expected=None, note=""):
    steps.append({"step": sid, "name": name, "rows": len(df), "cols": df.shape[1],
                  "expected": "" if expected is None else expected, "note": note})
    if expected is not None and len(df) != expected:
        raise SystemExit(f"STOP at {sid} {name}: {len(df):,} rows, expected {expected:,}")
    return df


def check(cid, after, what, ok, detail):
    checks.append({"id": cid, "after_step": after, "check": what, "result": "PASS" if ok else "FAIL", "detail": detail})


def sha12(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]


def read(name, dates):
    df = pd.read_csv(REF[name], keep_default_na=True)
    for c in dates:
        df[c] = pd.to_datetime(df[c])
    return df


# ------------------------------------------------------------------ inputs (I1..I8)
ports = step("I1", "Input ports_clean", read("ports_clean", ["date"]), 202160)
dimp = step("I2", "Input dim_port_typed", read("dim_port_typed", []), 70)
dimd = step("I3", "Input dim_date", read("dim_date", ["date", "month_start"]), 2888)
phase = step("I4", "Input crisis_phase_typed", read("crisis_phase_typed", ["start_date", "end_date"]), 5)
brent = step("I5", "Input brent_filled", read("brent_filled", ["date", "last_trading_date"]), 2888)
inc = step("I6", "Input incidents_clean", read("incidents_clean", ["incident_date", "report_date"]), 213)
choke = step("I7", "Input chokepoints_clean", read("chokepoints_clean", ["date"]), 11552)
val = step("I8", "Input validation_periods", read("validation_periods", ["period_start", "period_end"]), 19)
off = step("I9", "Input official_clean", read("official_clean", ["period_start", "period_end"]), 1623)
events = read("events_typed", ["event_date"])
n_ports, n_days = dimp.port_id.nunique(), len(dimd)

# ------------------------------------------------------------------ calendar branch (C1..C8)
c1 = step("C1", "phase key on dim_date", dimd.assign(one=1), 2888)
c2 = step("C2", "phase key on crisis_phase", phase.assign(one=1), 5)
c3 = step("C3", "phase cross join (one = one)", c1.merge(c2, on="one", how="inner"), n_days * len(phase),
          "Inner join on the constant key: every day x every phase")
c4 = step("C4", "phase date filter", c3[(c3.date >= c3.start_date) & (c3.date <= c3.end_date)], n_days,
          "Calculation filter [date] >= [start_date] AND [date] <= [end_date]")
# Method 1 (join clauses with <= / >=), emulated as an interval lookup: must give the same rows
iv = pd.IntervalIndex.from_arrays(phase.start_date, phase.end_date, closed="both")
m1 = dimd.assign(crisis_phase=phase.phase.values[iv.get_indexer(dimd.date)])
c5 = c4.drop(columns=["one", "start_date", "end_date", "days", "start_event_id", "start_event_confidence"]) \
       .rename(columns={"phase": "crisis_phase"}).sort_values("date").reset_index(drop=True)
step("C5", "phase fields", c5, n_days)
same_m1 = (m1.sort_values("date").crisis_phase.values == c5.crisis_phase.values).all()
per_day = c4.groupby("date").size()
days_per_phase = c5.crisis_phase.value_counts().to_dict()
exp_days = dict(zip(phase.phase, phase.days))
check("K-C1", "C4", "every day has exactly one phase (2,888 days, none twice, none missing)",
      per_day.max() == 1 and len(per_day) == n_days, f"{len(per_day):,} days; max phases per day {per_day.max()}")
check("K-C2", "C5", "days per phase = crisis_phase_typed.days", days_per_phase == exp_days,
      ", ".join(f"{k} {v:,}" for k, v in exp_days.items()))
check("K-C3", "C5", "Method 1 (operator join) and Method 2 (constant key + filter) give the same phase per day",
      bool(same_m1), "2,888 of 2,888 equal" if same_m1 else "DIFFER")
c7 = c5.merge(brent[["date", "brent_usd", "brent_imputed", "last_trading_date"]], on="date", how="left", validate="1:1")
step("C7", "brent join on date (Left)", c7, n_days, "last_trading_date kept here; removed for the master in P4 (Q-M-3)")
check("K-C4", "C7", "no NULL brent_usd in the window (calendar)", c7.brent_usd.notna().all(),
      f"NULL = {c7.brent_usd.isna().sum()}; brent_imputed true = {int(c7.brent_imputed.sum()):,}")
check("K-C5", "C7", "calendar date unique", c7.date.is_unique, f"{c7.date.nunique():,} distinct of {len(c7):,}")

# incidents (N1..N3), aggregated FIRST
n1 = inc.groupby("incident_date", as_index=False).agg(n_incidents=("row_id", "count"))
step("N1", "incidents aggregate by incident_date (COUNT row_id)", n1, inc.incident_date.nunique())
unmatched_inc_dates = set(n1.incident_date) - set(c7.date)
n2 = c7.merge(n1, left_on="date", right_on="incident_date", how="left", validate="1:1").drop(columns="incident_date")
step("N2", "incidents join on date (Left)", n2, n_days)
n3 = n2.assign(incidents_day=np.where(n2.date >= JMIC_START, n2.n_incidents.fillna(0), np.nan)).drop(columns="n_incidents")
n3["incidents_day"] = n3.incidents_day.astype("Int64")
cal = step("N3", "incidents_day (NULL before 2026-03-01, 0 if none after)", n3, n_days)
inc_window = inc[(inc.incident_date >= START) & (inc.incident_date <= FREEZE)]
inc_before = inc[inc.incident_date < JMIC_START]
check("K-N1", "N2", "every incident date exists in the calendar (0 unmatched right-side dates)",
      not unmatched_inc_dates, f"unmatched dates: {len(unmatched_inc_dates)}")
check("K-N2", "N3", "no incident dated before 2026-03-01 (it would be hidden by the NULL rule)", len(inc_before) == 0,
      f"{len(inc_before)} incidents before 2026-03-01; first incident {inc.incident_date.min().date()}")
check("K-N3", "N3", "SUM(incidents_day) over the 2,888 distinct dates = incidents in the window",
      int(cal.incidents_day.sum()) == len(inc_window), f"{int(cal.incidents_day.sum())} vs {len(inc_window)}")
pre = (cal.date < JMIC_START).sum()
check("K-N4", "N3", "incidents_day NULL exactly on the days before 2026-03-01; 0 or more on every day after",
      cal.incidents_day.isna().sum() == pre and cal.loc[cal.date >= JMIC_START, "incidents_day"].notna().all(),
      f"NULL days {cal.incidents_day.isna().sum():,} (expected {pre:,}); zero-incident days after 1 Mar "
      f"{int((cal.incidents_day == 0).sum())}; days with incidents {int((cal.incidents_day > 0).sum())}")

# ------------------------------------------------------------------ port branch (P1..P6)
grp = ports.groupby("port_id").date.agg(["count", "min", "max"])
dup = ports.duplicated(["port_id", "date"]).sum()
check("K-P1", "P1", f"spine check: {n_ports} ports x {n_days:,} days = {n_ports * n_days:,} rows (no cross join needed)",
      len(ports) == n_ports * n_days and (grp["count"] == n_days).all() and len(grp) == n_ports,
      f"{len(ports):,} rows; ports {len(grp)}; days per port min {grp['count'].min():,} max {grp['count'].max():,}")
check("K-P2", "P1", "(port_id, date) unique in ports_clean", dup == 0, f"duplicates: {dup}")
step("P1", "spine check (Aggregate port_id: COUNT date)", grp, n_ports, "check branch")
extra_dimp = ["port_id", "port_name_std", "country", "ISO3", "zone", "dist_hormuz_km", "context_only",
              "lat", "lon", "inside_hormuz", "control_group", "label_note", "portname_raw"]
p2 = ports.merge(dimp[extra_dimp], on="port_id", how="left", suffixes=("", "-1"), validate="m:1", indicator=True)
step("P2", "join dim_port_typed on port_id (Left)", p2, len(ports))
check("K-P3", "P2", "every port_id in ports_clean is in dim_port (0 unmatched left rows; 0 unused dim_port rows)",
      (p2._merge == "both").all() and set(dimp.port_id) == set(ports.port_id),
      f"unmatched rows {(p2._merge != 'both').sum()}; dim_port ids not used {len(set(dimp.port_id) - set(ports.port_id))}")
dup_cols = ["port_name_std", "country", "ISO3", "zone", "dist_hormuz_km", "context_only"]
agree = np.logical_and.reduce([(p2[c] == p2[c + "-1"]) | (p2[c].isna() & p2[c + "-1"].isna()) for c in dup_cols])
check("K-P4", "P3", "the 6 fields present on both sides agree on every row (port_name_std, country, ISO3, zone, dist, context_only)",
      bool(agree.all()), f"rows disagreeing: {(~agree).sum()}")
p3 = p2.drop(columns=[c + "-1" for c in dup_cols] + ["portname_raw", "_merge"])
step("P3", "dim_port fields (remove duplicates, portname_raw)", p3, len(ports))
cal_cols = [c for c in cal.columns]
p4 = p3.merge(cal, on="date", how="left", validate="m:1", indicator=True)
step("P4", "join calendar (dim_date + phase + brent + incidents_day) on date (Left)", p4, len(ports))
check("K-P5", "P4", "every port-day found its date in the calendar", (p4._merge == "both").all(),
      f"unmatched {(p4._merge != 'both').sum()}")
p4 = p4.drop(columns=["_merge", "last_trading_date"])  # Q-M-3: chokepoint_day only
order = (["port_id", "date", "port_name_std", "country", "ISO3", "zone", "inside_hormuz", "control_group", "context_only",
          "dist_hormuz_km", "lat", "lon", "label_note"]
         + [c for c in ports.columns if c.startswith(("portcalls", "import", "export"))]
         + ["lc_region", "lc_day", "zero_run", "low_confidence", "outlier_flag",
            "year", "month", "day", "year_month", "month_start", "weekday_name", "is_weekend",
            "crisis_phase", "brent_usd", "brent_imputed", "incidents_day"])
assert sorted(order) == sorted(p4.columns), set(order) ^ set(p4.columns)
master = step("P5", "master field order", p4[order].sort_values(["port_id", "date"]).reset_index(drop=True), 202160)

check("K-P6", "P5", "rows stay 202,160 through every join", len(master) == 202160, f"{len(master):,}")
check("K-P7", "P5", "(port_id, date) unique in port_day_master", not master.duplicated(["port_id", "date"]).any(),
      f"duplicates {master.duplicated(['port_id', 'date']).sum()}")
check("K-P8", "P5", "no NULL brent_usd in port_day_master", master.brent_usd.notna().all(), f"NULL {master.brent_usd.isna().sum()}")
dist = master.drop_duplicates("date")
check("K-P9", "P5", "SUM(incidents_day) over DISTINCT dates of the master = incidents in the window",
      int(dist.incidents_day.sum()) == len(inc_window),
      f"{int(dist.incidents_day.sum())} vs {len(inc_window)} (a plain SUM over all rows gives {int(master.incidents_day.sum()):,} = 70 x 213)")
flag_exp = {"low_confidence": 11406, "outlier_flag": 964, "zero_run": 535, "lc_region": 8190, "lc_day": 3395, "context_only": 5776}
flag_got = {k: int(master[k].sum()) for k in flag_exp}
check("K-P10", "P5", "flags carried unchanged from ports_clean", flag_got == flag_exp,
      ", ".join(f"{k} {v:,}" for k, v in flag_got.items()))
check("K-P11", "P5", "crisis_phase never NULL; days x 70 per phase",
      master.crisis_phase.notna().all() and master.crisis_phase.value_counts().to_dict() == {k: v * 70 for k, v in exp_days.items()},
      ", ".join(f"{k} {v:,}" for k, v in master.crisis_phase.value_counts().items()))
check("K-P12", "P5", "dates within [2019-01-01, 2026-11-27]", master.date.min() == START and master.date.max() == FREEZE,
      f"{master.date.min().date()} to {master.date.max().date()}")
viol = (master[["portcalls_container", "portcalls_dry_bulk", "portcalls_general_cargo", "portcalls_roro", "portcalls_tanker"]].sum(axis=1) != master.portcalls).sum()
neg = int((master[[c for c in master.columns if c.startswith(("portcalls", "import", "export"))]] < 0).sum().sum())
check("K-P13", "P5", "portcalls = sum of 5 types; no negative counts or tonnes", viol == 0 and neg == 0, f"violations {viol}; negatives {neg}")

# port-year reconciliation against RAW
raw = pd.read_csv(RAW_PORTS, usecols=["date", "portid", "portcalls", "import", "export"], parse_dates=["date"])
raw = raw[(raw.date >= START) & (raw.date <= FREEZE)]
ry = raw.assign(year=raw.date.dt.year).groupby(["portid", "year"])[["portcalls", "import", "export"]].sum()
my = master.groupby(["port_id", "year"])[["portcalls", "import", "export"]].sum()
ry.index.names = my.index.names
rec = ry.add_suffix("_raw").join(my.add_suffix("_master"), how="outer")
rec["calls_diff"] = rec.portcalls_master - rec.portcalls_raw
rec["import_diff"] = (rec.import_master - rec.import_raw).abs()
rec["export_diff"] = (rec.export_master - rec.export_raw).abs()
check("K-P14", "P5", "calls per port-year: raw = master (560 port-years)",
      len(rec) == n_ports * 8 and (rec.calls_diff == 0).all() and rec.notna().all().all(),
      f"{len(rec)} port-years; max |calls diff| {int(rec.calls_diff.abs().max())}; total raw {int(rec.portcalls_raw.sum()):,} "
      f"= master {int(rec.portcalls_master.sum()):,}; max tonnes diff {max(rec.import_diff.max(), rec.export_diff.max()):.6f}")
step("P6", "Output port_day_master", master, 202160)

# ------------------------------------------------------------------ chokepoint branch (K1..K3)
k1 = choke.merge(cal, on="date", how="left", validate="m:1", indicator=True)  # Q-M-2 B: same calendar as the ports
step("K1", "chokepoints join calendar (dim_date + phase + brent + last_trading_date + incidents_day) on date (Left)", k1, 11552)
check("K-K1", "K1", "every chokepoint-day found its date", (k1._merge == "both").all(), f"unmatched {(k1._merge != 'both').sum()}")
k1 = k1.drop(columns="_merge")
korder = (list(choke.columns) + ["year", "month", "day", "year_month", "month_start", "weekday_name", "is_weekend",
                                  "crisis_phase", "brent_usd", "brent_imputed", "last_trading_date", "incidents_day"])
chokeday = step("K2", "chokepoint_day field order", k1[korder].sort_values(["choke_id", "date"]).reset_index(drop=True), 11552)
check("K-K5", "K2", "chokepoint_day: SUM(incidents_day) over distinct dates = incidents; NULL only before 2026-03-01 (Q-M-2 B)",
      int(chokeday.drop_duplicates("date").incidents_day.sum()) == len(inc_window)
      and chokeday.incidents_day.isna().sum() == pre * chokeday.choke_id.nunique()
      and chokeday.loc[chokeday.date >= JMIC_START, "incidents_day"].notna().all(),
      f"{int(chokeday.drop_duplicates('date').incidents_day.sum())} vs {len(inc_window)}; NULL rows {chokeday.incidents_day.isna().sum():,} "
      f"(= 2,616 x 4); plain SUM over all rows {int(chokeday.incidents_day.sum()):,} = 4 x 213")
check("K-K6", "K2", "last_trading_date only in chokepoint_day, never NULL, <= date, and differs from date exactly on brent_imputed days (Q-M-3)",
      "last_trading_date" not in master.columns and chokeday.last_trading_date.notna().all()
      and (chokeday.last_trading_date <= chokeday.date).all()
      and ((chokeday.last_trading_date != chokeday.date) == chokeday.brent_imputed).all(),
      f"in master: {'last_trading_date' in master.columns}; imputed rows {int(chokeday.brent_imputed.sum()):,} = 882 x 4")
check("K-K2", "K2", "(choke_id, date) unique; 4 x 2,888 = 11,552", not chokeday.duplicated(["choke_id", "date"]).any()
      and len(chokeday) == chokeday.choke_id.nunique() * n_days, f"{chokeday.choke_id.nunique()} chokepoints; {len(chokeday):,} rows")
check("K-K3", "K2", "no NULL brent_usd in chokepoint_day", chokeday.brent_usd.notna().all(), f"NULL {chokeday.brent_usd.isna().sum()}")
cy0 = choke.assign(y=choke.date.dt.year).groupby(["choke_id", "y"]).n_total.sum()
cy1 = chokeday.groupby(["choke_id", "year"]).n_total.sum()
check("K-K4", "K2", "n_total per chokepoint-year unchanged; flags unchanged (low_confidence 273, outlier 58)",
      (cy0.values == cy1.values).all() and int(chokeday.low_confidence.sum()) == 273 and int(chokeday.outlier_flag.sum()) == 58,
      f"{len(cy1)} chokepoint-years equal; low_confidence {int(chokeday.low_confidence.sum())}; outlier {int(chokeday.outlier_flag.sum())}")
step("K3", "Output chokepoint_day", chokeday, 11552)

# ------------------------------------------------------------------ undated ship-call figures (U1..U6), Q-M-5
# Listing of the raw rows (4), kept for the page.
undated = off[(off.unit_std == "ship calls") & (off.period_start.isna() | off.period_end.isna())]
undated_out = undated[["row_key", "port_or_country", "metric", "period_label_as_written", "value_as_written", "value_std",
                       "source_class", "source_name", "source_url", "period_type"]]
u1 = step("U1", "official_clean: ship calls with no period dates", undated, 4,
          "Filter [unit_std] = 'ship calls' AND (ISNULL([period_start]) OR ISNULL([period_end]))")
# Same de-duplication rule as Lane D's V03-V05: same port, figure and class -> one row; first source_url alphabetically kept
u2 = u1.assign(dup_key=u1.port_or_country + "~" + u1.metric + "~" + u1.value_as_written.astype(str) + "~" + u1.source_class)
u2 = u2.sort_values(["dup_key", "source_url"])
u2["dup_rank"] = u2.groupby("dup_key").cumcount() + 1
u2["n_sources"] = u2.groupby("dup_key").source_url.transform("count")
step("U2", "dup_key, dup_rank, n_sources", u2, 4)
u3 = step("U3", "keep dup_rank 1", u2[u2.dup_rank == 1], 2)
u4 = pd.DataFrame({
    "entity": u3.entity, "port_id": u3.port_id, "period_start": u3.period_start, "period_end": u3.period_end,
    "days": (u3.period_end - u3.period_start).dt.days + 1,  # NULL: no dates
    "v12_class": u3.source_class, "calls_reported": u3.value_std,
    "source_rank_v12": np.where(u3.source_class == "official", u3.source_rank.fillna(1), u3.source_rank),
    "n_sources": u3.n_sources, "metric": u3.metric, "unit_std": u3.unit_std, "source_name": u3.source_name,
    "page_or_table": u3.page_or_table, "source_url": u3.source_url, "check_flag": u3.check_flag})[list(val.columns)]
step("U4", "the 15 validation_periods fields", u4, 2)
check("K-U1", "U4", "undated figures: 2 rows (107 and 122, Port Qasim press), n_sources = 2 each, no dates (Q-M-5)",
      sorted(u4.calls_reported.tolist()) == [107.0, 122.0] and (u4.n_sources == 2).all() and u4.period_start.isna().all()
      and (u4.port_id == "port775").all(), "; ".join(f"{int(r.calls_reported)} n_sources {r.n_sources} kept {r.source_url[:40]}…" for r in u4.itertuples()))
valu = step("U5", "Union validation_periods + undated figures", pd.concat([val, u4], ignore_index=True), len(val) + 2)
n_val = len(valu)

# ------------------------------------------------------------------ validation branch (V1..V7)
keycols = ["port_id", "period_start", "period_end", "v12_class", "calls_reported", "source_rank_v12"]
v1 = valu.sort_values(keycols, na_position="last").reset_index(drop=True)
v1.insert(0, "val_row", range(1, len(v1) + 1))
step("V1", "val_row (ROW_NUMBER ordered by the 6 key fields)", v1, n_val)
check("K-V1", "V1", "the first 5 ordering fields are unique per row (so val_row cannot depend on how NULLs sort)",
      not valu.duplicated(keycols[:5]).any(), f"duplicate tuples {valu.duplicated(keycols[:5]).sum()}")
slim = master[["port_id", "date", "portcalls"]]
v2 = v1[["val_row", "port_id", "period_start", "period_end"]].merge(slim, on="port_id", how="left")
step("V2", "validation x master on port_id (Left)", v2, int(sum(n_days if p in set(master.port_id) else 1 for p in v1.port_id)),
     "21 rows x 2,888 days of their port")
inp = (v2.date >= v2.period_start) & (v2.date <= v2.period_end)
v3 = v2.assign(calls_in=np.where(v2.period_start.isna() | v2.period_end.isna(), np.nan, np.where(inp, v2.portcalls, 0)),
               day_in=np.where(v2.period_start.isna() | v2.period_end.isna(), np.nan, inp.astype(int)))
step("V3", "calls_in / day_in (no filter: undated rows stay)", v3, len(v2))
v4 = v3.groupby("val_row", as_index=False).agg(ais_calls=("calls_in", lambda s: s.sum(min_count=1)),
                                               ais_days=("day_in", lambda s: s.sum(min_count=1)))
step("V4", "Aggregate by val_row: SUM calls_in, SUM day_in", v4, n_val)
v5 = v1.merge(v4, on="val_row", how="left", validate="1:1")
step("V5", "join back to the union on val_row (Left)", v5, n_val)
v6 = v5.copy()
v6["ratio_ais_to_official"] = np.where(v6.calls_reported > 0, v6.ais_calls / v6.calls_reported, np.nan)
v6["abs_diff"] = (v6.ais_calls - v6.calls_reported).abs()
# Q-M-4: test order no_dates -> outside_ais -> no_ais -> both (outside_ais keeps its partial ais_calls)
v6["match_status"] = np.select(
    [v6.period_start.isna() | v6.period_end.isna(),
     (v6.period_start < START) | (v6.period_end > FREEZE),
     v6.ais_days.isna() | (v6.ais_days == 0)],
    ["no_dates", "outside_ais", "no_ais"], "both")
v12 = step("V6", "ratio_ais_to_official, abs_diff, match_status", v6, n_val)
step("V7", "Output validation_v12", v12, n_val)
ms = v12.match_status.value_counts().to_dict()
check("K-V2", "V6", "rows = 19 + 2 = 21, none dropped; match_status both 19, no_dates 2 (Q-M-4, Q-M-5)",
      len(v12) == 21 and ms == {"both": 19, "no_dates": 2},
      f"{len(v12)} rows; match_status: " + ", ".join(f"{k} {v}" for k, v in ms.items()))
both = v12[v12.match_status == "both"]
check("K-V3", "V6", "'both' rows: official value and AIS sum present; AIS days = period days (period inside 2019-01-01 .. 2026-11-27)",
      both.calls_reported.notna().all() and both.ais_calls.notna().all() and (both.ais_days == both.days).all(),
      f"{len(both)} rows; periods {both.period_start.min().date()} .. {both.period_end.max().date()}")
spot = both.iloc[0]
manual = int(master[(master.port_id == spot.port_id) & (master.date >= spot.period_start) & (master.date <= spot.period_end)].portcalls.sum())
check("K-V4", "V6", "spot check: first 'both' row recomputed by a direct filter on the master", manual == int(spot.ais_calls),
      f"{spot.port_id} {spot.period_start.date()}..{spot.period_end.date()}: {manual:,} = {int(spot.ais_calls):,}")
nd = v12[v12.match_status == "no_dates"]
check("K-V5", "V6", "'no_dates' rows keep their official value and have no AIS sum, ratio or abs_diff",
      nd.calls_reported.notna().all() and nd.ais_calls.isna().all() and nd.ratio_ais_to_official.isna().all() and nd.abs_diff.isna().all(),
      f"{len(nd)} rows: " + ", ".join(str(int(x)) for x in nd.calls_reported))
# The match_status rule on made-up periods (not data): one per value, to show the test order works
syn = pd.DataFrame({"period_start": [pd.NaT, pd.Timestamp("2018-07-01"), pd.Timestamp("2024-01-01"), pd.Timestamp("2024-01-01")],
                    "period_end": [pd.NaT, pd.Timestamp("2019-06-30"), pd.Timestamp("2024-03-31"), pd.Timestamp("2024-03-31")],
                    "ais_days": [np.nan, 181, np.nan, 91]})
syn_ms = np.select([syn.period_start.isna() | syn.period_end.isna(), (syn.period_start < START) | (syn.period_end > FREEZE),
                    syn.ais_days.isna() | (syn.ais_days == 0)], ["no_dates", "outside_ais", "no_ais"], "both").tolist()
check("K-V6", "V6", "rule test on 4 made-up periods (undated / starts 2018 / no AIS rows / normal) gives the 4 values in order",
      syn_ms == ["no_dates", "outside_ais", "no_ais", "both"], ", ".join(syn_ms))

# ------------------------------------------------------------------ wrong-join demo (W1..W2)
w1 = master[["port_id", "date", "portcalls"]].merge(inc[["row_id", "incident_date"]], left_on="date", right_on="incident_date", how="left")
step("W1", "WRONG: master joined to incidents WITHOUT aggregating (Left, date = incident_date)", w1, None, "demo only, never output")
dist_inc_dates = inc.incident_date.nunique()
wrong_expected = len(master) + n_ports * (len(inc) - dist_inc_dates)
demo = pd.DataFrame([
    {"join": "right: aggregate first (incidents_day)", "rows": len(master), "sum_portcalls": int(master.portcalls.sum()),
     "dup_port_days": 0},
    {"join": "WRONG: incident rows joined directly", "rows": len(w1), "sum_portcalls": int(w1.portcalls.sum()),
     "dup_port_days": int(w1.duplicated(["port_id", "date"]).sum())},
])
check("K-W1", "W1", "wrong join inflates rows by 70 x (incidents - distinct incident dates)", len(w1) == wrong_expected,
      f"{len(w1):,} = 202,160 + 70 x ({len(inc)} - {dist_inc_dates}); portcalls inflated by "
      f"{int(w1.portcalls.sum() - master.portcalls.sum()):,}")

# ------------------------------------------------------------------ incidents_clean and events_typed stay separate
check("K-S1", "-", "incidents_clean: row_id unique; every incident_date inside the calendar (Tableau relationship on date)",
      inc.row_id.is_unique and inc.incident_date.between(START, FREEZE).all(),
      f"{len(inc)} rows; {inc.incident_date.min().date()} .. {inc.incident_date.max().date()}")
check("K-S2", "-", "events_typed: event_id unique; every event_date inside the calendar",
      events.event_id.is_unique and events.event_date.between(START, FREEZE).all(),
      f"{len(events)} events; {events.event_date.min().date()} .. {events.event_date.max().date()}")

# ------------------------------------------------------------------ write
OUT.mkdir(parents=True, exist_ok=True)


def wcsv(df, name):
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_datetime64_any_dtype(d[c]):
            d[c] = d[c].dt.strftime("%Y-%m-%d")
    d.to_csv(OUT / name, index=False)
    return OUT / name


files = {
    "port_day_master_ref.csv": wcsv(master, "port_day_master_ref.csv"),
    "chokepoint_day_ref.csv": wcsv(chokeday, "chokepoint_day_ref.csv"),
    "validation_v12_ref.csv": wcsv(v12, "validation_v12_ref.csv"),
    "calendar_ref.csv": wcsv(cal, "calendar_ref.csv"),
    "wrong_join_demo.csv": wcsv(demo, "wrong_join_demo.csv"),
    "undated_ship_call_rows.csv": wcsv(undated_out, "undated_ship_call_rows.csv"),
    "port_year_reconciliation.csv": wcsv(rec.reset_index(), "port_year_reconciliation.csv"),
}
pd.DataFrame(steps).to_csv(OUT / "step_counts.csv", index=False)
pd.DataFrame(checks).to_csv(OUT / "checks.csv", index=False)
expected = {
    "inputs": {k: str(v.relative_to(ROOT)).replace("\\", "/") for k, v in REF.items()},
    "input_sha12": {k: sha12(v) for k, v in REF.items()},
    "steps": {s["step"]: s["rows"] for s in steps},
    "port_day_master": {"rows": len(master), "cols": master.shape[1], "columns": list(master.columns)},
    "chokepoint_day": {"rows": len(chokeday), "cols": chokeday.shape[1], "columns": list(chokeday.columns)},
    "validation_v12": {"rows": len(v12), "cols": v12.shape[1], "columns": [c for c in v12.columns]},
    "incidents": {"rows": len(inc), "distinct_dates": int(dist_inc_dates), "days_with_incidents": int((cal.incidents_day > 0).sum()),
                  "zero_days_after_1mar": int((cal.incidents_day == 0).sum()), "null_days": int(cal.incidents_day.isna().sum()),
                  "max_per_day": int(cal.incidents_day.max())},
    "wrong_join_rows": len(w1),
    "brent_imputed_days": int(cal.brent_imputed.sum()),
    "undated_ship_call_rows": len(undated_out),
    "checks_failed": int(sum(c["result"] == "FAIL" for c in checks)),
    "output_sha12": {k: sha12(v) for k, v in files.items()},
}
(OUT / "P3_expected_counts.json").write_text(json.dumps(expected, indent=2, default=str), encoding="utf-8")

for s in steps:
    print(f"{s['step']:>4}  {s['rows']:>9,} x {s['cols']:<3} {s['name']}")
for c in checks:
    print(f"{c['result']}  {c['id']:<6} {c['check']}  [{c['detail']}]")
print(f"checks failed: {expected['checks_failed']} of {len(checks)}; outputs in {OUT.relative_to(ROOT)}")
