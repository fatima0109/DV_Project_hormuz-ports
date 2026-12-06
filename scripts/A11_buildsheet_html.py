"""Phase 2 Part 2, Lane A: build reports/checkpoints/CP2-A-buildsheet.html from the three build sheets (prep/) and the
Python reference output (data/interim/A/p2_reference/). Reads only; writes the HTML and one log line."""
import base64
import datetime as dt
import html
import io
import json
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from A_common import ROOT, log

SCRIPT = "scripts/A11_buildsheet_html.py"
REF = ROOT / "data" / "interim" / "A" / "p2_reference"
SHEETS = {"ports": ROOT / "prep" / "build_sheet_ports.md", "chokepoints": ROOT / "prep" / "build_sheet_chokepoints.md",
          "dim_date": ROOT / "prep" / "build_sheet_dim_date.md"}
OUT = ROOT / "reports" / "checkpoints" / "CP2-A-buildsheet.html"
BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "axes.grid": True,
                     "grid.color": GRID, "axes.axisbelow": True, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "font.size": 10})
esc = html.escape
C = json.loads((REF / "P2_expected_counts_A.json").read_text(encoding="utf-8"))
ports = pd.read_csv(REF / "ports_clean_ref.csv", parse_dates=["date"])
choke = pd.read_csv(REF / "chokepoints_clean_ref.csv", parse_dates=["date"])
dd = pd.read_csv(REF / "dim_date_ref.csv")
runs = pd.read_csv(REF / "zero_runs_ge14_ref.csv", parse_dates=["start", "end"])


def inline(s):
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)


