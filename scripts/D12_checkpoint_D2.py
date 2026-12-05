"""D2: check official_monthly_raw.csv and write reports/checkpoints/CP1-D2.html. Changes no data.

Values are turned into numbers only for checks and charts; the files keep the text as written.
"""
import base64
import datetime as dt
import html
import io
import json
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl
import pandas as pd
import pypdfium2 as pdfium
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

from D_common import INTERIM, RAW, ROOT, log, sha256

OUT_CSV = RAW / "official_monthly_raw.csv"
raw = pd.read_csv(OUT_CSV, dtype=str, keep_default_na=False)
fl = pd.read_csv(INTERIM / "official_monthly_raw_flags.csv", dtype=str, keep_default_na=False)
allc = pd.read_csv(INTERIM / "pbs_petroleum_all_columns.csv", dtype=str, keep_default_na=False)
assert len(raw) == len(fl)
d = pd.concat([fl, raw], axis=1)


def num(s):
    s = s.replace(",", "").strip()
    return float("nan") if s in ("", "–", "-") else float(s)


d["n"] = d.value_as_written.map(num)  # checks and plots only
checks, detail = [], {}


def check(name, fails, ok_text, rows=None):
    n = len(fails)
    checks.append((name, n == 0, ok_text if n == 0 else f"{n} failure(s): " + "; ".join(map(str, fails[:8])) + (" …" if n > 8 else "")))
    detail[name] = fails


# ---- structure
SPEC = ["port_or_country", "metric", "unit", "period_label_as_written", "value_as_written", "source_name", "source_url", "page_or_table", "retrieved_utc", "entered_by"]
check("raw file has exactly the docs/02 columns", [] if list(raw.columns) == SPEC else [list(raw.columns)], f"{len(raw)} rows × {len(SPEC)} columns")
check("every row has value, URL, period label and retrieval time", list(raw.index[(raw[["value_as_written", "source_url", "period_label_as_written", "retrieved_utc"]] == "").any(axis=1)]), "no blanks")
dup = d[d.duplicated(["source_file", "metric", "period_label_as_written", "page_or_table"], keep=False)]
check("no duplicate (file, metric, period, location)", sorted(set(dup.source_file + " | " + dup.metric)), "0 duplicates")

# ---- PBS
p = d[d.metric_group == "petroleum imports"].copy()
p["month"] = p.period_start.str[:7]
want = [str(x) for x in pd.period_range("2023-01", "2026-10", freq="M")]
gaps = [m for m in want if m not in set(p.month)]
check("PBS: every saved file gives 14 rows", [f"{k}: {v}" for k, v in p.groupby("month").size().items() if v != 14], f"{p.month.nunique()} files × 14 = {len(p)} rows")
check("PBS: a file for every month 2023-01..2026-10", gaps, "46/46")


def pv(month, row, measure):
    x = p[(p.month == month) & (p.metric == f"imports | {row} | {measure}")]
    return x.n.iloc[0] if len(x) else float("nan")


ROWS = ["22. PETROLEUM PRODUCTS", "23. PETROLEUM CRUDE", "24. NATURAL GAS, LIQUIFIED", "25. PETROLEUM GAS, LIQUIFIED", "26. OTHERS"]
bad, worst = [], 0
for m in sorted(set(p.month)):
    for meas in ("value rupees", "value dollars"):
        diff = sum(pv(m, r, meas) for r in ROWS) - pv(m, "D. PETROLEUM GROUP", meas)
        worst = max(worst, abs(diff))
        if abs(diff) > 3:
            bad.append(f"{m} {meas}: components − group = {diff:,.1f}")
check("PBS: five petroleum rows add up to the group (tolerance 3 units)", bad, f"all files, both values; largest difference {worst:.2f}")

a = allc.copy()
a["n"] = a.value_as_written.map(num)


def compare(column, shift):
    out, n = [], 0
    for r in a[a.column == column].itertuples():
        target = str(pd.Period(r.file_period, "M") - shift)
        v = pv(target, r.row, r.measure)
        if v != v or r.n != r.n:
            continue
        n += 1
        if abs(v - r.n) > 1:
            out.append((target, r.file_period, r.row, r.measure, v, r.n))
    return n, pd.DataFrame(out, columns=["month", "later_file", "row", "measure", "first_publication", "later_column"])


n_prev, rev_prev = compare("previous_month", 1)
n_year, rev_year = compare("same_month_previous_year", 12)
for nm, n, t in [("next month's 'previous month' column", n_prev, rev_prev), ("next year's 'same month' column", n_year, rev_year)]:
    big = t[(t.row == "D. PETROLEUM GROUP") & (t.measure == "value dollars")]
    check(f"PBS: first publication equals {nm}", [f"{r.month}: {r.first_publication:,.0f} → {r.later_column:,.0f}" for r in big.itertuples()] if len(big) else ([f"{len(t)} cells differ, none in group dollars"] if len(t) else []),
          f"{n} cells compared, all equal within 1")
    detail[nm] = (n, len(t), t.month.nunique())
