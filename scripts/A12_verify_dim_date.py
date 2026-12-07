"""Phase 2 step 2.5, Lane A: compare the Tableau Prep output data/clean/dim_date.csv with the Python reference.
Reads only. Writes reports/checkpoints/CP2-A-verify-dim_date.html and one agent-log line.
Prep writes CSV dates as M/D/YYYY, so dates are converted before comparing; row order is ignored (both sorted by date)."""
import csv
import datetime as dt
import html

import pandas as pd

from A_common import RAW, ROOT, log, sha256
from A_hyper import compare_hyper, typed

SCRIPT = "scripts/A12_verify_dim_date.py"
PREP = ROOT / "data" / "clean" / "dim_date.csv"
REF = ROOT / "data" / "interim" / "A" / "p2_reference" / "dim_date_ref.csv"
OUT = ROOT / "reports" / "checkpoints" / "CP2-A-verify-dim_date.html"
SCREENS = ROOT / "prep" / "screens"
HYPER = ROOT / "data" / "clean" / "dim_date.hyper"
COLS = ["date", "year", "month", "day", "year_month", "month_start", "weekday_name", "is_weekend"]
DATES, INTS = ["date", "month_start"], ["year", "month", "day"]
esc = html.escape
sha_before = sha256(PREP)

raw_p = pd.read_csv(PREP, dtype=str, keep_default_na=False, encoding="utf-8-sig")
raw_r = pd.read_csv(REF, dtype=str, keep_default_na=False, encoding="utf-8-sig")
with PREP.open(encoding="utf-8-sig", newline="") as f:
    prep_header = next(csv.reader(f))

checks, notes = [], []


def check(group, name, passed, expected, got):
    checks.append((group, name, bool(passed), str(expected), str(got)))


# ---------------- structure
check("Rows", "Prep row count", len(raw_p) == 2888, "2,888", f"{len(raw_p):,}")
check("Rows", "Reference row count", len(raw_r) == 2888, "2,888", f"{len(raw_r):,}")
check("Columns", "Column names (no missing, no extra)", set(prep_header) == set(raw_r.columns), ", ".join(raw_r.columns), ", ".join(prep_header))
check("Columns", "Column order", prep_header == COLS, ", ".join(COLS), ", ".join(prep_header))

# ---------------- types / text formats as written
patterns = {"date": (r"\d{1,2}/\d{1,2}/\d{4}", r"\d{4}-\d{2}-\d{2}", "date"),
            "year": (r"\d{4}", r"\d{4}", "whole number"), "month": (r"\d{1,2}", r"\d{1,2}", "whole number"),
            "day": (r"\d{1,2}", r"\d{1,2}", "whole number"), "year_month": (r"\d{4}-\d{2}", r"\d{4}-\d{2}", "text YYYY-MM"),
            "month_start": (r"\d{1,2}/\d{1,2}/\d{4}", r"\d{4}-\d{2}-\d{2}", "plain date (no time)"),
            "weekday_name": (r"(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day", r"(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day", "weekday text"),
            "is_weekend": (r"True|False", r"True|False", "Boolean True/False")}
type_rows = []
for col, (pp, rp, label) in patterns.items():
    if col not in raw_p:
        check("Types", f"{col}: {label}", False, label, "column missing")
        continue
    bad_p = raw_p[~raw_p[col].str.fullmatch(pp)][col]
    bad_r = raw_r[~raw_r[col].str.fullmatch(rp)][col]
    check("Types", f"{col}: {label} on every row", len(bad_p) == 0 and len(bad_r) == 0, "0 rows in another form",
          f"Prep {len(bad_p)}, reference {len(bad_r)}" + (f"; e.g. {bad_p.head(3).tolist()}" if len(bad_p) else ""))
    type_rows.append((col, label, raw_p[col].iloc[0], raw_r[col].iloc[0]))
has_time = int(raw_p.month_start.str.contains(":").sum())
check("Types", "month_start is a plain date, not a date-time", has_time == 0, "0 values with a time part", f"{has_time} values with a time part")


