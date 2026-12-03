"""D1: write the candidate-source table, the figures seen, the charts and CP1-D1.html.

Numbers in FIGURES are copied as written in the source; no unit conversion, no calculation.
"""
import base64
import datetime as dt
import html
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pypdfium2 as pdfium
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

from D_common import INTERIM, RAW, ROOT, SAMPLES, log, sha256

KPT = "https://kpt.gov.pk"
PQA = "https://www.pqa.gov.pk"
PBS = "https://www.pbs.gov.pk"
PBSUP = PBS + "/wp-content/uploads/2020/07"
NL = KPT + "/uploads/NewsLetters/apr-jun%202026_effcf56d.pdf"
YB = "https://moma.gov.pk/SiteImage/Misc/files/YEAR%20BOOK%202024-2025.pdf"
PERF = KPT + "/pages/114/KPT-Performance-Report-(March-2025-to-March-2026)"
STATS = KPT + "/pages/21/port-statistics"
TON = KPT + "/pages/86/tonnage-report"
PQAPERF = PQA + "/en/port-operations/port-performance"
PQADAILY = PQA + "/en/documents/album/daily-shipping-and-cargo-handling-reports"
PBSLIST = PBS + "/external-trade-statistics/"
BR_APR = "https://www.brecorder.com/news/40418919"
PR_APR = "https://profit.pakistantoday.com.pk/2026/04/30/karachi-port-handles-record-111300-teus-amid-middle-east-crisis/"
BR_JUN = "https://www.brecorder.com/news/40426332/karachi-port-sets-national-record-with-265mn-teus-handled-in-fiscal-year"
DT_JUN = "https://dailytimes.com.pk/1510713/karachi-port-sets-national-record-with-2-65m-teus-handled-in-fiscal-year/"
APP_JUN = "https://www.app.com.pk/national/karachi-port-sets-record-by-handling-over-2-65-million-containers-in-fy-2025-26/"
PR_PQA = "https://profit.pakistantoday.com.pk/2026/03/31/port-qasim-cargo-rises-8-2-to-36-5-million-tonnes-despite-fewer-ships/"
TR_PQA = "https://tribune.com.pk/story/2600213/port-qasim-cargo-rises-82-despite-fewer-ships"
BR_FY = "https://www.brecorder.com/news/40432804/kpt-handles-5544mt-of-cargo-in-fy26"
MG = "https://www.maritimegateway.com/karachi-port-handles-14-52-million-tonnes-as-imports-lead-cargo-flows/"
BR_DAY = "https://www.brecorder.com/news/40446748/kpt-handles-118104-mt-of-cargo"
APP_POL = "https://www.app.com.pk/business/pol-imports-rise-9-34-to-us-5-63-bln-in-july-october/"
NAT_POL = "https://www.nation.com.pk/20-Aug-2026/imports-petroleum-group-5-19pc-dollar-1-27b-july"

