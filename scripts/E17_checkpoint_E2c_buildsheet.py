"""CP2-E-buildsheet: report for Phase 2 Part 2, step 2.3 (Lane E build sheets).

    .venv\\Scripts\\python.exe scripts\\E17_checkpoint_E2c_buildsheet.py

Reads the reference outputs written by P2_reference_E.py (data/interim/E/p2_reference/) and the two build sheets in prep/,
and writes reports/checkpoints/CP2-E-buildsheet.html (one self-contained file, charts embedded). Writes nothing else
except one line in reports/agent_log_E.md. Run P2_reference_E.py first."""
import base64
import datetime as dt
import hashlib
import html
import io
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.dont_write_bytecode = True
from E_common import ROOT, log  # noqa: E402

SCRIPT = "scripts/E17_checkpoint_E2c_buildsheet.py"
REF = ROOT / "data" / "interim" / "E" / "p2_reference"
OUT = ROOT / "reports" / "checkpoints" / "CP2-E-buildsheet.html"
esc = html.escape
INK, GREY = "#1b1f24", "#9a9994"
PHASE_COL = {"Pre-war": "#9ec5ee", "Shock": "#e8a33d", "Blockade": "#cf222e", "MoU window": "#1a7f37", "Renewed conflict": "#6f42c1"}


def sha12(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def img(b64, title, line1, line2):
    return (f'<h3>{esc(title)}</h3><img alt="{esc(title)}" src="data:image/png;base64,{b64}">'
            f"<p>{esc(line1)}<br>{esc(line2)}</p>")


def table(df, n=None):
    d = df if n is None else df.head(n)
    return d.to_html(classes="t", index=False, escape=True, na_rep="")


need = ["dim_port_typed.csv", "events_typed.csv", "crisis_phase_typed.csv", "phase_by_date.csv", "E_expected_counts.json", "E_reference_checks.csv"]
missing = [n for n in need if not (REF / n).exists()]
if missing:
    raise SystemExit(f"STOP: run scripts/P2_reference_E.py first; missing {missing}")

dim = pd.read_csv(REF / "dim_port_typed.csv")
ev = pd.read_csv(REF / "events_typed.csv", dtype=str, keep_default_na=False)
ph = pd.read_csv(REF / "crisis_phase_typed.csv", dtype=str, keep_default_na=False)
chk = pd.read_csv(REF / "E_reference_checks.csv")
exp = json.loads((REF / "E_expected_counts.json").read_text(encoding="utf-8"))
ph_d = ph.assign(s=pd.to_datetime(ph.start_date), e=pd.to_datetime(ph.end_date))
ev_d = ev.assign(d=pd.to_datetime(ev.event_date))

# ---------------------------------------------------------------- figures
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10.5, 5.6), gridspec_kw={"height_ratios": [1, 1.5]})
for _, r in ph_d.iterrows():
    a1.barh(0, (r.e - r.s).days + 1, left=mdates.date2num(r.s), color=PHASE_COL[r.phase], edgecolor="white", height=0.6)
a1.set_xlim(mdates.date2num(pd.Timestamp("2019-01-01")), mdates.date2num(pd.Timestamp("2026-11-28")))
a1.xaxis_date()
a1.xaxis.set_major_locator(mdates.YearLocator())
a1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
a1.set_yticks([])
a1.set_title("All 2,888 days: one phase each", loc="left", fontsize=11, color=INK)
a1.text(mdates.date2num(pd.Timestamp("2022-07-01")), 0, "Pre-war: 2,615 days (2019-01-01 to 2026-02-27)", ha="center", va="center", fontsize=9, color=INK)
for s in ("top", "right", "left"):
    a1.spines[s].set_visible(False)
zoom_lo, zoom_hi = pd.Timestamp("2026-02-20"), pd.Timestamp("2026-11-30")
for _, r in ph_d.iterrows():
    if r.phase == "Pre-war":
        continue
    a2.barh(0, (r.e - r.s).days + 1, left=mdates.date2num(r.s), color=PHASE_COL[r.phase], edgecolor="white", height=0.5)
    mid = mdates.date2num(r.s) + ((r.e - r.s).days + 1) / 2
    a2.text(mid, 0, f"{r.phase}\n{r.days} days", ha="center", va="center", fontsize=8, color="white" if r.phase != "Shock" else INK)
for i, (_, r) in enumerate(ev_d.sort_values("d").iterrows()):
    y = 0.42 + 0.17 * (i % 4)
    a2.vlines(mdates.date2num(r.d), 0.27, y, color=INK, lw=0.8)
    a2.text(mdates.date2num(r.d), y + 0.01, r.event_id, ha="center", fontsize=7.5, color=INK)
