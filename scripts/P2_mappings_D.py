"""Phase 2 Part 2, Lane D: write the lookup tables Tableau Prep joins to (prep/mappings/).

Reads data/raw/pakistan_official/official_monthly_raw.csv and data/interim/D/ only. Writes nothing in
data/raw or data/clean. Every table encodes an approved decision (Q-D-8, 17, 19, 20, 21, 22, 23, 24, 25, 26,
27, 28); the table is the decision written out, Prep only joins to it.
"""
import datetime as dt
import json

import pandas as pd

from D_common import INTERIM, RAW, ROOT, log, sha256

MAP = ROOT / "prep" / "mappings"
REF = INTERIM / "p2_reference"
MAP.mkdir(parents=True, exist_ok=True)
REF.mkdir(parents=True, exist_ok=True)

SRC = RAW / "official_monthly_raw.csv"
sha0 = sha256(SRC)
raw = pd.read_csv(SRC, dtype=str, keep_default_na=False)
fl = pd.read_csv(INTERIM / "official_monthly_raw_flags.csv", dtype=str, keep_default_na=False)
allc = pd.read_csv(INTERIM / "pbs_petroleum_all_columns.csv", dtype=str, keep_default_na=False)
dim = pd.read_csv(ROOT / "data" / "clean" / "dim_port.csv", dtype=str, keep_default_na=False)
d = pd.concat([fl, raw], axis=1)
assert len(d) == 1589


def row_key(r):
    return "~".join([r["port_or_country"], r["metric"], r["period_label_as_written"], r["page_or_table"], r["source_url"]])


assert not raw.apply(lambda c: c.str.contains("~", regex=False)).any().any()  # "~" is the key separator
d["row_key"] = d.apply(row_key, axis=1)
assert d.row_key.is_unique


def num(s):
    s = s.replace(",", "").strip()
    return float("nan") if s in ("", "–", "-") else float(s)


d["n"] = d.value_as_written.map(num)  # checks only


def write(df, name):
    df.to_csv(MAP / name, index=False, encoding="utf-8")
    return len(df)


counts = {}

# ------------------------------------------------------------------ unit_map (R-D2: Q-D-19 A, Q-D-20 A, Q-D-21 A)
M, K = 1_000_000, 1_000
TONS = "'tons' read as metric tonnes (Q-D-19 A)"
UNITS = [  # unit as written, unit_std, multiplier, assumption
    ("000 Tonnes", "tonnes", K, ""),
    ("MT", "tonnes", 1, ""),
    ("Million Tons", "tonnes", M, TONS),
    ("million tons", "tonnes", M, TONS),
    ("M tons", "tonnes", M, TONS),
    ("tons", "tonnes", 1, TONS),
    ("million tonnes", "tonnes", M, ""),
    ("million", "tonnes", M, "KPT dry cargo: only 'million' is written; tonnes assumed from the metric"),
    ("M TEUs", "TEU", M, ""),
    ("Million TEUs", "TEU", M, ""),
    ("million TEUs", "TEU", M, ""),
    ("TEUs in Million", "TEU", M, ""),
    ("TEUs (Mn)", "TEU", M, ""),
    ("TEU(s) in Millions", "TEU", M, ""),
    ("million (tile labelled 'Million Tons')", "TEU", M, "headline tile of TEUs whose label says tons: read as TEU"),
    ("TEUs", "TEU", 1, ""),
    ("TEUS (as labelled)", "TEU", K, "scale inferred: thousand TEU (Q-D-20 A)"),
    ("nos.", "ship calls", 1, ""),
    ("ships", "ship calls", 1, ""),
    ("ship callings", "ship calls", 1, ""),
    ("ship calls", "ship calls", 1, ""),
    ("vessels", "ship calls", 1, ""),
    ("vessel calls", "ship calls", 1, ""),
    ("RUPEES IN MILLION", "PKR million", 1, "not converted (Q-D-21 A)"),
    ("U.S DOLLARS IN THOUSAND", "USD thousand", 1, "not converted (Q-D-21 A)"),
]
unit_map = pd.DataFrame(UNITS, columns=["unit", "unit_std", "unit_multiplier", "unit_assumption"])
assert set(unit_map.unit) == set(d.unit), set(d.unit) ^ set(unit_map.unit)
counts["unit_map"] = write(unit_map, "unit_map.csv")