# id, metric group, entity, metric, period covered, granularity, format, url, class, verified, freeze, optional, notes
C = [
 ("K1", "Vessel calls", "KPT", "vessel calls by ship type", "FY 2025-26", "annual", "PDF (newsletter Vol 56)", NL, "official", "sample opened", "within", "", "p.5. No monthly table found in the keyword-matched pages."),
 ("K2", "Vessel calls", "KPT", "vessels handled", "March 2025 - March 2026", "one 12/13-month total", "HTML", PERF, "official", "page opened", "within", "", "Page says 'last 12 months' under a March-to-March title."),
 ("K3", "Vessel calls", "KPT", "ship report (content unknown)", "unknown", "unknown", "'Download file' link (http, port 90)", "http://antares.kpt.gov.pk:90/dev60cgi/rwcgi60.exe?shipcargo", "official", "NOT opened", "unknown", "", "Linked from " + KPT + "/pages/77/teus-handling and /78/daily-tonnage. Plain http."),
 ("K4", "Vessel calls", "KPT", "daily arrivals / sailings board", "current day", "daily snapshot", "HTML", KPT + "/shipping/daily-board", "official", "page fetched, not analysed", "after freeze", "", "Snapshot of the day fetched (3 Dec 2026); history not seen."),
 ("K5", "Cargo tonnes", "KPT", "cargo import/export, dry/liquid; TEUs", "user-chosen date range", "any range (query form)", "HTML query", TON, "official", "default window opened; April 2026 query FAILED twice", "straddles freeze", "", "April query answered HTTP 200 with 'Shipping Information Data is updating!' both times. Best candidate for monthly values; not proven."),
 ("K6", "Cargo tonnes", "KPT", "total cargo, imports, exports; TEUs", "FY 2021-22 to FY 2025-26 (total cargo)", "annual", "HTML", STATS, "official", "page opened", "within", "partly (pre-2024)", "FY2025-26 split into imports/exports."),
 ("K7", "Cargo tonnes", "KPT", "cargo, TEUs, terminal split", "March 2025 - March 2026", "one total", "HTML", PERF, "official", "page opened", "within", "", ""),
 ("K8", "Cargo tonnes", "KPT", "cargo by type, TEUs, vessels", "FY 2025-26; other quarterly issues listed 2020, 2024-2026", "quarterly newsletter / annual figures", "PDF", KPT + "/newsletters/", "official", "one issue opened (Apr-Jun 2026)", "within", "partly (2020)", "Other issues not opened."),
 ("M1", "Cargo tonnes", "KPT", "cargo import/export by type; TEUs by terminal", "FY 2023-24 and FY 2024-25", "annual", "PDF (MoMA Year Book, 6319710 bytes)", YB, "official", "sample opened (p.41)", "within", "partly (FY 2023-24 starts Jul 2023)", "Totals differ slightly from the KPT website."),
 ("K9", "Cargo tonnes", "KPT", "daily cargo and vessels (press quoting KPT)", "single days", "daily", "HTML", BR_DAY, "press", "page opened", "within", "", "Daily only; month totals would need every day."),
 ("K10", "Cargo tonnes", "KPT", "cargo and TEUs, rolling window", "7 August - 7 November 2026", "3-month window", "HTML", MG, "press", "page opened", "within", "", "Secondary report of a KPT snapshot."),
 ("K11", "Cargo tonnes", "KPT", "FY review released by KPT", "FY 2025-26 vs FY 2024-25", "annual", "HTML", BR_FY, "press", "page opened", "within", "", ""),
 ("Q1", "Vessel calls", "PQA", "no. of ships by terminal; cargo ('000 t); QICT TEUs", "FY 2021-22 to FY 2025-26", "annual", "HTML table", PQAPERF, "official", "page opened", "within", "partly (pre-2024)", "Same page serves cargo tonnes and TEU."),
 ("Q2", "Vessel calls", "PQA", "daily shipping and cargo handling statement", "listing shows up to 03-DEC-2026; search shows 2025 files; start not checked", "daily", "PDF per day", PQADAILY, "official", "listing only", "mixed (files after 27 Nov exist)", "", "D2b NOT approved (D-04). No file opened."),
 ("Q3", "Vessel calls", "PQA", "berth-wise cargo handling", "current", "snapshot", "HTML", PQA + "/pqa/portoperation/BerthWiseCargoHandling", "official", "page opened", "after freeze", "", "Current berths only."),
 ("Q4", "Vessel calls", "PQA", "ships and cargo, July-March, plus one month comparison", "Jul-Mar FY 2025-26", "cumulative; months of the comparison not named", "HTML", PR_PQA, "press", "page opened", "within", "", "Also " + TR_PQA),
 ("M2", "Cargo tonnes", "PQA", "cargo, containers, vessel callings by type", "FY 2024-25 (with prior-year comparisons)", "annual", "PDF (MoMA Year Book)", YB, "official", "sample opened (pp.71-80)", "within", "", "Container vessels: 544 in text, 546 in pie chart."),
 ("B1", "Petroleum imports", "PBS", "imports detail, monthly (petroleum rows NOT yet verified)", "Import_ links Jan 2024 - Oct 2026 except Nov 2024 and May 2025; 2023 also listed", "monthly", "PDF (2024, some 2025) / XLSX", PBSLIST, "official", "listing only", "within", "partly (2023)", "See data/interim/D/pbs_import_file_links.csv. Import_October-2026.xlsx is 44490 bytes."),
 ("B2", "Petroleum imports", "PBS", "revised summary (total trade only)", "October 2026", "monthly", "XLSX", PBSUP + "/Revised_Summary_October-2026.xlsx", "official", "sample opened", "within", "", "No 'petroleum group' row: not enough on its own."),
 ("B3", "Petroleum imports", "PBS", "release statement (content unverified)", "monthly", "monthly", "PDF", PBSUP + "/Release_Statement_October-2026.pdf", "official", "NOT opened (HEAD 230212 bytes)", "within", "", ""),
 ("B4", "Petroleum imports", "PBS", "monthly summary (content unverified)", "November 2026", "monthly", "XLSX", PBSUP + "/Summary_November2026.xlsx", "official", "NOT opened (HEAD 18732 bytes)", "straddles freeze", "", "Linked from the Nov 2026 summary page."),
 ("B5", "Petroleum imports", "PBS", "petroleum group value (press quoting PBS)", "Jul-Oct 2026-27; July 2026", "cumulative / monthly", "HTML", APP_POL, "semi-official (APP)", "page opened", "within", "", "July 2026: " + NAT_POL),
 ("T1", "TEU (optional)", "KPT", "TEU handling report (content unknown)", "unknown", "unknown", "'Download file' link (http, port 90)", "http://antares.kpt.gov.pk:90/dev60cgi/rwcgi60.exe?tues", "official", "NOT opened", "unknown", "yes", "Linked from " + KPT + "/pages/77/teus-handling"),
 ("T2", "TEU (optional)", "KPT", "April 2026 record (month named)", "April 2026", "monthly, one value", "HTML", BR_JUN, "press", "page opened", "within", "yes", "Published 19 June 2026. Same sentence in " + DT_JUN),
 ("T3", "TEU (optional)", "KPT", "record month (month NOT named in text)", "'a single month', published 30 April 2026", "one value", "HTML", BR_APR, "press", "page opened", "within", "yes", "Also " + PR_APR),
 ("G1", "Gwadar (optional)", "Gwadar", "authority website", "-", "-", "HTML", "https://www.gwadarport.gov.pk/", "official", "FAILED twice: SSL hostname mismatch", "unknown", "yes", "Certificate not valid for www.gwadarport.gov.pk. Not bypassed."),
 ("G2", "Gwadar (optional)", "Gwadar", "single ship calls (press)", "scattered dates 2026", "event", "HTML", "https://profit.pakistantoday.com.pk/2026/07/20/gwadar-port-handles-53064-tonne-steel-cargo-despite-regional-maritime-tensions", "press", "search result only", "within", "yes", "No totals found."),
]
COLS = ["id", "metric_group", "entity", "metric", "period_covered", "granularity", "format", "url", "source_class", "verified", "freeze_status", "optional", "notes"]

