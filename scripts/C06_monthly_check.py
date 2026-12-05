"""C1: copy the browser-saved monthly statistics files, test their incident list, build CP1-C1b.

No network requests. Originals are left in place; existing copies are skipped.
Usage: python -I scripts/C06_monthly_check.py "<folder holding the saved files>"
"""
import base64
import datetime as dt
import hashlib
import io
import json
import re
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pdfplumber
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
MON, LISTING = BASE / "monthly", BASE / "listing"
INTERIM = ROOT / "data" / "interim" / "jmic_ukmto"
OUT = ROOT / "reports" / "checkpoints" / "CP1-C1b.html"
LOG = ROOT / "reports" / "agent_log_C.md"
SRC = Path(sys.argv[1])
PKT = dt.timezone(dt.timedelta(hours=5))
PAGE_URL = "https://www.ukmto.org/partner-products/jmic-products/jmic-monthly-statistics"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(src, dst, source, url, rows, notes):
    if not dst.exists():
        shutil.copy2(src, dst)
    assert sha(src) == sha(dst), f"copy differs: {dst}"
    side = Path(str(dst) + ".meta.json")
    if not side.exists():
        side.write_text(json.dumps({
            "source": source, "url": url, "http_status": None, "rows": rows, "sha256": sha(dst),
            "download_utc": dt.datetime.fromtimestamp(src.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds"),
            "notes": notes}, indent=2), encoding="utf-8")


MON.mkdir(parents=True, exist_ok=True)
files = []
for src in sorted(SRC.glob("JMIC Monthly Statistics*.pdf")):
    assert src.read_bytes()[:5] == b"%PDF-", src
    with pdfplumber.open(src) as pdf:
        pages = len(pdf.pages)
    stem = src.stem.lower()
    year = int(re.search(r"20\d\d", stem)[0])
    month = next(i for i, m in enumerate(MONTHS, 1) if re.search(r"[ _\-]" + m, stem))
    copy(src, MON / src.name, "JMIC monthly statistics, saved by the user in a browser", PAGE_URL, pages,
         "rows = PDF pages. url is the listing page; the file's own URL was not recorded.")
    files.append({"file": src.name, "year": year, "month": month, "pages": pages,
                  "bytes": src.stat().st_size, "sha256 (first 12)": sha(src)[:12]})
files = pd.DataFrame(files).sort_values(["year", "month", "file"])
copy(SRC / "UKMTO.html", LISTING / "UKMTO.html", "UKMTO JMIC monthly statistics page, saved by the user",
     PAGE_URL, None, "Year sections collapsed when saved: shows report counts, not report names.")
if not (LISTING / "UKMTO_files").exists():
    shutil.copytree(SRC / "UKMTO_files", LISTING / "UKMTO_files")
page_text = (LISTING / "UKMTO.html").read_text(encoding="utf-8", errors="replace")
page_text = re.sub(r"<(script|style)\b.*?</\1>", " ", page_text, flags=re.S)
page_text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page_text))
stated = {int(y): int(n) for y, n in re.findall(r"(20\d\d) (\d+) Reports", page_text)}
duplicates = files[files["sha256 (first 12)"].duplicated(keep=False)].file.tolist()


def squash(s):
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


apr_path = MON / "JMIC Monthly Statistics - Apr 2026.pdf"
rows, last_date = [], ""
with pdfplumber.open(apr_path) as pdf:
    for n in (11, 12):
        for table in pdf.pages[n - 1].extract_tables():
            for r in table:
                if len(r) == 7 and (r[1] or "").strip().isdigit():
                    last_date = r[2] or last_date
                    rows.append({"page": n, "serial": int(r[1]), "date_raw": r[2] or "",
                                 "date_carried_for_check": last_date,
                                 "name_raw": " ".join((r[3] or "").split()), "it_text": r[4] or "",
                                 "vt_text": r[5] or "", "aa_raw": r[6] or ""})
apr = pd.DataFrame(rows)
apr.to_csv(INTERIM / "monthly_apr2026_ag_list_rows.csv", index=False)

listed = pd.read_csv(INTERIM / "sample_list_rows.csv", dtype=str).fillna("")
l80 = listed[(listed.update_no.astype(int) == 80) & (listed.date_parsed_for_check <= "2026-04-30")]


def named(series):
    return {squash(x): x for x in series if x and "WITHH" not in squash(x) and "UNDISCLOSED" not in squash(x)}