jul_oct = sum(pv(f"2026-{m:02d}", "D. PETROLEUM GROUP", "value dollars") for m in range(7, 11)) / 1000
wb = openpyxl.load_workbook(RAW / "pbs" / "import_2026-10.xlsx", read_only=True, data_only=True)
grp = [r for r in wb.worksheets[0].iter_rows(values_only=True) if any("PETROLEUM GROUP" in str(v) for v in r if v)]
cum = grp[1][5] / 1000
check("PBS: Jul–Oct 2026 cumulative in the Oct file matches APP's 5,630.718 (US$ million)", [] if abs(cum - 5630.718) < 0.001 else [cum],
      f"file cumulative {cum:,.3f}; sum of four first-publication months {jul_oct:,.3f} (difference {cum - jul_oct:,.3f} = revisions)")

# ---- PQA
q = d[d.source_file == "web/pqa_port_performance.html"]
ft, fs, fte, ships_tab = [], [], [], []
for y, g in q.groupby("period_label_as_written"):
    yr = y[-7:]

    def one(metric):
        return g[g.metric == metric].n.iloc[0]

    s = g[(g.metric.str.endswith("No. of Ships"))].n.sum()
    tot = one("PORT TOTALS | TOTAL NO. OF SHIPS")
    ships_tab.append((yr, int(s), int(tot)))
    if s != tot:
        fs.append(f"{yr}: terminals {s:.0f} vs total {tot:.0f}")
    gt = one("PORT TOTALS | GRAND TOTAL")
    parts = one("PORT TOTALS | TOTAL (IMP+EXP)") + one("QICT - CONTAINER TERMINAL | Weight of Containers (000 Tonnes)")
    if gt != parts:
        ft.append(f"{yr}: {parts:.0f} vs {gt:.0f}")
    t = g[g.unit.str.startswith("TEUS")]
    if t[~t.metric.str.contains("TOTAL")].n.sum() != t[t.metric.str.contains("TOTAL")].n.sum():
        fte.append(yr)
check("PQA: terminal ship counts add up to TOTAL NO. OF SHIPS", fs, "5/5 years")
check("PQA: TOTAL (IMP+EXP) + container weight = GRAND TOTAL", ft, "5/5 years")
check("PQA: TEU imports + exports = total", fte, "5/5 years")
pie = d[d.metric.str.startswith("Port Callings")].n.sum()
check("PQA Year Book: callings pie adds up to the website total for FY2024-25 (1544)", [] if pie == 1544 else [pie], "11 slices = 1544")

# ---- KPT tables
k = d[(d.port_or_country == "KPT") & (d.source_class == "official")]
bad_c, bad_s, bad_t, nc = [], [], [], 0
for (src, label), g in k.groupby(["source_file", "period_label_as_written"]):
    v = dict(zip(g.metric, g.n))
    short = src.split("/")[1][:-4].replace("KPT_newsletter_", "")
    if "IMPORTS | TOTAL" in v:
        tests = []
        for sec in ("IMPORTS", "EXPORTS", "IMPORTS & EXPORTS"):
            tests.append((f"{sec} dry", v[f"{sec} | Dry General Cargo"] + v[f"{sec} | Dry Bulk Cargo"], v[f"{sec} | Total Dry Cargo"]))
            tests.append((f"{sec} total", v[f"{sec} | Total Dry Cargo"] + v[f"{sec} | Liquid Bulk Cargo"], v[f"{sec} | TOTAL"]))
        for c in ("Dry General Cargo", "Dry Bulk Cargo", "Total Dry Cargo", "Liquid Bulk Cargo", "TOTAL"):
            tests.append((f"imp+exp {c}", v[f"IMPORTS | {c}"] + v[f"EXPORTS | {c}"], v[f"IMPORTS & EXPORTS | {c}"]))
        if "containers | No. of Import" in v:
            tests.append(("TEU", v["containers | No. of Import"] + v["containers | No. of Export"], v["containers | TOTAL TEUs"]))
        for nm, x, y in tests:
            nc += 1
            if abs(x - y) > 0.0015:
                bad_c.append(f"{short} {label} {nm}: {x:.3f} vs {y:.3f}")
    sm = {m: x for m, x in v.items() if m.startswith("ship movement")}
    if sm:
        x = sum(val for m, val in sm.items() if not m.endswith("TOTAL"))
        if x != sm["ship movement | TOTAL"]:
            bad_s.append(f"{short} {label}: {x:.0f} vs {sm['ship movement | TOTAL']:.0f}")
    if "vessels | TOTAL" in v:
        x = sum(v[f"vessels | {c}"] for c in ("CONTAINER", "TANKER", "BULK", "GENERAL CARGO", "CAR CARRIER", "MISC (Navy, Bunker, Repair etc.)"))
        if x != v["vessels | TOTAL"]:
            bad_s.append(f"{short} {label}: types {x:.0f} vs printed total {v['vessels | TOTAL']:.0f}")
        x = sum(v[f"vessels | CONTAINER {c}"] for c in ("KICT", "KGTL", "SAPT", "KPT"))
        if x != v["vessels | CONTAINER"]:
            bad_s.append(f"{short} {label}: terminals {x:.0f} vs container {v['vessels | CONTAINER']:.0f}")
    if "vessel calls | total" in v:
        x = sum(val for m, val in v.items() if m.startswith("vessel calls | ") and not m.endswith("total"))
        if x != v["vessel calls | total"]:
            bad_s.append(f"{short}: {x:.0f} vs {v['vessel calls | total']:.0f}")