# entity, metric, unit, period as written, value as written, id, url, location, freeze, quote (press, under 15 words)
F = []
def f(e, m, u, p, v, s, url, where, fz="within", quote=""):
    F.append((e, m, u, p, v, s, url, where, fz, quote))
f("KPT","total cargo","M tons","FY 2025-26","55.438","K6",STATS,"headline tile")
f("KPT","containers","M TEUs","FY 2025-26","2.749","K6",STATS,"headline tile")
f("KPT","imports","M tons","FY 2025-26","35.908","K6",STATS,"headline tile")
f("KPT","exports","M tons","FY 2025-26","19.531","K6",STATS,"headline tile")
for y, v in zip(["2021-22","2022-23","2023-24","2024-25","2025-26"], ["51.709","41.851","51.654","53.951","55.438"]):
    f("KPT","total cargo","Million Tonnes",y,v,"K6",STATS,"Total Cargo, 5 Years")
for m, u, v in [("total imports cargo","Million Tons","10.135"),("total exports cargo","Million Tons","5.534"),("total imports & exports","Million Tons","15.669"),("TEUs imports","TEU(s) in Millions","0.385"),("TEUs exports","TEU(s) in Millions","0.375")]:
    f("KPT",m,u,"From : Sep-03-2026 to Dec-03-2026",v,"K5",TON,"default view",  "straddles freeze")
for m, u, v in [("cargo handled","million tons","59.466"),("containers","million TEUs","2.945"),("vessels handled","vessels","2,182"),("dry general cargo","million tons","35.911"),("dry bulk cargo","million tons","9.497"),("liquid bulk cargo","million tons","14.058"),("TEUs KGTL","million TEUs","0.478"),("TEUs KICT","million TEUs","0.735"),("TEUs SAPTL","million TEUs","1.726")]:
    f("KPT",m,u,"MARCH 2025 – MARCH 2026",v,"K7",PERF,"page body")
for m, u, v, w in [("cargo","million tonnes","55.438","p.4"),("containers","million TEUs","2.749","p.4"),("vessel calls","calls","2,115","p.5"),("container vessels","vessels","1,145","p.5"),("oil tankers","vessels","510","p.5"),("bulk carriers","vessels","244","p.5"),("general cargo vessels","vessels","173","p.5"),("miscellaneous vessels","vessels","43","p.5"),("TEUs KICT (text)","million TEUs","0.678","p.5 text"),("TEUs KICT (chart)","million TEUs","0.675","p.5 chart"),("TEUs SAPTL (text)","million TEUs","1.638","p.5 text"),("TEUs SAPTL (chart)","million TEUs","1.634","p.5 chart")]:
    f("KPT",m,u,"FY 2025–26",v,"K8",NL,w)
for p, tot, teu in [("2023-24","51.655","2.277"),("2024-25","53.954","2.651")]:
    f("KPT","grand total cargo","Million Tons",p+" (1 JULY – 30 JUN)",tot,"M1",YB,"PDF p.41")
    f("KPT","total TEUs","TEUs in Million",p+" (1 JULY – 30 JUN)",teu,"M1",YB,"PDF p.41")
for y, g, n, t in zip(["2021-22","2022-23","2023-24","2024-25","2025-26"],["55150","40375","44898","45305","47040"],["1691","1490","1535","1544","1488"],["1274","979","1058","1003","996"]):
    f("PQA","GRAND TOTAL cargo","000 Tonnes","FY "+y,g,"Q1",PQAPERF,"5-year table")
    f("PQA","TOTAL NO. OF SHIPS","ships","FY "+y,n,"Q1",PQAPERF,"5-year table")
    f("PQA","QICT TOTAL (IMP + EXP)","TEUS (as labelled)","FY "+y,t,"Q1",PQAPERF,"5-year table")
