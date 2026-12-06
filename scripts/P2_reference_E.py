"""Phase 2 Part 2, Lane E: Python reference for the Tableau Prep build sheets (branches dim_port and events).

    .venv\\Scripts\\python.exe scripts\\P2_reference_E.py

Applies only the APPROVED Lane E rules (R-E1 done at source, R-E2, R-E3 with Q-E-40 A) to copies of the inputs and
writes the expected Prep outputs and check results to data/interim/E/p2_reference/. It reads data/clean/dim_port.csv and
data/raw/events/*.csv and writes NOTHING there. Nothing goes to data/clean (the Prep outputs will, in step 2.4).
Prep outputs are compared with these files later (step 2.5)."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
from E_common import ROOT, log, sha256  # noqa: E402

SCRIPT = "scripts/P2_reference_E.py"
DIM = ROOT / "data" / "clean" / "dim_port.csv"
EV = ROOT / "data" / "raw" / "events" / "events_final.csv"
PH = ROOT / "data" / "raw" / "events" / "crisis_phase.csv"
OUT = ROOT / "data" / "interim" / "E" / "p2_reference"

DIM_SHA = "74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446"   # Q-E-38 A / Q-E-39 A, applied 6 Dec
PHASE_COPY_SHA = "9492bd8fb863a847d6f76b6fc5c5fc636fa0b64327415f250782a76933df2f34"  # CP2-E-questions.md, Q-E-40 option A
GWADAR_NOTE = "Context only: below 1 call/day in 2024; raw counts only (Q-E-23)"
START, FREEZE = pd.Timestamp("2019-01-01"), pd.Timestamp("2026-11-27")
PREWAR_START = pd.Timestamp("2019-01-01")                                      # Q-E-40 A
DIM_COLS = ["port_id", "portname_raw", "port_name_std", "country", "ISO3", "lat", "lon", "zone", "inside_hormuz",
            "control_group", "context_only", "label_note", "dist_hormuz_km"]

checks = []


def check(rule, what, ok, detail):
    checks.append({"rule": rule, "check": what, "result": "PASS" if ok else "FAIL", "detail": detail})


def newline_of(path):
    return "\r\n" if b"\r\n" in path.read_bytes() else "\n"


OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- dim_port (R-E1 done at source, R-E2)
raw = DIM.read_bytes()
dim = pd.read_csv(DIM)  # blank label_note -> NULL, as Prep reads it; True/False -> boolean
check("R-E1", "dim_port.csv sha256 is the approved Q-E-38 A file", sha256(DIM) == DIM_SHA, sha256(DIM)[:12])
gw = dim[dim.port_id == "port431"]
check("R-E1", "Gwadar (port431) label_note is the approved text", len(gw) == 1 and gw.label_note.iloc[0] == GWADAR_NOTE,
      gw.label_note.iloc[0] if len(gw) else "port431 missing")
check("R-E1", "no label_note still says 'needs Munazza'", not dim.label_note.fillna("").str.contains("needs Munazza").any(), "0 rows")
check("R-E2", "13 columns, in the approved order", list(dim.columns) == DIM_COLS, ", ".join(dim.columns))
check("R-E2", "70 rows, port_id unique", len(dim) == 70 and dim.port_id.is_unique, f"{len(dim)} rows")
need = ["port_id", "port_name_std", "lat", "lon", "zone", "inside_hormuz", "control_group", "context_only", "dist_hormuz_km"]
check("R-E2", "required columns have no NULL", all(dim[c].notna().all() for c in need),
      "; ".join(f"{c} {int(dim[c].notna().sum())}" for c in need))
check("R-E2", "zone in Z1..Z6", set(dim.zone) <= {"Z1", "Z2", "Z3", "Z4", "Z5", "Z6"}, ", ".join(sorted(set(dim.zone))))
check("R-E2", "lat/lon in range, dist_hormuz_km >= 0", dim.lat.between(-90, 90).all() and dim.lon.between(-180, 180).all()
      and (dim.dist_hormuz_km >= 0).all(), f"dist {dim.dist_hormuz_km.min()}..{dim.dist_hormuz_km.max()} km")
check("R-E2", "13 control ports, 2 context-only ports", int(dim.control_group.sum()) == 13 and int(dim.context_only.sum()) == 2,
      f"control {int(dim.control_group.sum())}, context_only {int(dim.context_only.sum())}")
dim_out = dim.copy()
dim_out.to_csv(OUT / "dim_port_typed.csv", index=False, lineterminator=newline_of(DIM))

# ---------------------------------------------------------------- events (R-E3 dates)
ev = pd.read_csv(EV, dtype=str, keep_default_na=False)
dates = pd.to_datetime(ev.event_date, format="%Y-%m-%d", errors="coerce")
check("R-E3", "17 events, event_id unique, all 17 columns present", len(ev) == 17 and ev.event_id.is_unique and ev.shape[1] == 17,
      f"{len(ev)} rows x {ev.shape[1]} columns")
check("R-E3", "every event_date parses as a date", dates.notna().all(), f"{int(dates.notna().sum())} of {len(ev)} parse")
check("R-E3", "every event_date lies in 2019-01-01 .. 2026-11-27", dates.between(START, FREEZE).all(),
      f"{dates.min().date()} .. {dates.max().date()}")
ev_out = ev.copy()
ev_out["event_date"] = dates.dt.strftime("%Y-%m-%d")
ev_out.to_csv(OUT / "events_typed.csv", index=False, lineterminator=newline_of(EV))

# ---------------------------------------------------------------- crisis_phase (R-E3 + Q-E-40 A)
ph = pd.read_csv(PH, dtype=str, keep_default_na=False)
ph["start_date"] = pd.to_datetime(ph.start_date.replace("", pd.NA), format="%Y-%m-%d")
ph["end_date"] = pd.to_datetime(ph.end_date, format="%Y-%m-%d")
blank = ph.start_date.isna()
check("Q-E-40", "only the Pre-war start_date is blank", list(ph.phase[blank]) == ["Pre-war"], ", ".join(ph.phase[blank]))
ph.loc[ph.phase == "Pre-war", "start_date"] = PREWAR_START
ph["days_calc"] = (ph.end_date - ph.start_date).dt.days + 1
given = pd.to_numeric(ph.days.replace("", pd.NA))
same = (given.dropna() == ph.days_calc[given.notna()]).all()
check("R-E3", "given days equal end - start + 1 for the 4 phases that have days", bool(same),
      ", ".join(f"{p} {d}" for p, d in zip(ph.phase[given.notna()], ph.days_calc[given.notna()])))
check("Q-E-40", "Pre-war days = 2615 once the start is 2019-01-01", int(ph.days_calc.iloc[0]) == 2615, str(int(ph.days_calc.iloc[0])))
ph = ph.sort_values("start_date").reset_index(drop=True)
contig = all(ph.start_date[i] == ph.end_date[i - 1] + pd.Timedelta(days=1) for i in range(1, len(ph)))
check("R-E3", "phases are contiguous (next start = previous end + 1): no gap, no overlap", contig, f"{len(ph)} phases")
check("R-E3", "first phase starts 2019-01-01, last ends 2026-11-27", ph.start_date.iloc[0] == START and ph.end_date.iloc[-1] == FREEZE,
      f"{ph.start_date.iloc[0].date()} .. {ph.end_date.iloc[-1].date()}")
ph_out = ph.copy()
ph_out["days"] = ph_out.days_calc
for c in ("start_date", "end_date"):
    ph_out[c] = ph_out[c].dt.strftime("%Y-%m-%d")
ph_out = ph_out.drop(columns="days_calc")
ph_out.to_csv(OUT / "crisis_phase_typed.csv", index=False, lineterminator=newline_of(PH))
check("Q-E-40", "typed file is byte-identical to the Q-E-40 option A copy in CP2-E-questions.md",
      sha256(OUT / "crisis_phase_typed.csv") == PHASE_COPY_SHA, sha256(OUT / "crisis_phase_typed.csv")[:12])

# calendar coverage: dim_date x crisis_phase (what the Prep check does)
cal = pd.DataFrame({"date": pd.date_range(START, FREEZE)})
cross = cal.assign(k=1).merge(ph.assign(k=1)[["k", "phase", "start_date", "end_date"]], on="k")  # constant-key cross join, as in Prep
inside = cross[(cross.date >= cross.start_date) & (cross.date <= cross.end_date)]
per_date = inside.groupby("date").size()
per_phase = inside.groupby("phase").size().reindex(ph.phase)
check("R-E3", "calendar 2019-01-01 .. 2026-11-27 has 2,888 days", len(cal) == 2888, str(len(cal)))
check("R-E3", "every calendar day has exactly one phase", len(per_date) == 2888 and (per_date == 1).all(),
      f"{len(per_date)} days with a phase; {int((per_date != 1).sum())} with 0 or 2+")
check("R-E3", "days per phase 2615 / 44 / 66 / 27 / 136", list(per_phase) == [2615, 44, 66, 27, 136],
      " / ".join(f"{p} {n}" for p, n in per_phase.items()))
inside[["date", "phase"]].sort_values("date").assign(date=lambda d: d.date.dt.strftime("%Y-%m-%d")).to_csv(
    OUT / "phase_by_date.csv", index=False, lineterminator="\n")

# every event lies in the phase its row says
ev_d = ev_out.assign(d=dates, k=1).merge(ph.assign(k=1)[["k", "phase", "start_date", "end_date"]], on="k")
ev_in = ev_d[(ev_d.d >= ev_d.start_date) & (ev_d.d <= ev_d.end_date)]
match = int((ev_in.phase == ev_in.crisis_phase).sum())
check("R-E3", "each of the 17 events lies in the phase named in its crisis_phase column", len(ev_in) == 17 and match == 17,
      f"{len(ev_in)} events placed, {match} agree")
starts = ev_out[ev_out.starts_phase != ""].set_index("starts_phase").event_date
bound = ph.set_index("phase").start_date.dt.strftime("%Y-%m-%d")
check("R-E3", "each phase start (except Pre-war) equals the date of its start event",
      all(starts.get(p) == bound[p] for p in ph.phase[1:]), ", ".join(f"{p} {starts.get(p)}" for p in ph.phase[1:]))

# expected row counts for the build sheets
expected = {
    "dim_port": {"input rows": 70, "input fields": 13, "output rows": 70, "label_note non-null": int(dim.label_note.notna().sum()),
                 "boolean true counts": {c: int(dim[c].sum()) for c in ("inside_hormuz", "control_group", "context_only")}},
    "events": {"input rows": 17, "input fields": 17, "output rows": 17},
    "crisis_phase": {"input rows": 5, "input fields": 6, "output rows": 5, "days": {p: int(n) for p, n in zip(ph.phase, ph.days_calc)}},
    "coverage_check": {"dim_date rows": 2888, "cross join rows (2888 x 5)": 2888 * 5, "rows after date-range filter": len(inside),
                       "dates with exactly one phase": int((per_date == 1).sum()), "rows by phase": {p: int(n) for p, n in per_phase.items()}},
    "event_phase_check": {"cross join rows (17 x 5)": 17 * 5, "rows after date-range filter": len(ev_in), "phase agrees": match},
}
(OUT / "E_expected_counts.json").write_text(json.dumps(expected, indent=1), encoding="utf-8")
pd.DataFrame(checks).to_csv(OUT / "E_reference_checks.csv", index=False, lineterminator="\n")

bad = [c for c in checks if c["result"] != "PASS"]
for c in checks:
    print(c["result"], c["rule"], c["check"], "|", c["detail"])
print(f"{len(checks) - len(bad)}/{len(checks)} checks PASS")
files = ["dim_port_typed.csv", "events_typed.csv", "crisis_phase_typed.csv", "phase_by_date.csv", "E_expected_counts.json", "E_reference_checks.csv"]
log(SCRIPT, "data/clean/dim_port.csv, data/raw/events/events_final.csv, crisis_phase.csv (read only)",
    "data/interim/E/p2_reference/ (" + ", ".join(files) + ")", "70 / 17 / 5 rows",
    f"build-sheet reference; {len(checks) - len(bad)}/{len(checks)} checks PASS; nothing written to data/clean or data/raw")
raise SystemExit(1 if bad else 0)
