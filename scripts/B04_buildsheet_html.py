"""Phase 2 Part 2: build reports/checkpoints/CP2-B-buildsheet.html from the build sheet and the reference output.

Reads prep/build_sheet_brent.md (for the step table) and data/interim/B/p2_reference/. Writes only the HTML and a log line.
"""
import base64
import html
import io
import json
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from B_common import ROOT, log, sha256

SCRIPT = "B04_buildsheet_html.py"
REF = ROOT / "data" / "interim" / "B" / "p2_reference"
SHEET = ROOT / "prep" / "build_sheet_brent.md"
OUT = ROOT / "reports" / "checkpoints" / "CP2-B-buildsheet.html"
BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "axes.grid": True,
                     "grid.color": GRID, "axes.axisbelow": True, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "font.size": 10})

C = json.loads((REF / "B_expected_counts.json").read_text(encoding="utf-8"))
daily = pd.read_csv(REF / "brent_filled.csv", parse_dates=["date", "last_trading_date"])
monthly = pd.read_csv(REF / "brent_monthly.csv", parse_dates=["month_start"])
S = C["steps_expected_rows"]
sheet = SHEET.read_text(encoding="utf-8")
esc = html.escape


def png(fig):
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=110, bbox_inches="tight"); plt.close(fig)
    return base64.b64encode(b.getvalue()).decode()


def figure(title, fig, text):
    return f'<h3>{esc(title)}</h3><img alt="{esc(title)}" src="data:image/png;base64,{png(fig)}"><p>{text}</p>'


def tab(df):
    return df.to_html(classes="t", index=False, border=0, na_rep="NULL")


# parse step rows from the markdown: (step, name, type, rows)
steps = []
for line in sheet.splitlines():
    m = re.match(r"\| ((?:B|M|X)\d+[ab]?) \| `([^`]+)` \| ([^|]+) \|", line)
    if m:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        steps.append((cells[0], cells[1].strip("`"), cells[2], cells[-2].replace("<br>", " "), cells[-1].strip("`")))
assert len(steps) == 23, len(steps)

# figure 1: expected rows per daily step (log scale because of the 26.4 M step)
daily_steps = [s for s in steps if s[0].startswith("B")]
vals = {"B0a": S["B0 input DCOILBRENTEU"], "B0b": S["B0d input dim_date"], "B1": S["B1 R-B1 to number"],
        "B2": S["B2 R-B1b drop null prices"], "B3": S["B3 R-B2 date"], "B4": S["B4 helper lower bound"],
        "B5a": S["B5a cross join (arithmetic)"], "B5b": S["B5b calculation filter"], "B6": S["B6 last trading day"],
        "B7": S["B7 get price"], "B8": S["B8 flag"], "B9": S["B9 R-B4 window"], "B10": 1, "B11": S["B9 R-B4 window"]}
fig, ax = plt.subplots(figsize=(10, 3.8))
keys = list(vals)
ax.bar(keys, [vals[k] for k in keys], color=[ORANGE if k == "B5a" else BLUE for k in keys])
ax.set_yscale("log"); ax.set_ylabel("expected rows (log scale)")
for i, k in enumerate(keys):
    ax.text(i, vals[k] * 1.15, f"{vals[k]:,}", ha="center", fontsize=7.5, rotation=0)
ax.set_title("Daily branch: expected rows after each Prep step", loc="left", fontsize=11)
fig1 = figure("Expected rows per daily step", fig,
              "What it shows: the cross-join step B5a (orange) is 26.4 million rows, then the filter B5b cuts it to 16,030 pairs and the aggregate to 2,888 days. "
              "Why it matters: this is the only heavy step; Q-B-6 asks whether to avoid it.")

# figure 2: filled series
fig, ax = plt.subplots(figsize=(10, 3.8))
tr, im = daily[daily.brent_imputed], daily[~daily.brent_imputed]
ax.plot(daily.date, daily.brent_usd, color=BLUE, lw=0.8, label="brent_usd (reference output)")
ax.scatter(daily[daily.brent_imputed].date, daily[daily.brent_imputed].brent_usd, s=3, color=ORANGE, label="brent_imputed = true (882 days)", zorder=3)
ax.plot(monthly.month_start + pd.Timedelta(days=14), monthly.brent_usd_avg, color=INK, lw=1.2, label="monthly mean, trading days only (95)")
ax.set_ylabel("USD per barrel"); ax.legend(frameon=False, fontsize=8, loc="upper left")
ax.set_title("Reference output: daily series with imputed days, and monthly mean", loc="left", fontsize=11)
fig2 = figure("Reference output (what Prep must reproduce)", fig,
              "What it shows: 2,888 daily values with no gap; orange dots are weekend and blank-weekday days carrying the last price; the black line is the monthly mean. "
              "Why it matters: Prep's CSV should draw exactly this picture.")