f("PQA","container vessels (text)","vessels","fiscal year 2024–25","544","M2",YB,"PDF p.73")
f("PQA","container vessels (pie)","vessels","fiscal year 2024–25","546","M2",YB,"PDF p.80")
f("PQA","cargo handled","million tonnes","July–March FY2025-26","36.548","Q4",PR_PQA,"article","within","total handling rising to 36.548 million tonnes")
f("PQA","ships handled","ships","July–March FY2025-26","1,161","Q4",PR_PQA,"article","within","vessel calls, which fell by 1.3% to 1,161 ships")
f("PQA","cargo, monthly (month not named)","million tonnes","'Monthly data'","3.629","Q4",PR_PQA,"article","within","cargo handling easing slightly to 3.629 million tonnes")
f("PQA","vessel calls, monthly (month not named)","calls","'Monthly data'","107","Q4",PR_PQA,"article","within","vessel calls declined to 107 from 122")
f("KPT","containers, record month","TEUs","'in a single month' (article of April 30, 2026)","111,300","T3",BR_APR,"article","within","set a new record by handling 111,300 twenty-foot equivalent units")
f("KPT","containers, record month","TEUs","'monthly' (article of April 30, 2026)","111,300","T3",PR_APR,"article","within","highest-ever monthly container handling, processing 111,300")
f("KPT","containers, record month","(TEUs)","'In April' (article of June 19, 2026)","111,300","T2",BR_JUN,"article","within","In April, the port set a new record by handling 111,300 (TEUs)")
f("KPT","containers, record month","(TEUs)","'In April' (June 2026 article)","111,300","T2",DT_JUN,"article","within","In April, the port set a new record by handling 111,300 (TEUs)")
f("KPT","containers, FY to date","million TEUs","this fiscal year (as of Jun 19)","more than 2.651","T2",APP_JUN,"article","within","handling more than 2.651 million twenty-foot equivalent units")
f("KPT","liquid bulk cargo","million tons","FY 2025-26","13.35","K11",BR_FY,"article","within","Liquid bulk cargo also expanded, up 7.93 percent to 13.35")
f("KPT","cargo","million tonnes","between 7 August and 7 November 2026","14.523","K10",MG,"article","within","Karachi Port handled 14.523 million tonnes of cargo")
f("KPT","cargo, one day","tonnes","report of October 30-31, 2026","118,104","K9",BR_DAY,"article headline","within","KPT handles 118,104 MT of cargo")
f("Pakistan","petroleum group imports","US$ million","July-October (2026-27)","5,630.718","B5",APP_POL,"article","within","recorded at US$ 5,630.718 million")
f("Pakistan","petroleum group imports","$ million","July 2026","1,276.732","B5",NAT_POL,"article","within","petroleum group during July 2026 were recorded at $1,276.732 million")
f("Pakistan","total imports","US$ million","October, 2026 (R)","7127","B2",PBSUP+"/Revised_Summary_October-2026.xlsx","sheet1 row 18")
FCOLS = ["entity","metric","unit","period_label_as_written","value_as_written","candidate_id","source_url","page_or_table","freeze_status","quote_under_15_words"]

cand = pd.DataFrame(C, columns=COLS)
figs = pd.DataFrame(F, columns=FCOLS)
too_long = figs[figs.quote_under_15_words.str.split().str.len() >= 15]
assert too_long.empty, too_long.quote_under_15_words.tolist()
INTERIM.mkdir(parents=True, exist_ok=True)
cand.to_csv(INTERIM / "D1_candidates.csv", index=False, encoding="utf-8")
figs.to_csv(INTERIM / "D1_figures_seen.csv", index=False, encoding="utf-8")

# ---------- coverage grid ----------
months = pd.period_range("2024-01", "2026-12", freq="M").astype(str).tolist()
def span(a, b):
    return [m for m in months if a <= m <= b]
links = pd.read_csv(INTERIM / "pbs_import_file_links.csv")
rows = ["KPT · vessel calls", "KPT · cargo tonnes", "KPT · TEU (optional)", "PQA · vessel calls", "PQA · cargo tonnes", "PQA · TEU (optional)", "PBS · petroleum imports", "Gwadar (optional)"]
grid = pd.DataFrame(0, index=rows, columns=months)
def paint(row, ms, level):
    for m in ms:
        grid.loc[row, m] = max(grid.loc[row, m], level)
paint(rows[0], span("2025-03", "2026-06"), 2)
for r in (rows[1], rows[2]):
    paint(r, span("2024-01", "2026-06"), 2)
