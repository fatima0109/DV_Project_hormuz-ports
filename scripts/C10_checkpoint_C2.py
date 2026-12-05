"""CP1-C2 checkpoint. No network requests. Run: python -I scripts/C10_checkpoint_C2.py"""
import base64
import datetime as dt
import hashlib
import io
import random
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
INT = ROOT / "data" / "interim" / "jmic_ukmto"
OUT = ROOT / "reports" / "checkpoints" / "CP1-C2.html"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
SEED = 20261127

rows = pd.read_csv(INT / "incidents_extracted_raw.csv", dtype=str).fillna("")
rows["update_no"] = rows.update_no.str.zfill(3)
ind = pd.read_csv(INT / "indicators_raw.csv", dtype=str).fillna("")
ind["update_no"] = ind.update_no.str.zfill(3)
pp = pd.read_csv(INT / "c2_per_pdf.csv", dtype=str).fillna("")
pp["rows_extracted"] = pp.rows_extracted.astype(int)
pp["update_no"] = pp.update_no.str.zfill(3)
man = pd.read_csv(INT / "c2_manifest.csv", dtype=str)
man["update_no"] = man.update_no.str.zfill(3)
inc = rows[rows.row_type == "incident"]

have = set(pp.update_no.astype(int))
missing = [f"{n:03d}" for n in range(80, 119) if n not in have]
pp["incident_rows"] = pp.update_no.map(inc.groupby("update_no").size()).fillna(0).astype(int)
pp["other_rows"] = pp.rows_extracted - pp.incident_rows
pp["matches_stated_new"] = ["n/a (not stated)" if r.stated_new == "" or r.update_no == "080"
                            else ("yes" if int(r.stated_new) == r.incident_rows else "NO") for r in pp.itertuples()]
pp["unexplained"] = pd.Series([""] * len(pp), dtype=object)
gaps = []
for i in range(1, len(pp)):
    a, b = pp.iloc[i - 1], pp.iloc[i]
    u = int(b.stated_total) - int(a.stated_total) - int(b.incident_rows)
    pp.loc[pp.index[i], "unexplained"] = u
    if u:
        skipped = [m for m in missing if int(a.update_no) < int(m) < int(b.update_no)]
        gaps.append({"from": a.update_no, "to": b.update_no, "total_from": int(a.stated_total),
                     "total_to": int(b.stated_total), "incident_rows_in_to": int(b.incident_rows),
                     "unexplained": u, "missing updates between": ", ".join(skipped) or "none"})
gaps = pd.DataFrame(gaps)
lost = int(gaps[gaps.unexplained > 0].unexplained.sum())
negative = int(gaps[gaps.unexplained < 0].unexplained.sum())

refs = []
for s in rows[rows.table_type == "since_last_report"].date_raw:
    refs += [int(x) for x in re.findall(r"UKMTO(?:WARNING)?(\d{3})-", re.sub(r"\s+", "", s))]
absent = [n for n in range(105, max(refs) + 1) if n not in refs]

n_full = int((inc.table_type == "full_list").sum())
since = inc[inc.table_type == "since_last_report"]
n_since, n_after = len(since), int((inc.after_freeze == "yes").sum())
usable = len(inc) - n_after


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return f"<img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}'>"


def table(frame):
    return frame.to_html(classes="t", index=False).replace("\\n", "<br>")


fig, ax = plt.subplots(figsize=(11, 3.4))
nums = list(range(80, 119))
by = dict(zip(pp.update_no.astype(int), pp.incident_rows))
ax.bar(nums, [by.get(n, 0) for n in nums], color="#0969da")
for n in missing:
    ax.axvspan(int(n) - 0.45, int(n) + 0.45, color="#cf222e", alpha=0.2)
for n, v in by.items():
    ax.text(n, v + 1, str(v), ha="center", fontsize=7)
ax.set_title("Incident rows per update (red band = update not downloaded; 080 = full list)")
ax.set_xlabel("update number")
fig.tight_layout()
c1 = png(fig)