a, b = named(apr.name_raw), named(l80.vessel_raw)
only_apr = sorted(a[k] for k in a.keys() - b.keys())
only_080 = sorted(b[k] for k in b.keys() - a.keys())


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return f"<img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}'>"


fig, ax = plt.subplots(figsize=(10, 2.8))
have = set(zip(files.year, files.month))
for yi, year in enumerate([2024, 2025, 2026]):
    for m in range(1, 13):
        wanted = year == 2026 and 8 <= m <= 11
        color = "#0969da" if (year, m) in have else ("#cf222e" if wanted else "#e4e7eb")
        ax.add_patch(plt.Rectangle((m - 1, yi), 0.92, 0.86, color=color))
    ax.text(12.15, yi + 0.43, f"saved {sum(y == year for y, _ in have)} / page says {stated.get(year, '?')}",
            va="center", fontsize=8)
ax.set_xlim(0, 15.5)
ax.set_ylim(3, 0)
ax.set_xticks([i + 0.46 for i in range(12)], [m.title() for m in MONTHS])
ax.set_yticks([0.43, 1.43, 2.43], ["2024", "2025", "2026"])
ax.set_title("Monthly reports: blue = saved, red = needed (Aug-Nov 2026) and not saved")
for s in ax.spines.values():
    s.set_visible(False)
fig.tight_layout()
chart = png(fig)

doc = pdfium.PdfDocument(apr_path)
buf = io.BytesIO()
doc[10].render(scale=100 / 72).to_pil().save(buf, format="PNG")
doc.close()
image = f"<img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}'>"


def table(frame):
    return frame.to_html(classes="t", index=False)


def row(*c):
    return "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"


bad, ok = "<span class='bad'>FAIL</span>", "<span class='ok'>PASS</span>"
fields = pd.DataFrame([("Date", "yes", "yes (merged cells)"), ("Vessel name", "yes", "yes"),
                       ("Vessel type", "text", "colour only"), ("Event type", "text", "colour only"),
                       ("Location", "yes", "NO"), ("Narrative", "yes", "NO"),
                       ("UKMTO reference", "yes", "NO (own serial number)")],
                      columns=["field", "Update 080 full list", "April 2026 monthly list (pages 11-12)"])