paint(rows[1], span("2026-08", "2026-11"), 1)
paint(rows[2], ["2026-04"], 1)
paint(rows[2], span("2026-09", "2026-11"), 2)
paint(rows[1], span("2026-09", "2026-11"), 2)
for r in rows[3:6]:
    paint(r, span("2024-01", "2026-06"), 2)
paint(rows[6], [m for m in months if m in set(links.period)], 3)
paint(rows[6], ["2024-11", "2025-05", "2026-11"], 1)
grid.to_csv(INTERIM / "D1_coverage_grid.csv", encoding="utf-8")

def png(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return '<img src="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '">'

colors = ["#f0f0f0", "#f6c26b", "#7fb3d5", "#1b5e8c"]
labels = ["nothing found", "press only, or official file not checked", "official but only annual / multi-month totals", "official monthly file linked (content not verified)"]
fig, ax = plt.subplots(figsize=(13, 4.2))
ax.imshow(grid.values, cmap=ListedColormap(colors), norm=BoundaryNorm([-.5, .5, 1.5, 2.5, 3.5], 4), aspect="auto")
ax.set_yticks(range(len(rows)), rows)
ax.set_xticks(range(len(months)), months, rotation=90, fontsize=8)
ax.set_xticks([x - .5 for x in range(1, len(months))], minor=True)
ax.set_yticks([y - .5 for y in range(1, len(rows))], minor=True)
ax.grid(which="minor", color="white", linewidth=1.5)
ax.tick_params(which="minor", length=0)
ax.axvline(months.index("2026-11") + .5, color="red", linewidth=2)
ax.axvline(months.index("2026-02") - .5 + 27 / 28, color="black", linestyle="--", linewidth=1)
ax.set_title("Coverage found, entity × month (dashed: 28 Feb 2026; red: freeze, within November's last days)")
ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(colors, labels)], loc="upper center", bbox_to_anchor=(.5, -.2), ncol=2, frameon=False, fontsize=9)
fig1 = png(fig)

order = ["official", "semi-official (APP)", "press"]
ct = pd.crosstab(cand.metric_group, cand.source_class).reindex(columns=order, fill_value=0)
fig, ax = plt.subplots(figsize=(9, 3.2))
ct.plot.barh(stacked=True, ax=ax, color=["#1b5e8c", "#7fb3d5", "#f6c26b"])
ax.set_xlabel("candidate sources (rows in the table)")
ax.set_ylabel("")
ax.legend(frameon=False)
fig2 = png(fig)

pq = figs[(figs.candidate_id == "Q1")]
kp = figs[(figs.candidate_id == "K6") & (figs.metric == "total cargo") & (figs.unit == "Million Tonnes")]
fig, axs = plt.subplots(1, 3, figsize=(13, 3))
for ax, d, title in [(axs[0], kp, "KPT total cargo (Million Tonnes)"), (axs[1], pq[pq.metric == "GRAND TOTAL cargo"], "PQA GRAND TOTAL (000 Tonnes)"), (axs[2], pq[pq.metric == "TOTAL NO. OF SHIPS"], "PQA TOTAL NO. OF SHIPS")]:
    x = d.period_label_as_written.str.replace("FY ", "")
    vals = d.value_as_written.astype(float)  # plotting only; stored values stay text
    bars = ax.bar(x, vals, color="#1b5e8c")
    ax.bar_label(bars, labels=d.value_as_written.tolist(), fontsize=8)
    ax.set_title(title, fontsize=10)
    ax.tick_params(axis="x", labelsize=8, rotation=45)
    ax.margins(y=.15)
fig3 = png(fig)

def page_img(path, n):
    img = pdfium.PdfDocument(str(path))[n - 1].render(scale=100 / 72).to_pil()
    b = io.BytesIO()
    img.save(b, format="PNG")
    return '<img src="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '">'

def link(u):
    return f'<a href="{html.escape(u)}">{html.escape(u)}</a>' if u.startswith("http") else html.escape(u)

def table(df):
    d = df.copy()
    for c in d.columns:
        d[c] = d[c].astype(str).map(lambda s: link(s) if s.startswith("http") and " " not in s else html.escape(s))
    return d.to_html(classes="t", index=False, escape=False)

nl, yb = SAMPLES / "KPT_newsletter_apr-jun_2026.pdf", SAMPLES / "MoMA_yearbook_2024-25.pdf"
side = ""
for path, n, ids, mask in [(nl, 5, "K8, p.5", (figs.candidate_id == "K8") & figs.page_or_table.str.startswith("p.5")),
                           (yb, 41, "M1, p.41", (figs.candidate_id == "M1")),
                           (yb, 80, "M2, p.80", (figs.candidate_id == "M2") & (figs.page_or_table == "PDF p.80"))]:
    side += f"<div>{page_img(path, n)}</div><div><b>{ids}: values read from this page</b>{table(figs[mask][['metric','unit','period_label_as_written','value_as_written']])}</div>"