# ------------------------------------------------------------------ entity_map (R-D3: Q-D-22 A)
names = dict(zip(dim.port_id, dim.port_name_std))
entity_map = pd.DataFrame([
    ("KPT", "port543", "port543", names["port543"]),
    ("PQA", "port775", "port775", names["port775"]),
    ("Pakistan", "Pakistan", "", "Pakistan (national total, no port)"),
], columns=["port_or_country", "entity", "port_id", "entity_name"])
assert set(entity_map.port_or_country) == set(d.port_or_country)
counts["entity_map"] = write(entity_map, "entity_map.csv")

# ------------------------------------------------------------------ gap fill (Q-D-8 A): 5 PBS months x 14 rows from next year's column
want = [str(x) for x in pd.period_range("2023-01", "2026-10", freq="M")]
p = d[d.metric_group == "petroleum imports"].copy()
p["month"] = p.period_start.str[:7]
gaps = [m for m in want if m not in set(p.month)]
assert gaps == ["2024-08", "2024-09", "2024-10", "2024-11", "2025-05"], gaps
fill = []
for g in gaps:
    ya = str(pd.Period(g, "M") + 12)
    later = p[p.month == ya]
    src = allc[(allc.file_period == ya) & (allc.column == "same_month_previous_year")]
    label = pd.Period(g, "M").strftime("%B").upper() + ", " + g[:4]
    for r in src.itertuples():
        metric = f"imports | {r.row} | {r.measure}"
        t = later[later.metric == metric]
        assert len(t) == 1, (g, metric)
        t = t.iloc[0]
        fill.append({"port_or_country": "Pakistan", "metric": metric, "unit": t["unit"], "period_label_as_written": label,
                     "value_as_written": r.value_as_written,
                     "source_name": f"PBS external trade, import file {ya} (same-month-previous-year column), Q-D-8 fill",
                     "source_url": t.source_url, "page_or_table": t.page_or_table + ", same-month-previous-year column",
                     "retrieved_utc": t.retrieved_utc, "entered_by": "Lane D (Claude Sonnet 5.5), Q-D-8 fill for the processed layer",
                     "fill_source_file": f"pbs/import_{ya}", "fill_source_column": "same_month_previous_year"})
fill = pd.DataFrame(fill)
assert len(fill) == 70 and (fill.value_as_written != "").all()
fill["row_key"] = fill.apply(row_key, axis=1)
assert not set(fill.row_key) & set(d.row_key)
counts["pbs_gap_fill"] = write(fill.drop(columns="row_key"), "pbs_gap_fill.csv")

# ------------------------------------------------------------------ period_map (R-D1: Q-D-17 A, Q-D-18 A)
pm = d.groupby("period_label_as_written")[["period_start", "period_end", "period_type"]].agg(lambda s: sorted(set(s)))
assert all(len(v) == 1 for c in pm.columns for v in pm[c])
pm = pm.map(lambda v: v[0]).reset_index()
unnamed = pm.period_type == "month not named"
assert unnamed.sum() == 2  # two labels, 8 rows
pm.loc[unnamed, ["period_start", "period_end"]] = ""  # Q-D-17 A: no date is invented
extra = pd.DataFrame([{"period_label_as_written": f.period_label_as_written, "period_start": f"{m}-01",
                       "period_end": str(pd.Period(m, "M").end_time.date()), "period_type": "month"}
                      for m, f in ((g, fill[fill.period_label_as_written == pd.Period(g, "M").strftime("%B").upper() + ", " + g[:4]].iloc[0]) for g in gaps)])
pm = pd.concat([pm, extra], ignore_index=True).sort_values(["period_start", "period_end", "period_label_as_written"], key=lambda s: s.replace("", "9999")).reset_index(drop=True)
pm["period_note"] = ""
pm.loc[pm.period_type == "month not named", "period_note"] = "month not named: dates empty (Q-D-17 A)"
pm.loc[pm.period_label_as_written.str.contains("April 30, 2026", regex=False), "period_note"] = "label omits the month; April 2026 kept (Q-D-17 A)"
pm.loc[pm.period_label_as_written == "MARCH 2025 – MARCH 2026", "period_note"] = "as written, 13 calendar months (Q-D-17 A)"
pm.loc[pm.period_label_as_written.isin(extra.period_label_as_written), "period_note"] = "label of a Q-D-8 fill row (month has no PBS file)"
assert set(d.period_label_as_written) <= set(pm.period_label_as_written) and len(pm) == 95
counts["period_map"] = write(pm, "period_map.csv")