check("KPT typed cargo/TEU tables add up (tolerance 0.0015)", bad_c, f"{nc} sums")
check("KPT ship-type counts add up to the printed totals", bad_s, "all tables")

# ---- files and scope
bad_h, nm_ = [], 0
for meta in RAW.rglob("*.meta.json"):
    f = meta.with_name(meta.name[:-10])
    nm_ += 1
    if json.loads(meta.read_text("utf-8"))["sha256"] != sha256(f):
        bad_h.append(f.name)
check("files in data/raw unchanged since saved (sha256 = meta.json)", bad_h, f"{nm_} files")
check("no November 2026 PBS rows; no Gwadar rows", list(p[p.month >= "2026-11"].month) + list(d[d.metric.str.contains("Gwadar", case=False)].metric), "none")
quotes = d[d.source_class == "press"].quote_under_15_words
check("press rows: quote under 15 words, found in the saved page", [x for x in quotes if not x or len(x.split()) >= 15], f"{len(quotes)} rows (presence asserted in D11)")


def one_value(src, metric, label):
    x = d[(d.source_file == src) & (d.metric == metric) & (d.period_label_as_written == label)]
    assert len(x) == 1, (src, metric, label, len(x))
    return x.n.iloc[0]


months_ = sum(one_value("kpt_newsletters/KPT_newsletter_oct-dec_2025.pdf", "IMPORTS & EXPORTS | TOTAL", m) for m in ("OCT, 25", "NOV, 25", "DEC, 25"))
quarter_ = one_value("kpt_newsletters/KPT_newsletter_jan-mar_2026.pdf", "IMPORTS & EXPORTS | TOTAL", "JAN - MAR, 2026")
inp_ = one_value("web/press_inp_kpt_octmar.html", "cargo handled", "October 2025–March 2026")
check("INP press cargo Oct 2025–Mar 2026 agrees with official KPT Oct–Dec months + Jan–Mar quarter (tolerance 0.0015)",
      [] if abs(months_ + quarter_ - inp_) <= 0.0015 else [f"{months_ + quarter_:.3f} vs {inp_:.3f}"], f"official {months_ + quarter_:.3f} vs press {inp_:.3f}")

# ---------------------------------------------------------------- pictures
def png(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    return '<img src="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '">'


months = [str(x) for x in pd.period_range("2023-01", "2026-12", freq="M")]
names = ["KPT · vessel calls", "KPT · cargo tonnes", "KPT · TEU", "PQA · vessel calls", "PQA · cargo tonnes", "PQA · TEU", "PBS · petroleum value", "PBS · petroleum quantity (products, crude)"]
grid = pd.DataFrame(0, index=names, columns=months)
for r in d.itertuples():
    if r.metric_group == "petroleum imports":
        targets = ["PBS · petroleum quantity (products, crude)" if r.metric.endswith("quantity") else "PBS · petroleum value"]
    else:
        targets = [f"{r.port_or_country} · " + {"vessel calls": "vessel calls", "cargo": "cargo tonnes", "TEU": "TEU"}[r.metric_group]]
    if r.period_type in ("single day", "month not named"):
        continue
    level = 1 if r.source_class == "press" else 3 if r.period_type == "month" else 2
    for m in months:
        if r.period_start[:7] <= m <= r.period_end[:7]:
            grid.loc[targets[0], m] = max(grid.loc[targets[0], m], level)
grid.to_csv(INTERIM / "D2_coverage_grid.csv", encoding="utf-8")
fig, ax = plt.subplots(figsize=(14, 4.2))
ax.imshow(grid.values, cmap=ListedColormap(["#f0f0f0", "#f6c26b", "#9ec9e2", "#1b5e8c"]), norm=BoundaryNorm([-.5, .5, 1.5, 2.5, 3.5], 4), aspect="auto")
ax.set_yticks(range(len(names)), names)
ax.set_xticks(range(len(months)), months, rotation=90, fontsize=7)
ax.set_xticks([x - .5 for x in range(1, len(months))], minor=True)
ax.set_yticks([y - .5 for y in range(1, len(names))], minor=True)
ax.grid(which="minor", color="white", linewidth=1.5)
ax.tick_params(which="minor", length=0)
ax.axvline(months.index("2026-02") + .46, color="black", linestyle="--", linewidth=1)
ax.axvline(months.index("2026-11") + .4, color="red", linewidth=2)
ax.legend(handles=[Patch(color=c, label=l) for c, l in [("#f0f0f0", "nothing"), ("#f6c26b", "press only"), ("#9ec9e2", "official, only inside a longer period"), ("#1b5e8c", "official value for that month")]],
          loc="upper center", bbox_to_anchor=(.5, -.22), ncol=4, frameon=False, fontsize=9)
ax.set_title("Coverage grid (dashed: 28 Feb 2026; red: freeze). Single days and 'month not named' figures are not painted", fontsize=10)
fig1 = png(fig)

fig, axs = plt.subplots(2, 1, figsize=(14, 5.6), sharex=True)
x = range(len(want))
for ax, series, title in [(axs[0], [("D. PETROLEUM GROUP", "value dollars")], "PBS petroleum group imports, U.S DOLLARS IN THOUSAND (first publication)"),
                          (axs[1], [("22. PETROLEUM PRODUCTS", "quantity"), ("23. PETROLEUM CRUDE", "quantity")], "PBS quantity, MT")]:
    for row, meas in series:
        ax.plot(x, [pv(m, row, meas) for m in want], marker="o", ms=3, label=row)
    for g in gaps:
        ax.axvspan(want.index(g) - .5, want.index(g) + .5, color="#f4cccc")
    ax.axvline(want.index("2026-02") + .46, color="black", ls="--", lw=1)
    ax.set_title(title, fontsize=10)
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=8, frameon=False)
axs[1].set_xticks(list(x), want, rotation=90, fontsize=7)
fig2 = png(fig)