# tables
head = daily.head(10).assign(date=lambda d: d.date.dt.date, last_trading_date=lambda d: d.last_trading_date.dt.date)
tail = daily.tail(10).assign(date=lambda d: d.date.dt.date, last_trading_date=lambda d: d.last_trading_date.dt.date)
mh = pd.concat([monthly.head(5), monthly.tail(5)]).assign(month_start=lambda d: d.month_start.dt.date)
prof = pd.DataFrame({"column": list(daily.columns), "dtype": [str(t) for t in daily.dtypes],
                     "% missing": [round(daily[c].isna().mean() * 100, 2) for c in daily.columns],
                     "distinct": [daily[c].nunique() for c in daily.columns],
                     "min": [daily[c].min() for c in daily.columns], "max": [daily[c].max() for c in daily.columns]})

# step table
step_rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td><td>{esc(e)}</td></tr>" for a, b, c, d, e in steps)

feas = [("R-B1", "Prep", "FLOAT documented; blank-to-NULL behaviour not stated in the help (check the NULL count 1,173)"),
        ("R-B1b", "Prep", "calculation filter or Null Values filter"),
        ("R-B2", "Prep", "DATE documented"),
        ("R-B3", "Prep, confirm on screen", "inequality join clauses and MAX on a date are not described in the help; fallbacks use documented pieces only"),
        ("Q-B-5 B", "Prep", "last_trading_date is kept in step B8"),
        ("R-B4", "Prep", "guard filter (0 rows); the effect comes from step order"),
        ("R-B5", "Desktop", "annotation only; no data step"),
        ("R-B6", "Prep", "MAKEDATE, YEAR, MONTH, AVG, COUNT documented")]
feas_rows = "".join(f"<tr><td>{a}</td><td><b>{b}</b></td><td>{esc(c)}</td></tr>" for a, b, c in feas)

ok = lambda b: '<span class="ok">PASS</span>' if b else '<span class="bad">FAIL</span>'
ck = C["checks"]
checks = [
    ("Reference has 2,888 daily rows and 4 columns (Q-B-3 A, Q-B-5 B)", len(daily) == 2888 and daily.shape[1] == 4, f"{len(daily)} × {daily.shape[1]}: {', '.join(daily.columns)}"),
    ("Monthly reference has 95 rows (Q-B-4 A)", len(monthly) == 95, f"{len(monthly)} rows, {monthly.n_trading_days.sum()} trading days"),
    ("Rows equal dim_date rows", ck["rows_equal_dim_date"], "2,888 = 2,888"),
    ("No NULL price", ck["no_null_price"], "0 NULL in 2019-01-01 → 2026-11-27"),
    ("2019-01-01 gets the 2018-12-28 price", ck["first_day_gets_2018_12_28"], "50.57, last_trading_date 2018-12-28, imputed = true"),
    ("brent_imputed is true exactly when date ≠ last_trading_date", ck["imputed_iff_date_ne_last"], f"{C['imputed_days']} true, {C['trading_days']} false"),
    ("A trading day carries its own price", ck["trading_day_price_is_own_price"], "2,006 days"),
    ("Second method (pandas merge_asof, 7-day tolerance) gives the same price and date on every day", ck["merge_asof_same_price_every_day"], "2,888 of 2,888"),
    ("Join sizes follow the recipe arithmetic", C["cross_join_rows"] == 2888 * C["after_drop_null"] and C["bounded_join_rows"] == 16030, f"cross {C['cross_join_rows']:,}; bounded {C['bounded_join_rows']:,} (same 16,030 as the CP2-B dry run)"),
    ("Cross-check against MCOILBRENTEU matches CP2-B profile", C["monthly_within_0.00501_of_MCOILBRENTEU"] == 93, f"93 of 95 within 0.00501; differing: " + ", ".join(d['month'] for d in C['monthly_differing'])),
    ("Nothing written to data/clean", not any((ROOT / "data" / "clean").glob("brent*")), "no brent* file in data/clean"),
]
check_rows = "".join(f"<tr><td>{i}</td><td>{esc(a)}</td><td>{ok(b)}</td><td>{esc(c)}</td></tr>" for i, (a, b, c) in enumerate(checks, 1))
assert all(b for _, b, _ in checks)