# ------------------------------------------------------------------ vcall_map (R-D6: Q-D-12 A, Q-D-28 A)
vcall = pd.DataFrame([
    ("vessels | TOTAL", "official", "KPT newsletter, FY table: printed total"),
    ("ship movement | TOTAL", "official", "KPT newsletter, ship movement total"),
    ("vessel calls | total", "official", "KPT sample newsletter Apr-Jun 2026"),
    ("PORT TOTALS | TOTAL NO. OF SHIPS", "official", "PQA website port performance table"),
    ("ship calls", "press", "press citing KPT"),
    ("vessel calls", "press", "press citing KPT"),
    ("ships handled", "press", "press citing PQA"),
    ("ship movement", "press", "INP-WealthPk citing KPT"),
], columns=["metric", "v12_class", "v12_note"])
assert set(vcall.metric) <= set(d.metric)
counts["vcall_map"] = write(vcall, "vcall_map.csv")

# ------------------------------------------------------------------ row_flags (Q-D-25 A, Q-D-26 A, Q-D-27 B)
first = {(r.month, r.metric): r for r in p.itertuples()}


def later_cols(column, shift):
    out = {}
    for r in allc[allc.column == column].itertuples():
        out[(str(pd.Period(r.file_period, "M") - shift), f"imports | {r.row} | {r.measure}")] = (num(r.value_as_written), r.value_as_written, r.file_period)
    return out


prev, year = later_cols("previous_month", 1), later_cols("same_month_previous_year", 12)
flags = {}
n_rev = 0
for (month, metric), r in first.items():
    cand = None
    if (month, metric) in year and year[(month, metric)][0] == year[(month, metric)][0]:
        cand = ("same month previous year", year[(month, metric)])
    elif (month, metric) in prev and prev[(month, metric)][0] == prev[(month, metric)][0]:
        cand = ("previous month", prev[(month, metric)])
    if cand and r.n == r.n and abs(cand[1][0] - r.n) > 1:
        n_rev += 1
        flags[r.row_key] = {"revision_note": f"later PBS file {cand[1][2]} ('{cand[0]}' column) gives {cand[1][1]}; first publication kept (Q-D-25 A)", "check_flag": "", "value_override": ""}
assert n_rev == 110, n_rev

q = d[d.source_file == "web/pqa_port_performance.html"]
for y, g in q.groupby("period_label_as_written"):
    s = g[g.metric.str.endswith("No. of Ships")].n.sum()
    tot_row = g[g.metric == "PORT TOTALS | TOTAL NO. OF SHIPS"].iloc[0]
    if int(s) != int(num(tot_row.value_as_written)):
        flags[tot_row.row_key] = {"revision_note": "", "check_flag": f"terminal ship counts add to {int(s):,}; printed TOTAL NO. OF SHIPS {int(num(tot_row.value_as_written)):,} used (Q-D-26 A)", "value_override": ""}
assert sum(1 for v in flags.values() if v["check_flag"]) == 3

dec = d[d.source_file.str.contains("oct-dec_2025") & (d.period_label_as_written == "DEC, 25") & d.metric.str.startswith("IMPORTS & EXPORTS | ")]
dv = {m.split(" | ")[1]: num(v) for m, v in zip(dec.metric, dec.value_as_written)}
comp = round(dv["Dry General Cargo"] + dv["Dry Bulk Cargo"], 3)
assert comp == 3.469 and dv["Total Dry Cargo"] == 3.496
k27 = dec[dec.metric == "IMPORTS & EXPORTS | Total Dry Cargo"].row_key.iloc[0]
flags[k27] = {"revision_note": "", "check_flag": "corrected (Q-D-27 B): printed 3.496; Dry General + Dry Bulk components add to 3.469; value_std uses 3.469", "value_override": "3.469"}
row_flags = pd.DataFrame([{"row_key": k, **v} for k, v in flags.items()])
assert len(row_flags) == 114
counts["row_flags"] = write(row_flags, "row_flags.csv")