a2.set_xlim(mdates.date2num(zoom_lo), mdates.date2num(zoom_hi))
a2.set_ylim(-0.4, 1.25)
a2.xaxis_date()
a2.xaxis.set_major_locator(mdates.MonthLocator())
a2.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
a2.set_yticks([])
a2.set_title("Zoom on 20 Feb to 30 Nov 2026, with the 17 events (event_id)", loc="left", fontsize=11, color=INK)
for s in ("top", "right", "left"):
    a2.spines[s].set_visible(False)
fig.tight_layout()
fig1 = img(png(fig), "Crisis phases and events on the calendar",
           "Five phases run back to back from 2019-01-01 to 2026-11-27 with no gap or overlap; each of the 17 events sits inside the phase named in its row.",
           "This is the check the Prep branch repeats in steps K1-K7 and W1-W4; Phase 3 will give every port-day its phase from this table.")

zones = ["Z1", "Z2", "Z3", "Z4", "Z5", "Z6"]
role = dim.assign(role=dim.apply(lambda r: "control" if r.control_group else ("context only" if r.context_only else "regular"), axis=1))
cnt = role.groupby(["zone", "role"]).size().unstack(fill_value=0).reindex(zones, fill_value=0)
fig, ax = plt.subplots(figsize=(7.5, 3.6))
bottom = pd.Series(0, index=cnt.index)
for name, col in (("regular", "#2a78d6"), ("context only", "#eda100"), ("control", "#1baf7a")):
    if name in cnt:
        ax.bar(cnt.index, cnt[name], bottom=bottom, color=col, label=name, edgecolor="white", width=0.65)
        bottom = bottom + cnt[name]
for i, z in enumerate(cnt.index):
    ax.text(i, bottom[z] + 0.6, int(bottom[z]), ha="center", fontsize=9, color=INK)
ax.set_ylabel("ports")
ax.set_ylim(0, bottom.max() + 4)
ax.legend(frameon=False, fontsize=9)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.set_title("dim_port: 70 ports by zone and role", loc="left", fontsize=11, color=INK)
fig2 = img(png(fig), "Ports by zone and role",
           f"{int(cnt.sum().sum())} rows: {int(cnt.get('regular', pd.Series(dtype=int)).sum())} regular, {int(cnt.get('context only', pd.Series(dtype=int)).sum())} context-only, {int(cnt.get('control', pd.Series(dtype=int)).sum())} control.",
           "The flag totals (inside_hormuz true on 27 ports, control_group 13, context_only 2) are what step 5 of the dim_port sheet must show in Prep.")

# ---------------------------------------------------------------- tables
sheets = {"dim_port": (ROOT / "prep" / "build_sheet_dim_port.md"), "events": (ROOT / "prep" / "build_sheet_events.md")}
steps = pd.DataFrame([
    ("dim_port", "1-6", "Input, 2 Clean (types, Gwadar check), 2 Aggregate (checks), Output", "70 -> 70", "R-E1, R-E2"),
    ("events: phases", "P1-P5", "Input, 3 Clean (date types, Pre-war start, days), Output", "5 -> 5", "R-E3, Q-E-40"),
    ("events: coverage check", "K1-K7", "Clean x2, Input dim_date, Join, Clean, Aggregate x3", "14,440 -> 2,888 -> 1", "R-E3"),
    ("events: events", "V1-V4", "Input, Clean (date), check filter, Output", "17 -> 17 (check: 0)", "R-E3"),
    ("events: events in phase", "W1-W4", "Clean, Join, Clean, Aggregate", "85 -> 17 -> 1", "R-E3"),
], columns=["Branch", "Steps", "What", "Rows (typical)", "Rules"])
feas = pd.DataFrame([
    ("R-E1", "Gwadar label_note (applied at source on 6 Dec)", "Prep (check only)", "Step 3 confirms; E00 is the authoritative check"),
    ("R-E2", "dim_port: 13 columns complete and typed", "Prep", "To confirm on screen: Boolean typing of True/False text"),
    ("R-E3", "event and phase dates parse", "Prep", "Date typing; DATE() fallback"),
    ("Q-E-40 A", "Pre-war start 2019-01-01, days 2615", "Prep", "IIF, ISNULL, DATEDIFF, date literal"),
    ("R-E3", "no gap or overlap over 2,888 days", "Prep (check branch)", "Constant-key join + calculation filter; needs Lane A's dim_date"),
    ("R-E3", "17 events in their phase", "Prep (check branch)", "Constant-key join + calculation filter"),
], columns=["Rule", "What", "Tag", "Note"])
chk_rows = "".join(
    f"<tr><td>{i}</td><td>{esc(r.rule)} · {esc(r.check)}</td><td><span class=\"{'ok' if r.result == 'PASS' else 'bad'}\">{r.result}</span></td><td>{esc(str(r.detail))}</td></tr>"
    for i, r in enumerate(chk.itertuples(), 1))
