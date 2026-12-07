"""Phase 2 Part 2, Part A (Lane C): prepare Saneha's three hand tasks as review files. NOTHING IS APPLIED.

Reads  data/interim/jmic_ukmto/p2/preview_rows.csv (Part 1 preview, 215 incident rows, row_id) and the PDFs (read only).
Writes data/interim/jmic_ukmto/p2/review_dates.csv   (Q-C-12 C: the 38 rows whose narrative holds an earlier date)
       data/interim/jmic_ukmto/p2/review_zones.csv   (Q-C-16 B: the 17 rows with zone Unknown)
       data/interim/jmic_ukmto/p2/spotcheck.csv      (R-C17: 20 random incident rows, fixed seed)
       reports/checkpoints/CP2-C-spotcheck.html      (PDF page image beside the extracted cells)
       reports/checkpoints/CP2-C-review.html         (how to fill the three CSVs in Excel)
Run: .venv\\Scripts\\python.exe -I -X utf8 scripts/C21_review_files.py
"""
import base64
import csv
import datetime as dt
import html
import importlib.util
import io
import random
import re
from pathlib import Path

import pandas as pd
import pdfplumber
import pypdfium2 as pdfium
from PIL import ImageDraw

ROOT = Path(__file__).resolve().parents[1]
INT = ROOT / "data" / "interim" / "jmic_ukmto"
P2 = INT / "p2"
PDF = ROOT / "data" / "raw" / "jmic_ukmto" / "pdf"
CP = ROOT / "reports" / "checkpoints"
LOG = ROOT / "reports" / "agent_log_C.md"
SEED = 20261206
N_SPOT = 20
ZONES = ["Strait of Hormuz", "Arabian Gulf", "Gulf of Oman", "Arabian Sea", "Red Sea/Gulf of Aden", "Other"]