captured = pp.incident_rows.copy()
captured.iloc[0] = int(pp.stated_total.iloc[0])
dates = pd.to_datetime(pp.report_date)
fig, ax = plt.subplots(figsize=(11, 3.4))
ax.step(dates, pp.stated_total.astype(int), where="post", label="total stated in each update", color="#57606a")
ax.step(dates, captured.cumsum(), where="post", label="080 stated total (80) + incident rows extracted afterwards", color="#0969da")
ax.axvline(pd.Timestamp("2026-11-27"), color="#cf222e", ls="--", lw=1, label="freeze")
ax.legend(fontsize=8)
ax.set_title("Stated running total vs what the extracted rows add")
fig.tight_layout()
c2 = png(fig)

monthly = inc[inc.incident_date_check != ""].assign(month=lambda d: d.incident_date_check.str[:7])
mt = pd.crosstab(monthly.month, monthly.table_type)
fig, ax = plt.subplots(figsize=(11, 3))
mt.plot.bar(stacked=True, ax=ax, rot=0, color=["#57606a", "#0969da"])
ax.set_title("Extracted incident rows by incident month (not de-duplicated)")
ax.set_xlabel("")
fig.tight_layout()
c3 = png(fig)

figures = (f"<h3>Rows per update</h3>{c1}<p>Shows: Update 080 supplies most rows; later updates add a few each. "
           "Why it matters: each missing update is a hole that no other advisory table fills.</p>"
           f"<h3>Running totals</h3>{c2}<p>Shows: the extracted line falls behind the stated totals at the gaps. Why it "
           f"matters: about {lost} counted incidents are not in the extracted rows.</p>"
           "<h3>Where the totals jump more than the rows explain</h3>" + table(gaps) +
           f"<p>Positive values sit exactly across missing updates (sum {lost}). The negative value ({negative}) is "
           "Update 094: it lists 3 rows but states NIL new incidents and an unchanged total.</p>"
           f"<h3>Rows by month</h3>{c3}<p>Shows: rows by the date written in the row. Why it matters: months crossing a gap "
           "will look quieter than they were.</p>"
           "<h3>Extraction result per PDF</h3>" + table(pp[["update_no", "report_date", "incident_rows", "other_rows",
                                                            "stated_new", "matches_stated_new", "stated_total", "unexplained"]]) +
           "<h3>Broken and non-incident rows (all of them)</h3>"
           + table(rows[(rows.row_type != "incident") | (rows.extraction_method == "crop_fallback")]
                   [["update_no", "page", "row_in_table", "row_type", "extraction_method", "date_raw", "vessel_raw",
                     "event_type_raw", "location_raw", "narrative_raw"]]) +
           "<h3>Rows after the freeze</h3>" + table(inc[inc.after_freeze == "yes"][["update_no", "date_raw", "vessel_raw", "event_type_raw", "location_raw"]]) +
           "<h3>Indicator values</h3>" + table(ind[ind.indicator != "4C traffic trends (text block)"]
                                               [["update_no", "date", "indicator", "value", "found", "after_freeze_update"]]))

random.seed(SEED)
picks = sorted(random.sample(sorted(pp.update_no), 3))
sides = ""
for number in picks:
    sub = rows[rows.update_no == number]
    page_no = sub.page.astype(int).min()
    name = man.loc[man.update_no == number, "file"].iloc[0]
    doc = pdfium.PdfDocument(BASE / "pdf" / name)
    buf = io.BytesIO()
    doc[int(page_no) - 1].render(scale=100 / 72).to_pil().save(buf, format="PNG")
    doc.close()
    shown = sub[sub.page.astype(int) == page_no][["row_in_table", "date_raw", "vessel_raw", "vessel_type_raw",
                                                  "event_type_raw", "location_raw", "narrative_raw"]]
    sides += (f"<div><b>Update {number}, page {page_no}</b><br><img src='data:image/png;base64,"
              f"{base64.b64encode(buf.getvalue()).decode()}'></div><div>{table(shown)}</div>")


def row(*c):
    return "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"