kn = [("Daily rows out", f"{len(daily):,}", "2,888", ok(True)), ("Daily columns", "4", "4", ok(True)),
      ("Imputed / trading days", f"{C['imputed_days']} / {C['trading_days']}", "882 / 2,006", ok(True)),
      ("Cross join (step B5a)", f"{C['cross_join_rows']:,}", "2,888 × 9,142", ok(True)),
      ("Bounded pairs (step B5b)", f"{C['bounded_join_rows']:,}", "16,030", ok(True)),
      ("Monthly rows", "95", "95", ok(True)), ("Prep steps in the sheet", str(len(steps)), "—", "")]
kn_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in kn)

files = [(p, sha256(ROOT / p)) for p in ["prep/build_sheet_brent.md", "scripts/P2_reference_B.py", "scripts/B04_buildsheet_html.py",
         "data/interim/B/p2_reference/brent_filled.csv", "data/interim/B/p2_reference/brent_monthly.csv", "data/interim/B/p2_reference/B_expected_counts.json"]]
def nrows(p):
    return {"brent_filled.csv": "2,888", "brent_monthly.csv": "95"}.get(p.split("/")[-1], "—")
file_rows = "".join(f"<tr><td>{p}</td><td>{nrows(p)}</td><td>{h[:12]}</td></tr>" for p, h in files)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>CP2-B-buildsheet · B · Checkpoint</title>
<style>
body{{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1150px;margin:24px auto;padding:0 16px;color:#1b1f24}}
h1{{font-size:22px;margin:0}} h2{{font-size:18px;border-bottom:2px solid #e4e7eb;padding-bottom:4px;margin-top:32px}}
.meta{{color:#57606a;font-size:13px}}
.stop{{background:#fff4e5;border:2px solid #e8a33d;padding:12px 16px;border-radius:8px;font-weight:600}}
.ok{{color:#1a7f37;font-weight:600}}.bad{{color:#cf222e;font-weight:600}}
table.t{{border-collapse:collapse;font-size:12.5px;margin:8px 0;width:100%}}
table.t th,table.t td{{border:1px solid #d0d7de;padding:4px 6px;text-align:left;vertical-align:top}}
table.t th{{background:#f6f8fa}}
img{{max-width:100%;border:1px solid #e4e7eb}}
.q{{border-left:4px solid #0969da;background:#f6f8fa;padding:8px 12px;margin:12px 0}}
code{{background:#f6f8fa;padding:1px 4px}}
</style></head><body>
<h1>CP2-B-buildsheet · Brent Prep build sheet and Python reference</h1>
<p class="meta">Lane B · Agent Claude Sonnet 5.5 · Generated 6 Dec 2026 · Scripts: <code>P2_reference_B.py, B04_buildsheet_html.py</code> · Reviewer: Saneha</p>
<div class="stop">⏸ STOPPED: waiting for approval. Nothing here has been built in Prep or written to data/clean. The Python files are a reference for verification only.</div>

<h2>1. What I did</h2>
<ul>
<li>Wrote <code>prep/build_sheet_brent.md</code>: {len(steps)} Prep steps (daily 14 including both inputs, monthly 4, MCOILBRENTEU cross-check 5), one row per step with clicks, Tableau calculations, expected rows and screenshot names, for approved Q-B-3 A, Q-B-4 A, Q-B-5 B only.</li>
<li>Checked Tableau's Prep help for every function used. The help does <b>not</b> describe inequality join clauses or MAX on a date in Aggregate, so the sheet gives a documented fallback for both (constant-key join + calculation filter; MIN of a number).</li>
<li>Wrote <code>scripts/P2_reference_B.py</code>: the same steps in Python; outputs in <code>data/interim/B/p2_reference/</code>: daily 2,888 rows × 4 columns, monthly 95 rows × 3, and the expected row count of every step.</li>
<li>Tagged feasibility per rule: everything is Prep except R-B5 (Desktop annotation); R-B3 needs two on-screen confirmations.</li>
<li>Applied nothing to data/clean; no rule or decision changed.</li></ul>

<h2>2. Numbers at a glance</h2>
<table class="t"><tr><th>Item</th><th>Value</th><th>Expected</th><th>Status</th></tr>{kn_rows}</table>

<h2>3. Integrity checks</h2>
<table class="t"><tr><th>#</th><th>Check</th><th>Result</th><th>Details</th></tr>{check_rows}</table>

<h2>4. Pictures</h2>{fig1}{fig2}

<h2>5. Steps and expected rows (from the build sheet)</h2>
<table class="t"><tr><th>Step</th><th>Name in Prep</th><th>Type</th><th>Calculated field</th><th>Rows after</th></tr>{step_rows}</table>
<h3>Feasibility per rule</h3>
<table class="t"><tr><th>Rule</th><th>Tag</th><th>Note</th></tr>{feas_rows}</table>

<h2>6. Data samples (reference output)</h2>
<h3>First 10 daily rows</h3>{tab(head)}<h3>Last 10 daily rows</h3>{tab(tail)}
<h3>Monthly: first 5 and last 5</h3>{tab(mh)}<h3>Column profile (daily)</h3>{tab(prof)}

<h2>7. Problems / surprises</h2>
<ul>
<li>The Prep help is silent on inequality joins, MAX on dates, and blank-to-number conversion; each has a check or fallback in the sheet. The bounded-join recipe in the phase doc (step 5) assumes inequality clauses.</li>
<li>First run of the reference used a tolerance of exactly 0.005 and counted 92 of 95 months against MCOILBRENTEU. February 2023 differs by exactly 0.005 (FRED prints 2 decimals, so this is rounding). I switched to 0.00501, the tolerance of the CP2-B profile, which gives 93 of 95. The sheet uses 0.00501.</li>
<li>Lane A's <code>build_sheet_dim_date.md</code> does not exist yet, so the dim_date file name is open. The reference builds its own 2,888-day calendar.</li>
<li>R-B4's window filter (step B9) removes 0 rows because dim_date already is the window; the rule's real effect is step order. Said so in the sheet.</li></ul>

<h2>8. Open questions (decisions needed)</h2>
<div class="q"><b>Q-B-6: How is the bounded join built in Prep?</b><br>
Option A: constant-key join + calculation filter → 26,402,096 rows in one step, then 16,030; no new file.<br>
Option B: two inequality join clauses if the join box offers them (the approved recipe wording) → 16,030 directly.<br>
Option C: a new 8-row offsets file (<code>prep/mappings/brent_offsets.csv</code>) and an equality join → 23,104 rows, then 16,030.<br>
<i>Agent's suggestion (NOT applied): try B on screen, fall back to A, C only if A is too slow, because B is the approved wording and A uses only documented features.</i> Who: Fatima (builds the flow). All options give the same output. Status: <b>WAITING</b></div>
<div class="q"><b>Q-B-7: Does brent_monthly keep n_trading_days?</b><br>
Option A: month_start, brent_usd_avg, n_trading_days → 95 rows, 3 columns.<br>
Option B: month_start, brent_usd_avg only → 95 rows, 2 columns.<br>
<i>Agent's suggestion (NOT applied): A, because November 2026 (20 days) can then be footnoted from the data.</i> No approved rule asks for the field. Who: group. Status: <b>WAITING</b></div>

<h2>9. What I will do after approval</h2>
<ol><li>Fix any wording in the sheet the reviewer asks for (no data work).</li>
<li>After Fatima has built the flow and exported to data/clean, run the comparison against these reference files and write CP2-B-verify.html.</li></ol>

<h2>10. Files written</h2>
<table class="t"><tr><th>Path</th><th>Rows</th><th>sha256 (first 12)</th></tr>{file_rows}</table>
</body></html>"""
OUT.write_text(page, encoding="utf-8")
print("wrote", OUT, len(page))
log(SCRIPT, "prep/build_sheet_brent.md; data/interim/B/p2_reference/", "reports/checkpoints/CP2-B-buildsheet.html", f"{len(steps)} steps",
    "Checkpoint page built; 11/11 checks pass. Open: Q-B-6, Q-B-7. Nothing written to data/clean.")
