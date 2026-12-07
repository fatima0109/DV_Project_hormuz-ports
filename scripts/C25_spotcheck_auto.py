"""Lane C (delegated): R-C17 done as an AUTOMATED cross-method check (not human). Re-extracts the 20 spot-check rows with pypdfium2 text
(cell rectangle from pdfplumber's row cells, text from a different engine) and compares each field with the original extraction in preview_rows.csv.
Whitespace and line breaks are ignored (not mismatches). Writes spotcheck.csv (fields = match / mismatch: note, method column)
and p2/spotcheck_crosscheck_detail.csv. Run with the project .venv python: -I -X utf8 scripts/C25_spotcheck_auto.py"""
import csv, re, unicodedata
from pathlib import Path
import pandas as pd, pdfplumber, pypdfium2 as pdfium
ROOT = Path(__file__).resolve().parents[1]; INT = ROOT/"data/interim/jmic_ukmto"; P2 = INT/"p2"; PDF = ROOT/"data/raw/jmic_ukmto/pdf"
sc = pd.read_csv(P2/"spotcheck.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
pv = pd.read_csv(P2/"preview_rows.csv", dtype=str, keep_default_na=False).set_index("row_id")
man = pd.read_csv(INT/"c2_manifest.csv", dtype=str, keep_default_na=False); man["update_no"] = man.update_no.str.zfill(3)
SRC = {"date_ref":"date_raw","vessel":"vessel_raw","vessel_type":"vessel_type_raw","event_type":"event_type_raw","location":"location_raw","narrative":"narrative_raw"}
FIELDS = list(SRC)
norm = lambda s: re.sub(r"\s+", "", unicodedata.normalize("NFKC", s))
def first_diff(a, b):
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    return f"first difference at character {i}: original ...{a[max(0,i-15):i+20]}... vs cross-check ...{b[max(0,i-15):i+20]}..."
out, detail = [], []
for rid in sc.row_id:
    r = pv.loc[rid]; nm = man.loc[man.update_no == r.update_no, "file"].iloc[0]; pgn = int(r.page)
    with pdfplumber.open(PDF/nm) as pdf:
        row = pdf.pages[pgn-1].find_tables()[int(r.table_no)-1].rows[int(r.row_in_table)]; cells = row.cells
    doc = pdfium.PdfDocument(PDF/nm); pg = doc[pgn-1]; H = pg.get_height(); tp = pg.get_textpage()
    rec = {"row_id": rid}
    for i, f in enumerate(FIELDS):
        x0, t, x1, b = cells[i]
        new = tp.get_text_bounded(left=x0, bottom=H-b, right=x1, top=H-t)
        a, c = norm(getattr(r, SRC[f])), norm(new)
        if a == c: res = "match"
        elif r.row_type == "continuation" and c and a.startswith(c): res = "match (first line only; the rest comes from the joined fragment, R-C1)"
        elif c and a.startswith(c[:max(1, len(c)-0)]) and False: res = ""
        else: res = "mismatch: " + first_diff(getattr(r, SRC[f]).replace("\n"," "), new.replace("\r"," ").replace("\n"," "))
        rec[f] = res
        detail.append({"row_id": rid, "field": f, "result": res.split(":")[0].split(" (")[0], "original_chars": len(a), "crosscheck_chars": len(c), "note": res})
    doc.close(); out.append(rec)
df = pd.DataFrame(out)
sc2 = sc[["row_id"]].merge(df, on="row_id")
sc2["note"] = "automated cross-check; the original extraction is compared with a pypdfium2 text re-extraction of the same cell rectangle"
sc2["method"] = "automated cross-check (not human)"
sc2.to_csv(P2/"spotcheck.csv", index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL)
d = pd.DataFrame(detail); d.to_csv(P2/"spotcheck_crosscheck_detail.csv", index=False, encoding="utf-8-sig")
n = len(d); m = int((d.result == "match").sum())
print("fields", n, "match", m, "mismatch", n-m, f"agreement {m/n:.1%}")
print(d[d.result != "match"].to_string(max_colwidth=230))
