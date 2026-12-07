"""Lane C: rebuild reports/checkpoints/CP2-C-spotcheck.html so that each of the 20 rows shows, for EACH field, the highlighted
PDF row beside the extracted value, in the same order as the columns of spotcheck.csv. No suggestions anywhere (independent human check).
Reads spotcheck.csv (row ids and column order), preview_rows.csv, the PDFs (read only). Writes only the html. Does not touch any csv.
Run: .venv\\Scripts\\python.exe -I -X utf8 scripts/C24_spotcheck_layout.py"""
import base64, datetime as dt, html, io
from pathlib import Path
import pandas as pd, pdfplumber, pypdfium2 as pdfium
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
INT = ROOT / "data" / "interim" / "jmic_ukmto"; P2 = INT / "p2"
PDF = ROOT / "data" / "raw" / "jmic_ukmto" / "pdf"; CP = ROOT / "reports" / "checkpoints"; LOG = ROOT / "reports" / "agent_log_C.md"
SEED = 20261206
sc = pd.read_csv(P2 / "spotcheck.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
pv = pd.read_csv(P2 / "preview_rows.csv", dtype=str, keep_default_na=False).set_index("row_id")
man = pd.read_csv(INT / "c2_manifest.csv", dtype=str, keep_default_na=False); man["update_no"] = man.update_no.str.zfill(3)
SRC = {"date_ref": ("date_raw", "date and UKMTO number"), "vessel": ("vessel_raw", "vessel name"), "vessel_type": ("vessel_type_raw", "vessel type"),
       "event_type": ("event_type_raw", "event type"), "location": ("location_raw", "location"), "narrative": ("narrative_raw", "narrative")}
FIELDS = [c for c in sc.columns if c in SRC]           # same order as the csv columns
assert FIELDS == ["date_ref", "vessel", "vessel_type", "event_type", "location", "narrative"], FIELDS
K = 1.6; PAD = 8

def b64(im):
    b = io.BytesIO(); im.save(b, format="PNG", optimize=True); return base64.b64encode(b.getvalue()).decode()

css = """body{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1400px;margin:24px auto;padding:0 16px;color:#1b1f24}
h1{font-size:22px;margin:0}.meta{color:#57606a;font-size:13px}.note{background:#fff4e5;border:2px solid #e8a33d;padding:10px 14px;border-radius:8px}
.case{border-top:3px solid #0969da;margin-top:30px;padding-top:6px}h2{font-size:18px;margin:6px 0}
table.f{border-collapse:collapse;width:100%;margin:8px 0}table.f td,table.f th{border:1px solid #d0d7de;padding:6px;vertical-align:top;text-align:left}
table.f th{background:#f6f8fa;font-size:13px}td.fn{width:110px;font-weight:600;background:#f6f8fa}td.v{width:34%;white-space:pre-wrap;font-size:14px}
td.p img{max-width:100%;border:1px solid #d0d7de}details{margin-top:8px}code{background:#f6f8fa;padding:1px 4px}img.full{max-width:100%;border:1px solid #d0d7de}"""
cases, issues = [], []
for n, rid in enumerate(sc.row_id, 1):
    r = pv.loc[rid]; page_no, tno, rno = int(r.page), int(r.table_no), int(r.row_in_table)
    name = man.loc[man.update_no == r.update_no, "file"].iloc[0]
    rows_html = ""
    try:
        with pdfplumber.open(PDF / name) as pdf:
            row = pdf.pages[page_no - 1].find_tables()[tno - 1].rows[rno]
            cells = [c for c in row.cells]
            box = row.bbox
        assert len(cells) == 6 and all(c is not None for c in cells), f"{len(cells)} cells"
        doc = pdfium.PdfDocument(PDF / name); pg = doc[page_no - 1]
        base = pg.render(scale=K).to_pil().convert("RGBA"); doc.close()
        x0, t, x1, b = [v * K for v in box]
        crop_box = (max(0, int(x0) - PAD), max(0, int(t) - PAD), min(base.width, int(x1) + PAD), min(base.height, int(b) + PAD))
        full = base.copy()
        for i, f in enumerate(FIELDS):
            im = base.copy(); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            d.rectangle([x0, t, x1, b], fill=(255, 235, 0, 70))                       # whole PDF row highlighted yellow
            im = Image.alpha_composite(im, ov); d = ImageDraw.Draw(im)
            c = cells[i]; d.rectangle([c[0] * K, c[1] * K, c[2] * K, c[3] * K], outline=(220, 20, 20), width=3)   # this field's cell
            if i == 0:
                fd = ImageDraw.Draw(full); fd.rectangle([x0 - 2, t - 2, x1 + 2, b + 2], outline=(220, 20, 20), width=3)
            val = getattr(r, SRC[f][0])
            rows_html += (f"<tr><td class='fn'>{f}<br><span class='meta'>{SRC[f][1]}</span></td>"
                          f"<td class='v'>{html.escape(val)}</td>"
                          f"<td class='p'><img src='data:image/png;base64,{b64(im.convert('RGB').crop(crop_box))}'></td></tr>")
        pages = f"<details><summary>Whole page {page_no}, row in red</summary><img class='full' src='data:image/png;base64,{b64(full.convert('RGB'))}'></details>"
    except Exception as e:
        issues.append((rid, str(e)))
        rows_html = f"<tr><td colspan='3'>Could not draw the row ({html.escape(str(e))}). Open the PDF at page {page_no}.</td></tr>"; pages = ""
    extra = "<p class='meta'>This row was joined to the row before it (R-C1); the PDF row shown is the first line.</p>" if r.row_type == "continuation" else ""
    cases.append(f"<div class='case'><h2>{n} of {len(sc)} · row_id <code>{rid}</code></h2><p class='meta'>PDF: {html.escape(r.source_pdf)}, page {page_no}, table {tno}, row {rno} (Update {r.update_no})</p>{extra}"
                 f"<table class='f'><tr><th>Field (csv column)</th><th>Extracted value</th><th>PDF row (yellow); this field's cell in red</th></tr>{rows_html}</table>{pages}</div>")
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime("%Y-%m-%d %H:%M PKT")
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CP2-C spot check (R-C17)</title><style>{css}</style></head><body>
<h1>CP2-C · Spot check of 20 incident rows (R-C17)</h1>
<p class="meta">Lane C · generated {now} · script <code>scripts/C24_spotcheck_layout.py</code> · seed <b>{SEED}</b> · fields are listed in the same order as the columns of <code>spotcheck.csv</code> (same row_id order)</p>
<div class="note">For each field: compare the extracted value (middle) with the PDF row beside it (the row is yellow, the field's own cell has a red frame). In
<code>data/interim/jmic_ukmto/p2/spotcheck.csv</code> type <b>match</b> or <b>mismatch: short note</b> in that field's column. This is an independent check: nothing here is suggested. Line breaks inside a cell are not mismatches. Nothing has been changed.</div>
{''.join(cases)}</body></html>"""
(CP / "CP2-C-spotcheck.html").write_text(page, encoding="utf-8")
with open(LOG, "a", encoding="utf-8") as f:
    f.write(f"| {dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime('%Y-%m-%d %H:%M')} | C24_spotcheck_layout.py | p2/spotcheck.csv, preview_rows.csv, PDFs (read only) | CP2-C-spotcheck.html | 20 rows x 6 fields, PDF row beside each field | rebuilt layout, no suggestions, csv untouched |\n")
print("cases", len(cases), "issues", issues, "bytes", (CP / "CP2-C-spotcheck.html").stat().st_size)