mk = d[(d.port_or_country == "KPT") & (d.period_type == "month") & (d.source_class == "official")]
fig, axs = plt.subplots(1, 2, figsize=(14, 3.2))
for ax, metric, title in [(axs[0], "IMPORTS & EXPORTS | TOTAL", "KPT cargo, official monthly (Million Tons)"), (axs[1], "containers | TOTAL TEUs", "KPT TEUs, official monthly (Million TEUs)")]:
    g = mk[mk.metric == metric].sort_values("period_start")
    bars = ax.bar(g.period_label_as_written, g.n, color="#1b5e8c")
    ax.bar_label(bars, labels=g.value_as_written.tolist(), fontsize=7)
    ax.set_title(title, fontsize=10)
    ax.tick_params(axis="x", rotation=45, labelsize=8)
    ax.margins(y=.15)
fig3 = png(fig)

v = d[(d.metric_group == "vessel calls") & d.metric.isin(["ship movement | TOTAL", "vessels | TOTAL", "vessel calls | total", "vessels handled", "ship calls", "vessel calls", "PORT TOTALS | TOTAL NO. OF SHIPS", "ships handled", "ship movement"])]
vt = v[["port_or_country", "period_label_as_written", "period_start", "period_end", "value_as_written", "source_class", "source_file"]].sort_values(["port_or_country", "period_start", "period_end"])
vt.to_csv(INTERIM / "D2_vessel_call_totals.csv", index=False, encoding="utf-8")
fig, axs = plt.subplots(1, 2, figsize=(14, 7))
for ax, port in zip(axs, ["KPT", "PQA"]):
    g = vt[vt.port_or_country == port].reset_index(drop=True)
    labels = [f"{r.period_start} → {r.period_end}  [{re.sub('.*/(KPT_newsletter_|press_)?', '', r.source_file).rsplit('.', 1)[0]}]" for r in g.itertuples()]
    bars = ax.barh(range(len(g)), [num(x) for x in g.value_as_written], color=["#1b5e8c" if c == "official" else "#f6c26b" for c in g.source_class])
    ax.bar_label(bars, labels=g.value_as_written.tolist(), fontsize=8)
    ax.set_yticks(range(len(g)), labels, fontsize=7)
    ax.invert_yaxis()
    ax.margins(x=.15)
    ax.set_title(f"{port}: vessel-call totals, each over its own period (blue official, orange press)", fontsize=10)
fig.tight_layout()
fig4 = png(fig)
figures = ("<h3>A. Coverage grid</h3>" + fig1 + "<p>Which months have a value, and how fine it is. For vessel calls (V12) no month is dark: only period totals exist.</p>"
           "<h3>B. PBS petroleum imports (red bands = missing months)</h3>" + fig2 + "<p>The only continuous monthly series. Five months are missing (Q-D-8).</p>"
           "<h3>C. KPT official monthly cargo and TEU</h3>" + fig3 + "<p>Found in quarterly newsletters: 9 months only (Jul–Sep 2024, Jul–Dec 2025). None after 28 Feb 2026. This goes beyond fallback C (Q-D-10).</p>"
           "<h3>D. Vessel-call totals by period</h3>" + fig4 + "<p>Bars have different period lengths; compare only equal windows. These are the V12 candidates (Q-D-12).</p>")


# ---------------------------------------------------------------- tables
def table(df):
    return df.to_html(classes="t", index=False, escape=True, na_rep="")


def jpg(im, w=900):
    im = im.convert("RGB")
    im.thumbnail((w, 1600))
    b = io.BytesIO()
    im.save(b, format="JPEG", quality=72)
    return '<img src="data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode() + '">'


def page_img(rel, n):
    return jpg(pdfium.PdfDocument(str(RAW / rel))[n - 1].render(scale=110 / 72).to_pil())


side = ""
for rel, n, mask, title in [
    ("pbs/import_2024-01.pdf", 2, d.source_file == "pbs/import_2024-01.pdf", "PBS, January 2024"),
    ("kpt_newsletters/KPT_newsletter_jan-mar_2026.pdf", 9, d.source_file == "kpt_newsletters/KPT_newsletter_jan-mar_2026.pdf", "KPT Jan–Mar 2025 vs 2026"),
    ("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", 22, d.page_or_table == "PDF p.22 (printed 19)", "KPT vessels FY 2023-24 and 2024-25"),
    ("kpt_newsletters/KPT_newsletter_oct-dec_2025.pdf", 27, d.source_file == "kpt_newsletters/KPT_newsletter_oct-dec_2025.pdf", "KPT Oct–Dec 2025 monthly"),
    ("samples/MoMA_yearbook_2024-25.pdf", 80, d.metric.str.startswith("Port Callings"), "PQA callings, FY 2024-25")]:
    t = d[mask][["metric", "period_label_as_written", "value_as_written", "unit"]]
    side += f"<div>{page_img(rel, n)}</div><div><b>{title}: {len(t)} rows extracted</b><div style='max-height:900px;overflow:auto'>{table(t)}</div></div>"

