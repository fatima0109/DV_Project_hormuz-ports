"""D2: transcribe the approved figures to official_monthly_raw.csv, exactly as written.

No unit conversion, no filling, no derived values in the raw file.
  data/raw/pakistan_official/official_monthly_raw.csv  spec columns of docs/02
  data/interim/D/official_monthly_raw_flags.csv        one row per raw row (same row_id order)
  data/interim/D/pbs_petroleum_all_columns.csv         all three value columns of each PBS file (for checks only)

How rows are read:
  parsed    - taken by code from the saved XLSX / PDF text / HTML table
  typed     - read by eye from a page image or page text and typed below
"""
import csv
import datetime as dt
import html
import json
import re
from html.parser import HTMLParser

import openpyxl
import pdfplumber

from D_common import INTERIM, RAW, ROOT, log, sha256

ENTERED = "Lane D (Claude Sonnet 5.5)"
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
OUT = RAW / "official_monthly_raw.csv"
SPEC = ["port_or_country", "metric", "unit", "period_label_as_written", "value_as_written", "source_name", "source_url", "page_or_table", "retrieved_utc", "entered_by"]
FLAG = ["row_id", "metric_group", "source_class", "source_file", "read_method", "period_type", "period_start", "period_end", "freeze_status", "pre_2024", "beyond_fallback_C", "quote_under_15_words", "note"]
rows, flags = [], []


def meta(rel):
    return json.loads((RAW / (rel + ".meta.json")).read_text("utf-8"))


def add(group, port, metric, unit, label, value, rel, where, start, end, ptype, *, cls="official", method="typed",
        name=None, quote="", note="", beyond=False):
    m = meta(rel)
    freeze = "within" if end <= "2026-11-27" else ("after freeze" if start > "2026-11-27" else "straddles freeze")
    rows.append([port, metric, unit, label, value, name or m["source"], m["url"], where, m["download_utc"], ENTERED])
    flags.append([len(rows), group, cls, rel, method, ptype, start, end, freeze, "yes" if end < "2024-01-01" else "no",
                  "yes" if beyond else "no", quote, note])


def fy(y):  # "2023-24" -> Pakistan fiscal year, July to June
    a = int(y[:4])
    return f"{a}-07-01", f"{a + 1}-06-30"


def month_span(y, m):
    nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
    return f"{y}-{m:02d}-01", str(nxt - dt.timedelta(days=1))


# ---------------------------------------------------------------- PBS petroleum
ITEMS = [  # (regex on the row label, label recorded, has quantity)
    (r"PETROLEUM GROUP", "D. PETROLEUM GROUP", False),
    (r"22\.\s*PETROLEUM PRODUCTS", "22. PETROLEUM PRODUCTS", True),
    (r"23\.\s*PETROLEUM CRUDE", "23. PETROLEUM CRUDE", True),
    (r"24\.\s*NATURAL GAS, ?LIQUIFIED", "24. NATURAL GAS, LIQUIFIED", False),
    (r"25\.\s*PETROLEUM GAS, ?LIQUIFIED", "25. PETROLEUM GAS, LIQUIFIED", False),
    (r"26\.\s*OTHERS", "26. OTHERS", False),
]
NUM = re.compile(r"^-?[\d,]*\d(\.\d+)?$")


def pbs_pdf(path, mname, year):
    with pdfplumber.open(path) as d:
        for n, page in enumerate(d.pages, 1):
            t = page.extract_text() or ""
            title = re.search(r"DURING THE MONTH OF\s+([A-Z]+)\s*,?\s*(20\d\d)", t)
            if title and "PETROLEUM GROUP" in t:
                break
        else:
            raise ValueError("no month page")
    assert (title.group(1).lower(), title.group(2)) == (mname, year), (path.name, title.groups())
    lines, out = t.split("\n"), {}
    start = next(i for i, l in enumerate(lines) if "PETROLEUM GROUP" in l)
    for pat, label, qty in ITEMS:
        line = next(l for l in lines[start:start + 12] if re.search(pat, l))
        rest = line[re.search(pat, line).end():]
        if qty:
            rest = rest.split("MT", 1)[1]
        nums = [x for x in rest.split() if NUM.match(x)]
        k = 3 if qty else 2
        assert len(nums) >= 3 * k, (path.name, line)
        out[label] = [nums[i * k:(i + 1) * k] for i in range(3)]
    return f"PDF p.{n}", out