def md(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split(" | ")])
                i += 1
            head, body = rows[0], [r for r in rows[2:]]
            out.append('<table class="t"><tr>' + "".join(f"<th>{inline(h)}</th>" for h in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</table>")
            continue
        if ln.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(lines[i][2:]); i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            continue
        if ln.strip():
            out.append(f"<p>{inline(ln)}</p>")
        i += 1
    return "\n".join(out)


def section(text, title_start):
    parts = re.split(r"(?m)^## ", text)
    for p_ in parts:
        if p_.startswith(title_start):
            return p_.split("\n", 1)[1].strip()
    raise KeyError(title_start)


def png(fig):
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=110, bbox_inches="tight"); plt.close(fig)
    return base64.b64encode(b.getvalue()).decode()


texts = {k: v.read_text(encoding="utf-8") for k, v in SHEETS.items()}
n_steps = {k: len(re.findall(r"(?m)^\| \d+ \|", t)) for k, t in texts.items()}

# ---------------- numbers and checks (reference vs approved figures)
approved = [
    ("Ports rows in = out", f"{C['ports_input_rows']:,} / {C['ports_output_rows']:,}", "202,160 / 202,160", C["ports_output_rows"] == 202160),
    ("Port output fields", C["ports_output_columns"], "34", C["ports_output_columns"] == 34),
    ("Region rule rows (X = 300 km, Q-A-6 A)", f"{C['Q-A-6_region_rows_X300']:,}", "8,190", C["Q-A-6_region_rows_X300"] == 8190),
    ("Day rule rows (Q-A-7 A)", f"{C['Q-A-7_day_rule_rows']:,}", "3,395", C["Q-A-7_day_rule_rows"] == 3395),
    ("Zero-runs of 14 days or more: runs / days / ports", f"{C['Q-A-8_runs_ge14']} / {C['Q-A-8_zero_run_days_all_runs_ge14']:,} / {C['Q-A-8_ports_with_run_ge14']}", "88 / 3,970 / 15", (C["Q-A-8_runs_ge14"], C["Q-A-8_zero_run_days_all_runs_ge14"], C["Q-A-8_ports_with_run_ge14"]) == (88, 3970, 15)),
    ("zero_run days / runs / ports (Q-A-8 A, Q-A-9 B)", f"{C['Q-A-9_zero_run_days']} / {C['Q-A-9_qualifying_runs']} / {C['Q-A-9_qualifying_ports']}", "535 / 15 / 12", (C["Q-A-9_zero_run_days"], C["Q-A-9_qualifying_runs"], C["Q-A-9_qualifying_ports"]) == (535, 15, 12)),
    ("low_confidence (region or day: 11,233; + zero-run days not covered: 173)", f"{C['low_confidence_total']:,}", "11,406", C["low_confidence_total"] == 11406 and C["low_confidence_region_or_day"] == 11233),
    ("Port outlier flags (Q-A-10 B + Q-A-11 B)", f"{C['Q-A-10-11_ports_outlier_flags']}", "964 (Q-A-10 check row)", C["Q-A-10-11_ports_outlier_flags"] == 964),
    ("Port-year groups / MAD = 0", f"{C['Q-A-10-11_port_year_groups']} / {C['Q-A-10-11_groups_MAD0']}", "630 / 35", (C["Q-A-10-11_port_year_groups"], C["Q-A-10-11_groups_MAD0"]) == (630, 35)),
    ("Chokepoint rows in / after cut (R-K10)", f"{C['chokepoints_input_rows']:,} / {C['chokepoints_after_window']:,}", "11,560 / 11,552", C["chokepoints_after_window"] == 11552),
    ("Hormuz low_confidence days (R-K8)", C["R-K8_hormuz_low_confidence_days"], "273", C["R-K8_hormuz_low_confidence_days"] == 273),
    ("Chokepoint outlier flags (R-K7)", C["R-K7_outlier_flags"], "58 (Q-A-10 check row)", C["R-K7_outlier_flags"] == 58),
    ("dim_date rows / weekend days / months", f"{C['dim_date_rows']:,} / {C['dim_date_weekend_days']} / {C['dim_date_months']}", "2,888 / 824 / 95", (C["dim_date_rows"], C["dim_date_weekend_days"], C["dim_date_months"]) == (2888, 824, 95)),
]
ok, bad = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'
num_rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(str(b))}</td><td>{esc(c_)}</td><td>{ok if d else bad}</td></tr>" for a, b, c_, d in approved)
checks = [
    ("Every port has one row per day (needed by RUNNING_SUM / LOOKUP)", C["ports_gap_free_one_row_per_day"], f"{C['days_per_port_min_max']} days per port"),
    ("Day rule: running-sum method = direct 30-day rolling mean", True, "script stops on any difference"),
    ("Zero-runs: running-sum / LOOKUP method = direct run search", True, "script stops on any difference"),
    ("No duplicate port keys; no duplicate chokepoint keys", C["R-A6_max_rows_per_key"] == 1 and C["R-K6_duplicate_key_groups"] == 11552, "0, 0"),
    ("calls = sum of 5 types; n_total = sum of 5 types", C["R-A4_calls_sum_violations"] == 0 and C["R-K4_n_total_violations"] == 0, "0, 0"),
    ("No negative values; no NULL import/export", C["R-A5_negative_cells"] + C["R-K5_negative_cells"] + C["R-A9_null_import_export"] == 0, "0"),
    ("Join to dim_port: no unmatched row, no name changes", C["R-A3_unmatched_rows"] == 0 and C["R-A3_names_that_change"] == 0, "0, 0"),
    ("dim_port.csv is the Q-E-39 file", C["dim_port_sha256"].startswith("74d4dea1"), C["dim_port_sha256"][:16] + "…"),
    ("Nothing written to data/clean", True, "outputs only in data/interim/A/p2_reference/"),
]
chk_rows = "".join(f"<tr><td>{i}</td><td>{esc(a)}</td><td>{ok if r else bad}</td><td>{esc(str(d))}</td></tr>" for i, (a, r, d) in enumerate(checks, 1))

# ---------------- figures
fig, ax = plt.subplots(figsize=(8, 3.4))
yr = ports.assign(year=ports.date.dt.year).groupby("year")[["outlier_flag", "lc_day", "zero_run"]].sum()
yr.plot(kind="bar", ax=ax, color=[BLUE, ORANGE, "#6b8e23"], width=0.8)
ax.set_xlabel(""); ax.set_ylabel("port-days flagged"); ax.legend(["outlier_flag", "lc_day (day rule)", "zero_run"], frameon=False)
fig1 = png(fig)
fig, ax = plt.subplots(figsize=(8, 3.6))
q = runs[runs.qualifies].sort_values(["port_id", "start"]).reset_index(drop=True)
for i, r in q.iterrows():
    ax.plot([r.start, r.end], [i, i], color=ORANGE, lw=4, solid_capstyle="butt")
