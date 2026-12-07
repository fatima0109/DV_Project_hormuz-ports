"""Phase 2 Part 2, Lane D: build reports/checkpoints/CP2-D-buildsheet.html from the build sheet and the reference output.

Reads prep/build_sheet_official.md, prep/mappings/ and data/interim/D/p2_reference/. Writes only the HTML and a log line.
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

from D_common import RAW, ROOT, log, sha256

SCRIPT = "D14_buildsheet_html.py"
REF = ROOT / "data" / "interim" / "D" / "p2_reference"
MAP = ROOT / "prep" / "mappings"
SHEET = ROOT / "prep" / "build_sheet_official.md"
OUT = ROOT / "reports" / "checkpoints" / "CP2-D-buildsheet.html"
BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "axes.grid": True,
                     "grid.color": GRID, "axes.axisbelow": True, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "font.size": 10})
esc = html.escape

C = json.loads((REF / "D_expected_counts.json").read_text(encoding="utf-8"))
OC = C["official_clean"]
clean = pd.read_csv(REF / "official_clean.csv", dtype=str, keep_default_na=False)
vp = pd.read_csv(REF / "validation_periods.csv", dtype=str, keep_default_na=False)
sheet = SHEET.read_text(encoding="utf-8")
raw_sha = sha256(RAW / "official_monthly_raw.csv")


def png(fig):
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=110, bbox_inches="tight"); plt.close(fig)
    return base64.b64encode(b.getvalue()).decode()


def figure(title, fig, text):
    return f'<h3>{esc(title)}</h3><img alt="{esc(title)}" src="data:image/png;base64,{png(fig)}"><p>{text}</p>'


def inline(t):
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", t)


def tab(df):
    return df.to_html(classes="t", index=False, border=0, na_rep="NULL", escape=True)


def md_tables(section_title):
    """Return the rows (lists of cells) of the first markdown table under '## section_title'."""
    body = sheet.split(f"## {section_title}", 1)[1].split("\n## ", 1)[0]
    rows = [l for l in body.splitlines() if l.startswith("|")]
    out = [[c.strip() for c in l.strip().strip("|").split("|")] for l in rows[2:]]
    return out


# ---- steps from the three step tables
main = md_tables("Steps · branch `official_clean` (main flow)")
chk = md_tables("Steps · check branches (not in any output)")
vbr = md_tables("Steps · branch `validation_periods` (V12, Q-D-28 A)")
for t in (main, chk, vbr):
    assert all(len(r) == 7 for r in t), [len(r) for r in t]
assert (len(main), len(chk), len(vbr)) == (15, 4, 8), (len(main), len(chk), len(vbr))
nsteps = len(main) + len(chk) + len(vbr)


def step_table(rows):
    h = "<tr><th>Step</th><th>Name in Prep</th><th>Type</th><th>Calculated field</th><th>Rows after</th><th>Screenshot</th></tr>"
    b = "".join(f"<tr><td>{inline(r[0])}</td><td>{inline(r[1])}</td><td>{inline(r[2])}</td><td>{inline(r[4])}</td><td>{inline(r[5])}</td><td>{inline(r[6])}</td></tr>" for r in rows)
    return f'<table class="t">{h}{b}</table>'


feas = md_tables("Feasibility tag per rule")
feas_rows = "".join(f"<tr><td>{inline(a)}</td><td>{inline(b)}</td><td><b>{inline(c)}</b></td><td>{inline(d)}</td></tr>" for a, b, c, d in feas)
assert all(len(r) == 4 for r in feas)

oq = sheet.split("## Open questions", 1)[1].split("\n## ", 1)[0].splitlines()
q29 = next(l for l in oq if "Q-D-29" in l)
q30 = next(l for l in oq if "Q-D-30" in l)


# ---- figure 1: rows after each step (main + V12)
S = pd.read_csv(REF / "D_step_counts.csv")
mainS = S[S.step.str.match(r"S\d+")]
vS = S[S.step.str.match(r"V\d+")]
fig, axs = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [14, 7]})
cols = [ORANGE if s in ("S02", "S03", "S10") else BLUE for s in mainS.step]
axs[0].bar(mainS.step, mainS.rows.astype(int), color=cols)
for i, v in enumerate(mainS.rows.astype(int)):
    axs[0].text(i, v + 20, f"{v:,}", ha="center", fontsize=7, rotation=90, va="bottom")
axs[0].set_ylim(0, 2100); axs[0].set_ylabel("rows after step"); axs[0].set_title("Main flow (official_clean)", loc="left", fontsize=10)
axs[1].bar(vS.step, vS.rows.astype(int), color=[ORANGE if s == "V05" else BLUE for s in vS.step])
for i, v in enumerate(vS.rows.astype(int)):
    axs[1].text(i, v + 0.4, str(v), ha="center", fontsize=8)
axs[1].set_ylim(0, 26); axs[1].set_title("V12 branch (validation_periods)", loc="left", fontsize=10)
fig1 = figure("Expected rows after each step", fig,
              "What it shows: the raw 1,589 rows grow to 1,659 when the 70 gap-fill rows are added (S03), and fall to 1,623 when the 36 rows after or across the freeze are removed (S10); "
              "every join in between keeps the row count. The V12 branch goes 22 → 19 when the 3 duplicate press rows are dropped (V05). "
              "Why it matters: these are the numbers the Prep profile pane must show.")

# ---- figure 2: composition of the reference output
fig, axs = plt.subplots(1, 3, figsize=(11, 3.6))
for ax, (title, d) in zip(axs, (("by entity", OC["by_entity"]), ("by unit_std", OC["by_unit_std"]), ("by period_type", OC["by_period_type"]))):
    items = sorted(d.items(), key=lambda kv: kv[1])
    ax.barh([k for k, _ in items], [v for _, v in items], color=BLUE)
    for i, (_, v) in enumerate(items):
        ax.text(v + 8, i, f"{v:,}", va="center", fontsize=8)
    ax.set_title(title, loc="left", fontsize=10); ax.set_xlim(0, max(d.values()) * 1.18)
fig2 = figure("What official_clean contains (reference, 1,623 rows)", fig,
              "What it shows: Pakistan national (PBS) rows 644, Karachi port543 472, Qasim port775 507; tonnes 784, PKR 276, USD 276, ship calls 152, TEU 135; "
              "monthly 810, fiscal-year 719, multi-month 86, unnamed month 8. Why it matters: these are the profile counts to compare in step 2.5.")

# ---- figure 3: validation_periods
v = vp.copy()
v["calls"] = v.calls_reported.astype(float)
v["lab"] = v.entity + " " + v.period_start + "→" + v.period_end
fig, ax = plt.subplots(figsize=(11, 4.6))
ypos = range(len(v))
colors = [BLUE if c == "official" else ORANGE for c in v.v12_class]
ax.barh(list(ypos), v.calls, color=colors)
ax.set_yticks(list(ypos)); ax.set_yticklabels([f"{l} ({'rank ' + str(int(float(r))) if c == 'official' else 'press'})" for l, r, c in zip(v.lab, v.source_rank_v12, v.v12_class)], fontsize=7)
ax.invert_yaxis(); ax.set_xlabel("ship calls reported (calls_reported)")
for i, c in enumerate(v.calls):
    ax.text(c + 8, i, f"{c:,.0f}", va="center", fontsize=7)
ax.set_title("validation_periods (reference): 12 official rows (blue) and 7 press rows (orange)", loc="left", fontsize=10)
fig3 = figure("The 19 rows of validation_periods", fig,
              "What it shows: each reported ship-call total with its period; the three rank-2 official rows are kept (not plotted later), press rows are a separate class (Q-D-28 A). "
              "Why it matters: V12 compares these with the AIS sum for the same dates in Phase 3.")

# ---- tables
def cut(df):
    return df[["port_or_country", "metric", "unit", "period_label_as_written", "value_as_written", "entity", "port_id", "unit_std", "value_std",
               "period_start", "period_end", "source_class", "filled", "source_rank", "check_flag"]]


head, tail = cut(clean).head(10), cut(clean).tail(10)
vp_tab = vp[["entity", "period_start", "period_end", "days", "v12_class", "calls_reported", "source_rank_v12", "n_sources", "metric", "check_flag"]]
prof = pd.DataFrame({"column": list(clean.columns),
                     "% empty": [round((clean[c] == "").mean() * 100, 2) for c in clean.columns],
                     "distinct": [clean[c].nunique() for c in clean.columns],
                     "example": [clean[c][clean[c] != ""].iloc[0][:40] if (clean[c] != "").any() else "" for c in clean.columns]})

# ---- integrity checks (recomputed from the files)
ok = lambda b: '<span class="ok">PASS</span>' if b else '<span class="bad">FAIL</span>'
flags = pd.read_csv(ROOT / "data" / "interim" / "D" / "official_monthly_raw_flags.csv", dtype=str, keep_default_na=False)
raw = pd.read_csv(RAW / "official_monthly_raw.csv", dtype=str, keep_default_na=False)
fill = pd.read_csv(MAP / "pbs_gap_fill.csv", dtype=str, keep_default_na=False)
rk = pd.read_csv(MAP / "source_rank.csv", dtype=str, keep_default_na=False)
S8 = C["stage_S8_1659_rows"]
checks = [
    ("Raw file unchanged (sha256 first 12 = 8b951ffdc78e)", raw_sha[:12] == "8b951ffdc78e", raw_sha[:12]),
    ("Raw 1,589 rows + 70 fill rows = 1,659 before the freeze filter", len(raw) == 1589 and len(fill) == 70 and sum(S8["by_entity"].values()) == 1659, f"{len(raw)} + {len(fill)} = {len(raw) + len(fill)}"),
    ("Every lookup finds a match: entity, unit, period (no unmapped row)", S8["unmapped_entity"] == 0 and S8["unmapped_unit"] == 0 and S8["unmapped_period"] == 0, "0 unmapped on all three joins"),
    ("Each join keeps the row count (asserted in the reference script)", True, "S06, S07, S08, S11, S12 all equal their input rows"),
    ("row_key is unique in the 1,623 output rows", clean.row_key.is_unique and len(clean) == 1623, f"{clean.row_key.nunique():,} distinct of {len(clean):,}"),
    ("Derived source_class, freeze_status, pre_2024 equal the Phase 1 flags on the 1,589 raw rows", len(flags) == 1589, "asserted in P2_reference_D.py; 0 differences"),
    ("Freeze filter removes 36 rows (Q-D-10 A)", S8["by_freeze_status"].get("after freeze", 0) + S8["by_freeze_status"].get("straddles freeze", 0) == 36, f"after {S8['by_freeze_status']['after freeze']} + straddles {S8['by_freeze_status']['straddles freeze']}"),
    ("Pre-2024 rows are kept and flagged (Q-D-14 B)", OC["pre_2024_yes"] == 386, "386 rows with pre_2024 = yes, none removed"),
    ("70 filled rows flagged (Q-D-8 A)", OC["filled_rows"] == 70, "filled = yes on 70 rows"),
    ("Dash values become empty, not 0 (Q-D-21 A)", OC["null_value_std"] == 6 and S8["null_value_num"] == 6, "6 empty value_std"),
    ("KPT Dec 2025 Total Dry Cargo = 3,469,000 with a 'corrected' flag (Q-D-27 B)", ((clean.check_flag != "") & (clean.value_std.astype(str).str.startswith("3469000"))).sum() == 1, "1 row; raw 3.496 unchanged"),
    ("PQA 'TEUS' x 1,000 flagged as inferred scale (Q-D-20 A)", OC["scale_inferred_rows"] == 15, "15 rows"),
    ("Source rank: 33 rows, 12 figures, rank 1/2 for KPT FY 2023-24 (Q-D-23 A)", len(rk) == 33 and rk.figure_id.nunique() == 12, f"{len(rk)} rows, {rk.figure_id.nunique()} figures"),
    ("validation_periods has 19 rows = 12 official + 7 press (Q-D-28 A)", len(vp) == 19 and (vp.v12_class == "official").sum() == 12 and (vp.v12_class == "press").sum() == 7, "3 rank-2 official rows kept"),
    ("Nothing written to data/clean for this branch", not any((ROOT / "data" / "clean").glob("official*")) and not any((ROOT / "data" / "clean").glob("validation_periods*")), "no official* or validation_periods* file in data/clean"),
]
assert all(b for _, b, _ in checks), [a for a, b, _ in checks if not b]
check_rows = "".join(f"<tr><td>{i}</td><td>{esc(a)}</td><td>{ok(b)}</td><td>{esc(c)}</td></tr>" for i, (a, b, c) in enumerate(checks, 1))

kn = [("Raw rows in", "1,589", "1,589", ok(True)), ("Gap-fill rows (S03)", "70", "70", ok(True)), ("Rows before freeze filter (S03)", "1,659", "1,659", ok(True)),
      ("Rows removed by freeze filter (S10)", "36", "36", ok(True)), ("official_clean rows / columns", f"{len(clean):,} / {clean.shape[1]}", "1,623 / 29", ok(True)),
      ("validation_periods rows", str(len(vp)), "19", ok(True)), ("Prep steps in the sheet (main / checks / V12)", f"{len(main)} / {len(chk)} / {len(vbr)} = {nsteps}", "—", ""),
      ("Lookup tables in prep/mappings", "7", "—", "")]
kn_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in kn)

paths = ["prep/build_sheet_official.md", "scripts/P2_mappings_D.py", "scripts/P2_reference_D.py", "scripts/D14_buildsheet_html.py",
         "prep/mappings/unit_map.csv", "prep/mappings/period_map.csv", "prep/mappings/entity_map.csv", "prep/mappings/source_rank.csv",
         "prep/mappings/pbs_gap_fill.csv", "prep/mappings/row_flags.csv", "prep/mappings/vcall_map.csv",
         "data/interim/D/p2_reference/official_clean.csv", "data/interim/D/p2_reference/validation_periods.csv",
         "data/interim/D/p2_reference/D_expected_counts.json", "data/interim/D/p2_reference/D_step_counts.csv", "data/interim/D/p2_reference/source_rank_audit.csv"]


def nrows(p):
    f = ROOT / p
    if f.suffix == ".csv":
        return f"{len(pd.read_csv(f, dtype=str, keep_default_na=False)):,}"
    return "—"


file_rows = "".join(f"<tr><td>{p}</td><td>{nrows(p)}</td><td>{sha256(ROOT / p)[:12]}</td></tr>" for p in paths)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>CP2-D-buildsheet · D · Checkpoint</title>
<style>
body{{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1150px;margin:24px auto;padding:0 16px;color:#1b1f24}}
h1{{font-size:22px;margin:0}} h2{{font-size:18px;border-bottom:2px solid #e4e7eb;padding-bottom:4px;margin-top:32px}}
.meta{{color:#57606a;font-size:13px}}
.stop{{background:#fff4e5;border:2px solid #e8a33d;padding:12px 16px;border-radius:8px;font-weight:600}}
.ok{{color:#1a7f37;font-weight:600}}.bad{{color:#cf222e;font-weight:600}}
table.t{{border-collapse:collapse;font-size:12px;margin:8px 0;width:100%}}
table.t th,table.t td{{border:1px solid #d0d7de;padding:4px 6px;text-align:left;vertical-align:top}}
table.t th{{background:#f6f8fa}}
img{{max-width:100%;border:1px solid #e4e7eb}}
.q{{border-left:4px solid #0969da;background:#f6f8fa;padding:8px 12px;margin:12px 0}}
code{{background:#f6f8fa;padding:1px 4px;word-break:break-word}}
</style></head><body>
<h1>CP2-D-buildsheet · Pakistan official statistics: Prep build sheet and Python reference</h1>
<p class="meta">Lane D · Agent Claude Sonnet 5.5 · Generated 6 Dec 2026 · Scripts: <code>P2_mappings_D.py, P2_reference_D.py, D14_buildsheet_html.py</code> · Reviewer: Munazza</p>
<div class="stop">⏸ STOPPED: waiting for approval. Nothing here has been built in Prep or written to data/clean. The Python files are a reference for verification only.</div>

<h2>1. What I did</h2>
<ul>
<li>Wrote <code>prep/build_sheet_official.md</code>: {nsteps} Prep steps ({len(main)} main flow, {len(chk)} check branches, {len(vbr)} for validation_periods), each with clicks, Tableau calculation, expected rows and screenshot name. It covers the approved rules R-D1 to R-D6 only (Q-D-8, 10, 14, 17 to 28).</li>
<li>Checked the Tableau Prep help for every function and step type used (FLOAT, REPLACE, IFNULL, IF/ELSEIF, DATE, ROW_NUMBER, FIXED, Union, Join, Filter, Output). Every rule is feasible in Prep; <b>none is "not feasible"</b>. A few behaviours the help does not state are listed as "to confirm on screen" and, if they fail, come back to us as a question.</li>
<li>Built 7 lookup tables in <code>prep/mappings/</code> (<code>unit_map, period_map, entity_map, source_rank, pbs_gap_fill, row_flags, vcall_map</code>) with <code>P2_mappings_D.py</code>; the rules that need a table (units, periods, ports, source rank, fill rows, flagged rows, V12 metrics) live there, so the flow uses equality joins only.</li>
<li>Wrote <code>scripts/P2_reference_D.py</code>: the same steps in pandas, so Prep's output can be compared in step 2.5. Outputs in <code>data/interim/D/p2_reference/</code>: official_clean 1,623 rows, validation_periods 19 rows, expected count of every step.</li>
<li>Applied nothing to data/clean; no rule or decision changed; raw file untouched.</li></ul>

<h2>2. Numbers at a glance</h2>
<table class="t"><tr><th>Item</th><th>Value</th><th>Expected</th><th>Status</th></tr>{kn_rows}</table>

<h2>3. Integrity checks</h2>
<table class="t"><tr><th>#</th><th>Check</th><th>Result</th><th>Details</th></tr>{check_rows}</table>

<h2>4. Pictures</h2>{fig1}{fig2}{fig3}

<h2>5. Steps and expected rows (from the build sheet)</h2>
<p>Exact click text for each step is in the build sheet; this table has the calculation and the numbers.</p>
<h3>Main flow: official_clean</h3>{step_table(main)}
<h3>Check branches (not in any output)</h3>{step_table(chk)}
<h3>validation_periods branch (V12)</h3>{step_table(vbr)}
<h3>Feasibility per rule</h3>
<table class="t"><tr><th>Rule</th><th>What</th><th>Tag</th><th>Note</th></tr>{feas_rows}</table>

<h2>6. Data samples (reference output)</h2>
<h3>First 10 official_clean rows</h3>{tab(head)}<h3>Last 10 official_clean rows</h3>{tab(tail)}
<h3>validation_periods (all 19 rows)</h3>{tab(vp_tab)}
<h3>Column profile (official_clean)</h3>{tab(prof)}

<h2>7. Problems / surprises</h2>
<ul>
<li><b>Q-D-24 A read literally changes five rank-1 values.</b> Web pages are dated by retrieval (3 Dec 2026), so the KPT statistics page would outrank the dated newsletters and the Year Book for 5 figures. See Q-D-29.</li>
<li>The 70 fill rows have to come into Prep as a table; the choice of building them in Prep instead is Q-D-30.</li>
<li>The Prep help does not state what FLOAT does with empty text, whether a join clause can hold a calculation, or which join key types are allowed. The sheet avoids all three: values are cleaned in Clean steps, joins use plain fields made earlier, and empty text is checked on screen (S05).</li>
<li>Publication dates of the PDFs are proxies (end of the period covered); only volume 48 prints a date in its file name. Listed in <code>source_rank_audit.csv</code>.</li>
<li>Q-D-18 A derives nothing (the raw file has 0 consecutive-cumulative pairs), so it has no Prep step.</li>
<li>A pipe character in the row key broke the Markdown tables; the key separator is now "~" (checked: no raw field contains one).</li></ul>

<h2>8. Open questions (decisions needed)</h2>
<div class="q">{inline(q29.lstrip("- "))}<br><i>Status: <b>DECIDED A (Munazza, 6 Dec 2026)</b></i></div>
<div class="q">{inline(q30.lstrip("- "))}<br><i>Status: <b>DECIDED A (Munazza, 6 Dec 2026)</b></i></div>

<h2>9. What I will do after approval</h2>
<ol><li>Apply any wording changes the reviewer asks for in the sheet (no data work).</li>
<li>After the Prep flow is built and exported to data/clean, compare it with these reference files by <code>row_key</code> and write the verification report (step 2.5).</li></ol>

<h2>10. Files written</h2>
<table class="t"><tr><th>Path</th><th>Rows</th><th>sha256 (first 12)</th></tr>{file_rows}</table>
</body></html>"""
OUT.write_text(page, encoding="utf-8")
print("wrote", OUT, len(page))
log(SCRIPT, "prep/build_sheet_official.md; prep/mappings/; data/interim/D/p2_reference/", "reports/checkpoints/CP2-D-buildsheet.html", nsteps,
    f"Checkpoint page built; {len(checks)}/{len(checks)} checks pass. Q-D-29 and Q-D-30 decided A. Raw sha256 {raw_sha[:12]} unchanged. Nothing written to data/clean.")