# ------------------------------------------------------------------ source_rank (R-D4: Q-D-23 A, Q-D-24 A)
PUB = {  # publication date used to order sources (basis written in the audit table)
    "kpt_newsletters/KPT_newsletter_vol48_30-07-2024.pdf": ("2024-07-30", "date in the file name"),
    "kpt_newsletters/KPT_newsletter_jan-mar_2025.pdf": ("2025-03-31", "proxy: end of the quarter covered"),
    "kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf": ("2025-06-30", "proxy: end of the quarter covered"),
    "kpt_newsletters/KPT_newsletter_jan-mar_2026.pdf": ("2026-03-31", "proxy: end of the quarter covered"),
    "samples/KPT_newsletter_apr-jun_2026.pdf": ("2026-06-30", "proxy: end of the quarter covered"),
    "samples/MoMA_yearbook_2024-25.pdf": ("2025-06-30", "proxy: end of the fiscal year covered"),
}
KPT = "KPT"
FIGS = [  # figure_id, figure, [(source_file, metric, label, form)]
    ("C01", "KPT ship total FY 2023-24 (Q-D-23)", [("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "vessels | TOTAL", "2023-24", "table"),
                                                  ("kpt_newsletters/KPT_newsletter_vol48_30-07-2024.pdf", "ship movement | TOTAL", "2023-24 (JULY-JUNE)", "table")]),
    ("C02", "KPT ship total Jan-Mar 2025", [("kpt_newsletters/KPT_newsletter_jan-mar_2026.pdf", "ship movement | TOTAL", "JAN - MAR, 2025", "table"),
                                          ("kpt_newsletters/KPT_newsletter_jan-mar_2025.pdf", "ship movement | TOTAL", "2025 (JAN-MAR)", "table")]),
    ("C03", "KPT container ships Jan-Mar 2025", [("kpt_newsletters/KPT_newsletter_jan-mar_2026.pdf", "ship movement | Container", "JAN - MAR, 2025", "table"),
                                               ("kpt_newsletters/KPT_newsletter_jan-mar_2025.pdf", "ship movement | Container Ships", "2025 (JAN-MAR)", "table")]),
    ("C04", "KPT total cargo FY 2023-24", [("web/kpt_port_statistics.html", "Cargo by Category | TOTAL", "2023-24", "table"),
                                          ("samples/MoMA_yearbook_2024-25.pdf", "IMPORTS & EXPORTS | TOTAL", "2023-24 (1 JULY - 30 JUN)", "table"),
                                          ("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "IMPORTS & EXPORTS | TOTAL", "2023-24 (1 JULY - 30 JUN)", "table"),
                                          ("kpt_newsletters/KPT_newsletter_vol48_30-07-2024.pdf", "IMPORTS & EXPORTS | TOTAL", "2023-24 (JULY-JUNE)", "table")]),
    ("C05", "KPT total cargo FY 2024-25", [("web/kpt_port_statistics.html", "Cargo by Category | TOTAL", "2024-25", "table"),
                                          ("samples/MoMA_yearbook_2024-25.pdf", "IMPORTS & EXPORTS | TOTAL", "2024-25 (1 JULY - 30 JUN)", "table"),
                                          ("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "IMPORTS & EXPORTS | TOTAL", "2024-25 (1 JULY - 30 JUN)", "table")]),
    ("C06", "KPT dry general cargo FY 2024-25", [("web/kpt_port_statistics.html", "Cargo by Category | Dry General Cargo", "2024-25", "table"),
                                                ("samples/MoMA_yearbook_2024-25.pdf", "IMPORTS & EXPORTS | Dry General Cargo", "2024-25 (1 JULY - 30 JUN)", "table"),
                                                ("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "IMPORTS & EXPORTS | Dry General Cargo", "2024-25 (1 JULY - 30 JUN)", "table")]),
    ("C07", "KPT import TEUs FY 2023-24", [("web/kpt_port_statistics.html", "Containers Import & Export | Import TEUs", "2023-24", "table"),
                                          ("samples/MoMA_yearbook_2024-25.pdf", "containers | No. of Import", "2023-24 (1 JULY - 30 JUN)", "table"),
                                          ("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "containers | No. of Import", "2023-24 (1 JULY - 30 JUN)", "table"),
                                          ("kpt_newsletters/KPT_newsletter_vol48_30-07-2024.pdf", "containers | No. of Import", "2023-24 (JULY-JUNE)", "table")]),
    ("C08", "KPT import TEUs FY 2024-25", [("web/kpt_port_statistics.html", "Containers Import & Export | Import TEUs", "2024-25", "table"),
                                          ("samples/MoMA_yearbook_2024-25.pdf", "containers | No. of Import", "2024-25 (1 JULY - 30 JUN)", "table"),
                                          ("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "containers | No. of Import", "2024-25 (1 JULY - 30 JUN)", "table")]),
    ("C09", "KPT ship calls FY 2024-25 (official vs press)", [("kpt_newsletters/KPT_newsletter_apr-jun_2025.pdf", "vessels | TOTAL", "2024-25", "table"),
                                                            ("web/press_profit_kpt_fy26.html", "vessel calls", "the previous year (to FY26)", "press")]),
    ("C10", "KPT liquid bulk FY 2025-26 (same web page)", [("web/kpt_port_statistics.html", "Cargo by Category | Liquid Bulk Cargo", "2025-26", "table"),
                                                          ("web/kpt_port_statistics.html", "headline | liquid bulk cargo", "FY 2025-26", "prose")]),
    ("C11", "KPT KICT TEUs FY 2025-26", [("web/kpt_port_statistics.html", "Containers Terminal-wise | KICT", "2025-26", "table"),
                                        ("web/kpt_port_statistics.html", "headline | KICT containers (text)", "FY 2025-26", "prose"),
                                        ("samples/KPT_newsletter_apr-jun_2026.pdf", "containers KICT (p.5 chart)", "Fiscal Year 2025–26", "chart"),
                                        ("samples/KPT_newsletter_apr-jun_2026.pdf", "containers KICT (p.5 text)", "Fiscal Year 2025–26", "prose")]),
    ("C12", "PQA container vessels FY 2024-25 (same Year Book)", [("samples/MoMA_yearbook_2024-25.pdf", "Port Callings Distribution | Container vessels", "fiscal year 2024–25 (chapter year; chart has no period label)", "chart"),
                                                                 ("samples/MoMA_yearbook_2024-25.pdf", "container vessels called (text)", "fiscal year 2024–25", "prose")]),
]
rank_rows, audit = [], []
for fid, fig, members in FIGS:
    rows = []
    for src, metric, label, form in members:
        x = d[(d.source_file == src) & (d.metric == metric) & (d.period_label_as_written == label)]
        assert len(x) == 1, (fid, src, metric, label, len(x))
        x = x.iloc[0]
        if src.startswith("web/"):
            pub, basis = x.retrieved_utc[:10], "undated page: date retrieved (Q-D-24 A)"
        else:
            pub, basis = PUB[src]
        rows.append({"x": x, "form": form, "cls": 1 if x.source_class == "press" else 0, "ftier": 1 if form in ("prose", "press") else 0, "pub": pub, "basis": basis})
    keys = sorted({(r["cls"], r["ftier"], -int(r["pub"].replace("-", ""))) for r in rows})
    for r in rows:
        rank = keys.index((r["cls"], r["ftier"], -int(r["pub"].replace("-", "")))) + 1
        x = r["x"]
        reason = "official before press" if len({q["cls"] for q in rows}) > 1 else ""
        if len({q["ftier"] for q in rows}) > 1 and not reason:
            reason = "table or chart before headline or prose, then latest"
        if not reason:
            reason = "latest publication"
        if fid == "C01":
            reason = "Q-D-23 A: latest publication"
        rank_rows.append({"row_key": x.row_key, "figure_id": fid, "figure": fig, "source_rank": rank, "rank_reason": f"{reason}; date used {r['pub']}"})
        audit.append({"figure_id": fid, "figure": fig, "source_rank": rank, "value_as_written": x.value_as_written, "unit": x.unit, "source_file": x.source_file,
                      "page_or_table": x.page_or_table, "form": r["form"], "source_class": x.source_class, "date_used": r["pub"], "date_basis": r["basis"]})
source_rank = pd.DataFrame(rank_rows)
audit = pd.DataFrame(audit)
assert source_rank.row_key.is_unique
counts["source_rank"] = write(source_rank, "source_rank.csv")
audit.to_csv(REF / "source_rank_audit.csv", index=False, encoding="utf-8")

# which figures change their rank-1 value if web pages did not outrank dated PDFs (question for the group)
web_first = audit[(audit.source_rank == 1) & audit.source_file.str.startswith("web/")]
(REF / "D_mapping_counts.json").write_text(json.dumps({"rows_per_mapping_file": counts, "revision_rows": n_rev, "raw_sha256": sha0,
                                                       "web_rank1_figures": list(web_first.figure_id)}, indent=2), encoding="utf-8")
assert sha256(SRC) == sha0
for f in sorted(MAP.glob("*.csv")):
    pass
log("scripts/P2_mappings_D.py", "data/raw/pakistan_official/official_monthly_raw.csv (read only), data/interim/D, data/clean/dim_port.csv",
    "prep/mappings/*.csv (8 lookup tables) + data/interim/D/p2_reference/source_rank_audit.csv", sum(counts.values()), "; ".join(f"{k} {v}" for k, v in counts.items()) + f"; raw sha256 {sha0[:12]} unchanged")
print(counts)
print(audit.sort_values(["figure_id", "source_rank"])[["figure_id", "source_rank", "value_as_written", "source_file", "date_used", "form"]].to_string(index=False))
print("rank-1 from web:", list(web_first.figure_id))