spec = importlib.util.spec_from_file_location("ref", ROOT / "scripts" / "P2_reference_C.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)
flat = ref.flat

pv = pd.read_csv(P2 / "preview_rows.csv", dtype=str, keep_default_na=False)
# Safety: never overwrite review files that a person has already started to fill
for _name, _cols in (("review_dates.csv", ["decision"]), ("review_zones.csv", ["zone"]),
                     ("spotcheck.csv", ["date_ref", "vessel", "vessel_type", "event_type", "location", "narrative", "note"])):
    _f = P2 / _name
    if _f.exists():
        _d = pd.read_csv(_f, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        if (_d[_cols] != "").any().any():
            raise SystemExit(f"{_name} already has answers in it; not overwriting. Stop.")
man = pd.read_csv(INT / "c2_manifest.csv", dtype=str, keep_default_na=False)
man["update_no"] = man.update_no.str.zfill(3)
assert len(pv) == 215 and pv.row_id.is_unique


def write_csv(path, df):
    # UTF-8 with BOM so that Excel shows the characters correctly; all fields quoted so Excel keeps text as text
    df.to_csv(path, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL)


# ------------------------------------------------------------------ 1) review_dates.csv (Q-C-12)
def excerpt(narrative, report, candidate):
    t = flat(narrative)
    parts = re.split(r"(?<=[.;])\s+", t)
    for i, sentence in enumerate(parts):
        if ref.narrative_date_candidate(sentence, report) == candidate:
            if (sentence.endswith("approx.") or len(sentence) < 70) and i + 1 < len(parts):
                return sentence + " " + parts[i + 1]
            return sentence
    return t[:300]


d = pv[(pv.narrative_date != "") & (pv.narrative_date < pv.date)].copy()
assert len(d) == 38, len(d)
rd = pd.DataFrame({
    "row_id": d.row_id,
    "vessel": d.vessel_raw.map(flat),
    "ukmto_ref": d.ukmto_ref,
    "report_date": d.date,
    "narrative_date_candidate": d.narrative_date,
    "narrative_excerpt": [excerpt(r.narrative_raw, r.date, r.narrative_date) for r in d.itertuples()],
    "decision": "",
}).sort_values("row_id")
write_csv(P2 / "review_dates.csv", rd)

# ------------------------------------------------------------------ 2) review_zones.csv (Q-C-16)
u = pv[pv.incident_zone == "Unknown"].copy()
assert len(u) == 17, len(u)
rz = pd.DataFrame({"row_id": u.row_id, "location_raw": u.location_raw.map(flat), "narrative_excerpt": u.narrative_raw.map(flat),
                   "zone": ""}).sort_values("row_id")
write_csv(P2 / "review_zones.csv", rz)

# ------------------------------------------------------------------ 3) spot check (R-C17)
ids = sorted(pv.row_id)
pick = sorted(random.Random(SEED).sample(ids, N_SPOT))
spot_fields = [("date_ref", "date_raw", "date and UKMTO number"), ("vessel", "vessel_raw", "vessel name"),
               ("vessel_type", "vessel_type_raw", "vessel type"), ("event_type", "event_type_raw", "event type"),
               ("location", "location_raw", "location"), ("narrative", "narrative_raw", "narrative")]
write_csv(P2 / "spotcheck.csv", pd.DataFrame({"row_id": pick, **{f: "" for f, _, _ in spot_fields}, "note": ""}))


def row_box(update, page_no, table_no, row_in_table):
    """Row rectangle in PDF points, found the way C09 numbered the rows (find_tables index, rows[i])."""
    name = man.loc[man.update_no == update, "file"].iloc[0]
    with pdfplumber.open(PDF / name) as pdf:
        t = pdf.pages[page_no - 1].find_tables()[table_no - 1]
        return t.rows[row_in_table].bbox, pdf.pages[page_no - 1].width, pdf.pages[page_no - 1].height


def images(update, page_no, box):
    name = man.loc[man.update_no == update, "file"].iloc[0]
    doc = pdfium.PdfDocument(PDF / name)
    pg = doc[page_no - 1]
    full = pg.render(scale=1.1).to_pil().convert("RGB")
    k = 1.1
    dr = ImageDraw.Draw(full)
    x0, top, x1, bottom = box
    dr.rectangle([x0 * k - 2, top * k - 2, x1 * k + 2, bottom * k + 2], outline=(220, 20, 20), width=3)
    zoom = pg.render(scale=2.2).to_pil().convert("RGB")
    pad = 14
    crop = zoom.crop((max(0, int(x0 * 2.2) - pad), max(0, int(top * 2.2) - pad), min(zoom.width, int(x1 * 2.2) + pad),
                      min(zoom.height, int(bottom * 2.2) + pad)))
    doc.close()
    out = []
    for im in (crop, full):
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        out.append(base64.b64encode(buf.getvalue()).decode())
    return out


css = """
body{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1250px;margin:24px auto;padding:0 16px;color:#1b1f24}
h1{font-size:22px;margin:0} h2{font-size:18px;border-bottom:2px solid #e4e7eb;padding-bottom:4px;margin-top:30px}
.meta{color:#57606a;font-size:13px} .note{background:#fff4e5;border:2px solid #e8a33d;padding:10px 14px;border-radius:8px}
table.t{border-collapse:collapse;font-size:13px;margin:8px 0;width:100%}
table.t th,table.t td{border:1px solid #d0d7de;padding:4px 6px;text-align:left;vertical-align:top}
table.t th{background:#f6f8fa;width:120px} .grid{display:grid;grid-template-columns:1.25fr 1fr;gap:16px;align-items:start}
img{max-width:100%;border:1px solid #d0d7de} code{background:#f6f8fa;padding:1px 4px} .case{border-top:3px solid #0969da;margin-top:28px;padding-top:6px}
.q{border-left:4px solid #0969da;background:#f6f8fa;padding:8px 12px;margin:12px 0}
"""
sp = []
box_notes = []
for n, rid in enumerate(pick, 1):
    r = pv[pv.row_id == rid].iloc[0]
    page_no, table_no, row_no = int(r.page), int(r.table_no), int(r.row_in_table)
    try:
        box, _, _ = row_box(r.update_no, page_no, table_no, row_no)
        crop, full = images(r.update_no, page_no, box)
        pics = (f"<p><b>The row, enlarged</b></p><img src='data:image/png;base64,{crop}'>"
                f"<p><b>Whole page {page_no}, row in red</b></p><img src='data:image/png;base64,{full}'>")
    except Exception as e:  # keep the page usable and say so
        pics = f"<p class='note'>Could not draw the row ({html.escape(str(e))}). Open the PDF and find page {page_no}.</p>"
        box_notes.append((rid, str(e)))
    cells = "".join(f"<tr><th>{label}</th><td>{html.escape(getattr(r, col)).replace(chr(10), '<br>')}</td></tr>"
                    for _, col, label in spot_fields)
    extra = ""
    if r.row_type == "continuation":
        extra = "<p class='meta'>This row was joined to the row before it (R-C1).</p>"
    sp.append(f"<div class='case'><h2>{n} of {N_SPOT} · row_id <code>{rid}</code></h2>"
              f"<p class='meta'>PDF: {html.escape(r.source_pdf)}, page {page_no}, table {table_no}, row {row_no} "
              f"(Update {r.update_no}). Line breaks in the cells are shown as line breaks.</p>{extra}"
              f"<div class='grid'><div><table class='t'><tr><th>Field</th><th>Extracted cell (before any rule)</th></tr>{cells}</table></div>"
              f"<div>{pics}</div></div></div>")
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime("%Y-%m-%d %H:%M PKT")
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CP2-C spot check (R-C17)</title><style>{css}</style></head><body>
<h1>CP2-C · Spot check of 20 incident rows (R-C17)</h1>
<p class="meta">Lane C · generated {now} · script <code>scripts/C21_review_files.py</code> · random seed <b>{SEED}</b>
(Python <code>random.Random({SEED}).sample(sorted row_ids, {N_SPOT})</code> from the {len(ids)} incident rows) · reviewer: Saneha</p>
<div class="note">For each row, compare the extracted cells (left) with the PDF (right) and record, in
<code>data/interim/jmic_ukmto/p2/spotcheck.csv</code>, <b>match</b> or <b>mismatch + a short note</b> for each field.
The cells shown are exactly what the extraction wrote (before any cleaning rule). Nothing has been changed.</div>
{''.join(sp)}</body></html>"""
(CP / "CP2-C-spotcheck.html").write_text(page, encoding="utf-8")

# ------------------------------------------------------------------ 4) CP2-C-review.html
ex_d = rd.iloc[0]
review = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CP2-C review: how to fill the three CSVs</title><style>{css}</style></head><body>
<h1>CP2-C · How to fill the three review files</h1>
<p class="meta">Lane C · generated {now} · for Saneha · about 1 to 1.5 hours · nothing has been applied; your answers are used only after you tell Lane C they are filled.</p>

<h2>Before you start</h2>
<ul>
<li>Open each file in <b>Excel</b> (double-click works: the files are UTF-8 with a header row).</li>
<li>Fill <b>only</b> the empty column named below. Do not edit, sort-and-save over, delete or add rows, and do not change the other columns.</li>
<li>When finished, <b>Save As</b> the same name, type <b>CSV UTF-8 (Comma delimited) (*.csv)</b>, in the same folder. Excel may warn that some features are lost: choose Yes.</li>
<li>All three files are in <code>data/interim/jmic_ukmto/p2/</code>.</li>
</ul>

<h2>1) review_dates.csv · decision column · Q-C-12 (38 rows)</h2>
<p>Each row has the date in the date cell (<code>report_date</code>) and an earlier date the narrative seems to give
(<code>narrative_date_candidate</code>), with the sentence it came from (<code>narrative_excerpt</code>). The candidate comes from a word search and can be wrong
(for example a date for another event, or a time group read as a date). For each row type exactly one of:</p>
<table class="t"><tr><th>Type</th><th>When</th></tr>
<tr><td><code>report</code></td><td>The incident happened on the report date, or the narrative date is not the incident's date.</td></tr>
<tr><td><code>narrative</code></td><td>The candidate date is the date of the incident.</td></tr>
<tr><td><code>other:YYYY-MM-DD</code></td><td>Neither is right; give the date, for example <code>other:2026-08-01</code>.</td></tr></table>
<p>Leave a row empty only if you cannot decide; empty rows keep the report date and are listed as "waiting for review". Row 1 of the file is {html.escape(ex_d.row_id)}: report date {ex_d.report_date}, candidate {ex_d.narrative_date_candidate}.</p>
<p class="meta">Two other rows have a narrative date <i>later</i> than the report date; they are not in this file.</p>

<h2>2) review_zones.csv · zone column · Q-C-16 (17 rows)</h2>
<p>These rows have a <code>location_raw</code> with no sea or place keyword. Read the narrative and type exactly one of these (copy the spelling):</p>
<p>{' · '.join(f'<code>{z}</code>' for z in ZONES)}</p>
<p>Use <code>Other</code> for a position outside the five named areas (for example the Somali Basin). Leave empty only if the text does not tell you; the row then stays Unknown.</p>

<h2>3) spotcheck.csv · one column per field · R-C17 (20 rows)</h2>
<p>Open <b>CP2-C-spotcheck.html</b> next to the CSV (same row_id order). For each row, compare each extracted cell with the PDF and type in the field's column:
<code>match</code> or <code>mismatch</code> followed by a short note (for example <code>mismatch: second line of the location is missing</code>).
The six columns are <code>date_ref</code> (date and UKMTO number), <code>vessel</code>, <code>vessel_type</code>, <code>event_type</code>, <code>location</code>, <code>narrative</code>.
The <code>note</code> column is free text for anything else. Line breaks inside a cell are not mismatches.</p>
<p>Seed used to pick the rows: <b>{SEED}</b>; rows are listed in the same file so the pick can be repeated.</p>

<h2>When you are done</h2>
<div class="q">Tell Lane C:<br><code>Review files filled (dates, zones, spotcheck). Read them, report the results (rows moved, zones assigned, spot-check error rate), log them, apply nothing yet. Stop.</code></div>
</body></html>"""
(CP / "CP2-C-review.html").write_text(review, encoding="utf-8")

with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime('%Y-%m-%d %H:%M')} | C21_review_files.py | p2/preview_rows.csv, PDFs (read only) | "
            "p2/review_dates.csv, review_zones.csv, spotcheck.csv, CP2-C-spotcheck.html, CP2-C-review.html | 38 / 17 / 20 | "
            f"Part A review files for Saneha (re-run after widening one excerpt); nothing applied; spot-check seed {SEED}; rows not drawn on the page: {len(box_notes)} |\n")
print("review_dates", len(rd), "review_zones", len(rz), "spotcheck", len(pick), "seed", SEED, "undrawn", box_notes)
print(pick)
