"""C1: test the 5 sample PDFs for a cumulative incident list. A check only, NOT the C2 extraction.

Writes data/interim/jmic_ukmto/sample_list_rows.csv (raw cell text of compiled-list rows)
and sample_summary.csv. Run with: python -I scripts/C05_check_cumulative.py
"""
import datetime as dt
import re
from pathlib import Path

import pandas as pd
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "data" / "raw" / "jmic_ukmto" / "samples"
OUT = ROOT / "data" / "interim" / "jmic_ukmto"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
FILES = {"040": "Update_040_JMIC_Advisory_Note_03_May.pdf",
         "053": "Update_053_JMIC_Advisory_Note_02_June.pdf",
         "073": "Update 073 JMIC Advisory Note 19 July.pdf",
         "080": "Update 080 JMIC Advisory Note 04 August.pdf",
         "117": "JMIC_Advisory_Update_117_26 Nov.pdf"}
HEADING = "Confirmed Maritime Security Incidents List since 28 February"


def flat(s):
    return re.sub(r"\s+", " ", s or "").strip()


def refs(s):
    return re.findall(r"UKMTO(?:WARNING)?(\d{3})-", re.sub(r"\s+", "", s or ""))


def parse_date(s):
    s = flat(s)
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", s)
    if m:
        return dt.date(int(m[3]), int(m[2]), int(m[1]))
    m = re.match(r"(\d{1,2}) ([A-Za-z]{3})[a-z]* (\d{4})", s)
    if m:
        return dt.datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%d %b %Y").date()
    return None


rows, summary = [], []
for number, name in FILES.items():
    with pdfplumber.open(SAMPLES / name) as pdf:
        texts = [p.extract_text() or "" for p in pdf.pages]
        full = "\n".join(texts)
        heading = next((i for i, t in enumerate(texts) if HEADING in t), None)
        last_report, listed, blank = [], [], 0
        for i, page in enumerate(pdf.pages):
            for table in page.extract_tables():
                if len(table[0]) != 6:
                    continue
                for r in table:
                    if flat(r[0]) == "Date":
                        continue
                    if heading is None or i < heading:
                        last_report += refs(r[0])
                    elif not flat(r[0]):
                        blank += 1
                    else:
                        listed.append({"update_no": number, "page": i + 1, "date_ref_raw": flat(r[0]),
                                       "vessel_raw": flat(r[1]), "date_parsed_for_check": parse_date(r[0]),
                                       "ukmto_refs": " ".join(refs(r[0]))})
    rows += listed
    cover = re.search(r"(?:01|1) March\s*\S+\s*(\d{1,2} [A-Z][a-z]+ 2026)", flat(texts[0]))
    total = re.search(r"Total of (\d+) incidents since", full)
    dates = [r["date_parsed_for_check"] for r in listed if r["date_parsed_for_check"]]
    note = [flat(l) for l in re.findall(r"[^\n]*(?:Weekly Report|Monthly statistics)[^\n]*", full)]
    summary.append({
        "update_no": number, "cover_end_date": cover[1] if cover else "", "pages": len(texts),
        "since_last_report_heading": "since last report" in texts[0],
        "table1_refs": " ".join(last_report),
        "list_since_28Feb_page": "" if heading is None else heading + 1,
        "list_rows": len(listed), "rows_without_date_cell": blank,
        "unparsed_dates": len(listed) - len(dates),
        "first_date": min(dates) if dates else "", "last_date": max(dates) if dates else "",
        "reported_total": int(total[1]) if total else "",
        "rows_minus_total": len(listed) - int(total[1]) if total and listed else "",
        "schedule_note": " / ".join(note)})

OUT.mkdir(parents=True, exist_ok=True)
rows = pd.DataFrame(rows)
summary = pd.DataFrame(summary)
rows.to_csv(OUT / "sample_list_rows.csv", index=False)
summary.to_csv(OUT / "sample_summary.csv", index=False)
stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C05_check_cumulative.py | 5 sample PDFs | sample_list_rows.csv, sample_summary.csv | "
            f"5 PDFs -> {len(rows)} list rows | Check only, not C2 extraction. |\n")
print(summary.T.to_string())
sets = {n: set(" ".join(g.ukmto_refs).split()) for n, g in rows.groupby("update_no")}
for a, b in [("040", "073"), ("073", "080")]:
    print(a, "refs missing from", b, sorted(sets[a] - sets[b]))
for n, g in rows.groupby("update_no"):
    all_refs = " ".join(g.ukmto_refs).split()
    print(n, "unique refs", len(sets[n]), "dup refs", sorted({x for x in all_refs if all_refs.count(x) > 1}),
          "rows w/o ref", int((g.ukmto_refs == "").sum()))
print("053 table1 refs in 073 list:", [r in sets["073"] for r in summary.set_index("update_no").table1_refs["053"].split()])