ok, bad = "<span class='ok'>PASS</span>", "<span class='bad'>FAIL</span>"
mismatch = pp[pp.matches_stated_new == "NO"]
stated_ok = int((pp.matches_stated_new == "yes").sum())
stated_all = int(pp.matches_stated_new.isin(["yes", "NO"]).sum())
numbers = "".join(row(*r) for r in [
    ("PDFs processed", len(pp), "39 numbers, 080-118 (080, 081-118)", f"<span class='bad'>{len(missing)} missing</span>"),
    ("Missing updates", ", ".join(missing), "none", ""),
    ("Table rows written", len(rows), "-", ""),
    ("Incident rows: 080 full list / later tables", f"{n_full} / {n_since}", "-", "not de-duplicated"),
    ("Incident rows dated after 27 Nov", n_after, "-", "kept, marked"),
    ("Incident rows up to the freeze", usable, "about 150-250 unique expected", "before de-duplication"),
    ("Non-incident rows (continuation, NSTR)", len(rows) - len(inc), "-", "kept"),
    ("Indicator rows", len(ind), f"{len(pp) * 3}", f"{int((ind.found == 'no').sum())} sections not found")])
checks = "".join(row(*r) for r in [
    (1, "every PDF yields an incident table", ok if pp.rows_extracted.gt(0).all() else bad, f"{int(pp.rows_extracted.gt(0).sum())} of {len(pp)}"),
    (2, "cover number matches file number", ok if (man.cover_number == man.update_no).all() else bad, f"{len(man)} PDFs"),
    (3, "incident rows = stated new incidents", ok if mismatch.empty else bad,
     f"{stated_ok} of {stated_all} PDFs that state a number; differ: " + (", ".join(
         f"{r.update_no} ({r.incident_rows} vs {r.stated_new})" for r in mismatch.itertuples()) or "none")),
    (4, "running totals fully explained", bad, f"{lost} unexplained across gaps; {negative} at 094"),
    (5, "080 list rows = stated total", bad, f"{n_full} rows vs 80; carried to CP1-C3 (C-ROWS)"),
    (6, "every incident row has a readable date", ok if (inc.incident_date_check != "").all() else bad, f"{len(inc)} rows"),
    (7, "UKMTO references 105 onward all present in later tables", bad if absent else ok,
     f"{len(absent)} not seen: {', '.join(map(str, absent))}. A reference may not be a counted vessel incident.")])

profile = pd.DataFrame([{"column": c, "dtype": "text", "% blank": round(100 * (rows[c] == "").mean(), 1),
                         "distinct": rows[c].nunique(),
                         "min": rows.loc[rows[c] != "", c].min() if c in ("update_no", "incident_date_check") else "",
                         "max": rows.loc[rows[c] != "", c].max() if c in ("update_no", "incident_date_check") else "",
                         "top values": "; ".join(f"{k!r} ({v})" for k, v in rows[c].value_counts().head(4).items())
                         if c in ("event_type_raw", "vessel_type_raw", "table_type", "row_type", "after_freeze") else ""}
                        for c in rows.columns])


def question(n, text, options, suggestion):
    return (f'<div class="q"><b>Q-C-{n}: {text}</b><br>' + "".join(o + "<br>" for o in options)
            + f"<i>Agent's suggestion (NOT applied): {suggestion}</i><br>Status: <b>WAITING</b></div>")


questions = question(
    7, f"{len(missing)} updates are missing ({', '.join(missing)}). About {lost} counted incidents are not captured. What now?",
    ["<b>Option A:</b> a person expands 2026 on the UKMTO advisories page and downloads any of these that exist; I re-run "
     "C08-C10. A saved X post gives a link for 082: <code>https://www.ukmto.org/-/media/ukmto/products/update-082-jmic-advisory-note-09-august.pdf</code> (not opened).",
     f"<b>Option B:</b> proceed without them and state the gap. {usable} incident rows up to the freeze, before de-duplication.",
     "<b>Option C:</b> additionally look for the missing incidents in JMIC monthly reports, if later ones can be saved. "
     "April's list had no location or narrative."],
    f"A, because the gaps are concentrated (largest: updates 109-111) and the files may exist under other names.") + question(
    8, "Accept the raw extraction as the input for C3?",
    [f"<b>Option A:</b> yes, as written: {len(rows)} rows, continuation and NSTR rows kept separate; joining split text "
     "and handling NSTR rows become P2 cleaning rules.",
     "<b>Option B:</b> join continuation text to the row above now, in interim. Rows affected: "
     f"{int((rows.row_type == 'continuation').sum())}.",
     "<b>Option C:</b> reject and name what must be re-extracted."],
    "A, because C2 is meant to be exact text with no fixing.")

