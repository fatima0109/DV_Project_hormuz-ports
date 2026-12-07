"""Phase 2 Part 2 (Lane C): build reports/checkpoints/CP2-C-buildsheet.html from prep/build_sheet_incidents.md and the
Python reference outputs. Nothing is applied; nothing is written to data/clean.
Run: .venv\\Scripts\\python.exe -I -X utf8 scripts/C22_checkpoint_buildsheet.py
"""
import datetime as dt
import html
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "data" / "interim" / "jmic_ukmto" / "p2_reference"
MAPS = ROOT / "prep" / "mappings"
P2 = ROOT / "data" / "interim" / "jmic_ukmto" / "p2"
MD = ROOT / "prep" / "build_sheet_incidents.md"
OUT = ROOT / "reports" / "checkpoints" / "CP2-C-buildsheet.html"
BR = "\x00BR\x00"


def inline(text):
    t = html.escape(text.replace("<br>", BR))
    t = re.sub(r"`([^`]+)`", lambda m: f"<code>{m[1]}</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    return t.replace(html.escape(BR), "<br>").replace(BR, "<br>")


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [c.strip().replace("\\|", "|") for c in cells]


def md_to_html(md):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            head = split_row(block[0])
            body = [split_row(b) for b in block[2:]]
            th = "".join(f"<th>{inline(h)}</th>" for h in head) if any(head) else ""
            tr = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(f"<table class='t'>{('<tr>' + th + '</tr>') if th else ''}{tr}</table>")
            continue
        if ln.startswith("# "):
            out.append(f"<h2>{inline(ln[2:])}</h2>")
        elif ln.startswith("## "):
            out.append(f"<h3>{inline(ln[3:])}</h3>")
        elif re.match(r"\s*(- |\d+\. )", ln):
            tag = "ol" if re.match(r"\s*\d+\. ", ln) else "ul"
            items = []
            while i < len(lines) and re.match(r"\s*(- |\d+\. )", lines[i]):
                items.append(re.sub(r"^\s*(- |\d+\. )", "", lines[i]))
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        elif ln.strip():
            out.append(f"<p>{inline(ln)}</p>")
        i += 1
    return "\n".join(out)


def tbl(df):
    return df.to_html(classes="t", index=False, escape=True, na_rep="")


counts = json.loads((REF / "expected_counts.json").read_text(encoding="utf-8"))
checks = pd.read_csv(REF / "checks.csv", dtype=str, keep_default_na=False)
rec = pd.read_csv(REF / "reconciliation_counts.csv", dtype=str)
md = MD.read_text(encoding="utf-8")
# the feasibility table and the open questions are shown first; the whole sheet follows
feas = md[md.index("## Feasibility tag per rule"):md.index("## Answers to the questions raised")]
openq = md[md.index("## Answers to the questions raised"):]
steps = md[md.index("## Inputs, lookup tables and outputs"):md.index("## Feasibility tag per rule")]
intro = md[:md.index("## Inputs, lookup tables and outputs")]
n_steps = len(re.findall(r"^\| (?:S|R|I)\d+b? \|", md, re.M))

key_rows = [
    ("Rows in (incidents_extracted_raw)", counts["input_rows"], 221),
    ("After R-C2 (NSTR rows removed)", counts["after_R-C2"], 219),
    ("NSTR rows removed / rows containing NIL", f"{counts['R-C2_removed_nstr']} / {counts['R-C2_rows_containing_NIL']}", "2 / 0"),
    ("After R-C1 (fragments joined to parents)", counts["after_R-C1"], 215),
    ("PDF pages with incident rows (step S07)", counts["R-C1_pages_with_incident_rows"], 52),
    ("After R-C9 (incidents after 2026-11-27 removed)", counts["after_R-C9"], 214),
    ("After R-C7 (K3: later report of AZINI folded)", counts["after_R-C7"], 213),
    ("R-C8 rows flagged jmic_uncounted", counts["R-C8_flagged"], 5),
    ("R-C10 written positions / zone level / none", f"{counts['R-C10_precision']['position']} / {counts['R-C10_precision']['zone']} / {counts['R-C10_precision']['none']}", "7 / 184 / 22"),
    ("Words over 20 letters after R-C14 (Q-C-25)", counts["Q-C-25_words_over_20_letters"], 0),
    ("Rows waiting for date review (Q-C-12 C)", counts["R-C3_rows_waiting_for_date_review"], 38),
    ("Unknown-zone rows waiting for review (Q-C-16 B)", counts["Q-C-16_still_unknown"], 17),
    ("Output incidents_clean (reference copy incidents_typed)", counts["output_incidents"], 213),
    ("Output indicators_clean (reference copy indicators_typed)", counts["output_indicators"], 111),
]
key_html = "".join(
    f"<tr><td>{html.escape(a)}</td><td>{b}</td><td>{c}</td><td>{'<span class=ok>OK</span>' if str(b) == str(c) else '<span class=bad>DIFF</span>'}</td></tr>"
    for a, b, c in key_rows)
chk_html = "".join(
    f"<tr><td>{i + 1}</td><td>{html.escape(r.check)}</td><td>{'<span class=ok>PASS</span>' if r.result == 'PASS' else '<span class=bad>FAIL</span>'}</td>"
    f"<td>{html.escape(r.detail)}</td></tr>" for i, r in enumerate(checks.itertuples()))
maps = {n: pd.read_csv(MAPS / n, dtype=str, keep_default_na=False) for n in
        ["vessel_type_map.csv", "event_type_map.csv", "portwatch_type_map.csv", "location_zone_map.csv", "event_type_fix.csv",
         "written_positions.csv", "zone_points.csv"]}
hashes = json.loads((REF / "mapping_hashes.json").read_text(encoding="utf-8"))
map_html = "".join(f"<h3>{n} ({len(d)} rows)</h3><p class='meta'>sha256 {hashes[n]}</p>{tbl(d.head(8))}" for n, d in maps.items()
                   if n not in ("zone_points.csv",))
zp = maps["zone_points.csv"].copy()
zp["source_of_point"] = zp.source_of_point.str.slice(0, 160)
rc = rec.rename(columns={"definition": "Definition (Q-C-21 C: all shown, no headline)", "count": "Count"})
rd = pd.read_csv(P2 / "review_dates.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime("%Y-%m-%d %H:%M PKT")
css = """
body{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1250px;margin:24px auto;padding:0 16px;color:#1b1f24}
h1{font-size:22px;margin:0} h2{font-size:18px;border-bottom:2px solid #e4e7eb;padding-bottom:4px;margin-top:32px} h3{font-size:15px}
.meta{color:#57606a;font-size:13px}.stop{background:#fff4e5;border:2px solid #e8a33d;padding:12px 16px;border-radius:8px;font-weight:600}
.ok{color:#1a7f37;font-weight:600}.bad{color:#cf222e;font-weight:600}
table.t{border-collapse:collapse;font-size:12.5px;margin:8px 0;width:100%}
table.t th,table.t td{border:1px solid #d0d7de;padding:4px 6px;text-align:left;vertical-align:top}
table.t th{background:#f6f8fa} code{background:#f6f8fa;padding:1px 4px;word-break:break-word}
.q{border-left:4px solid #0969da;background:#f6f8fa;padding:8px 12px;margin:12px 0}
"""
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CP2-C-buildsheet · Lane C · Checkpoint</title><style>{css}</style></head><body>
<h1>CP2-C-buildsheet · Incidents build sheet (Lane C)</h1>
<p class="meta">Lane C · generated {now} · scripts <code>scripts/P2_reference_C.py</code>, <code>scripts/C21_review_files.py</code>, <code>scripts/C22_checkpoint_buildsheet.py</code> · reviewer: Saneha · build sheet: <code>prep/build_sheet_incidents.md</code></p>
<div class="stop">⏸ STOPPED: waiting for approval. Nothing was applied; nothing was written to data/clean.</div>

<h2>1. What I did</h2><ul>
<li><b>Part A:</b> prepared Saneha's three hand tasks as review files (<code>review_dates.csv</code> 38 rows, <code>review_zones.csv</code> 17 rows, <code>spotcheck.csv</code> 20 rows, seed 20261206) with <code>CP2-C-spotcheck.html</code> and <code>CP2-C-review.html</code>. Applied nothing.</li>
<li><b>Part B:</b> wrote the Prep build sheet for the approved Lane C rules: {n_steps} steps, with a feasibility tag per rule (all Prep; the R-C17 spot check is a hand task).</li>
<li>Built the lookup tables Prep joins to in <code>prep/mappings/</code>, including <code>portwatch_type_map.csv</code> and a <b>proposed</b> <code>zone_points.csv</code>.</li>
<li>Wrote the Python reference. It reads the same lookup tables, reproduces the Part 1 preview on all 215 incident rows (0 differences), and gives the expected counts for every Prep step.</li>
<li>Read the Tableau Prep help (via its redirect to docs.salesforce.com) for the functions used; parts of two pages were not readable, so six points are marked <b>to confirm on screen</b>.</li></ul>

<h2>2. Numbers at a glance (reference vs plan)</h2>
<table class="t"><tr><th>Item</th><th>Reference value</th><th>Expected</th><th>Status</th></tr>{key_html}</table>
<p class="meta">Counts at 27 October (step R2), today's values; they move with Saneha's date and zone decisions:</p>{tbl(rc)}

<h2>3. Integrity checks (reference script)</h2>
<table class="t"><tr><th>#</th><th>Check</th><th>Result</th><th>Details</th></tr>{chk_html}</table>

<h2>4. Feasibility and answers to the earlier questions</h2>
{md_to_html(feas)}
{md_to_html(openq)}

<h2>5. Zone points (proposal, needs Saneha's approval)</h2>
<div class="q"><b>proposal, needs Saneha's approval</b> · V4 is drawn at zone level at these documented representative points (Q-C-18 A).</div>
{tbl(zp[["incident_zone", "zone_lat", "zone_lon", "source_of_point", "reference", "note", "status"]])}

<h2>6. Lookup tables (first 8 rows each)</h2>{map_html}

<h2>7. Review files for Saneha (4 files, none filled yet)</h2>
<p>Saneha fills the empty column in Excel, saves as CSV, and tells Lane C. How: <code>reports/checkpoints/CP2-C-review.html</code>. The 4th file is <code>review_positions.csv</code> (Q-C-24, 7 rows). Spot check pages: <code>reports/checkpoints/CP2-C-spotcheck.html</code>.
First 5 rows of <code>review_dates.csv</code>:</p>{tbl(rd.head(5))}

<h2>8. Full build sheet</h2>
{md_to_html(intro)}
{md_to_html(steps)}
</body></html>"""
OUT.write_text(page, encoding="utf-8")
with (ROOT / "reports" / "agent_log_C.md").open("a", encoding="utf-8") as f:
    f.write(f"| {dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime('%Y-%m-%d %H:%M')} | C22_checkpoint_buildsheet.py | prep/build_sheet_incidents.md, p2_reference/*, prep/mappings/* | "
            f"reports/checkpoints/CP2-C-buildsheet.html | {n_steps} steps | Built the buildsheet checkpoint; nothing applied; STOPPED |\n")
print("ok", n_steps, len(page))