def pbs_xlsx(path, mname, year):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        R = list(ws.iter_rows(values_only=True))
        hit = [i for i, r in enumerate(R) if any("PETROLEUM GROUP" in str(v) for v in r if v is not None)]
        if hit:
            i = hit[0]
            break
    titles = [str(v) for r in R[:i] for v in r if v and "DURING THE MONTH OF" in str(v)]
    title = re.search(r"DURING THE MONTH OF\s+([A-Z]+)\s*,?\s*(20\d\d)", titles[-1])
    assert (title.group(1).lower(), title.group(2)) == (mname, year), (path.name, title.groups())
    out = {}
    for pat, label, qty in ITEMS:
        j = next(j for j in range(i, i + 12) if any(re.search(pat, str(v)) for v in R[j] if v is not None))
        r = R[j]
        cols = [(3, 4, 5), (6, 7, 8), (9, 10, 11)]
        out[label] = [[("" if r[c] is None else str(r[c])) for c in (t if qty else t[1:])] for t in cols]
    return f"XLSX sheet {ws.title}, row {i + 1} onward", out


all_cols, pbs_files = [], sorted(p for p in (RAW / "pbs").glob("import_*") if not p.name.endswith(".json"))
for path in pbs_files:
    per = path.stem.split("_")[1]
    y, m = per.split("-")
    where, data = (pbs_pdf if path.suffix == ".pdf" else pbs_xlsx)(path, MONTHS[int(m) - 1], y)
    s, e = month_span(int(y), int(m))
    for pat, label, qty in ITEMS:
        cur = data[label][0]
        names = (["quantity", "value rupees", "value dollars"] if qty else ["value rupees", "value dollars"])
        units = (["MT", "RUPEES IN MILLION", "U.S DOLLARS IN THOUSAND"] if qty else ["RUPEES IN MILLION", "U.S DOLLARS IN THOUSAND"])
        for nm, un, v in zip(names, units, cur):
            note = "" if qty or label.startswith("D.") else "no quantity printed for this row"
            if path.suffix == ".xlsx" and "." in v:
                note = (note + "; " if note else "") + "stored XLSX value, not the displayed rounding"
            add("petroleum imports", "Pakistan", f"imports | {label} | {nm}", un, f"{MONTHS[int(m) - 1].upper()}, {y}", v,
                f"pbs/{path.name}", where, s, e, "month", method="parsed", note=note)
        for ci, colname in enumerate(["current", "previous_month", "same_month_previous_year"]):
            for nm, v in zip(names, data[label][ci]):
                all_cols.append([per, colname, label, nm, v])

# ---------------------------------------------------------------- PQA port performance table
class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.t, self.row, self.cell = [], None, None

    def handle_starttag(self, tag, a):
        if tag == "table":
            self.t.append([])
        elif tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None and self.t:
            self.t[-1].append(self.row)
            self.row = None

    def handle_data(self, d):
        if self.cell is not None:
            self.cell.append(d)


def tables(rel):
    p = Tables()
    p.feed((RAW / rel).read_text("utf-8", "replace"))
    return p.t


