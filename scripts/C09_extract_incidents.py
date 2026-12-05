"""C2: extract incident rows and indicator text from Update 080 and Updates 083-118. Raw, no fixing.

Update 080: the full list since 28 Feb. Later updates: the "since last report" table only.
Cell text is written exactly as pdfplumber returns it (line breaks kept). Page-break continuation
rows are kept as separate rows. Nothing is merged, de-duplicated or removed.
Fallback (task C2 step 2): a row inside a table whose date cell was lost is re-read by cropping
each column (extraction_method = crop_fallback).
Run: python -I scripts/C09_extract_incidents.py
"""
import datetime as dt
import re
from pathlib import Path

import pandas as pd
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data" / "raw" / "jmic_ukmto" / "pdf"
OUT = ROOT / "data" / "interim" / "jmic_ukmto"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
FREEZE = dt.date(2026, 11, 27)
HEADING = "Confirmed Maritime Security Incidents List since 28 February"
COLS = ["date_raw", "vessel_raw", "vessel_type_raw", "event_type_raw", "location_raw", "narrative_raw"]
WORDS = {"nil": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
         "eight": 8, "nine": 9, "ten": 10}


def first_date(s):
    s = " ".join((s or "").split())
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", s)
    if m:
        return dt.date(int(m[3]), int(m[2]), int(m[1]))
    m = re.search(r"(\d{1,2}) ([A-Za-z]{3})[a-z]* (\d{4})", s)
    if m:
        try:
            return dt.datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%d %b %Y").date()
        except ValueError:
            return None
    return None


def tables_for(pdf, number):
    """Yield (table_type, page_no, table_no, table) for the incident tables of one PDF."""
    if number == "080":
        start = next(i for i, p in enumerate(pdf.pages) if HEADING in (p.extract_text() or ""))
        for i in range(start, len(pdf.pages)):
            for k, t in enumerate(pdf.pages[i].find_tables(), 1):
                yield "full_list", i + 1, k, t
        return
    for i, page in enumerate(pdf.pages[:6]):
        hits = page.search(r"2\.\s*Operational", regex=True)
        top = hits[0]["top"] if hits else None
        for k, t in enumerate(page.find_tables(), 1):
            if top is None or t.bbox[1] < top:
                yield "since_last_report", i + 1, k, t
        if hits:
            return
    raise SystemExit(f"update {number}: end of the first table (section 2) not found")


manifest = pd.read_csv(OUT / "c2_manifest.csv", dtype=str)
manifest["update_no"] = manifest.update_no.str.zfill(3)
rows, indicators, per_pdf = [], [], []
for m in manifest.itertuples():
    number, name = m.update_no, m.file
    end = first_date(m.cover_end_date)
    with pdfplumber.open(PDF / name) as pdf:
        found = 0
        for table_type, page_no, table_no, t in tables_for(pdf, number):
            data = t.extract()
            if not data or len(data[0]) != 6:
                continue
            header = next((r for r in t.rows if all(r.cells)), None)
            for i, (values, geometry) in enumerate(zip(data, t.rows)):
                values = [v or "" for v in values]
                if values[0].strip() == "Date":
                    continue
                method, row_type = "extract_tables", "incident"
                if not values[0].strip():
                    row_type = "continuation"
                    if i > 0 and header is not None:
                        page = pdf.pages[page_no - 1]
                        again = [page.crop((c[0], geometry.bbox[1], c[2], geometry.bbox[3])).extract_text() or ""
                                 for c in header.cells]
                        if first_date(again[0]):
                            values, method, row_type = again, "crop_fallback", "incident"
                elif not first_date(values[0]):
                    row_type = "no_date_text"
                d = first_date(values[0])
                rows.append({"update_no": number, "source_pdf": name, "page": page_no, "row_in_table": i,
                             **dict(zip(COLS, values)), "table_no": table_no, "table_type": table_type,
                             "row_type": row_type, "extraction_method": method,
                             "incident_date_check": d.isoformat() if d else "",
                             "after_freeze": ("yes" if d > FREEZE else "no") if d else "unknown"})
                found += 1
        texts = [p.extract_text() or "" for p in pdf.pages]
    full = "\n".join(texts)
    sec_a = re.search(r"4\s*A\.\s*Confirmed Vessel Incidents.*?(?=\n\s*4\s*B\.)", full, re.S)
    sec_c = re.search(r"4\s*C\.\s*Traffic Trends.*?(?=\n\s*4\s*D\.)", full, re.S)
    flat = " ".join(sec_a[0].split()) if sec_a else ""
    total = re.search(r"Total of (\d+) (?:vessel )?incidents since", flat)
    new = re.search(r";\s*(\w+) (?:UKMTO )?incidents? since the last report", flat, re.I)
    new_value = ""
    if new:
        w = new[1].lower()
        new_value = int(w) if w.isdigit() else WORDS.get(w, "")
    after = "yes" if end and end > FREEZE else "no"
    for label, text, value in [("4A total since 01 March", sec_a[0] if sec_a else "", total[1] if total else ""),
                               ("4A new since last report", sec_a[0] if sec_a else "", new_value),
                               ("4C traffic trends (text block)", sec_c[0] if sec_c else "", "")]:
        indicators.append({"update_no": number, "date": end.isoformat() if end else "", "indicator_text": text,
                           "value": value, "indicator": label, "after_freeze_update": after,
                           "found": "yes" if text else "no"})
    per_pdf.append({"update_no": number, "report_date": end.isoformat() if end else "", "rows_extracted": found,
                    "stated_total": int(total[1]) if total else "", "stated_new": new_value})

rows = pd.DataFrame(rows)
rows.to_csv(OUT / "incidents_extracted_raw.csv", index=False)
pd.DataFrame(indicators).to_csv(OUT / "indicators_raw.csv", index=False)
pd.DataFrame(per_pdf).to_csv(OUT / "c2_per_pdf.csv", index=False)
stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C09_extract_incidents.py | {len(manifest)} PDFs | incidents_extracted_raw.csv, indicators_raw.csv, "
            f"c2_per_pdf.csv | {len(manifest)} PDFs -> {len(rows)} rows | Raw text; nothing merged or removed. |\n")
print(pd.DataFrame(per_pdf).to_string(index=False))
print(len(rows)); print(rows.groupby(["table_type", "row_type", "after_freeze"]).size())
print(rows[rows.row_type != "incident"][["update_no", "page", "row_in_table", "row_type", "date_raw", "vessel_raw", "narrative_raw"]].to_string(index=False, max_colwidth=50))
print(rows[rows.extraction_method == "crop_fallback"][["update_no", "date_raw", "vessel_raw"]])
