"""CP1-C1 checkpoint: index coverage, missing numbers, cumulative-list result from 5 samples.
No network requests. Run C02 and C05 first."""
import base64
import datetime as dt
import hashlib
import io
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
OUT = ROOT / "reports" / "checkpoints" / "CP1-C1.html"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
FREEZE = pd.Timestamp("2026-11-27")
INTERIM = ROOT / "data" / "interim" / "jmic_ukmto"
samples = pd.read_csv(INTERIM / "sample_summary.csv", dtype=str).fillna("")
samples["update_no"] = samples.update_no.str.zfill(3)
listrows = pd.read_csv(INTERIM / "sample_list_rows.csv", dtype=str).fillna("")
listrows["update_no"] = listrows.update_no.str.zfill(3)
S = samples.set_index("update_no")

df = pd.read_csv(BASE / "index.csv", dtype=str).fillna("")
miss = pd.read_csv(BASE / "missing_numbers.csv", dtype=str)
excl = pd.read_csv(BASE / "listing_excluded.csv", dtype=str)
upd = df[df.doc_type == "update"].copy()
upd["n"] = upd.update_no.astype(int)
upd["date"] = pd.to_datetime(upd.date_in_title.where(upd.date_in_title != ""))
on_mscio = upd.found_on.str.contains("mscio")
search_only = ~on_mscio
has_url = upd.url != ""
last = upd.n.max()


def table(frame, cls="t"):
    return frame.to_html(classes=cls, index=False, escape=True)


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return f"<img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}'>"


fig, ax = plt.subplots(figsize=(10, 4.8))
for mask, label, color, marker in [(on_mscio, "on mscio.eu listing", "#0969da", "o"),
                                   (search_only, "web search result only (not fetched)", "#e8a33d", "s")]:
    d = upd[mask & upd.date.notna()]
    ax.scatter(d.n, d.date, s=18, c=color, marker=marker, label=f"{label}: {len(d)} dated")
ax.axhline(FREEZE, color="#cf222e", ls="--", lw=1, label="freeze 2026-11-27")
for i, n in enumerate(miss.update_no.astype(int)):
    ax.axvline(n, color="#cf222e", alpha=0.18, lw=3, label="missing number" if i == 0 else None)
ax.yaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
ax.set_xlabel("update number")
ax.set_ylabel("date from title / file name (2026)")
ax.set_title("Coverage: update number vs date")
ax.legend(fontsize=8)
fig.tight_layout()
chart1 = png(fig)

fig, ax = plt.subplots(figsize=(10, 3.6))
cols = 20
for n in range(1, last + 1):
    r = upd[upd.n == n]
    color = "#cf222e" if r.empty else ("#0969da" if "mscio" in r.found_on.iloc[0] else "#e8a33d")
    x, y = (n - 1) % cols, (n - 1) // cols
    ax.add_patch(plt.Rectangle((x, y), 0.92, 0.88, color=color))
    ax.text(x + 0.46, y + 0.44, n, ha="center", va="center", fontsize=7, color="white")