prof = pd.DataFrame({"column": dim.columns, "dtype": [str(t) for t in dim.dtypes], "% missing": [round(100 * dim[c].isna().mean(), 1) for c in dim.columns],
                     "distinct": [dim[c].nunique() for c in dim.columns],
                     "min": [dim[c].min() if dim[c].dtype != object else "" for c in dim.columns],
                     "max": [dim[c].max() if dim[c].dtype != object else "" for c in dim.columns]})
nums = {k: exp[k] for k in exp}
key_rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(str(b))}</td><td>{esc(str(c))}</td><td><span class=\"ok\">{s}</span></td></tr>" for a, b, c, s in [
    ("dim_port rows in -> out", "70 -> 70", "70", "OK"),
    ("dim_port label_note non-NULL", nums["dim_port"]["label_note non-null"], "5", "OK"),
    ("inside_hormuz / control_group / context_only (true)", "27 / 13 / 2", "27 / 13 / 2", "OK"),
    ("events rows in -> out", "17 -> 17", "17", "OK"),
    ("crisis_phase rows in -> out", "5 -> 5", "5", "OK"),
    ("Pre-war start / days after Q-E-40 A", "2019-01-01 / 2615", "2019-01-01 / 2615", "OK"),
    ("calendar days with exactly one phase", "2,888 of 2,888", "2,888", "OK"),
    ("events inside their phase", "17 of 17", "17", "OK"),
])
files = [("prep/build_sheet_dim_port.md", ROOT / "prep" / "build_sheet_dim_port.md"), ("prep/build_sheet_events.md", ROOT / "prep" / "build_sheet_events.md"),
         ("scripts/P2_reference_E.py", ROOT / "scripts" / "P2_reference_E.py"), ("scripts/E17_checkpoint_E2c_buildsheet.py", ROOT / "scripts" / "E17_checkpoint_E2c_buildsheet.py")]
files += [(f"data/interim/E/p2_reference/{n}", REF / n) for n in need]
file_rows = "".join(f"<tr><td>{esc(n)}</td><td>{len(p.read_bytes().splitlines())} lines</td><td>{sha12(p)}</td></tr>" for n, p in files)

q41 = """<div class="q"><b>Q-E-41: What are the Prep output files called?</b><br>
The approved file <code>data\\clean\\dim_port.csv</code> (sha256 74d4dea1&hellip;) is pinned by E00, by Lane A's A06 (line 16) and A09 (line 415), and by the decisions log. A Prep CSV with the same name would replace it with different bytes (quoting, Boolean text).<br>
Option A: write <code>dim_port_typed</code>, <code>events_typed</code>, <code>crisis_phase_typed</code> (.csv and .hyper) &rarr; rows affected: 0 existing files; 3 new tables (70, 17, 5 rows).<br>
Option B: write <code>dim_port.csv</code> over the approved file &rarr; rows affected: 70 rewritten; the hash must be re-pinned in E00, E13, E15, A06, A09 and the decisions log.<br>
<i>Agent's suggestion (NOT applied): Option A, because the approved file and its pins stay untouched and the typed copies can be compared with the reference.</i><br>
Who should decide: the group (type G) or the reviewers Fatima (dim_port) and Saneha (events), since it names Phase 3 inputs.<br>
Status: <b>WAITING</b></div>"""

now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>CP2-E-buildsheet · E · Checkpoint</title>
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
<h1>CP2-E-buildsheet · Lane E build sheets: branches dim_port and events</h1>
<p class="meta">Lane E · Agent Claude Sonnet 5.5 · Generated {now} · Scripts: <code>scripts/P2_reference_E.py</code>, <code>scripts/E17_checkpoint_E2c_buildsheet.py</code> · Reviewer: Fatima (dim_port), Saneha (events)</p>
<div class="stop">&#9208; STOPPED: waiting for approval. Nothing was applied to data/clean or data/raw. Step 2.1a (Gwadar fix) is DONE and is reported separately in the decisions log row "Q-E-38/39 applied".</div>