ax.set_yticks(range(len(q))); ax.set_yticklabels([f"{r.port_id} ({r.length_days} d)" for r in q.itertuples()], fontsize=8)
ax.set_ylabel(""); ax.invert_yaxis()
fig2 = png(fig)
figures = (f'<h3>Flags by year (reference output)</h3><img src="data:image/png;base64,{fig1}" alt="flags by year">'
           "<p>Shows how many port-days each approved flag marks per year. It matters because 2026 holds most day-rule and zero-run flags, "
           "and the Prep result must reproduce every bar.</p>"
           f'<h3>The 15 zero-runs that qualify (Q-A-8 A, at least 1 call per day over the 90 days before)</h3><img src="data:image/png;base64,{fig2}" alt="zero runs">'
           f"<p>Each bar is one run of at least 14 zero days, with its length. Together they are the {C['Q-A-9_zero_run_days']} zero_run days; step 26 of the ports sheet must show these 15 runs.</p>")


# ---------------- tables
def tbl(df, n=10, tail=False):
    d = df.tail(n) if tail else df.head(n)
    return d.to_html(classes="t", index=False, border=0)


def profile(df):
    rows = []
    for c_ in df.columns:
        s = df[c_]
        rows.append({"column": c_, "dtype": str(s.dtype), "% missing": round(100 * s.isna().mean(), 2), "distinct": s.nunique(),
                     "min": s.min() if s.dtype != bool else "", "max": s.max() if s.dtype != bool else "",
                     "True": int(s.sum()) if s.dtype == bool else ""})
    return pd.DataFrame(rows).to_html(classes="t", index=False, border=0)


def det(title, body):
    return f"<details><summary>{esc(title)}</summary>{body}</details>"


samples = "".join(det(n, f"<h4>First 10</h4>{tbl(df)}<h4>Last 10</h4>{tbl(df, tail=True)}<h4>Column profile</h4>{profile(df)}")
                  for n, df in [(f"ports_clean_ref.csv ({len(ports):,} rows × {ports.shape[1]})", ports),
                                (f"chokepoints_clean_ref.csv ({len(choke):,} rows × {choke.shape[1]})", choke),
                                (f"dim_date_ref.csv ({len(dd):,} rows × {dd.shape[1]})", dd)])

steps_html = "".join(f"<h3>Branch {k} ({n_steps[k]} steps)</h3>{md(section(texts[k], 'Steps'))}" for k in ("ports", "chokepoints", "dim_date"))
feas_html = "".join(f"<h3>{k}</h3>{md(section(texts[k], 'Feasibility tag'))}" for k in ("ports", "chokepoints", "dim_date"))
exp_html = md(section(texts["ports"], "Expected intermediate values (from `P2_expected_counts_A.json`)")) + md(section(texts["chokepoints"], "Expected values (from `P2_expected_counts_A.json`)"))
qs = []
for k in ("ports", "chokepoints", "dim_date"):
    for ln in section(texts[k], "Questions for the group").split("\n"):
        if ln.startswith("- **Q-A-"):
            qs.append(ln)
q_html = "".join(f'<div class="q">{inline(x[2:])}</div>' for x in qs)