prof = pd.DataFrame([{"column": c, "dtype": "text", "% missing": round(100 * (raw[c] == "").mean(), 1), "distinct": raw[c].nunique(),
                      "min": raw[c].min()[:40], "max": raw[c].max()[:40], "top values": "; ".join(f"{k[:30]} ({n})" for k, n in raw[c].value_counts().head(3).items())} for c in SPEC])

counts = d.groupby(["metric_group", "port_or_country", "source_class", "period_type"]).size().rename("rows").reset_index()
flag_sum = []
for name, mask in [("freeze: straddles freeze", d.freeze_status == "straddles freeze"), ("freeze: after freeze", d.freeze_status == "after freeze"),
                   ("cumulative / multi-month period", d.period_type == "multi-month"), ("rolling window", d.period_type == "rolling window"),
                   ("single day", d.period_type == "single day"), ("monthly figure, month not named", d.period_type == "month not named"),
                   ("press (not official)", d.source_class == "press"), ("period ends before 2024", d.pre_2024 == "yes"),
                   ("goes beyond fallback C (KPT cargo/TEU)", d.beyond_fallback_C == "yes"), ("PBS row without quantity", d.note.str.contains("no quantity")),
                   ("stored XLSX value with decimals", d.note.str.contains("stored XLSX"))]:
    flag_sum.append((name, int(mask.sum())))
odd = d[(d.freeze_status != "within") | (d.source_class == "press") | d.period_type.isin(["rolling window", "single day", "month not named"])]
multi = d[d.period_type == "multi-month"].groupby(["port_or_country", "metric_group", "period_label_as_written", "source_file"]).size().rename("rows").reset_index()
units = d.groupby(["port_or_country", "metric_group", "unit"]).size().rename("rows").reset_index()


def val(src, metric, label):
    x = d[(d.source_file.str.contains(src, regex=False)) & (d.metric == metric) & d.period_label_as_written.str.contains(label, regex=False)]
    assert len(x) >= 1, (src, metric, label)
    return x.value_as_written.iloc[0]


YB, AJ, V48, WEB, JM25, JM26, AJ26 = "MoMA", "apr-jun_2025", "vol48", "kpt_port_statistics", "jan-mar_2025", "jan-mar_2026", "apr-jun_2026"
dis = []
for what, a_, b_ in [
    ("KPT total cargo FY 2023-24", (YB, "IMPORTS & EXPORTS | TOTAL", "2023-24"), (V48, "IMPORTS & EXPORTS | TOTAL", "2023-24")),
    ("KPT total cargo FY 2024-25", (YB, "IMPORTS & EXPORTS | TOTAL", "2024-25"), (WEB, "Cargo by Category | TOTAL", "2024-25")),
    ("KPT dry general cargo FY 2024-25", (YB, "IMPORTS & EXPORTS | Dry General Cargo", "2024-25"), (WEB, "Cargo by Category | Dry General Cargo", "2024-25")),
    ("KPT import TEUs FY 2023-24", (AJ, "containers | No. of Import", "2023-24"), (V48, "containers | No. of Import", "2023-24")),
    ("KPT import TEUs FY 2024-25", (AJ, "containers | No. of Import", "2024-25"), (WEB, "Containers Import & Export | Import TEUs", "2024-25")),
    ("KPT total ships FY 2023-24", (AJ, "vessels | TOTAL", "2023-24"), (V48, "ship movement | TOTAL", "2023-24")),
    ("KPT total ships Jan–Mar 2025", (JM25, "ship movement | TOTAL", "2025"), (JM26, "ship movement | TOTAL", "2025")),
    ("KPT container ships Jan–Mar 2025", (JM25, "ship movement | Container Ships", "2025"), (JM26, "ship movement | Container", "2025")),
    ("KPT ships FY 2024-25 (official vs press)", (AJ, "vessels | TOTAL", "2024-25"), ("press_profit_kpt", "vessel calls", "previous")),
    ("KPT liquid bulk FY 2025-26 (same web page)", (WEB, "headline | liquid bulk cargo", "FY"), (WEB, "Cargo by Category | Liquid Bulk Cargo", "2025-26")),
    ("KPT KICT TEUs FY 2025-26", (AJ26, "containers KICT (p.5 text)", "2025"), (AJ26, "containers KICT (p.5 chart)", "2025")),
    ("PQA container vessels FY 2024-25 (same Year Book)", (YB, "container vessels called (text)", "2024"), (YB, "Port Callings Distribution | Container vessels", "2024"))]:
    dis.append((what, val(*a_), a_[0], val(*b_), b_[0]))
dis = pd.DataFrame(dis, columns=["figure", "value A", "source A", "value B", "source B"])