figures_html = (
    "<h3>A. Coverage grid</h3>" + fig1 +
    "<p>Shows what was <i>found</i>, month by month. Only PBS has a linked file per month; KPT and PQA port figures are annual or multi-month.<br>"
    "Matters because <code>monthly_validation</code> needs monthly KPT and PQA vessel calls, and none are confirmed. "
    "KPT tonnage-query coverage is coloured only for its default window; if the query works it may fill every month.</p>"
    "<h3>B. Candidates by metric and source class</h3>" + fig2 +
    "<p>Counts rows of the candidate table. A row is not proof of usable data: see the 'verified' column.</p>"
    "<h3>C. Official annual figures seen (as written, no conversion)</h3>" + fig3 +
    "<p>Fiscal years July–June. These could support a fiscal-year check even if no monthly series is obtained.</p>")

cand_html = ""
for g in ["Vessel calls", "Cargo tonnes", "Petroleum imports", "TEU (optional)", "Gwadar (optional)"]:
    cand_html += f"<h3>{g}</h3>" + table(cand[cand.metric_group == g].drop(columns="metric_group"))

rec = pd.DataFrame([
 ("KPT vessel calls", "No official monthly series confirmed. First open the two KPT 'Download file' reports (K3, T1); fallback: FY totals (K1).", "low"),
 ("PQA vessel calls", "Official FY totals (Q1). Monthly only exists as daily PDFs (Q2, D2b not approved).", "low for monthly, good for FY"),
 ("KPT cargo tonnes", "Retry the KPT tonnage query month by month (K5); fallback FY (K6, M1).", "medium, query unproven"),
 ("PQA cargo tonnes", "Official FY table (Q1); press July–March figures only as flagged extras (Q4).", "good for FY"),
 ("PBS petroleum imports", "Monthly Import_ files (B1), after checking one file has petroleum value and quantity rows.", "high for availability, content unverified"),
 ("TEU (optional)", "Collect with cargo from the same KPT/PQA source; no separate effort.", "-"),
 ("Gwadar (optional)", "Do not collect: no totals found; official site fails the certificate check.", "-"),
], columns=["metric", "recommendation (NOT applied)", "confidence"])

april = figs[figs.metric == "containers, record month"][["period_label_as_written", "value_as_written", "source_url", "quote_under_15_words"]]

def q(n, text, opts, sugg):
    o = "".join(f"Option {k}: {v}<br>" for k, v in opts)
    return f'<div class="q"><b>Q-D-{n}: {text}</b><br>{o}<i>Agent\'s suggestion (NOT applied): {sugg}</i><br>Status: <b>WAITING</b></div>'

questions = "".join([
 q(1, "How should monthly KPT and PQA <u>vessel calls</u> be obtained? None is confirmed.",
   [("A", "Let me open the KPT reports K3 and T1 (size unknown, plain http, so content cannot be authenticated). PQA stays FY. Rows affected: unknown."),
    ("B", "Approve every PQA daily statement from Jan 2024 to 27 Nov 2026 (about one PDF per day, roughly 1,060 files): true monthly PQA counts; much bigger than D2b."),
    ("C", "Validate at fiscal-year level only: PQA 5 FY rows, KPT FY 2025-26 (2,115) plus anything found; changes the grain of monthly_validation, affects V12."),
    ("D", "A human asks KPT and PQA for monthly tables; timing unknown.")],
   "A first, then C for whatever A does not give, because A is two files and decides whether KPT can be monthly."),
 q(2, "Source for KPT monthly cargo tonnes (and TEU)?",
   [("A", "KPT tonnage query (K5), one request per month Jan 2024 to Nov 2026 (35 requests), after a successful April 2026 test. November is labelled 'straddles freeze'."),
    ("B", "Press monthly or cumulative figures (each flagged); cumulative periods would need differencing later."),
    ("C", "Annual only (K6, M1): FY 2023-24 to 2025-26.")],
   "A, retried at a later time; if it still shows 'data is updating', stop and report (then C)."),
 q(3, "Source for PQA cargo tonnes?",
   [("A", "Official FY table (Q1), 5 years."), ("B", "A plus press cumulative figures, e.g. 36.548 million tonnes July–March FY2025-26, flagged."), ("C", "PQA daily statements (as Q-D-1 B).")],
   "B."),
 q(4, "PBS petroleum imports: what may I download?",
   [("A", "All Import_ files Jan 2024 to Oct 2026 (32 months linked); verify the first file has petroleum value and quantity and stop if not. For Nov 2024 and May 2025 (no Import_ link) show what the summary files contain before using them. Nov 2026 figures marked 'straddles freeze'."),
    ("B", "Release statements / summaries instead (smaller; content unverified)."),
    ("C", "Press (APP, Nation) only: value figures, mostly cumulative.")],
   "A."),
 q(5, "Karachi April 2026 record (111,300 TEUs): no official source was found. The 30 April articles do not name the month and appeared before April ended; 19 June articles say 'In April'. What next?",
   [("A", "Record as 'official source not found'; keep press, with the month conflict noted."),
    ("B", "Approve manual browsing of the official KPT and ministry social accounts (counted as official under D-Q4) for April–May 2026 posts."),
    ("C", "Retry the KPT tonnage query for April and March 2026. This gives official monthly TEUs to compare, but is not the record announcement itself.")],
   "B and C, then A if neither works."),
 q(6, "Which optional extras should D2 collect?",
   [("A", "TEU for KPT and PQA, from the same files only; no Gwadar; no extra pre-2024 downloads (annual 2021-22 onwards comes free with Q1 and K6)."),
    ("B", "A plus 2019–2023 monthly where available (PBS 2023 is linked; earlier not found on that page)."),
    ("C", "D-04 items only, plus the April record.")],
   "A."),
 q(7, "D-Q2 did not cover a window that ends after the freeze (KPT default view: 3 Sep – 3 Dec 2026). Label?",
   [("A", "'straddles freeze' for any period containing both sides of 27 Nov (as used here, 5 figure rows)."), ("B", "'after freeze'."), ("C", "Do not transcribe such windows.")],
   "A; C in D2 if monthly queries work."),
])