rel = "web/pqa_port_performance.html"
tab = tables(rel)[0]
years = tab[1][-5:]
assert years == ["2021-22", "2022-23", "2023-24", "2024-25", "2025-26"], years
SUBS = {"LIQUID IMPORTS", "DRY EXPORTS", "LIQUID EXPORTS", "IMPORT", "EXPORT"}
section, sub = "", ""
for n, r in enumerate(tab[2:], 3):
    label = r[0]
    if not label:
        continue
    if all(v == "" for v in r[1:]):
        if label in SUBS:
            sub = label
        else:
            section, sub = label, ""
        continue
    if label.startswith(("TOTAL DRY", "TOTAL LIQUID", "TOTAL IMP", "TOTAL EXP", "TOTAL (IMP+", "GRAND", "TOTAL NO")):
        section, sub = "PORT TOTALS", ""
    if label in ("DRY CARGO AT M.P.T.", "LIQUID CARGO AT M.P.T", "TOTAL MPT"):
        sub = ""
    unit = "ships" if "SHIPS" in label.upper() else "TEUS (as labelled)" if "TEUS" in label else "000 Tonnes"
    if section.startswith("QICT") and label.startswith("TOTAL (IMP"):
        unit = "TEUS (as labelled)"
    group = "vessel calls" if unit == "ships" else "TEU" if unit.startswith("TEUS") else "cargo"
    metric = " | ".join(x for x in (section, sub, label) if x)
    for y, v in zip(years, r[1:6]):
        if v == "":
            continue
        s, e = fy(y)
        add(group, "PQA", metric, unit, f"FINANCIAL YEAR ENDING JUNE {y}", v, rel, f"port performance table, row {n}", s, e, "fiscal year", method="parsed")

# ---------------------------------------------------------------- KPT statistics page
rel = "web/kpt_port_statistics.html"
page_tables = tables(rel)
for ti, (title, unit, group) in enumerate([("Cargo by Category", "million tonnes", "cargo"),
                                           ("Containers Import & Export", "million TEUs", "TEU"),
                                           ("Containers Terminal-wise", "million TEUs", "TEU")]):
    t = page_tables[ti]
    for n, r in enumerate(t[1:], 2):
        for y, v in zip(t[0][1:], r[1:]):
            s, e = fy(y)
            add(group, "KPT", f"{title} | {r[0]}", unit, y, v, rel, f"{title} table, row {n}", s, e, "fiscal year", method="parsed",
                note="dash = page legend 'not operational / nil'" if v == "–" else "")
text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", (RAW / rel).read_text("utf-8", "replace"))).split())
for metric, unit, v, group, pat in [("headline | total cargo", "million tons", "55.438", "cargo", r"reaching 55\.438 million tons"),
                                    ("headline | import cargo", "million tons", "35.908", "cargo", r"35\.908 million tons"),
                                    ("headline | liquid bulk cargo", "million tons", "13.249", "cargo", r"to 13\.249 million tons"),
                                    ("headline | dry cargo", "million tons", "42.189", "cargo", r"to 42\.189 million tons"),
                                    ("headline | containers", "million TEUs", "2.749", "TEU", r"2\.749 million TEUs"),
                                    ("headline | KICT containers (text)", "million TEUs", "0.678", "TEU", r"\(KICT\) handled 0\.678")]:
    assert re.search(pat.replace(r" million tons", r" million tons").replace(" ", r"\s*"), text), pat
    add(group, "KPT", metric, unit, "FY 2025-26", v, rel, "page text", *fy("2025-26"), "fiscal year", method="typed")

# ---------------------------------------------------------------- KPT performance report page
rel = "web/kpt_performance_report.html"
for metric, unit, v, group in [("vessels handled", "vessels", "2,182", "vessel calls"), ("cargo handled", "M tons", "59.466", "cargo"),
                               ("containers", "M TEUs", "2.945", "TEU")]:
    assert v in (RAW / rel).read_text("utf-8", "replace")
    add(group, "KPT", metric, unit, "MARCH 2025 – MARCH 2026", v, rel, "page body", "2025-03-01", "2026-03-31", "multi-month",
        note="page also says 'in the last 12 months'; title spans 13 calendar months", beyond=group != "vessel calls")


# ---------------------------------------------------------------- KPT cargo/TEU tables typed from page images
def block(rel, where, label_by_col, spans, ptype, data, name=None, beyond=True, note=""):
    for metric, unit, group, values in data:
        for lab, (s, e), v in zip(label_by_col, spans, values.split()):
            add(group, "KPT", metric, unit, lab, v, rel, where, s, e, ptype, name=name, note=note,
                beyond=beyond and group != "vessel calls")


def cargo(values):
    """values: 15 strings, order = imports DG, DB, total dry, liquid, total; exports same; both same."""
    keys = [f"{a} | {b}" for a in ("IMPORTS", "EXPORTS", "IMPORTS & EXPORTS")
            for b in ("Dry General Cargo", "Dry Bulk Cargo", "Total Dry Cargo", "Liquid Bulk Cargo", "TOTAL")]
    return [(k, "Million Tons", "cargo", v) for k, v in zip(keys, values)]