def convert(df, date_format):
    out = df.copy()
    for c in DATES:
        out[c] = pd.to_datetime(out[c], format=date_format, errors="coerce")
    for c in INTS:
        out[c] = pd.to_numeric(out[c], errors="coerce").astype("Int64")
    out["is_weekend"] = out.is_weekend.map({"True": True, "False": False}).astype("boolean")
    for c in ("year_month", "weekday_name"):
        out[c] = out[c].replace("", pd.NA)
    return out.sort_values("date").reset_index(drop=True)


p = convert(raw_p, "%m/%d/%Y")
r = convert(raw_r, "%Y-%m-%d")


# ---------------- per-column statistics
def stats(s):
    nn = s.dropna()
    total = int(nn.sum()) if s.name in INTS + ["is_weekend"] else "n/a"
    mn, mx = (nn.min(), nn.max()) if len(nn) and s.name != "is_weekend" else (("n/a", "n/a"))
    if s.name in DATES:
        mn, mx = mn.date(), mx.date()
    return {"sum": total, "min": mn, "max": mx, "nulls": int(s.isna().sum()), "distinct": int(s.nunique())}


stat_rows = []
for col in COLS:
    a, b = stats(p[col]), stats(r[col])
    same = all(str(a[k]) == str(b[k]) for k in a)
    check("Column statistics", f"{col}: sum / min / max / nulls / distinct equal", same,
          " / ".join(str(b[k]) for k in b), " / ".join(str(a[k]) for k in a))
    stat_rows.append((col, a, b, same))

# ---------------- full-key diff on date
dup_p, dup_r = int(p.date.duplicated().sum()), int(r.date.duplicated().sum())
check("Key diff", "date is unique in both", dup_p == 0 and dup_r == 0, "0 / 0", f"{dup_p} / {dup_r}")
m = p.merge(r, on="date", how="outer", suffixes=("_prep", "_ref"), indicator=True)
only_p, only_r = m[m._merge == "left_only"], m[m._merge == "right_only"]
check("Key diff", "Dates only in the Prep output", len(only_p) == 0, 0, len(only_p))
check("Key diff", "Dates only in the reference", len(only_r) == 0, 0, len(only_r))
both = m[m._merge == "both"]
check("Key diff", "Dates present in both", len(both) == 2888, "2,888", f"{len(both):,}")
mismatch_blocks = []
for col in COLS[1:]:
    a, b = both[f"{col}_prep"], both[f"{col}_ref"]
    diff = both[~((a == b).fillna(False).astype(bool) | (a.isna() & b.isna()))]
    check("Key diff", f"{col}: values that differ", len(diff) == 0, 0, len(diff))
    if len(diff):
        mismatch_blocks.append((col, diff[["date", f"{col}_prep", f"{col}_ref"]].head(10)))
for label, d in (("Only in Prep", only_p), ("Only in reference", only_r)):
    if len(d):
        mismatch_blocks.append((label, d.head(10)))

# ---------------- calendar and requested figures
full = pd.date_range("2019-01-01", "2026-11-27")
check("Calendar", "Every day 2019-01-01 to 2026-11-27, no gap", len(p) == len(full) and (p.date.values == full.values).all(),
      "2,888 consecutive days", f"{p.date.min().date()} to {p.date.max().date()}, {p.date.nunique():,} distinct")
wk = int(p.is_weekend.sum())
check("Calendar", "is_weekend = True count", wk == 824, 824, wk)
check("Calendar", "is_weekend agrees with the real weekday of date", bool((p.is_weekend.astype(bool) == (p.date.dt.day_of_week >= 5)).all())
      and bool((p.weekday_name == p.date.dt.day_name()).all()), "all rows", "all rows" if (p.weekday_name == p.date.dt.day_name()).all() else "differences")
check("Calendar", "year / month / day / year_month / month_start agree with date",
      bool((p.year == p.date.dt.year).all() and (p.month == p.date.dt.month).all() and (p.day == p.date.dt.day).all()
           and (p.year_month == p.date.dt.strftime("%Y-%m")).all() and (p.month_start == p.date.dt.to_period("M").dt.start_time).all()),
      "all rows", "checked")