# gap-month evidence for Q-D-8
gap_rows = []
for g in gaps:
    nxt, ya = str(pd.Period(g, "M") + 1), str(pd.Period(g, "M") + 12)
    for row, meas in [("D. PETROLEUM GROUP", "value dollars"), ("22. PETROLEUM PRODUCTS", "quantity"), ("23. PETROLEUM CRUDE", "quantity")]:
        def pick(file, col):
            x = a[(a.file_period == file) & (a.column == col) & (a.row == row) & (a.measure == meas)]
            return x.value_as_written.iloc[0] if len(x) else "(no file)"
        gap_rows.append((g, row, meas, f"{pick(ya, 'same_month_previous_year')}  [file {ya}]", f"{pick(nxt, 'previous_month')}  [file {nxt}]"))
gap_t = pd.DataFrame(gap_rows, columns=["missing month", "row", "measure", "next year's 'same month' column", "next month's 'previous month' column"])
revs = rev_prev[(rev_prev.row == "D. PETROLEUM GROUP") & (rev_prev.measure == "value dollars")][["month", "first_publication", "later_column", "later_file"]]
revs_y = rev_year[(rev_year.row == "D. PETROLEUM GROUP") & (rev_year.measure == "value dollars")][["month", "first_publication", "later_column", "later_file"]]

n_beyond, n_pre = int((d.beyond_fallback_C == "yes").sum()), int((d.pre_2024 == "yes").sum())
n_pre_pbs = int(((d.pre_2024 == "yes") & (d.metric_group == "petroleum imports")).sum())


def q_(n, text, opts, sugg, extra=""):
    o = "".join(f"Option {k}: {v}<br>" for k, v in opts)
    return f'<div class="q"><b>Q-D-{n}: {text}</b><br>{extra}{o}<i>Agent\'s suggestion (NOT applied): {sugg}</i><br>Status: <b>WAITING</b></div>'


n_drop = int(((d.beyond_fallback_C == "yes") & d.period_type.isin(["rolling window", "single day"])).sum())
answered = pd.DataFrame([
    ("Newsletter downloads", "within D1-A4", "confirmed"),
    ("Q-D-8", "A, with condition", "NOT APPLIED: would fill. Waiting below"),
    ("Q-D-9", "A, with condition", "in effect: first publication stays in raw. Revision note: later PBS columns revise earlier values; see the two comparison checks"),
    ("Q-D-10", "B, with condition", "NOT APPLIED: would delete. Waiting below"),
    ("Q-D-11", "A, with condition", "recorded as a Phase 2 selection rule; raw keeps every value. FY 2023-24 ships (1,751 vs 1,767) is not settled by it"),
    ("Q-D-12", "A, with condition", "recorded: V12 compares official and press totals with exact dates; 107/122 and 2,182 stay in raw, not compared. The INP ship rows have exact periods"),
    ("Q-D-13", "article link given", "done: 4 press rows added"),
    ("Q-D-14", "B, with condition", "NOT APPLIED: would delete. Waiting below"),
    ("Q-D-15", "A, with condition", "in effect: ten columns, flags in companion file"),
    ("Failed checks", "stay as found", "carried to the Phase 2 rules meeting"),
], columns=["item", "answer (Munazza, type R, 5 Dec 2026)", "what happened"])
WAIT = [("A", "Take to the Phase 2 rules meeting; apply there to the processed layer only → 0 raw rows change."),
        ("B", "Apply to the raw file now (needs an exception to 'Phase 1 is raw only')."),
        ("C", "Drop the suggestion → 0 rows change.")]
inp_other = ("Not recorded, seen in the same article: imports 18.185 vs 17.139 and their split (dry bulk, liquid, dry general, general cargo); exports 10.149 vs 10.578 and split; "
             "containers 1.364 vs 1.338 million TEUs, import/export and terminal split (the article calls this 'H1 FY26'); oil tankers 275, bulk carriers 134, container ships 542.")
questions = "<h3>Answers received</h3>" + answered.to_html(classes="t", index=False) + "<h3>Still waiting</h3>" + "".join([
    q_(8, f"(accepted A, not applied) Filling {len(gaps)} PBS months ({', '.join(gaps)}) from the file one year later would add {14 * len(gaps)} rows. Where should it happen?",
       WAIT, "A: a gap filled in the processed layer, flagged, leaves raw as published.", table(gap_t)),
    q_(10, f"(accepted B, not applied) Dropping the default query view and the two daily reports would remove {n_drop} rows. Where should it happen?",
       WAIT, "A: these rows are already flagged straddles / after freeze, so a processed-layer filter can exclude them."),
    q_(14, f"(accepted B, not applied) Removing the FY 2021-22 and 2022-23 columns of the PQA and KPT web tables would remove {n_pre - n_pre_pbs} rows. Where should it happen?",
       WAIT, "A: the pre_2024 flag lets the processed layer exclude them."),
    q_(16, "The INP article holds more figures than the four you named. Record them too?",
       [("A", "No → raw keeps the four rows."), ("B", "Yes → add them as press rows citing KPT.")],
       "A, because the same periods are largely covered by official newsletters (October–December 2025 months, January–March 2026).", f"<p>{inp_other}</p>"),
])