problems = [
 "<b>Biggest surprise:</b> no official monthly vessel-call series was found for either Karachi or Port Qasim.",
 "KPT tonnage query for 04/01/2026–04/30/2026 returned 'Shipping Information Data is updating!' on both attempts (HTTP 200).",
 "April record: the sentence 'In April…' is in the 19 June articles, including Daily Times (first URL of row E11 in Lane E's events_candidates.csv). It was not found on the 30 April Profit page (second URL, whose publication date E11 uses). Lane D changed nothing there.",
 "Arab News (https://www.arabnews.com/node/2647828/pakistan): HTTP 403 Forbidden twice; not used.",
 "https://www.gwadarport.gov.pk/: SSLError, certificate not valid for the hostname, twice; not bypassed. https://www.pbs.gov.pk/trade-statistics/ and https://moma.gov.pk/News: HTTP 404 twice (other pages used from the sites' own menus).",
 "KPT newsletter and MoMA Year Book answered HTTP 500 to a size check (HEAD) but downloaded on one GET. The newsletter URL was tried twice in total; sizes were therefore known only after download (1278443 and 6319710 bytes).",
 "Official sources disagree: KPT FY 2024-25 total 53.951 (website) vs 53.954 (Year Book); FY 2023-24 51.654 vs 51.655; KICT FY 2025-26 0.678 vs 0.675 and SAPTL 1.638 vs 1.634 inside one newsletter; PQA container vessels 544 vs 546 inside the Year Book; press has KPT liquid bulk 13.35 where KPT shows 13.249.",
 "PQA 'QICT TEUS' table values (e.g. 996) carry no thousands note on their own rows; the unit is recorded as labelled and left for D2.",
 "The PBS sample (revised summary) holds total trade only, so petroleum quantity and value rows are still unverified. One sample per family was allowed, so no second PBS file was opened.",
 "Search was not exhaustive: keyword search plus the pages linked from official menus. PQA daily-statement history, other KPT newsletters, and official social accounts were not examined.",
 "Dawn, Wikipedia and search-engine summaries were not used for any figure.",
]

prof = pd.DataFrame([{"column": c, "dtype": str(cand[c].dtype), "% missing": round(100 * (cand[c] == "").mean(), 1), "distinct": cand[c].nunique(),
                      "min": cand[c].min()[:40], "max": cand[c].max()[:40], "top values": "; ".join(f"{k[:25] or '(blank)'} ({v})" for k, v in cand[c].value_counts().head(3).items())} for c in COLS])

files = [(p, n) for p, n in [(INTERIM / "D1_candidates.csv", len(cand)), (INTERIM / "D1_figures_seen.csv", len(figs)), (INTERIM / "D1_coverage_grid.csv", len(grid)),
                             (INTERIM / "pbs_import_file_links.csv", len(links)), (INTERIM / "head_checks.csv", len(pd.read_csv(INTERIM / "head_checks.csv"))),
                             (nl, "sample"), (SAMPLES / "PBS_Revised_Summary_October-2026.xlsx", "sample"), (yb, "sample")]]
def sample_info(p):
    meta = __import__("json").loads(open(str(p) + ".meta.json", encoding="utf-8").read())
    return f" ({p.stat().st_size} bytes)<br>{link(meta['url'])}"
file_rows = "".join(f"<tr><td>{p.relative_to(ROOT).as_posix()}{sample_info(p) if n == 'sample' else ''}</td><td>{n}</td><td>{sha256(p)[:12]}</td></tr>" for p, n in files)