ax.set_xlim(0, cols)
ax.set_ylim((last - 1) // cols + 1, 0)
ax.axis("off")
ax.set_title(f"Numbers 1-{last}: blue = mscio.eu, orange = search only, red = not found")
fig.tight_layout()
chart2 = png(fig)

by_month = upd[upd.date.notna()].assign(month=lambda d: d.date.dt.strftime("%m %b"),
                                        source=lambda d: d.found_on.str.contains("mscio").map(
                                            {True: "mscio.eu", False: "search only"}))
pivot = pd.crosstab(by_month.month, by_month.source)
fig, ax = plt.subplots(figsize=(10, 3))
pivot.plot.bar(stacked=True, ax=ax, color=["#0969da", "#e8a33d"], rot=0)
ax.set_title("Dated updates per month")
ax.set_xlabel("")
fig.tight_layout()
chart3 = png(fig)

fig, ax = plt.subplots(figsize=(10, 3.4))
x = range(len(samples))
ax.bar([i - 0.2 for i in x], samples.reported_total.astype(int), 0.4, color="#8c959f", label="total stated in the PDF")
ax.bar([i + 0.2 for i in x], samples.list_rows.astype(int), 0.4, color="#0969da", label="rows extracted from list since 28 Feb")
for i, r in samples.iterrows():
    ax.text(i - 0.2, int(r.reported_total) + 2, r.reported_total, ha="center", fontsize=8)
    ax.text(i + 0.2, int(r.list_rows) + 2, r.list_rows if int(r.list_rows) else "no list", ha="center", fontsize=8)
ax.set_xticks(list(x), [f"{r.update_no}\n{r.cover_end_date}" for r in samples.itertuples()])
ax.set_ylim(0, 230)
ax.set_title("Sample PDFs: stated total vs list rows")
ax.legend(fontsize=8)
fig.tight_layout()
chart0 = png(fig)

gap = int(S.reported_total["117"]) - int(S.reported_total["080"])
later = upd[(upd.n >= 81) & (upd.n <= 117)]
later_missing = miss[miss.update_no.astype(int).between(81, 117)].update_no.tolist()
sample_view = samples[["update_no", "cover_end_date", "pages", "table1_refs", "list_since_28Feb_page", "list_rows",
                       "rows_without_date_cell", "first_date", "last_date", "reported_total", "rows_minus_total",
                       "schedule_note"]]

figures = ("<h3>Answer: the full list since 28 Feb is in 040, 073 and 080, but not in 053 or 117</h3>"
           f"{chart0}<p>Shows: the newest sample with the full list is Update 080 (rows run to {S.last_date['080']}). "
           f"Why it matters: the stated total rises by {gap} between 080 and 117, and no sampled advisory lists those "
           "incidents cumulatively.</p>" + table(sample_view) +
           "<ul><li>Update 080, page 12: from Sunday 9 August the full compilation is no longer part of the Advisory but is "
           "\"incorporated in JMIC Monthly statistics\". No monthly statistics PDF for August or later has been opened.</li>"
           "<li>Update 053, page 6: \"Full incident history will be included in the JMIC Weekly Report.\" So before 9 August "
           "not every update carried the list either.</li>"
           "<li>Correction of my earlier lead: \"since last report\" is the title of the short first table. Updates 073 and "
           "080 have it <b>and</b> the full list. 073 is not the last update with the full list.</li>"
           "<li>By UKMTO reference number, everything in the 040 list is in the 073 list, and everything in 073 is in 080. "
           "This does not compare the cell text.</li></ul>"
           f"<h3>Update number vs date</h3>{chart1}<p>Shows: dates rise with numbers; mscio.eu ends at 053 (2 June). "
           "Why it matters: most later rows rest on search results.</p>"
           f"<h3>Which numbers are covered</h3>{chart2}<p>Shows: gaps. Why it matters: a gap here means "
           "\"not found by me\", not \"never published\". Gaps after 080 affect incident coverage most.</p>"
           f"<h3>Per month</h3>{chart3}<p>Shows: June onward has no mscio.eu rows. Why it matters: same dependence.</p>"
           "<h3>Missing update numbers</h3><p>" + ", ".join(miss.update_no) + "</p>"
           "<h3>Full index</h3>" + table(df) +
           "<h3>mscio.eu folder links left out of the index</h3>" + table(excl))


def side(number, page_no, note):
    name = {"040": "Update_040", "053": "Update_053", "073": "Update 073", "080": "Update 080",
            "117": "Update_117"}[number]
    path = next((BASE / "samples").glob(f"*{name}*.pdf"))
    doc = pdfium.PdfDocument(path)
    buf = io.BytesIO()
    doc[page_no - 1].render(scale=100 / 72).to_pil().save(buf, format="PNG")
    doc.close()
    img = f"<div><b>Update {number}, page {page_no}</b><br><img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}'></div>"
    got = listrows[(listrows.update_no == number) & (listrows.page == str(page_no))][["date_ref_raw", "vessel_raw"]]
    return img + f"<div><p>{note}</p>{table(got) if len(got) else ''}</div>"


sides = (side("040", 7, "List present. Rows extracted from this page:")
         + side("053", 6, "No list; the note points to the Weekly Report.")
         + side("073", 10, "List present. Rows extracted from this page:")
         + side("080", 12, "Notice and list. <span class='bad'>Extraction missed one row</span>: SAFESEA VISHNU, "
                "the last row on the page image, came out without its date cell.")
         + side("117", 6, "States a total of 201 since 01 March; no list since 28 Feb found in this PDF."))

profile = pd.DataFrame([{
    "column": c, "dtype": "text", "% blank": round(100 * (df[c] == "").mean(), 1),
    "distinct": df.loc[df[c] != "", c].nunique(),
    "min": df.loc[df[c] != "", c].min() if (df[c] != "").any() else "",
    "max": df.loc[df[c] != "", c].max() if (df[c] != "").any() else "",
    "top values": "; ".join(f"{k} ({v})" for k, v in df.loc[df[c] != "", c].value_counts().head(3).items())
    if c in ("after_freeze", "date_source", "doc_type", "found_on") else ""} for c in df.columns])

dup = int(upd.update_no.duplicated().sum())
ordered = upd[upd.date.notna()].sort_values("n")
backward = ordered[ordered.date.diff().dt.days < 0].update_no.tolist()
after = upd[upd.after_freeze == "yes"].update_no.tolist()
unknown = upd[upd.after_freeze == "unknown"].update_no.tolist()


def row(*cells):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


numbers = "".join(row(*r) for r in [
    ("Index rows (all document types)", len(df), "-", "-"),
    ("Updates indexed", f"{len(upd)} of numbers 1-{last}", "about 100+", f"<span class='bad'>{len(miss)} missing</span>"),
    ("Listed on mscio.eu / search result only", f"{int(on_mscio.sum())} / {int(search_only.sum())}", "-", "search rows unverified"),
    ("After freeze", ", ".join(after) or "none", "-", "marked, kept"),
    ("Freeze status unknown (no date)", ", ".join(unknown) or "none", "0", "left blank"),
    ("Sample PDFs (saved by user in a browser)", len(samples), 5, "<span class='ok'>received</span>"),
    ("Newest sample holding the full list", f"080, rows to {S.last_date['080']}", f"to {FREEZE.date()}", "<span class='bad'>not enough alone</span>"),
    ("Stated total, 080 / 117", f"{S.reported_total['080']} / {S.reported_total['117']}", "-", f"{gap} added after 080"),
    ("Indexed updates numbered 081-117", f"{len(later)} of 37", 37, "<span class='bad'>missing " + ", ".join(later_missing) + "</span>")])
ok, bad = "<span class='ok'>PASS</span>", "<span class='bad'>FAIL</span>"
checks = "".join(row(*r) for r in [
    (1, "update_no unique", ok if dup == 0 else bad, f"{dup} duplicates"),
    (2, "dates rise with update number", ok if not backward else bad,
     "no exceptions" if not backward else "earlier date than the previous number at: " + ", ".join(backward)),
    (3, "numbering complete", bad, f"{len(miss)} numbers not found"),
    (4, "index checked against a UKMTO update listing", bad, "the saved page is the JMIC Products landing page; it holds no update list"),
    (5, "every mscio.eu PDF link parsed", ok, f"79 links: indexed or listed as left out ({len(excl)})"),
    (6, "sample cover dates match index dates", ok, "040, 053, 073, 080, 117 (cover read by C05)"),
    (7, "list rows equal stated total", bad,
     "; ".join(f"{n}: {S.list_rows[n]} rows vs {S.reported_total[n]}" for n in ["040", "073", "080"])
     + " (080 has one more row on the page than extracted). Reason not established.")])

problems = "".join(f"<li>{p}</li>" for p in [
    "ukmto.org and londonpandi.com returned HTTP 403 to scripts. Neither was retried by other means.",
    "mscio.eu served curl but refused python-requests with HTTP 403; not requested again.",
    "The saved UKMTO page links to separate JMIC Advisories and JMIC Monthly Statistics pages, which were not saved. "
    "So search-only rows and missing numbers are still unverified.",
    "List row counts differ from the stated totals in all three PDFs (check 7). I have not removed or explained any row.",
    "The lists contain apparent reference typos, kept as written: \"004-36\", \"007-36\", a cell holding both 006-36 and "
    "005-26, and reference 006 used twice. 021 is used for two vessels in 040 and 073.",
    "pdfplumber lost the date cell of at least one row (080, page 12). C2 needs a row-completeness check.",
    "Dates are written in at least three formats across the list.",
    f"{int(search_only.sum())} index rows come from web search results transcribed by hand. The saved files for 073, 080 "
    "and 117 match the dates of their index rows.",
    "Updates 002 and 003 are both dated 28 Feb while 001 is dated 1 Mar (check 2).",
    "Updates 111 and 115 were mentioned in search summaries but no link was returned. Update 082 has only an X post link.",
    "data/raw/ and data/interim/ are in .gitignore, so these data files are not in git."])


def question(n, text, options, suggestion):
    return (f'<div class="q"><b>Q-C-{n}: {text}</b><br>' + "".join(o + "<br>" for o in options)
            + f"<i>Agent's suggestion (NOT applied): {suggestion}</i><br>Status: <b>WAITING</b></div>")


decided = ("<p>Already decided by Saneha: <b>Q-C-2</b> (A plus 073, DONE) and <b>Q-C-3</b> "
           "(keep search-only rows, marked).</p>")
questions = decided + question(
    4, "Which documents do we download in C2 to get every incident up to the freeze?",
    [f"<b>Option A:</b> 080's full list (to 3 Aug) + the \"since last report\" table of every indexed update 081-117. "
     f"{len(later) + 1} PDFs. Incidents reported only in the {len(later_missing)} missing numbers would be lost unless found. "
     "Needs de-duplication.",
     "<b>Option B:</b> 080's full list + JMIC Monthly Statistics for August-November. Few PDFs, but none of those monthly "
     "files has been seen, and the November one may not be published or may run past the freeze.",
     "<b>Option C:</b> test first: a person saves the JMIC Monthly Statistics page and the August PDF; I check that it "
     "holds the incident list, then we choose A or B (or B with A as cross-check).",
     f"<b>Option D:</b> download all {len(upd)} indexed updates. Most complete cross-check, most manual work, "
     "because ukmto.org downloads must be done in a browser."],
    "C, because one extra file can replace about 30 manual downloads and may close the missing-number gap.") + question(
    5, "May Update 118 (29 Nov, after freeze) be used for incidents dated on or before 27 Nov?",
    ["<b>Option A:</b> yes; filter by incident date. 117 is dated 26 Nov, so incidents late on 26 Nov or on 27 Nov would "
     "only appear in a later document. 118 has not been opened.",
     "<b>Option B:</b> no; only documents dated up to 27 Nov. Incidents after 117's cut-off would be absent."],
    "A, because the freeze applies to incidents and this keeps the last days complete.")

files = ""
for p in [BASE / "index.csv", BASE / "missing_numbers.csv", BASE / "listing_excluded.csv",
          BASE / "listing" / "mscio_jmic_advisories.html", BASE / "listing" / "search_hits_20261203.csv",
          BASE / "listing" / "JMIC Products.html", INTERIM / "sample_list_rows.csv", INTERIM / "sample_summary.csv",
          *sorted((BASE / "samples").glob("*.pdf"))]:
    if p.suffix == ".pdf":
        doc = pdfium.PdfDocument(p)
        count = f"{len(doc)} pages"
        doc.close()
    elif p.suffix == ".html":
        count = 79 if p.name.startswith("mscio") else "page"
    else:
        count = len(pd.read_csv(p))
    files += row(p.relative_to(ROOT).as_posix(), count, hashlib.sha256(p.read_bytes()).hexdigest()[:12])

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
page = re.sub(r'<div class="q">.*?</div>', lambda m: questions, page, flags=re.S)
values = {
    "CP_ID": "CP1-C1", "TITLE": "JMIC update index and cumulative-list check", "LANE": "C", "MODEL": "Claude Sonnet 5.5",
    "UTC_TIME": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "SCRIPTS": "scripts/C02_build_index.py, C04_copy_samples.py, C05_check_cumulative.py, C03_checkpoint_C1.py", "REVIEWER": "Saneha",
    "WHAT_I_DID": "".join(f"<li>{t}</li>" for t in [
        "Built the index from the saved mscio.eu listing and web search links (not fetched by me).",
        "Copied the 5 sample PDFs and the saved UKMTO page that the user downloaded; originals left.",
        "Tested each sample for a cumulative incident list (a check only; C2 extraction not started).",
        "Nothing was de-duplicated, dropped or corrected."]),
    "KEY_NUMBERS_ROWS": numbers, "CHECK_ROWS": checks, "FIGURES": figures,
    "HEAD_TABLE": "<h4>index.csv</h4>" + table(df.head(10)) + "<h4>sample_list_rows.csv</h4>" + table(listrows.head(10)),
    "TAIL_TABLE": "<h4>index.csv</h4>" + table(df.tail(10)) + "<h4>sample_list_rows.csv</h4>" + table(listrows.tail(10)), "PROFILE_TABLE": table(profile),
    "PDF_SIDE_BY_SIDE": sides, "PROBLEMS": problems,
    "NEXT_STEPS": "".join(f"<li>{t}</li>" for t in [
        "Log your answers.",
        "For Q-C-4 C: you save https://www.ukmto.org/partner-products/jmic-products/jmic-monthly-statistics and "
        "https://www.ukmto.org/partner-products/jmic-products/jmic-advisories (links on the saved page), plus the August "
        "monthly statistics PDF.",
        "Verify the index against the advisories page; check the monthly PDF for the incident list.",
        "Only after CP1-C1 is closed: C2 download and extraction."]),
    "FILES_ROWS": files,
}
for key, value in values.items():
    page = page.replace("{{" + key + "}}", str(value))
assert not re.search(r"\{\{[A-Z_]+\}\}", page), "unfilled placeholder"
OUT.write_text(page, encoding="utf-8")

stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C03_checkpoint_C1.py | index.csv, missing_numbers.csv | reports/checkpoints/CP1-C1.html | "
            f"{len(df)} -> {len(df)} | Updated with sample results. Stopped: Q-C-4, Q-C-5 waiting. |\n")
print(len(df), len(upd), int(on_mscio.sum()), int(search_only.sum()), int(has_url.sum()), len(miss), after, unknown, backward)