def teu(imp, exp, tot):
    return [("containers | No. of Import", "TEUs in Million", "TEU", imp), ("containers | No. of Export", "TEUs in Million", "TEU", exp),
            ("containers | TOTAL TEUs", "TEUs in Million", "TEU", tot)]


def ships(pairs):
    return [(f"ship movement | {k}", "nos.", "vessel calls", v) for k, v in pairs]


FY_TABLE = cargo(["18.269 21.365", "4.313 1.407", "22.582 22.772", "10.272 11.162", "32.854 33.933",
                  "13.399 12.250", "4.260 6.657", "17.660 18.907", "1.141 1.114", "18.801 20.020",
                  "31.669 33.615", "8.573 8.063", "40.241 41.678", "11.413 12.276", "51.655 53.954"]) + teu("1.172 1.363", "1.105 1.288", "2.277 2.651") + [
    (f"containers by terminal | {k}", "TEUs in Million", "TEU", v) for k, v in
    [("KGTL", "0.415 0.398"), ("KICT", "0.681 0.660"), ("SAPTL", "1.171 1.586"), ("KPT BERTHS", "0.010 0.007")]]
TWO = (["2023-24 (1 JULY - 30 JUN)", "2024-25 (1 JULY - 30 JUN)"], [fy("2023-24"), fy("2024-25")])
block("samples/MoMA_yearbook_2024-25.pdf", "PDF p.41", *TWO, "fiscal year", FY_TABLE, beyond=False)
block("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "PDF p.21 (printed 18)", *TWO, "fiscal year", FY_TABLE)
block("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "PDF p.22 (printed 19)", ["2023-24", "2024-25"], TWO[1], "fiscal year",
      [(f"vessels | {k}", "nos.", "vessel calls", v) for k, v in
       [("ARRIVAL", "1,767 1,969"), ("DEPARTURE", "1,766 1,952"), ("SHIFTING", "288 270"), ("TOTAL MOVEMENTS", "3,821 4,191"),
        ("CONTAINER", "996 1093"), ("CONTAINER KICT", "314 300"), ("CONTAINER KGTL", "148 189"), ("CONTAINER SAPT", "520 593"),
        ("CONTAINER KPT", "14 11"), ("TANKER", "413 453"), ("BULK", "209 217"), ("GENERAL CARGO", "119 167"),
        ("CAR CARRIER", "13 14"), ("MISC (Navy, Bunker, Repair etc.)", "14 25"), ("TOTAL", "1767 1969")]])

block("kpt_newsletters/KPT_newsletter_vol48_30-07-2024.pdf", "PDF p.23", ["2023-24 (JULY-JUNE)"], [fy("2023-24")], "fiscal year",
      cargo(["18.269", "4.313", "22.582", "10.272", "32.854", "13.399", "4.260", "17.659", "1.141", "18.800", "31.668", "8.573", "40.241", "11.413", "51.654"])
      + teu("1.171", "1.106", "2.277")
      + ships([("Container Ships", "998"), ("Bulk Cargo Ships", "208"), ("Gen. Cargo Ships", "133"), ("Oil Tankers", "412"), ("TOTAL", "1,751")]))

q1 = ["JAN - MAR, 2025", "JAN - MAR, 2026"]
q1s = [("2025-01-01", "2025-03-31"), ("2026-01-01", "2026-03-31")]
block("kpt_newsletters/KPT_newsletter_jan-mar_2025.pdf", "PDF p.21", ["2025 (JAN-MAR)"], q1s[:1], "multi-month",
      cargo(["5.879", "0.232", "6.111", "2.813", "8.924", "3.177", "1.364", "4.541", "0.336", "4.877", "9.057", "1.596", "10.652", "3.149", "13.801"])
      + teu("0.352", "0.342", "0.694")
      + ships([("Container Ships", "292"), ("Bulk Cargo Ships", "48"), ("Gen. Cargo Ships", "49"), ("Oil Tankers", "125"), ("TOTAL", "514")]))
block("kpt_newsletters/KPT_newsletter_jan-mar_2026.pdf", "PDF p.9 (printed 06)", q1, q1s, "multi-month",
      cargo(["5.879 5.216", "0.232 0.742", "6.111 5.958", "2.813 2.896", "8.924 8.855", "3.177 2.995", "1.364 1.997", "4.541 4.993",
             "0.336 0.345", "4.877 5.338", "9.057 8.212", "1.596 2.739", "10.652 10.951", "3.149 3.241", "13.801 14.192"])
      + [("containers | TEUs (headline tile)", "million (tile labelled 'Million Tons')", "TEU", "0.694 0.667")]
      + ships([("Container", "290 255"), ("Bulk", "48 74"), ("Gen. cargo", "49 42"), ("Oil tankers", "125 138"), ("TOTAL", "512 509")]))
block("kpt_newsletters/KPT_newsletter_jan-mar_2026.pdf", "PDF p.9 (printed 06), terminal chart", q1[1:], q1s[1:], "multi-month",
      [(f"containers by terminal | {k}", "TEUs (Mn)", "TEU", v) for k, v in [("SAPTL", "0.398"), ("KICT", "0.159"), ("KGTL", "0.108"), ("KPT BERTHS", "0.001")]])

for tag, where, yr, ms, cols, t in [
    ("jul-sep_2024", "PDF p.22", 2024, (7, 8, 9), ["JULY, 24", "AUG, 24", "SEP, 24"],
     ["1.659 1.472 1.756", "0.085 0.165 0.108", "1.744 1.637 1.864", "0.868 0.928 0.969", "2.613 2.565 2.833",
      "1.025 0.996 1.045", "0.382 0.308 0.630", "1.407 1.304 1.675", "0.077 0.075 0.113", "1.484 1.379 1.788",
      "2.684 2.468 2.801", "0.467 0.472 0.738", "3.151 2.940 3.539", "0.946 1.003 1.081", "4.097 3.944 4.621",
      "0.100 0.105 0.115", "0.102 0.102 0.107", "0.202 0.207 0.222"]),
    ("jul-sep_2025", "PDF p.19 (printed 16)", 2025, (7, 8, 9), ["JULY, 25", "AUG, 25", "SEP, 25"],
     ["1.841 1.880 1.877", "0.099 0.164 0.072", "1.940 2.045 1.949", "1.028 1.028 1.012", "2.968 3.073 2.961",
      "1.063 0.962 0.915", "0.636 0.493 0.423", "1.700 1.455 1.338", "0.052 0.086 0.065", "1.752 1.542 1.403",
      "2.905 2.842 2.792", "0.735 0.658 0.495", "3.640 3.500 3.287", "1.080 1.114 1.077", "4.720 4.614 4.364",
      "0.127 0.115 0.125", "0.124 0.115 0.113", "0.251 0.230 0.239"]),
    ("oct-dec_2025", "PDF p.27 (printed 25)", 2025, (10, 11, 12), ["OCT, 25", "NOV, 25", "DEC, 25"],
     ["1.974 1.763 1.774", "0.254 0.215 0.190", "2.228 1.978 1.964", "0.946 1.120 1.093", "3.175 3.098 3.058",
      "1.011 1.001 0.910", "0.572 0.343 0.595", "1.584 1.345 1.505", "0.125 0.128 0.126", "1.708 1.472 1.631",
      "2.986 2.764 2.684", "0.826 0.558 0.785", "3.812 3.323 3.496", "1.071 1.248 1.219", "4.883 4.571 4.688",
      "0.124 0.117 0.116", "0.127 0.116 0.098", "0.251 0.233 0.213"])]:
    block(f"kpt_newsletters/KPT_newsletter_{tag}.pdf", where, cols, [month_span(yr, m) for m in ms], "month",
          cargo(t[:15]) + [(m, "Million TEUs", g, v) for m, _, g, v in teu(*t[15:])])

block("samples/KPT_newsletter_apr-jun_2026.pdf", "PDF pp.4-5", ["Fiscal Year 2025–26"], [fy("2025-26")], "fiscal year",
      [("cargo handled", "million tonnes", "cargo", "55.438"), ("dry cargo", "million", "cargo", "42.189"),
       ("containers", "million TEUs", "TEU", "2.749"), ("containers KGTL", "million TEUs", "TEU", "0.426"),
       ("containers KICT (p.5 text)", "million TEUs", "TEU", "0.678"), ("containers KICT (p.5 chart)", "million TEUs", "TEU", "0.675"),
       ("containers SAPTL (p.5 text)", "million TEUs", "TEU", "1.638"), ("containers SAPTL (p.5 chart)", "million TEUs", "TEU", "1.634")]
      + [(f"vessel calls | {k}", "vessels", "vessel calls", v) for k, v in
         [("total", "2,115"), ("container vessels", "1,145"), ("oil tankers", "510"), ("bulk carriers", "244"), ("general cargo vessels", "173"), ("miscellaneous vessels", "43")]])

# ---------------------------------------------------------------- PQA vessel callings, MoMA Year Book
rel = "samples/MoMA_yearbook_2024-25.pdf"
add("vessel calls", "PQA", "container vessels called (text)", "vessels", "fiscal year 2024–25", "544", rel, "PDF p.73", *fy("2024-25"), "fiscal year")
for k, v in [("Container vessels", "546"), ("Coal carriers", "138"), ("Chamicals tankers", "106"), ("Edible oil atnkers", "168"), ("LNG Carreiers", "119"),
             ("POL Carriers", "152"), ("LPG Carriers", "104"), ("Grain ships", "120"), ("Cement ships", "36"), ("Bitumen ships", "7"), ("Other ships", "48")]:
    add("vessel calls", "PQA", f"Port Callings Distribution | {k}", "ship callings", "fiscal year 2024–25 (chapter year; chart has no period label)", v, rel,
        "PDF p.80, pie chart", *fy("2024-25"), "fiscal year", note="slice-to-legend match read by colour")

# ---------------------------------------------------------------- KPT daily reports and default query view
rel = "kpt_antares/kpt_antares_shipcargo.pdf"
for k, vals in [("Containers (Tons)", ("37802", "22050", "59852")), ("General Cargo", ("0", "1328", "1328")), ("Bulk Cargo", ("14213", "17300", "31513")),
                ("Liquid Cargo", ("59819", "5381", "65200")), ("GRAND TOTAL", ("111,834", "46,059", "157,893"))]:
    for col, v in zip(("Imports", "Exports", "Total"), vals):
        add("cargo", "KPT", f"daily tonnage | {k} | {col}", "tons", "During 24 Hrs. ending at 0730 Hrs. on 03-DEC-2026", v, rel, "PDF, SUMMARY",
            "2026-12-02", "2026-12-03", "single day", beyond=True, note="plain http, not authenticated")
rel = "kpt_antares/kpt_antares_teus.pdf"
for k, v in [("KICT", "912"), ("PICT", "717"), ("SAPTL", "4,706"), ("GRAND TOTAL", "6,335")]:
    add("TEU", "KPT", f"daily containers | {k} | Total TEUs", "TEUs", "During 24 Hrs. Ending 0700 Hrs. on 03-DEC-2026", v, rel, "PDF p.2, SUMMARY",
        "2026-12-02", "2026-12-03", "single day", beyond=True, note="plain http, not authenticated")
rel = "web/kpt_tonnage_default.html"
t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", (RAW / rel).read_text("utf-8", "replace"))).split())
echo = re.search(r"From : (\S+) to (\S+)", t)
MON = {m[:3].title(): i for i, m in enumerate(MONTHS, 1)}
iso = [f"{x[7:]}-{MON[x[:3]]:02d}-{x[4:6]}" for x in echo.groups()]
view = []
for sec in ("Imports / Million Tons", "Exports / Million Tons", "Total Imports & Exports / Million Tons"):
    part = t[t.index(sec):]
    for k in ("Bulk Cargo", "General Cargo", "Total Dry Cargo", "Total Liquid Cargo", "Total Cargo"):
        view.append((f"{sec.split(' /')[0]} | {k}", "Million Tons", re.search(k + r" ([\d.]+)", part).group(1), "cargo"))
teus = re.search(r"Total TEU\(s\) in Millions Imports Exports ([\d.]+) ([\d.]+)", t)
view += [("TEUs imports", "TEU(s) in Millions", teus.group(1), "TEU"), ("TEUs exports", "TEU(s) in Millions", teus.group(2), "TEU")]
for metric, unit, v, group in view:
    add(group, "KPT", metric, unit, echo.group(0), v, rel, "tonnage report, default view", iso[0], iso[1], "rolling window", beyond=True,
        note="live view: exports and total differ by 0.001 from the view seen earlier the same day (CP1-D1)")


# ---------------------------------------------------------------- press
def page_text(rel):
    b = re.sub(r"(?s)<(script|style).*?</\1>", " ", (RAW / rel).read_text("utf-8", "replace"))
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", b)).split())


def press(group, port, metric, unit, label, value, rel, s, e, ptype, quote, note=""):
    assert len(quote.split()) < 15, quote
    assert quote.lower() in page_text(rel).lower(), (rel, quote)
    add(group, port, metric, unit, label, value, rel, "article text", s, e, ptype, cls="press", method="typed", quote=quote, note=note)


J = ("2025-07-01", "2026-06-13")
for rel in ("web/press_arynews_kpt_2003.html", "web/press_dailytimes_1508555.html"):
    press("vessel calls", "KPT", "ship calls", "ship calls", "between July 2025 and June 13, 2026", "2,003", rel, *J, "multi-month",
          "Karachi Port handled 2,003 ship calls between July 2025 and June 13, 2026")
rel = "web/press_profit_kpt_fy26.html"
press("vessel calls", "KPT", "vessel calls", "vessel calls", "FY26", "2,115", rel, *fy("2025-26"), "fiscal year",
      "KPT recording 2,115 vessel calls, up 7.36% from 1,970 the previous year")
press("vessel calls", "KPT", "vessel calls", "vessel calls", "the previous year (to FY26)", "1,970", rel, *fy("2024-25"), "fiscal year",
      "KPT recording 2,115 vessel calls, up 7.36% from 1,970 the previous year", "official newsletter shows 1,969 for 2024-25")
a, b = ("2025-07-01", "2026-03-31"), ("2024-07-01", "2025-03-31")
NM = "month not named in article; dates are the Jul-Mar window it appears in, NOT the month"
for rel, qs in [("web/press_profit_pqa_julmar.html", [
        "total handling rising to 36.548 million tonnes", "rising to 36.548 million tonnes from 33.768 million tonnes",
        "vessel calls, which fell by 1.3% to 1,161 ships", "to 1,161 ships compared to 1,176 in the corresponding period",
        "cargo handling easing slightly to 3.629 million tonnes", "3.629 million tonnes from 3.676 million tonnes", "vessel calls declined to 107 from 122"]),
                ("web/press_tribune_pqa_julmar.html", [
        "total cargo handled rising to 36.548 million tonnes from 33.768 million tonnes", "total cargo handled rising to 36.548 million tonnes from 33.768 million tonnes",
        "decreasing marginally to 1,161 vessels from 1,176 vessels", "decreasing marginally to 1,161 vessels from 1,176 vessels",
        "overall cargo volume dropped from 3.676 million tonnes to 3.629 million tonnes", "overall cargo volume dropped from 3.676 million tonnes to 3.629 million tonnes",
        "number of vessels handled decreased from 122 to 107"])]:
    spec = [("cargo", "cargo handled", "million tonnes", "July–March FY2025-26", "36.548", a, "multi-month", 0, ""),
            ("cargo", "cargo handled", "million tonnes", "same period last year (to July–March FY2025-26)", "33.768", b, "multi-month", 1, ""),
            ("vessel calls", "ships handled", "ships", "July–March FY2025-26", "1,161", a, "multi-month", 2, ""),
            ("vessel calls", "ships handled", "ships", "corresponding period last year (to July–March FY2025-26)", "1,176", b, "multi-month", 3, ""),
            ("cargo", "cargo handled, monthly figure", "million tonnes", "monthly (month not named)", "3.629", a, "month not named", 4, NM),
            ("cargo", "cargo handled, monthly comparison figure", "million tonnes", "monthly comparison (month not named)", "3.676", a, "month not named", 5, NM),
            ("vessel calls", "vessel calls, monthly figure", "vessels", "monthly (month not named)", "107", a, "month not named", 6, NM),
            ("vessel calls", "vessel calls, monthly comparison figure", "vessels", "monthly comparison (month not named)", "122", a, "month not named", 6, NM)]
    for group, metric, unit, label, v, (s, e), ptype, qi, note in spec:
        press(group, "PQA", metric, unit, label, v, rel, s, e, ptype, qs[qi], note)

APR = ("2026-04-01", "2026-04-30")
for rel, label, quote, note in [
    ("web/press_brecorder_40418919.html", "'in a single month' (article of April 30, 2026)", "set a new record by handling 111,300 twenty-foot equivalent units", "month not named; published before April ended"),
    ("web/press_profit_april_record.html", "'monthly' (article of April 30, 2026)", "highest-ever monthly container handling, processing 111,300", "month not named; published before April ended"),
    ("web/press_brecorder_40426332.html", "'In April' (article of June 19, 2026)", "In April, the port set a new record by handling 111,300 (TEUs)", ""),
    ("web/press_dailytimes_1510713.html", "'In April' (June 2026 article)", "In April, the port set a new record by handling 111,300 (TEUs)", "")]:
    press("TEU", "KPT", "containers, record month (press-only, D1-A3)", "TEUs", label, "111,300", rel, *APR, "month", quote, note)

# INP-WealthPk (May 11, 2026) citing KPT; only the four figures named in Q-D-13. Appended last so earlier row numbers do not move.
rel = "web/press_inp_kpt_octmar.html"
om, om_prev = ("2025-10-01", "2026-03-31"), ("2024-10-01", "2025-03-31")
for group, metric, unit, label, v, (s, e), quote in [
        ("vessel calls", "ship movement", "vessels", "Oct 2025-March 2026", "1,045", om, "Ship movement rose 5.13% to 1,045 during Oct 2025-March 2026"),
        ("vessel calls", "ship movement", "ships", "a year earlier (to Oct 2025-March 2026)", "994", om_prev, "compared to 994 ships a year earlier"),
        ("cargo", "cargo handled", "million tons", "October 2025–March 2026", "28.335", om, "handled 28.335 million tons of cargo during October 2025–March 2026"),
        ("cargo", "cargo handled", "million tons", "corresponding period of FY25 (to October 2025–March 2026)", "27.717", om_prev, "compared with 27.717 million tons in the corresponding period of FY25")]:
    press(group, "KPT", metric, unit, label, v, rel, s, e, "multi-month", quote, "press citing KPT")

# ---------------------------------------------------------------- write
INTERIM.mkdir(parents=True, exist_ok=True)
for path, head, data in [(OUT, SPEC, rows), (INTERIM / "official_monthly_raw_flags.csv", FLAG, flags),
                         (INTERIM / "pbs_petroleum_all_columns.csv", ["file_period", "column", "row", "measure", "value_as_written"], all_cols)]:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(data)
Path_meta = OUT.with_name(OUT.name + ".meta.json")
Path_meta.write_text(json.dumps({"source": "transcription of the saved files listed per row (scripts/D11_transcribe.py)",
                                 "url": "see column source_url", "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                 "http_status": None, "rows": len(rows), "sha256": sha256(OUT),
                                 "notes": "transcribed file; awaiting CP1-D2 approval"}, indent=2), encoding="utf-8")
log("scripts/D11_transcribe.py", "data/raw/pakistan_official/*", "data/raw/pakistan_official/official_monthly_raw.csv + data/interim/D flags", len(rows),
    f"{len(pbs_files)} PBS files; sha256 {sha256(OUT)[:12]}; awaiting CP1-D2")
print("rows", len(rows), "pbs files", len(pbs_files))
from collections import Counter
print(Counter((f[1], f[2]) for f in flags))
print(Counter(f[8] for f in flags), "pre2024", sum(f[9] == "yes" for f in flags), "beyondC", sum(f[10] == "yes" for f in flags))