check("Calendar", "Distinct year_month values", p.year_month.nunique() == 95, 95, int(p.year_month.nunique()))

# ---------------- the .hyper extract against the reference and the CSV (shared Lane A check)
FAM = {"date": "date", "year": "int", "month": "int", "day": "int", "year_month": "text", "month_start": "date",
       "weekday_name": "text", "is_weekend": "bool"}
as_typed = lambda df: pd.DataFrame({c: typed(df[c], FAM[c]) if c not in ("date", "month_start") else df[c] for c in COLS})
hinfo, h_examples = compare_hyper(HYPER, {"reference": as_typed(r), "CSV": as_typed(p)}, FAM, COLS, ["date"], check)
mismatch_blocks += h_examples

# ---------------- input field selection (raw header + what the Prep screenshots show)
with (RAW / "ports_daily_raw.csv").open(encoding="utf-8-sig", newline="") as f:
    reader = csv.reader(f)
    raw_header = next(reader)
    n_raw = sum(1 for _ in reader)
check("Input and output fields", "Input step: fields listed (screenshot 1)", len(raw_header) + 1 == 31,
      "31", f"{len(raw_header)} file columns + Prep's 'Source Row Number' (excluded) = {len(raw_header) + 1}")
check("Input and output fields", "Output fields", len(prep_header) == 8, "8", len(prep_header))
check("Input and output fields", "Input rows (exact count of the raw file; Prep shows it rounded)", n_raw == 202160, "202,160", f"{n_raw:,}")
check("Input and output fields", "Raw input file unchanged (sha256 = sidecar)",
      sha256(RAW / "ports_daily_raw.csv") == __import__("json").loads((RAW / "ports_daily_raw.csv.meta.json").read_text())["sha256"], "match", "compared")
notes.append("Input field selection: all 30 file columns pass into step 2 and only <code>date</code> survives the aggregate in step 3. "
             "Build sheet step 1 was reworded on 7 Dec 2026 to say so (it first said to untick the other fields at the input). The output is the same either way.")
notes.append("The field counts 31 and 30 are read from the screenshots <code>dim_date_01_input.png</code> and <code>dim_date_02_R-A1_date.png</code>; the flow file itself was not parsed.")
notes.append("Format differences that are not value differences: Prep writes dates as M/D/YYYY and the file starts with a byte-order mark; the reference uses YYYY-MM-DD. Row order differs (Prep output is unsorted); both were sorted by date.")
notes.append(f"<code>data/clean/dim_date.hyper</code> (table {esc(hinfo['table'])}, {hinfo['rows']:,} rows, sha256 {hinfo['sha256']}) was read with "
             "tableauhyperapi from a temporary copy (usage telemetry off) and compared with both the reference and the CSV: checks in group Hyper extract.")

shots = sorted(SCREENS.glob("dim_date_*.png"))
check("Evidence", "Screenshots in prep/screens (8 steps + second output)", len(shots) == 9, 9, len(shots))
check("Evidence", "Verification changed nothing (dim_date.csv sha256 before = after)", sha256(PREP) == sha_before, "same", sha_before[:16] + "…")

# ---------------- page
ok, bad = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'
n_fail = sum(not c[2] for c in checks)
rows = "".join(f'<tr class="{"" if c[2] else "badrow"}"><td>{i}</td><td>{esc(c[0])}</td><td>{esc(c[1])}</td><td>{ok if c[2] else bad}</td><td>{esc(c[3])}</td><td>{esc(c[4])}</td></tr>'
               for i, c in enumerate(checks, 1))
types_html = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td><code>{esc(c_)}</code></td><td><code>{esc(d)}</code></td></tr>" for a, b, c_, d in type_rows)
stats_html = "".join(f"<tr><td>{c_}</td>" + "".join(f"<td>{esc(str(a[k]))}</td><td>{esc(str(b[k]))}</td>" for k in ("sum", "min", "max", "nulls", "distinct"))
                     + f"<td>{ok if s else bad}</td></tr>" for c_, a, b, s in stat_rows)