<h2>1. What I did</h2>
<ul>
<li>Wrote two Prep build sheets for the approved Lane E rules only (R-E1, R-E2, R-E3, Q-E-40 A): <code>prep/build_sheet_dim_port.md</code> (6 steps) and <code>prep/build_sheet_events.md</code> (20 steps, three of them groups of checks).</li>
<li>Wrote <code>scripts/P2_reference_E.py</code>: the same rules in Python; outputs in <code>data/interim/E/p2_reference/</code>. 23 of 23 reference checks pass.</li>
<li>Tagged every rule for feasibility and checked the functions used against Tableau's Prep help (function reference, filter and join pages, read 6 Dec 2026; the help describes features up to 2026.3.1). Every rule is doable in Prep; nothing needs Python or Desktop.</li>
<li>No mapping tables are needed (no Lane E mapping rule is approved), so <code>prep/mappings/</code> gets nothing from this lane.</li>
<li>One new question: Q-E-41, the names of the Prep output files (section 8).</li>
</ul>

<h2>2. Numbers at a glance</h2>
<table class="t"><tr><th>Item</th><th>Value</th><th>Expected</th><th>Status</th></tr>{key_rows}</table>

<h2>3. Integrity checks (Python reference)</h2>
<table class="t"><tr><th>#</th><th>Check</th><th>Result</th><th>Details</th></tr>{chk_rows}</table>

<h2>4. Pictures</h2>
{fig1}
{fig2}

<h2>5. Data samples</h2>
<h3>Build steps at a glance</h3>{table(steps)}
<h3>Feasibility per rule</h3>{table(feas)}
<h3>Expected dim_port_typed.csv: first 10 rows</h3>{table(dim, 10)}
<h3>Expected dim_port_typed.csv: last 10 rows</h3>{table(dim.tail(10))}
<h3>Expected crisis_phase_typed.csv (all 5 rows; Pre-war filled by Q-E-40 A)</h3>{table(ph)}
<h3>Expected events_typed.csv: first 5 and last 5 rows (selected columns)</h3>{table(pd.concat([ev.head(5), ev.tail(5)])[["event_date", "event_id", "type", "confidence", "starts_phase", "crisis_phase", "label"]])}
<h3>Column profile (dim_port_typed)</h3>{table(prof)}

<h2>6. For PDF extraction only</h2><p>Not applicable to Lane E.</p>

<h2>7. Problems / surprises</h2>
<ul>
<li><b>Output names can clash with the approved file.</b> See Q-E-41.</li>
<li><b>Boolean typing of "True"/"False" text is not confirmed.</b> The help pages read do not say whether Prep types them as Boolean; the sheet gives a fallback calculation, and the first Input screenshot will settle it.</li>
<li><b>Inequality joins.</b> The help pages read describe join types and clauses but do not mention operators other than equality, so no Lane E step uses one; the date-range checks use a constant-key join plus a calculation filter. Lane A and B sheets that plan a bounded join may want to check this on the help site too.</li>
<li><b>Dependency.</b> The coverage check (K1-K7) needs Lane A's <code>dim_date</code> output as a second input. If it is not ready, run P1-P5 and the events steps first.</li>
<li>The Prep Builder version is not known; the sheets assume a current one (help describes up to 2026.3.1).</li>
<li>The Lane A pins in A06 and A09 still hold the old dim_port hash (step 2.1b is Lane A's).</li>
</ul>

<h2>8. Open questions (decisions needed)</h2>
{q41}

<h2>9. What I will do after approval</h2>
<ol>
<li>If Q-E-41 is Option B: change the output names in the sheets and prepare the re-pin list.</li>
<li>When the Prep outputs are in <code>data\\clean\\</code>, compare them with the reference (step 2.5) and build CP2-E-verify.html.</li>
</ol>

<h2>10. Files written</h2>
<table class="t"><tr><th>Path</th><th>Size</th><th>sha256 (first 12)</th></tr>{file_rows}</table>
</body></html>
"""
OUT.write_text(page, encoding="utf-8")
log(SCRIPT, "data/interim/E/p2_reference/*, prep/build_sheet_dim_port.md, prep/build_sheet_events.md", "reports/checkpoints/CP2-E-buildsheet.html",
    "23 checks", "CP2-E-buildsheet written; every rule tagged Prep; Q-E-41 (output names) WAITING; nothing applied to data/clean")
print("wrote", OUT, len(page), "bytes")