problems = [
    "<b>KPT April 2026 tonnage query failed four times</b> ('Shipping Information Data is updating'): twice about 16:46 and twice about 17:08 and 17:13 PKT on 3 Dec. The last two tries were only minutes apart on the same afternoon. Stopped as instructed; the 35 monthly requests were not made.",
    "The query's default view changed during the day: total exports 5.534 → 5.535 and total 15.669 → 15.670 for the same window (3 Sep–3 Dec 2026). The later saved page is what is transcribed.",
    "KPT's two plain-http 'Download file' links are daily reports (24 hours ending 03-DEC-2026): no vessel-call or period totals. After freeze, not authenticated.",
    "PBS Import files for August, September and October 2024 answer HTTP 404 (twice each). November 2024 and May 2025 have no Import file link. Summary_November_2024.pdf also 404 twice.",
    "<b>What the summary files contain</b> (revised November 2024, May 2025, revised May 2025): total exports, imports and trade balance only (monthly, yearly, cumulative; rupees and US dollars in million). <b>No petroleum rows.</b> Not used.",
    "PBS gives quantity only for petroleum products and crude. LNG, LPG and 'others' have values only; V-checks on LNG tonnes are not possible from these files.",
    "KPT newsletters (seven issues, about 52 MB) were downloaded under D1-A4 (confirmed by Munazza). Several are image-only, so their figures were read by eye and checked by the sums in section 3.",
    "PQA web table: terminal ship counts do not add to the printed total in three years: 2021-22 1718 vs 1691; 2022-23 1489 vs 1490; 2024-25 1396 vs 1544 (the FOTCO cell is blank there). Nothing filled or corrected.",
    "KPT Oct–Dec 2025 newsletter prints combined Total Dry Cargo for DEC as 3.496; its own components give 3.469 (and the grand total 4.688 agrees with 3.469). Looks like swapped digits in the source (page image in section 6). Recorded as printed.",
    "The six FAILs (missing PBS months; two PBS revision comparisons; PQA ship counts; KPT December 2025 dry cargo; KPT FY 2023-24 ship types) stay recorded as found and go to the Phase 2 rules meeting.",
    "INP-WealthPk (May 11, 2026), press citing KPT: 4 rows added. The article writes 'million tons' (the answer said tonnes); recorded as the article writes it. 994 is labelled 'ships' and 1,045 is a 'ship movement' count of 'vessels'. The saved page was fetched on 3 Dec 17:46 PKT in an earlier attempt at this step and reused; its sha256 matches its meta.json.",
    "While checking, one transcription error of mine was found and fixed before this report: the PQA container 'TOTAL (IMP + EXP)' rows had been given unit '000 Tonnes' instead of TEUs.",
    "KPT Apr–Jun 2025 newsletter: FY 2023-24 vessel types add to 1,764, printed total 1,767. Nothing corrected.",
    "No official monthly vessel-call figure exists in anything collected. Press monthly PQA figures (107, 122; 3.629, 3.676) do not name the month; the dates in the flags file are only the window of the article.",
    "April 2026 record 111,300 TEU stays press-only (D1-A3); the two 30 April articles do not name the month.",
    "Not transcribed although seen in D1: press KPT cargo figures (13.35 liquid bulk; 14.523 for 7 Aug–7 Nov; single-day 118,104), APP 'more than 2.651 million' TEUs, press PBS values (used only as a cross-check).",
    "The first run of the transcription stopped on a failed assertion (default-view values), then ran after reading the saved page.",
]

pas, fai = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'
check_rows = "".join(f"<tr><td>{i}</td><td>{html.escape(n)}</td><td>{pas if ok else fai}</td><td>{html.escape(t)}</td></tr>" for i, (n, ok, t) in enumerate(checks, 1))
key = "".join(f"<tr><td>{a_}</td><td>{b_}</td><td>{c}</td><td>{e}</td></tr>" for a_, b_, c, e in [
    ("rows × columns", f"{len(raw)} × {len(SPEC)}", "-", "-"), ("official / press rows", f"{(d.source_class == 'official').sum()} / {(d.source_class == 'press').sum()}", "-", "-"),
    ("PBS months", f"{p.month.nunique()}", "46 (2023-01..2026-10)", f'<span class="bad">{len(gaps)} missing</span>'),
    ("official monthly vessel-call months", 0, "-", '<span class="bad">none</span>'),
    ("official monthly KPT cargo/TEU months", mk.period_start.nunique(), "34 (2024-01..2026-10)", '<span class="bad">partial</span>'),
    ("monthly KPT queries made", 0, "up to 35", "fallback C"),
    ("rows within / straddles / after freeze", " / ".join(str((d.freeze_status == s).sum()) for s in ["within", "straddles freeze", "after freeze"]), "-", "-"),
    ("checks passed", f"{sum(c[1] for c in checks)} of {len(checks)}", "-", "failures explained in 7 and 8")])