problems = "".join(f"<li>{p}</li>" for p in [
    f"Missing PDFs: {', '.join(missing)}. 110 had a link in index.csv but no file was found; the rest had no PDF link.",
    "One row of the 080 list (SAFESEA VISHNU, page 12) was lost by table extraction and recovered by cropping columns.",
    "Rows split over a page break appear as a separate continuation row; the narrative of the row above is incomplete until joined.",
    "Updates 091 and 100 contain an 'NSTR' row instead of an incident.",
    "Update 094 lists rows although it states NIL new incidents; its text mentions U.S. strikes on Iran-linked tankers separately.",
    "Updates 096-099 and 101-104 do not state a 'since the last report' number in a form read here.",
    "Update 105: a search result had labelled a copy DRAFT; I did not check which version this file is.",
    "The same incident may appear in more than one table; nothing is de-duplicated (C3).",
    "The 'except ...' part of the download message was blank, so I do not know which downloads failed or why.",
    "The saved advisories page shows only year counts (2026: 135 reports), so the index is still not verified against it."])

files = ""
for p in [INT / "incidents_extracted_raw.csv", INT / "indicators_raw.csv", INT / "c2_per_pdf.csv", INT / "c2_manifest.csv"]:
    files += row(p.relative_to(ROOT).as_posix(), len(pd.read_csv(p)), hashlib.sha256(p.read_bytes()).hexdigest()[:12])
files += "".join(row("data/raw/jmic_ukmto/pdf/" + r.file, f"{r.pages} pages", r.sha256[:12]) for r in man.itertuples())

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
page = re.sub(r'<div class="q">.*?</div>', lambda m: questions, page, flags=re.S)
values = {
    "CP_ID": "CP1-C2", "TITLE": "JMIC download and raw extraction", "LANE": "C", "MODEL": "Claude Sonnet 5.5",
    "UTC_TIME": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "SCRIPTS": "scripts/C08_copy_c2_pdfs.py, C09_extract_incidents.py, C10_checkpoint_C2.py", "REVIEWER": "Saneha",
    "WHAT_I_DID": "".join(f"<li>{t}</li>" for t in [
        f"Copied {len(pp)} user-downloaded PDFs into data/raw/jmic_ukmto/pdf/; originals left.",
        "Extracted the full list from Update 080 and the 'since last report' table from every later update.",
        "Extracted section 4A and 4C text into indicators_raw.csv.",
        "Marked rows dated after 27 Nov; nothing removed, merged or corrected."]),
    "KEY_NUMBERS_ROWS": numbers, "CHECK_ROWS": checks, "FIGURES": figures,
    "HEAD_TABLE": table(rows.head(10)), "TAIL_TABLE": table(rows.tail(10)), "PROFILE_TABLE": table(profile),
    "PDF_SIDE_BY_SIDE": sides, "PROBLEMS": problems,
    "NEXT_STEPS": "".join(f"<li>{t}</li>" for t in [
        "Log your answers.", "If Q-C-7 A: add the new PDFs and re-run.",
        "C3: propose a de-duplication key (not applied), including the carried row-count mismatches."]),
    "FILES_ROWS": files,
}
for key, value in values.items():
    page = page.replace("{{" + key + "}}", str(value))
OUT.write_text(page, encoding="utf-8")
stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C10_checkpoint_C2.py | C2 interim files | reports/checkpoints/CP1-C2.html | {len(rows)} -> {len(rows)} "
            "| Stopped: Q-C-7, Q-C-8 waiting. |\n")
print(pp[["update_no", "incident_rows", "other_rows", "stated_new", "matches_stated_new", "stated_total", "unexplained"]].to_string(index=False))
print(gaps.to_string(index=False))
print("full", n_full, "since", n_since, "after", n_after, "usable", usable, "lost", lost, negative)
print("absent refs", absent, "picks", picks, "ind not found", int((ind.found == "no").sum()), "bad dates", int((inc.incident_date_check == "").sum()))