textless = int(((apr.it_text == "") & (apr.vt_text == "")).sum())
question = f"""<div class="q"><b>Q-C-6: The August monthly report is not among the saved files. How do we proceed?</b><br>
<b>Option A:</b> you open the monthly statistics page, expand "2026" so all {stated.get(2026)} reports show, save the page again
and any report not yet saved. If there is an August (or later) report, I test it for location and narrative.<br>
<b>Option B:</b> drop the monthly route now: Update 080's list (to 3 Aug) + the "since last report" tables of updates 081-118
(118 only up to 27 Nov). Needs about 31 browser downloads; incidents reported only in missing update numbers may be lost.<br>
<b>Option C:</b> use monthly reports for counts only (validation) and take incident rows from Option B.<br>
<i>Agent's suggestion (NOT applied): A, because it is quick and settles whether the August report exists; expect B or C
if its list looks like April's, which has no location.</i><br>Status: <b>WAITING</b></div>"""

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
page = re.sub(r'<div class="q">.*?</div>', lambda m: question, page, flags=re.S)
values = {
    "CP_ID": "CP1-C1b", "TITLE": "Monthly statistics check (addendum to CP1-C1)", "LANE": "C",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "SCRIPTS": "scripts/C06_monthly_check.py", "REVIEWER": "Saneha",
    "WHAT_I_DID": f"<li>Copied {len(files)} monthly PDFs and the saved monthly statistics page; originals left.</li>"
                  "<li>Looked for the August 2026 report: not among them. No JMIC Advisories page was found either.</li>"
                  "<li>Tested the newest saved report (April 2026) to see what a monthly incident list holds.</li>",
    "KEY_NUMBERS_ROWS": "".join(row(*r) for r in [
        ("Monthly PDFs copied", len(files), "-", ""),
        ("2026 reports saved / stated on page", f"{int((files.year == 2026).sum())} / {stated.get(2026)}", "equal", "<span class='bad'>1 short</span>"),
        ("Aug-Nov 2026 reports", int(((files.year == 2026) & files.month.between(8, 11)).sum()), "those that exist", "<span class='bad'>none saved</span>"),
        ("April 2026 report, Gulf list rows (pages 11-12)", len(apr), "-", f"serials {apr.serial.min()}-{apr.serial.max()}"),
        ("Update 080 list rows dated to 30 April", len(l80), "-", "all areas")]),
    "CHECK_ROWS": "".join(row(*r) for r in [
        (1, "August 2026 report holds the incident list", "NOT CHECKED", "file not saved"),
        (2, "serial numbers consecutive in April list", ok if len(apr) == apr.serial.max() - apr.serial.min() + 1 else bad, f"{len(apr)} rows"),
        (3, "monthly list has location and narrative", bad, "April 2026: neither column exists"),
        (4, "vessel and event type readable as text", bad, f"{textless} of {len(apr)} rows have no text; coded by colour"),
        (5, "JMIC Advisories page received", bad, "not found in the folder; index still unverified")]),
    "FIGURES": f"<h3>Which monthly reports are saved</h3>{chart}<p>Shows: 2026 stops at April. Why it matters: the planned "
               "test of August cannot be done, and the page shows one more 2026 report than was saved. Its month is not shown.</p>"
               "<h3>Fields: advisory list vs monthly list</h3>" + table(fields) +
               "<p>This describes the April report. Reports written after 9 August may differ; none has been seen.</p>"
               "<h3>Named vessels, April report vs Update 080 list up to 30 April</h3>"
               f"<p>Exact match after removing spaces and punctuation; withheld names left out. Only in April report: "
               f"{', '.join(only_apr) or 'none'}. Only in 080: {', '.join(only_080) or 'none'}. "
               "The April report list covers the Arabian Gulf and Gulf of Oman only, so absences in it may be area. "
               "Seen on page 11: 'HERCULES' vs 'HERCULES STAR' is a split extraction (the image shows the full name), and "
               "SAFESEA VISHNU is the row Update 080's extraction lost. MAYUREE NAREE and SONANGOL NAMIBE appear on the April "
               "page and not among the extracted 080 names. Nothing is resolved here; for CP1-C3.</p><h3>Files copied</h3>" + table(files),
    "HEAD_TABLE": table(apr.head(10)), "TAIL_TABLE": table(apr.tail(10)),
    "PROFILE_TABLE": table(pd.DataFrame([{"column": c, "% blank": round(100 * (apr[c].astype(str) == "").mean(), 1),
                                          "distinct": apr[c].nunique()} for c in apr.columns])),
    "PDF_SIDE_BY_SIDE": f"<div><b>April 2026 report, page 11</b><br>{image}</div><div>{table(apr[apr.page == 11][['serial', 'date_raw', 'name_raw', 'aa_raw']])}</div>",
    "PROBLEMS": "".join(f"<li>{p}</li>" for p in [
        "The message listing the saved months still read \"[list months]\", so I do not know whether August to November were looked for.",
        "Saved 2025 and 2024 reports are outside the incident period; copied because asked, not used.",
        f"Identical files: {', '.join(duplicates) or 'none'}.",
        "Search results earlier returned only January and March 2026 monthly reports."]),
    "NEXT_STEPS": "<li>Log your answer to Q-C-6.</li><li>Test the August report, or write the C2 download plan for the update route.</li>"
                  "<li>Download nothing further before the plan is approved.</li>",
    "FILES_ROWS": row("data/raw/jmic_ukmto/monthly/", f"{len(files)} PDFs", "see table above")
                  + row("data/raw/jmic_ukmto/listing/UKMTO.html", "page", sha(LISTING / "UKMTO.html")[:12])
                  + row("data/interim/jmic_ukmto/monthly_apr2026_ag_list_rows.csv", len(apr),
                        sha(INTERIM / "monthly_apr2026_ag_list_rows.csv")[:12]),
}
for key, value in values.items():
    page = page.replace("{{" + key + "}}", str(value))
assert not re.search(r"\{\{[A-Z_]+\}\}", page), "unfilled placeholder"
OUT.write_text(page, encoding="utf-8")

stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C06_monthly_check.py | {SRC.as_posix()}: monthly PDFs, UKMTO.html | monthly/, listing/, "
            f"monthly_apr2026_ag_list_rows.csv, CP1-C1b.html | {len(files)} PDFs; {len(apr)} list rows | "
            "No Aug-Nov 2026 report; no advisories page. Stopped: Q-C-6 waiting. |\n")
print(len(files), stated, duplicates, len(apr), apr.serial.min(), apr.serial.max(), len(l80), textless)
print("only apr:", only_apr)
print("only 080:", only_080)