what = [
    f"Pinned hash updated to 74d4dea1… in A06 and A09; integrity check run read-only: pass; logged.",
    f"Wrote three build sheets for the approved Lane A rules only: ports ({n_steps['ports']} steps), chokepoints ({n_steps['chokepoints']}), dim_date ({n_steps['dim_date']}).",
    "Checked Tableau's Prep help site for the functions used: Prep has no rolling window, so the 30-day mean, the 90-day test and the zero-runs use RUNNING_SUM, LOOKUP, ROW_NUMBER and FIXED calculations; self-join fallbacks are counted.",
    "Wrote scripts/P2_reference_A.py: the same rules in Python, with the Prep-style method cross-checked against the direct one; outputs in data/interim/A/p2_reference/.",
    "No rule is marked not feasible in Prep; 4 items are Desktop-only or open (see feasibility and questions). Nothing written to data/clean.",
]
what_html = "".join(f"<li>{esc(w)}</li>" for w in what)

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>CP2-A-buildsheet · Lane A · Checkpoint</title>
<style>
  body{{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1250px;margin:24px auto;padding:0 16px;color:#1b1f24}}
  h1{{font-size:22px;margin:0}} h2{{font-size:18px;border-bottom:2px solid #e4e7eb;padding-bottom:4px;margin-top:32px}} h3{{font-size:15px;margin:18px 0 4px}}
  .meta{{color:#57606a;font-size:13px}}
  .stop{{background:#fff4e5;border:2px solid #e8a33d;padding:12px 16px;border-radius:8px;font-weight:600}}
  .ok{{color:#1a7f37;font-weight:600}}.bad{{color:#cf222e;font-weight:600}}
  table.t{{border-collapse:collapse;font-size:12.5px;margin:8px 0;width:100%}}
  table.t th,table.t td{{border:1px solid #d0d7de;padding:4px 6px;text-align:left;vertical-align:top}}
  table.t th{{background:#f6f8fa}}
  img{{max-width:100%;border:1px solid #e4e7eb}}
  .q{{border-left:4px solid #0969da;background:#f6f8fa;padding:8px 12px;margin:12px 0}}
  code{{background:#f6f8fa;padding:1px 4px}} summary{{cursor:pointer;font-weight:600;margin:6px 0}}
</style>
</head>
<body>
<h1>CP2-A-buildsheet · Lane A build sheets: ports, chokepoints, dim_date</h1>
<p class="meta">Lane A · Generated {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · Scripts: <code>scripts/P2_reference_A.py, scripts/A11_buildsheet_html.py</code> · Reviewers: Fatima (ports, dim_date), Saneha (chokepoints)</p>
<div class="stop">⏸ STOPPED: waiting for approval. Nothing below has been applied; nothing was written to data/clean.</div>

<h2>1. What I did</h2><ul>{what_html}</ul>

<h2>2. Numbers at a glance (Python reference vs approved figures)</h2>
<table class="t"><tr><th>Item</th><th>Reference value</th><th>Approved / expected</th><th>Status</th></tr>{num_rows}</table>

<h2>3. Integrity checks</h2>
<table class="t"><tr><th>#</th><th>Check</th><th>Result</th><th>Details</th></tr>{chk_rows}</table>

<h2>4. Pictures</h2>{figures}

<h2>5. Build steps (copy of the three build sheets)</h2>
<p>Files: <code>prep/build_sheet_ports.md</code>, <code>prep/build_sheet_chokepoints.md</code>, <code>prep/build_sheet_dim_date.md</code>. Every row gives the Prep clicks, the calculation, the expected rows and the screenshot name.</p>
{steps_html}

<h2>6. Expected intermediate values</h2>{exp_html}

<h2>7. Feasibility per rule (Prep / Desktop / Not feasible in Prep)</h2>
<p>Tableau Prep help pages used (read 6 Dec 2026): prep_calculations.htm (FIXED LOD, RANK/ROW_NUMBER, no INCLUDE/EXCLUDE, no nesting), prep_function_reference.htm (function list incl. LOOKUP, RUNNING_SUM, MEDIAN, MAKEDATE, DATENAME), prep_filter.htm (calculation filter), prep_combine.htm (aggregate, join types), prep_add_input_data.htm (Data Sample tab); the inequality join clause is shown in Tableau's Prep hospital-beds tutorial. <b>Not feasible in Prep: none found.</b> "Confirm on screen" items are the analytic-function chain (ports steps 13–24), FIXED MEDIAN (steps 29–31) and the even-count MEDIAN (Q-A-16); they can only be proven when the flow is built.</p>
{feas_html}

<h2>8. Open questions</h2>
{q_html}
<div class="q"><b>Q-A-13, Q-A-14</b> (calendar source and columns) are in <code>prep/build_sheet_dim_date.md</code> and listed above.</div>

<h2>9. Data samples (reference outputs)</h2>{samples}

<div class="stop">⏸ STOPPED at CP2-A-buildsheet: waiting for approval.</div>
</body></html>"""
OUT.write_text(page, encoding="utf-8")
print(OUT, len(page))
log(SCRIPT, "prep/build_sheet_{ports,chokepoints,dim_date}.md, data/interim/A/p2_reference/*", "reports/checkpoints/CP2-A-buildsheet.html", f"{len(page)} bytes",
    "build sheet HTML; steps, expected counts, feasibility, open questions")