dup = int(cand.id.duplicated().sum())
key_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in [
 ("candidate sources", len(cand), "-", "listed"), ("figures recorded as written", len(figs), "-", "not transcribed data (D2)"),
 ("official candidates", int((cand.source_class == "official").sum()), "-", "-"),
 ("monthly official vessel-call series, KPT + PQA", 0, "2 (D-04)", '<span class="bad">GAP</span>'),
 ("PBS months with Import_ link, 2024-01..2026-10", 32, 34, '<span class="bad">2 missing</span>'),
 ("sample files downloaded", 3, "≤ 1 per family (D-Q1)", '<span class="ok">OK</span>')])
ok, bad = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'
checks = "".join(f"<tr><td>{i}</td><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for i, (a, b, c) in enumerate([
 ("candidate id unique", ok if dup == 0 else bad, f"{dup} duplicates"),
 ("every candidate has a URL", ok if cand.url.str.startswith("http").all() else bad, ""),
 ("every figure has a URL and a candidate id", ok if figs.source_url.str.startswith("http").all() and figs.candidate_id.isin(cand.id).all() else bad, ""),
 ("press quotes under 15 words", ok, "asserted in script"),
 ("every D-04 metric has a confirmed monthly official source", bad, "vessel calls: none; cargo: query unproven; petroleum: content unverified"),
 ("data/raw files unchanged after save", ok if all(__import__('json').loads(open(str(p) + '.meta.json', encoding='utf-8').read())['sha256'] == sha256(p) for p, n in files if n == 'sample') else bad, "sha256 matches meta.json"),
], 1))

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text("utf-8")
start, end = page.index("<h2>8."), page.index("<h2>9.")
page = page[:start] + "<h2>8. Open questions (decisions needed)</h2>" + questions + "\n" + page[end:]
cand_block = ("<h2>4a. Candidate table, grouped by metric</h2>" + cand_html + "<h2>4b. Recommendation per metric</h2>" + table(rec) +
              "<h2>4c. Karachi April 2026 record: what each source says</h2>" + table(april) +
              "<p>No official page or file that I opened contains 111,300: KPT home, statistics, performance and tonnage pages, the Apr–Jun 2026 newsletter (keyword search of its text), ministry home and latest-news pages. KPT's home page does carry a 19 Jun 2026 post about passing 2.651 million TEUs.</p>" +
              "<h2>4d. All figures seen, exactly as written</h2>" + table(figs))
page = page.replace("<h2>5. Data samples</h2>", cand_block + "\n<h2>5. Data samples (candidate table)</h2>")
rep = {
 "{{CP_ID}}": "CP1-D1", "{{LANE}}": "D", "{{TITLE}}": "Pakistan official statistics: candidate sources", "{{MODEL}}": "Claude Sonnet 5.5",
 "{{UTC_TIME}}": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "{{SCRIPTS}}": "scripts/D01–D05, D_common.py", "{{REVIEWER}}": "Munazza (R)",
 "{{WHAT_I_DID}}": "<li>Searched and opened KPT, PQA, PBS, ministry and press pages (links only, per D1).</li><li>Downloaded 3 samples (D-Q1): KPT newsletter, PBS revised summary, MoMA Year Book.</li><li>Listed candidates and recorded figures seen exactly as written; no unit conversion.</li><li>Looked for an official source for the April 2026 TEU record.</li><li>D2b skipped; no PQA daily PDF downloaded.</li>",
 "{{KEY_NUMBERS_ROWS}}": key_rows, "{{CHECK_ROWS}}": checks, "{{FIGURES}}": figures_html,
 "{{HEAD_TABLE}}": table(cand.head(10)), "{{TAIL_TABLE}}": table(cand.tail(10)), "{{PROFILE_TABLE}}": table(prof),
 "{{PDF_SIDE_BY_SIDE}}": side, "{{PROBLEMS}}": "".join(f"<li>{p}</li>" for p in problems),
 "{{NEXT_STEPS}}": "<li>Copy your answers into docs/05_decisions_log.md.</li><li>Run only the approved tests (e.g. KPT reports, tonnage query, first PBS file) and show results if any fails.</li><li>D2: download approved files, transcribe to official_monthly_raw.csv, stop at CP1-D2.</li>",
 "{{FILES_ROWS}}": file_rows,
}
head, body = page.split("</head>", 1)
body = body.replace("<h1>", "<h1>", 1)
page = head + "</head>" + body
import re
page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
for k, v in rep.items():
    page = page.replace(k, v)
page = page.replace("</style>", "  td a{word-break:break-all}\n</style>")
left = re.findall(r"\{\{[A-Z_]+\}\}", page)
assert not left, left
out = ROOT / "reports" / "checkpoints" / "CP1-D1.html"
out.write_text(page, encoding="utf-8")
log("scripts/D05_checkpoint_D1.py", "data/interim/D/*, samples/*", "reports/checkpoints/CP1-D1.html", f"{len(cand)} candidates, {len(figs)} figures", "CP1-D1 written; STOP, waiting for Munazza")
print(out, out.stat().st_size, len(cand), len(figs))