mis = "".join(f"<h3>{esc(str(n))} (first 10)</h3>{d.to_html(classes='t', index=False, border=0)}" for n, d in mismatch_blocks) or "<p>None: no row or value differs.</p>"
hyper_types = "".join(f"<tr><td>{esc(c[0])}</td><td>{esc(c[2])}</td></tr>" for c in hinfo["columns"])
verdict = "ALL CHECKS GREEN" if n_fail == 0 else f"{n_fail} CHECK(S) RED"
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>CP2-A-verify-dim_date · Lane A</title>
<style>
 body{{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1200px;margin:24px auto;padding:0 16px;color:#1b1f24}}
 h1{{font-size:22px;margin:0}} h2{{font-size:18px;border-bottom:2px solid #e4e7eb;padding-bottom:4px;margin-top:32px}}
 .meta{{color:#57606a;font-size:13px}} .stop{{background:#fff4e5;border:2px solid #e8a33d;padding:12px 16px;border-radius:8px;font-weight:600}}
 .ok{{color:#1a7f37;font-weight:600}} .bad{{color:#cf222e;font-weight:600}} tr.badrow{{background:#ffebe9}}
 table.t{{border-collapse:collapse;font-size:12.5px;margin:8px 0;width:100%}} table.t th,table.t td{{border:1px solid #d0d7de;padding:4px 6px;text-align:left;vertical-align:top}}
 table.t th{{background:#f6f8fa}} code{{background:#f6f8fa;padding:1px 4px}}
</style></head><body>
<h1>CP2-A-verify-dim_date · Tableau Prep output vs Python reference</h1>
<p class="meta">Lane A · Generated {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · Script <code>{SCRIPT}</code> · Reviewer: Fatima<br>
Prep: <code>data/clean/dim_date.csv</code> (sha256 {sha_before}) · Reference: <code>data/interim/A/p2_reference/dim_date_ref.csv</code></p>
<div class="stop">{verdict}: {len(checks) - n_fail} of {len(checks)} checks pass. Nothing was changed. ⏸ STOPPED for review.</div>
<h2>1. Checks</h2>
<table class="t"><tr><th>#</th><th>Group</th><th>Check</th><th>Result</th><th>Expected / reference</th><th>Found</th></tr>{rows}</table>
<h2>2. Notes</h2><ul>{''.join(f'<li>{n}</li>' for n in notes)}</ul>
<h2>3. Types and formats as written (first row of each file)</h2>
<table class="t"><tr><th>Column</th><th>Type checked</th><th>Prep text</th><th>Reference text</th></tr>{types_html}</table>
<h2>4. Per-column statistics (after converting dates)</h2>
<table class="t"><tr><th>Column</th><th>sum Prep</th><th>sum ref</th><th>min Prep</th><th>min ref</th><th>max Prep</th><th>max ref</th><th>nulls Prep</th><th>nulls ref</th><th>distinct Prep</th><th>distinct ref</th><th>Result</th></tr>{stats_html}</table>
<h2>5. Mismatch examples</h2>{mis}
<h2>5b. Stored types in the .hyper extract</h2><table class="t"><tr><th>Column</th><th>Hyper type</th></tr>{hyper_types}</table>
<h2>6. Sorted samples of the Prep output</h2>
<h3>First 10</h3>{p.head(10).to_html(classes='t', index=False, border=0)}
<h3>Last 10</h3>{p.tail(10).to_html(classes='t', index=False, border=0)}
</body></html>"""
OUT.write_text(page, encoding="utf-8")
print(f"{verdict}: {len(checks) - n_fail}/{len(checks)}")
for c in checks:
    print("PASS" if c[2] else "FAIL", "|", c[0], "|", c[1], "|", c[4][:90])
log(SCRIPT, "data/clean/dim_date.csv, p2_reference/dim_date_ref.csv, data/clean/dim_date.hyper, ports_daily_raw.csv (all read only)",
    "reports/checkpoints/CP2-A-verify-dim_date.html", f"{len(p)} rows", f"{verdict}: {len(checks) - n_fail}/{len(checks)} checks pass; nothing changed")