full = raw.assign(row=range(1, len(raw) + 1))[["row"] + SPEC[:5] + ["page_or_table"]]
full["source"] = d.source_file
sources = d[["source_file", "source_name", "source_url", "retrieved_utc"]].drop_duplicates("source_file")
extra = ("<h2>4a. Rows by metric, port, class, period type</h2>" + table(counts) +
         "<h2>4b. Flagged rows</h2>" + table(pd.DataFrame(flag_sum, columns=["flag", "rows"])) +
         "<h3>Cumulative and multi-month periods</h3>" + table(multi) +
         "<h3>Units as written (unit oddities)</h3><p>KPT writes 'Million Tons', 'million tonnes', 'M tons', 'tons'; the Jan–Mar 2026 TEU tile is labelled 'Million Tons'; PQA TEU rows carry no 'thousand' note although values such as 996 sit beside '000 Tonnes' rows. Nothing converted.</p>" + table(units) +
         "<h3>Straddles / after freeze, press, rolling, single-day and unnamed-month rows</h3><div style='max-height:500px;overflow:auto'>" +
         table(odd[["port_or_country", "metric", "period_label_as_written", "value_as_written", "unit", "source_class", "freeze_status", "period_type", "quote_under_15_words", "note", "source_url"]]) + "</div>" +
         "<h2>4c. Vessel-call totals, each with its exact period</h2>" + table(vt) +
         "<h2>4d. Full raw table</h2><p>All rows of data/raw/pakistan_official/official_monthly_raw.csv (URL per source file below).</p><details><summary>Show " + str(len(raw)) +
         " rows</summary><div style='max-height:700px;overflow:auto'>" + table(full) + "</div></details><h3>Source files</h3><div style='max-height:400px;overflow:auto'>" + table(sources) + "</div>")

short = raw.drop(columns=["source_url", "entered_by"])
files = [OUT_CSV, INTERIM / "official_monthly_raw_flags.csv", INTERIM / "pbs_petroleum_all_columns.csv", INTERIM / "D2_coverage_grid.csv", INTERIM / "D2_vessel_call_totals.csv"]
file_rows = "".join(f"<tr><td>{f.relative_to(ROOT).as_posix()}</td><td>{len(pd.read_csv(f))}</td><td>{sha256(f)[:12]}</td></tr>" for f in files)
for folder in ["pbs", "kpt_newsletters", "kpt_antares", "web", "samples"]:
    fs_ = [f for f in (RAW / folder).iterdir() if not f.name.endswith(".meta.json")]
    file_rows += f"<tr><td>data/raw/pakistan_official/{folder}/ ({len(fs_)} files, each with .meta.json)</td><td>-</td><td>see meta.json</td></tr>"

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text("utf-8")
start, end = page.index("<h2>8."), page.index("<h2>9.")
page = page[:start] + "<h2>8. Open questions (decisions needed)</h2>" + questions + "\n" + page[end:]
page = page.replace("<h2>5. Data samples</h2>", extra + "\n<h2>5. Data samples</h2>")
page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
rep = {
    "{{CP_ID}}": "CP1-D2", "{{LANE}}": "D", "{{TITLE}}": "Pakistan official statistics: raw transcription", "{{MODEL}}": "Claude Sonnet 5.5",
    "{{UTC_TIME}}": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "{{SCRIPTS}}": "scripts/D06–D12, D_common.py", "{{REVIEWER}}": "Munazza (R)",
    "{{WHAT_I_DID}}": "<li><b>5 Dec update:</b> logged Munazza's answers; added 4 INP press rows at the end (earlier rows unchanged); applied nothing that deletes, fills, converts or corrects (section 8).</li><li>Opened KPT's two http reports; retried the April 2026 query twice more; fell back (Q-D-2 C).</li><li>Downloaded PBS Import files 2023-01..2026-10 where available (first-file check passed) and the gap-month summaries.</li><li>Downloaded KPT newsletters 2024–2026 and saved the source web and press pages.</li><li>Transcribed figures as written into official_monthly_raw.csv and ran integrity checks; no conversion, no filling.</li>",
    "{{KEY_NUMBERS_ROWS}}": key, "{{CHECK_ROWS}}": check_rows, "{{FIGURES}}": figures,
    "{{HEAD_TABLE}}": table(short.head(10)), "{{TAIL_TABLE}}": table(short.tail(10)), "{{PROFILE_TABLE}}": table(prof),
    "{{PDF_SIDE_BY_SIDE}}": side, "{{PROBLEMS}}": "".join(f"<li>{x}</li>" for x in problems) + "<li><b>Sources that disagree:</b>" + table(dis) + "</li>",
    "{{NEXT_STEPS}}": "<li>Log the answers to the waiting questions in docs/05_decisions_log.md.</li><li>Carry the failed checks and any deferred item to the Phase 2 rules meeting; change no raw value.</li>",
    "{{FILES_ROWS}}": file_rows,
}
for key_, v_ in rep.items():
    page = page.replace(key_, v_)
left = re.findall(r"\{\{[A-Z_]+\}\}", page)
assert not left, left
page = page.replace("</style>", "  td{word-break:break-word}\n</style>")
out = ROOT / "reports" / "checkpoints" / "CP1-D2.html"
out.write_text(page, encoding="utf-8")
log("scripts/D12_checkpoint_D2.py", "data/raw/pakistan_official/official_monthly_raw.csv", "reports/checkpoints/CP1-D2.html", len(raw),
    f"checks {sum(c[1] for c in checks)}/{len(checks)} pass; CP1-D2 written; STOP, waiting for Munazza")
print(out, out.stat().st_size)
for c in checks:
    print("PASS" if c[1] else "FAIL", c[0], "::", c[2][:600])
print(dis.to_string()); print(gap_t.to_string()); print(flag_sum); print(len(revs), len(revs_y), n_beyond, n_pre, n_pre_pbs)
