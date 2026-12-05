"""CP2-D-profile: profile official_monthly_raw.csv and propose rules R-D1..R-D6. Applies NO rule.

Reads data/raw/ and data/interim/ only. Writes reports/checkpoints/CP2-D-profile.html and three
proposal drafts in data/interim/D/ (D13_*). Numbers are parsed from text only for profiling.
"""
import base64
import datetime as dt
import html
import io
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

from D_common import INTERIM, RAW, ROOT, log, sha256

SRC = RAW / "official_monthly_raw.csv"
sha_before = sha256(SRC)
raw = pd.read_csv(SRC, dtype=str, keep_default_na=False)
fl = pd.read_csv(INTERIM / "official_monthly_raw_flags.csv", dtype=str, keep_default_na=False)
allc = pd.read_csv(INTERIM / "pbs_petroleum_all_columns.csv", dtype=str, keep_default_na=False)
dim = pd.read_csv(ROOT / "data" / "clean" / "dim_port.csv", dtype=str, keep_default_na=False)
assert len(raw) == len(fl) == 1589
d = pd.concat([fl, raw], axis=1)
SPEC = list(raw.columns)
BLUE, ORANGE, GREY, LIGHT = "#2a78d6", "#eb6834", "#8a8a86", "#f0efec"


def num(s):
    s = s.replace(",", "").strip()
    return float("nan") if s in ("", "–", "-") else float(s)


d["n"] = d.value_as_written.map(num)
allc["n"] = allc.value_as_written.map(num)


def png(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=95, bbox_inches="tight")
    plt.close(fig)
    return '<img src="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '">'


def table(df):
    return df.to_html(classes="t", index=False, escape=True, na_rep="")


def fmt(x):
    if x != x:
        return "NULL"
    return f"{x:,.0f}" if abs(x - round(x)) < 1e-9 else f"{x:,.3f}"


for ax_key, ax_val in [("axes.spines.top", False), ("axes.spines.right", False), ("axes.titlesize", 9), ("font.size", 8)]:
    plt.rcParams[ax_key] = ax_val

# ------------------------------------------------------------------ R-D2 units (proposal only)
M, K = 1_000_000, 1_000
UNIT = {  # unit as written: (proposed unit_std, factor, why)
    "000 Tonnes": ("tonnes", K, "thousands of tonnes"),
    "MT": ("tonnes", 1, "PBS quantity: metric tonnes"),
    "Million Tons": ("tonnes", M, "'Tons' read as metric tonnes (Q-D-19)"),
    "million tons": ("tonnes", M, "'tons' read as metric tonnes (Q-D-19)"),
    "M tons": ("tonnes", M, "'tons' read as metric tonnes (Q-D-19)"),
    "million tonnes": ("tonnes", M, "stated"),
    "million": ("tonnes", M, "KPT dry cargo, the text gives only 'million'"),
    "tons": ("tonnes", 1, "'tons' read as metric tonnes (Q-D-19)"),
    "M TEUs": ("TEU", M, "stated"),
    "Million TEUs": ("TEU", M, "stated"),
    "million TEUs": ("TEU", M, "stated"),
    "TEUs in Million": ("TEU", M, "stated"),
    "TEUs (Mn)": ("TEU", M, "stated"),
    "TEU(s) in Millions": ("TEU", M, "stated"),
    "million (tile labelled 'Million Tons')": ("TEU", M, "tile headed TEUs, label says tons: label read as an error"),
    "TEUs": ("TEU", 1, "plain counts"),
    "TEUS (as labelled)": ("TEU", K, "scale NOT printed; ×1,000 inferred (Q-D-20)"),
    "nos.": ("ship calls", 1, "count"),
    "ships": ("ship calls", 1, "count"),
    "ship callings": ("ship calls", 1, "count"),
    "ship calls": ("ship calls", 1, "count"),
    "vessels": ("ship calls", 1, "count"),
    "vessel calls": ("ship calls", 1, "count"),
    "RUPEES IN MILLION": ("PKR million", 1, "money: not converted (Q-D-21)"),
    "U.S DOLLARS IN THOUSAND": ("USD thousand", 1, "money: not converted (Q-D-21)"),
}
missing_units = sorted(set(d.unit) - set(UNIT))
assert not missing_units, missing_units
d["unit_std_prop"] = d.unit.map(lambda u: UNIT[u][0])
d["value_std_prop"] = d.n * d.unit.map(lambda u: UNIT[u][1])

unit_t = (d.groupby(["unit", "metric_group"]).agg(rows=("n", "size"), official=("source_class", lambda s: int((s == "official").sum())),
                                                   press=("source_class", lambda s: int((s == "press").sum())),
                                                   ports=("port_or_country", lambda s: ", ".join(sorted(set(s))))).reset_index())
unit_t["proposed unit_std"] = unit_t.unit.map(lambda u: UNIT[u][0])
unit_t["factor"] = unit_t.unit.map(lambda u: f"× {UNIT[u][1]:,}")
unit_t["example: as written → value_std"] = [
    (lambda r: f"{r.value_as_written} → {fmt(r.value_std_prop)}")(d[(d.unit == u) & (d.metric_group == g)].dropna(subset=["n"]).iloc[0])
    for u, g in zip(unit_t.unit, unit_t.metric_group)]
unit_t["basis"] = unit_t.unit.map(lambda u: UNIT[u][2])
unit_t = unit_t.rename(columns={"unit": "unit as written"})
unit_t.to_csv(INTERIM / "D13_unit_map_proposed.csv", index=False, encoding="utf-8")
assert unit_t.rows.sum() == 1589

# ------------------------------------------------------------------ R-D1 periods (proposal only)
per = (d.groupby(["period_label_as_written", "period_start", "period_end", "period_type"])
       .agg(rows=("n", "size"), ports=("port_or_country", lambda s: ", ".join(sorted(set(s)))),
            press=("source_class", lambda s: int((s == "press").sum())), freeze=("freeze_status", lambda s: ", ".join(sorted(set(s)))))
       .reset_index().sort_values(["period_start", "period_end", "period_label_as_written"]))
per["proposed period_start"], per["proposed period_end"], per["proposed period_type"] = per.period_start, per.period_end, per.period_type
per["note"] = ""
unnamed = per.period_type == "month not named"
per.loc[unnamed, ["proposed period_start", "proposed period_end"]] = "NULL"
per.loc[unnamed, "note"] = "today holds the article window; month unknown (Q-D-17)"
april = per.period_label_as_written.str.contains("April 30, 2026", regex=False)
per.loc[april, "note"] = "label does not name the month; mapped to 2026-04 (Q-D-17)"
per.loc[per.period_label_as_written == "MARCH 2025 – MARCH 2026", "note"] = "13 calendar months; the same page also says 'last 12 months' (Q-D-17)"
per.loc[per.freeze != "within", "note"] += " ends after the 27 Nov freeze (Q-D-10)"
per = per.rename(columns={"period_label_as_written": "period label as written", "period_start": "start now (flags)", "period_end": "end now (flags)", "period_type": "type now (flags)"})
per = per[["period label as written", "ports", "rows", "press", "proposed period_start", "proposed period_end", "proposed period_type", "start now (flags)", "end now (flags)", "freeze", "note"]]
per.to_csv(INTERIM / "D13_period_map_proposed.csv", index=False, encoding="utf-8")
assert per.rows.sum() == 1589
n_labels = per["period label as written"].nunique()
n_unnamed, n_april30, n_mar = int(per[unnamed.reindex(per.index)].rows.sum()), int(per[per.note.str.contains("does not name")].rows.sum()), int(per[per["period label as written"] == "MARCH 2025 – MARCH 2026"].rows.sum())

# consecutive cumulatives from one source (same entity, metric, source, start; ends one month apart; both > 1 month)
cum = []
for key, g in d[d.period_start != ""].groupby(["port_or_country", "metric", "source_name", "period_start"]):
    g = g.drop_duplicates("period_end").sort_values("period_end")
    ends = [pd.Period(x[:7], "M") for x in g.period_end]
    for a, b in zip(ends, ends[1:]):
        if (b - a).n == 1:
            cum.append(key)
n_cum = len(cum)

# ------------------------------------------------------------------ R-D3 ports
PORT = {"KPT": "port543", "PQA": "port775", "Pakistan": ""}
names = dict(zip(dim.port_id, dim.port_name_std))
assert names["port543"] == "Karachi" and "Qasim" in names["port775"]
d["port_id_prop"] = d.port_or_country.map(PORT)
assert d.port_id_prop.notna().all()

# ------------------------------------------------------------------ PBS evidence
p = d[d.metric_group == "petroleum imports"].copy()
p["month"] = p.period_start.str[:7]
p["row"] = p.metric.str.split(" | ", regex=False).str[1]
p["measure"] = p.metric.str.split(" | ", regex=False).str[2]
first = {(r.month, r.row, r.measure): r.n for r in p.itertuples()}
want = [str(x) for x in pd.period_range("2023-01", "2026-10", freq="M")]
gaps = [m for m in want if m not in set(p.month)]


def later(column, shift):
    out = {}
    for r in allc[allc.column == column].itertuples():
        out[(str(pd.Period(r.file_period, "M") - shift), r.row, r.measure)] = (r.n, r.value_as_written, r.file_period)
    return out


prev, year = later("previous_month", 1), later("same_month_previous_year", 12)


def diffs(src):
    return [(k, first[k], v[0], v[2]) for k, v in src.items() if k in first and v[0] == v[0] and first[k] == first[k] and abs(first[k] - v[0]) > 1]


rev_prev, rev_year = diffs(prev), diffs(year)
latest = {k: (year[k] if k in year and year[k][0] == year[k][0] else prev.get(k)) for k in first}
n_rev_rows = sum(1 for k, v in latest.items() if v and v[0] == v[0] and first[k] == first[k] and abs(first[k] - v[0]) > 1)
G = ("D. PETROLEUM GROUP", "value dollars")
grp_prev = sorted([x for x in rev_prev if x[0][1:] == G])
grp_year = sorted([x for x in rev_year if x[0][1:] == G])

fill = []
for g in gaps:
    for k, v in sorted(year.items()):
        if k[0] == g:
            pv_ = prev.get(k)
            fill.append({"missing month": g, "row": k[1], "measure": k[2], "A: next year's 'same month' column": v[1], "from file": v[2],
                         "B: next month's 'previous month' column": pv_[1] if pv_ else "(no file)"})
fill = pd.DataFrame(fill)
assert len(fill) == 70, len(fill)
both = fill[fill["B: next month's 'previous month' column"] != "(no file)"]
n_both, n_both_diff = len(both), int(sum(abs(num(a) - num(b)) > 1 for a, b in zip(both["A: next year's 'same month' column"], both["B: next month's 'previous month' column"])
                                         if num(a) == num(a) and num(b) == num(b)))

# ------------------------------------------------------------------ Q-D-10 / Q-D-14
m10 = (d.beyond_fallback_C == "yes") & d.period_type.isin(["rolling window", "single day"])
m14 = (d.pre_2024 == "yes") & (d.metric_group != "petroleum imports")
n10, n14, n_beyond, n_pre = int(m10.sum()), int(m14.sum()), int((d.beyond_fallback_C == "yes").sum()), int((d.pre_2024 == "yes").sum())
assert (n10, n14) == (36, 218)
assert m10.sum() == (d.freeze_status != "within").sum() and (m10 == (d.freeze_status != "within")).all()
SHOW = ["port_or_country", "metric", "unit", "period_label_as_written", "value_as_written", "period_start", "period_end"]
v14 = d[m14 & (d.metric == "PORT TOTALS | TOTAL NO. OF SHIPS")]


# ------------------------------------------------------------------ conflicts
def pick(src, metric, label):
    x = d[d.source_file.str.contains(src, regex=False) & (d.metric == metric) & d.period_label_as_written.str.contains(label, regex=False)]
    assert len(x) >= 1, (src, metric, label)
    return x.iloc[0]


YB, AJ, V48, WEB, JM25, JM26, AJ26 = "MoMA", "apr-jun_2025", "vol48", "kpt_port_statistics", "jan-mar_2025", "jan-mar_2026", "apr-jun_2026"
CONF = [
    ("KPT ship total FY 2023-24", "ship calls", (AJ, "vessels | TOTAL", "2023-24"), (V48, "ship movement | TOTAL", "2023-24"), "two publications (Q-D-23)"),
    ("KPT ship total Jan–Mar 2025", "ship calls", (JM26, "ship movement | TOTAL", "2025"), (JM25, "ship movement | TOTAL", "2025"), "two publications"),
    ("KPT container ships Jan–Mar 2025", "ship calls", (JM26, "ship movement | Container", "2025"), (JM25, "ship movement | Container Ships", "2025"), "two publications"),
    ("KPT total cargo FY 2023-24", "tonnes", (YB, "IMPORTS & EXPORTS | TOTAL", "2023-24"), (V48, "IMPORTS & EXPORTS | TOTAL", "2023-24"), "two publications"),
    ("KPT total cargo FY 2024-25", "tonnes", (YB, "IMPORTS & EXPORTS | TOTAL", "2024-25"), (WEB, "Cargo by Category | TOTAL", "2024-25"), "two publications"),
    ("KPT dry general cargo FY 2024-25", "tonnes", (YB, "IMPORTS & EXPORTS | Dry General Cargo", "2024-25"), (WEB, "Cargo by Category | Dry General Cargo", "2024-25"), "two publications"),
    ("KPT import TEUs FY 2023-24", "TEU", (AJ, "containers | No. of Import", "2023-24"), (V48, "containers | No. of Import", "2023-24"), "two publications"),
    ("KPT import TEUs FY 2024-25", "TEU", (AJ, "containers | No. of Import", "2024-25"), (WEB, "Containers Import & Export | Import TEUs", "2024-25"), "two publications"),
    ("KPT ships FY 2024-25", "ship calls", (AJ, "vessels | TOTAL", "2024-25"), ("press_profit_kpt", "vessel calls", "previous"), "official vs press"),
    ("KPT liquid bulk FY 2025-26", "tonnes", (WEB, "Cargo by Category | Liquid Bulk Cargo", "2025-26"), (WEB, "headline | liquid bulk cargo", "FY"), "same web page: table vs headline"),
    ("KPT KICT TEUs FY 2025-26", "TEU", (AJ26, "containers KICT (p.5 chart)", "2025"), (AJ26, "containers KICT (p.5 text)", "2025"), "same page: chart vs text"),
    ("PQA container vessels FY 2024-25", "ship calls", (YB, "Port Callings Distribution | Container vessels", "2024"), (YB, "container vessels called (text)", "2024"), "same Year Book: chart vs text"),
]
conf = []
for what, u, a_, b_, kind in CONF:
    a, b = pick(*a_), pick(*b_)
    conf.append({"figure": what, "kind": kind, "value A": a.value_as_written, "source A": f"{a_[0]} · {a.page_or_table}", "value B": b.value_as_written,
                 "source B": f"{b_[0]} · {b.page_or_table}", "diff % of B": round(100 * (a.value_std_prop - b.value_std_prop) / b.value_std_prop, 3)})
conf = pd.DataFrame(conf)

kpt23_a = d[d.source_file.str.contains(AJ) & (d.period_label_as_written == "2023-24") & d.metric.str.startswith("vessels | ")]
kpt23_b = d[d.source_file.str.contains(V48) & d.period_label_as_written.str.contains("2023-24") & d.metric.str.startswith("ship movement | ")]
kpt23 = pd.concat([kpt23_a, kpt23_b])[["source_file", "page_or_table", "metric", "value_as_written"]]
types = ("CONTAINER", "TANKER", "BULK", "GENERAL CARGO", "CAR CARRIER", "MISC (Navy, Bunker, Repair etc.)")
sum_a = sum(kpt23_a[kpt23_a.metric == f"vessels | {t}"].n.iloc[0] for t in types)
assert sum_a == 1764, sum_a

# PQA ship-count check
q = d[d.source_file == "web/pqa_port_performance.html"]
pqa = []
for y, g in q.groupby("period_label_as_written"):
    s = g[g.metric.str.endswith("No. of Ships")].n.sum()
    t = g[g.metric == "PORT TOTALS | TOTAL NO. OF SHIPS"].n.iloc[0]
    blank = ", ".join(g[g.metric.str.endswith("No. of Ships") & g.n.isna()].metric.str.split("-").str[0]) or "none"
    pqa.append({"fiscal year": y[-7:], "sum of terminal ship counts": int(s), "TOTAL NO. OF SHIPS": int(t), "difference": int(s - t), "blank terminal cells": blank})
pqa = pd.DataFrame(pqa)

dec = d[d.source_file.str.contains("oct-dec_2025") & (d.period_label_as_written == "DEC, 25") & d.metric.str.startswith("IMPORTS & EXPORTS | ")]
dv = dict(zip(dec.metric.str.split(" | ", regex=False).str[1], dec.n))
dec_calc = dv["Dry General Cargo"] + dv["Dry Bulk Cargo"]
assert abs(dv["Total Dry Cargo"] - 3.496) < 1e-9 and abs(dec_calc - 3.469) < 1e-9

six = pd.DataFrame([
    ("F1", "PBS: no import file for 5 months", ", ".join(gaps), "0 rows present; 70 could be filled", "Q-D-8"),
    ("F2", "PBS: next month's 'previous month' column differs from first publication", f"{len(grp_prev)} group-dollar months; {len(rev_prev)} cells in all", "; ".join(f"{k[0]}: {a:,.0f} → {b:,.0f}" for k, a, b, _ in grp_prev), "Q-D-25"),
    ("F3", "PBS: next year's 'same month' column differs from first publication", f"{len(grp_year)} group-dollar months; {len(rev_year)} cells in all", "; ".join(f"{k[0]}: {a:,.0f} → {b:,.0f}" for k, a, b, _ in grp_year[:6]) + " …", "Q-D-25"),
    ("F4", "PQA: terminal ship counts do not add up to TOTAL NO. OF SHIPS", f"{(pqa.difference != 0).sum()} of 5 years", "; ".join(f"{r['fiscal year']}: {r['sum of terminal ship counts']} vs {r['TOTAL NO. OF SHIPS']}" for _, r in pqa[pqa.difference != 0].iterrows()), "Q-D-26"),
    ("F5", "KPT Dec 2025: combined Total Dry Cargo does not equal its components", "1 value, 3 sums fail", f"printed 3.496; components 3.469; grand total {dv['TOTAL']:.3f}", "Q-D-27"),
    ("F6", "KPT FY 2023-24: ship types do not add to the printed total (apr-jun 2025)", "1 total", f"types {sum_a:,.0f} vs printed 1,767; vol48 prints 1,751 (adds up)", "Q-D-23"),
], columns=["#", "failed check", "size", "evidence", "question"])

# ------------------------------------------------------------------ R-D6 validation periods draft
v = d[d.metric_group == "vessel calls"]


def vrow(src, metric, label, cls, rank, note=""):
    x = v[v.source_file.str.contains(src, regex=False) & (v.metric == metric) & v.period_label_as_written.str.contains(label, regex=False)]
    assert len(x) >= 1 and x.n.nunique() == 1, (src, metric, label, len(x))
    r = x.iloc[0]
    days = (dt.date.fromisoformat(r.period_end) - dt.date.fromisoformat(r.period_start)).days + 1
    return {"port": r.port_or_country, "port_id": r.port_id_prop, "period_start": r.period_start, "period_end": r.period_end, "days": days,
            "official_calls": int(r.n), "source_class": cls, "proposed source_rank": rank, "source": r.source_name, "file": r.source_file,
            "location": r.page_or_table, "wording": r.metric, "source_url": r.source_url, "note": note}


official = [
    vrow(AJ, "vessels | TOTAL", "2023-24", "official", "1 (Q-D-23)", "ship types add to 1,764; equals printed arrivals"),
    vrow(V48, "ship movement | TOTAL", "2023-24", "official", "2 (Q-D-23)", "ship types add up"),
    vrow(AJ, "vessels | TOTAL", "2024-25", "official", "1", "press prints 1,970"),
    vrow(JM26, "ship movement | TOTAL", "2025", "official", "1", "later publication"),
    vrow(JM25, "ship movement | TOTAL", "2025", "official", "2", "earlier publication"),
    vrow(AJ26, "vessel calls | total", "2025", "official", "1", ""),
    vrow(JM26, "ship movement | TOTAL", "2026", "official", "1", "inside FY 2025-26; includes 28 Feb 2026"),
]
for y in ["2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]:
    t = pqa[pqa["fiscal year"] == y].iloc[0]
    note = f"terminal sum {t['sum of terminal ship counts']} differs (Q-D-26)" if t.difference else ""
    if y < "2023-24":
        note = (note + "; " if note else "") + "pre-2024: lost if Q-D-14 excludes"
    official.append(vrow("pqa_port_performance", "PORT TOTALS | TOTAL NO. OF SHIPS", y, "official", "1", note))
official = pd.DataFrame(official).sort_values(["port", "period_start", "period_end", "proposed source_rank"])

press = []
for (pt, st, en, val), g in v[(v.source_class == "press") & (v.period_type != "month not named")].groupby(["port_or_country", "period_start", "period_end", "value_as_written"]):
    r = g.iloc[0]
    press.append({"port": pt, "port_id": r.port_id_prop, "period_start": st, "period_end": en,
                  "days": (dt.date.fromisoformat(en) - dt.date.fromisoformat(st)).days + 1, "official_calls": int(r.n), "source_class": "press",
                  "proposed source_rank": "separate class", "source": "; ".join(sorted(set(g.source_name))), "file": "; ".join(sorted(set(g.source_file))),
                  "location": r.page_or_table, "wording": r.metric, "source_url": " ; ".join(sorted(set(g.source_url))), "note": f"{len(g)} raw row(s)"})
press = pd.DataFrame(press)
excl = v[(v.metric == "vessels handled") | ((v.period_type == "month not named") & v.metric.str.startswith("vessel calls"))].drop_duplicates(["port_or_country", "value_as_written"])
excl = excl[["port_or_country", "metric", "period_label_as_written", "value_as_written", "source_class", "source_url"]]
vp = pd.concat([official, press], ignore_index=True)
vp.to_csv(INTERIM / "D13_validation_periods_draft.csv", index=False, encoding="utf-8")
n_off, n_off_periods = len(official), len(official.drop_duplicates(["port", "period_start", "period_end"]))
VSHOW = ["port", "port_id", "period_start", "period_end", "days", "official_calls", "proposed source_rank", "source", "location", "wording", "note"]


# ------------------------------------------------------------------ pictures: profile
def hist_fig():
    combos = [(g, u) for (g, u), x in d.dropna(subset=["n"]).groupby(["metric_group", "unit"]) if len(x) >= 10]
    cols = 4
    rows = -(-len(combos) // cols)
    fig, axs = plt.subplots(rows, cols, figsize=(14, 2.3 * rows))
    for ax, (g, u) in zip(axs.flat, combos):
        x = d[(d.metric_group == g) & (d.unit == u)].n.dropna()
        ax.hist(x, bins=25, color=BLUE)
        ax.set_title(f"{g} · {u} (n={len(x)})", fontsize=8)
    for ax in axs.flat[len(combos):]:
        ax.axis("off")
    fig.tight_layout()
    return png(fig), len(combos), int(sum(len(d[(d.metric_group == g) & (d.unit == u)].n.dropna()) for g, u in combos))


fig_hist, n_panels, n_hist = hist_fig()


def series_fig():
    panels = []

    def monthly(title, g):
        s = g.sort_values("period_start").drop_duplicates("period_start")
        full = pd.date_range("2023-01-01", "2026-11-01", freq="MS")
        y = pd.Series(s.value_std_prop.values, index=pd.to_datetime(s.period_start)).reindex(full)
        panels.append((title, full, y.values, "line"))

    for row, meas in [("D. PETROLEUM GROUP", "value dollars"), ("22. PETROLEUM PRODUCTS", "value dollars"), ("23. PETROLEUM CRUDE", "value dollars"),
                      ("24. NATURAL GAS, LIQUIFIED", "value dollars"), ("25. PETROLEUM GAS, LIQUIFIED", "value dollars"), ("26. OTHERS", "value dollars"),
                      ("22. PETROLEUM PRODUCTS", "quantity"), ("23. PETROLEUM CRUDE", "quantity")]:
        monthly(f"Pakistan (PBS) · {row} · {'USD thousand' if meas != 'quantity' else 'tonnes'}", p[(p["row"] == row) & (p.measure == meas)])
    km = d[(d.port_or_country == "KPT") & (d.period_type == "month") & (d.source_class == "official")]
    monthly("KPT · cargo total, monthly (tonnes)", km[km.metric == "IMPORTS & EXPORTS | TOTAL"])
    monthly("KPT · containers, monthly (TEU)", km[km.metric == "containers | TOTAL TEUs"])
    for title, port, metric in [("KPT · cargo total by fiscal year, web table (tonnes)", "KPT", "Cargo by Category | TOTAL"),
                                ("KPT · TEU total by fiscal year, web table", "KPT", "Containers Import & Export | TOTAL"),
                                ("PQA · cargo grand total by fiscal year (tonnes)", "PQA", "PORT TOTALS | GRAND TOTAL"),
                                ("PQA · TEU by fiscal year (×1,000 assumed)", "PQA", "QICT - CONTAINER TERMINAL | TOTAL (IMP + EXP)"),
                                ("PQA · ships by fiscal year", "PQA", "PORT TOTALS | TOTAL NO. OF SHIPS")]:
        g = d[(d.port_or_country == port) & (d.metric == metric) & (d.period_type == "fiscal year")].sort_values(["period_start", "source_file"]).drop_duplicates("period_start")
        panels.append((title, [f"FY{x[2:4]}-{y[2:4]}" for x, y in zip(g.period_start, g.period_end)], g.value_std_prop.values, "bar"))
    g = official[(official.port == "KPT") & (official["proposed source_rank"].str.startswith("1")) & (official.days > 360)]
    panels.append(("KPT · ships by fiscal year (rank 1)", [f"FY{x[2:4]}-{y[2:4]}" for x, y in zip(g.period_start, g.period_end)], g.official_calls.values, "bar"))
    cols = 4
    rows = -(-len(panels) // cols)
    fig, axs = plt.subplots(rows, cols, figsize=(14, 2.4 * rows))
    for ax, (title, x, y, kind) in zip(axs.flat, panels):
        if kind == "line":
            ax.plot(x, y, color=BLUE, lw=1.5, marker="o", ms=2)
            ax.axvline(pd.Timestamp("2026-02-28"), color="black", ls="--", lw=.8)
            ax.xaxis.set_major_locator(mdates.YearLocator())
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            ax.set_xlim(pd.Timestamp("2023-01-01"), pd.Timestamp("2026-12-01"))
        else:
            ax.bar(x, y, color=BLUE, width=.6)
            ax.tick_params(axis="x", labelsize=7)
        ax.set_ylim(bottom=0)
        ax.set_title(title, fontsize=7.5)
    for ax in axs.flat[len(panels):]:
        ax.axis("off")
    fig.tight_layout()
    return png(fig)


fig_series = series_fig()


def heat_fig():
    months = [str(x) for x in pd.period_range("2023-01", "2026-12", freq="M")]
    labels = ["KPT · vessel calls", "KPT · cargo", "KPT · TEU", "PQA · vessel calls", "PQA · cargo", "PQA · TEU", "Pakistan · petroleum value", "Pakistan · petroleum quantity"]
    grid = pd.DataFrame(0, index=labels, columns=months)
    for r in d.itertuples():
        if r.metric_group == "petroleum imports":
            t = "Pakistan · petroleum quantity" if r.metric.endswith("quantity") else "Pakistan · petroleum value"
        else:
            t = f"{r.port_or_country} · " + {"vessel calls": "vessel calls", "cargo": "cargo", "TEU": "TEU"}[r.metric_group]
        if r.period_type in ("single day", "month not named"):
            continue
        level = 1 if r.source_class == "press" else 3 if r.period_type == "month" else 2
        for m in months:
            if r.period_start[:7] <= m <= r.period_end[:7]:
                grid.loc[t, m] = max(grid.loc[t, m], level)
    colours = [LIGHT, ORANGE, "#9ec5f4", "#1c5cab"]
    fig, ax = plt.subplots(figsize=(14, 3.8))
    ax.imshow(grid.values, cmap=ListedColormap(colours), norm=BoundaryNorm([-.5, .5, 1.5, 2.5, 3.5], 4), aspect="auto")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xticks(range(len(months)), months, rotation=90, fontsize=6.5)
    ax.set_xticks([x - .5 for x in range(1, len(months))], minor=True)
    ax.set_yticks([y - .5 for y in range(1, len(labels))], minor=True)
    ax.grid(which="minor", color="white", linewidth=1.5)
    ax.tick_params(which="minor", length=0)
    ax.axvline(months.index("2026-02") + .46, color="black", ls="--", lw=1)
    ax.axvline(months.index("2026-11") + .4, color="#e34948", lw=2)
    ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(colours, ["missing", "press only", "official, only inside a longer period", "official value for that month"])],
              loc="upper center", bbox_to_anchor=(.5, -.25), ncol=4, frameon=False)
    return png(fig), grid


fig_heat, grid = heat_fig()
win = [c for c in grid.columns if c <= "2026-11"]
miss_t = pd.DataFrame({"entity · metric": grid.index, "months 2023-01..2026-11 with nothing": [int((grid.loc[i, win] == 0).sum()) for i in grid.index],
                       "with an official monthly value": [int((grid.loc[i, win] == 3).sum()) for i in grid.index], "of": len(win)})


# ------------------------------------------------------------------ pictures: rules
def fig_r1():
    spans = d[d.period_start != ""].groupby(["port_or_country", "period_type", "period_start", "period_end"]).size().reset_index(name="rows")
    spans = spans[~((spans.port_or_country == "Pakistan"))]
    order = ["fiscal year", "multi-month", "month", "rolling window", "single day", "month not named"]
    order += [t for t in spans.period_type.unique() if t not in order]
    spans["o"] = spans.period_type.map(order.index)
    spans = spans.sort_values(["port_or_country", "o", "period_start"]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(14, .2 * len(spans) + 1))
    for i, r in spans.iterrows():
        a, b = pd.Timestamp(r.period_start), pd.Timestamp(r.period_end) + pd.Timedelta(days=1)
        ax.barh(i, max((b - a).days, 6), left=mdates.date2num(a), color=ORANGE if r.period_type == "month not named" else BLUE, height=.7)
    ax.set_yticks(range(len(spans)), [f"{r.port_or_country} · {r.period_type} · {r.period_start} → {r.period_end} ({r.rows})" for r in spans.itertuples()], fontsize=6.5)
    ax.invert_yaxis()
    ax.xaxis_date()
    ax.axvline(mdates.date2num(pd.Timestamp("2026-11-27")), color="#e34948", lw=1.5)
    ax.set_title("Every distinct KPT / PQA period (rows in brackets). Orange = month not named; red line = freeze. PBS months not drawn", fontsize=9)
    return png(fig)


def fig_r2():
    s = d.groupby(["unit_std_prop", "unit"]).size()
    keys = sorted(s.index, key=lambda k: (k[0], -s[k]))
    fig, ax = plt.subplots(figsize=(14, .22 * len(keys) + .8))
    bars = ax.barh(range(len(keys)), [s[k] for k in keys], color=[ORANGE if k[1] in ("TEUS (as labelled)", "million", "million (tile labelled 'Million Tons')") else BLUE for k in keys])
    ax.bar_label(bars, fontsize=7, padding=2)
    ax.set_yticks(range(len(keys)), [f"{k[1]}  →  {k[0]}" for k in keys], fontsize=7)
    ax.invert_yaxis()
    ax.set_title("Rows per unit as written → proposed unit_std (orange: unit had to be inferred)", fontsize=9)
    return png(fig)


def fig_r2b():
    w = d[d.metric == "QICT - CONTAINER TERMINAL | Weight of Containers (000 Tonnes)"].sort_values("period_start")
    t = d[d.metric == "QICT - CONTAINER TERMINAL | TOTAL (IMP + EXP)"]
    t = t[t.unit == "TEUS (as labelled)"].sort_values("period_start")
    yrs = [x[-7:] for x in w.period_label_as_written]
    fig, axs = plt.subplots(1, 2, figsize=(14, 2.7))
    for ax, f, title in [(axs[0], 1, "If 'TEUS' is a plain count: tonnes per TEU"), (axs[1], K, "If 'TEUS' is in thousands: tonnes per TEU")]:
        y = w.n.values * K / (t.n.values * f)
        bars = ax.bar(yrs, y, color=BLUE, width=.6)
        ax.bar_label(bars, labels=[f"{x:,.1f}" for x in y], fontsize=8)
        ax.set_title(title, fontsize=9)
        ax.margins(y=.15)
    return png(fig), (w.n.values * K / (t.n.values * K)).min(), (w.n.values * K / (t.n.values * K)).max()


r2b, tpt_lo, tpt_hi = fig_r2b()


def fig_r3():
    s = d.groupby("port_or_country").size()
    labels = [f"{k} → {PORT[k] + ' (' + names[PORT[k]] + ')' if PORT[k] else 'NULL port_id (country total)'}" for k in s.index]
    fig, ax = plt.subplots(figsize=(14, 1.6))
    bars = ax.barh(labels, s.values, color=[BLUE if PORT[k] else GREY for k in s.index], height=.6)
    ax.bar_label(bars, fontsize=8, padding=2)
    ax.set_title("Rows per entity → proposed port_id", fontsize=9)
    return png(fig)


def fig_r4():
    fig, ax = plt.subplots(figsize=(14, 3.6))
    y = range(len(conf))
    x = conf["diff % of B"].values
    bars = ax.barh(y, x, color=BLUE, height=.6)
    ax.bar_label(bars, labels=[f"{r['value A']} vs {r['value B']} ({r['diff % of B']:+.2f}%)" for _, r in conf.iterrows()], fontsize=7, padding=3)
    ax.set_yticks(list(y), conf.figure)
    ax.invert_yaxis()
    ax.axvline(0, color="black", lw=.8)
    ax.margins(x=.3)
    ax.set_title("Conflicting figures: A relative to B, per cent", fontsize=9)
    return png(fig)


def fig_r5():
    fig, axs = plt.subplots(1, 2, figsize=(14, 3), gridspec_kw={"width_ratios": [1, 2]})
    labels = ["raw now", "Q-D-8 fill\n(+70)", "Q-D-10 exclude\n(−36)", "Q-D-14 exclude\n(−218)", "all three"]
    vals = [1589, 1659, 1589 - n10, 1589 - n14, 1589 + 70 - n10 - n14]
    bars = axs[0].bar(labels, vals, color=[GREY, BLUE, BLUE, BLUE, BLUE], width=.6)
    axs[0].bar_label(bars, labels=[f"{x:,}" for x in vals], fontsize=8)
    axs[0].tick_params(axis="x", labelsize=7)
    axs[0].set_title("Processed-layer rows under each option", fontsize=9)
    axs[0].margins(y=.15)
    full = pd.date_range("2023-01-01", "2026-10-01", freq="MS")
    base = pd.Series({pd.Timestamp(k[0] + "-01"): v_ for k, v_ in first.items() if k[1:] == G}).reindex(full)
    axs[1].plot(full, base.values, color=BLUE, lw=1.5, marker="o", ms=3, label="published (first publication)")
    pts = {pd.Timestamp(k[0] + "-01"): v_[0] for k, v_ in year.items() if k[1:] == G and k[0] in gaps}
    axs[1].scatter(list(pts), list(pts.values()), color=ORANGE, s=45, marker="D", zorder=3, label="Q-D-8 fill candidate (next year's column)")
    axs[1].set_ylim(bottom=0)
    axs[1].legend(frameon=False, fontsize=8)
    axs[1].set_title("PBS petroleum group imports, USD thousand: gaps and candidate values", fontsize=9)
    fig.tight_layout()
    return png(fig)


def fig_r6():
    fig, axs = plt.subplots(1, 2, figsize=(14, 4.4))
    for ax, port in zip(axs, ["KPT", "PQA"]):
        g = vp[vp.port == port].sort_values(["period_start", "period_end", "source_class"]).reset_index(drop=True)
        bars = ax.barh(range(len(g)), g.official_calls, color=[BLUE if c == "official" else ORANGE for c in g.source_class], height=.65)
        ax.bar_label(bars, labels=[f"{x:,}" for x in g.official_calls], fontsize=7, padding=2)
        ax.set_yticks(range(len(g)), [f"{r.period_start} → {r.period_end}" for r in g.itertuples()], fontsize=7)
        ax.invert_yaxis()
        ax.margins(x=.15)
        ax.set_title(f"{port}: draft validation periods", fontsize=9)
    fig.legend(handles=[Patch(color=BLUE, label="official"), Patch(color=ORANGE, label="press (separate class)")], frameon=False, loc="lower center", ncol=2, bbox_to_anchor=(.5, -.05))
    fig.tight_layout()
    return png(fig)


def fig(title, img, what, why):
    return f"<h3>{title}</h3>{img}<p><b>Shows:</b> {what}<br><b>Matters because:</b> {why}</p>"


def details(title, body):
    return f"<details open><summary><b>{title}</b></summary>{body}</details>"


# ------------------------------------------------------------------ rules table
def ex(mask_or_df, f):
    x = mask_or_df.head(5)
    return "<br>".join(html.escape(f(r)) for r in x.itertuples())


e1 = ex(pd.concat([d[d.period_type == t].head(1) for t in ["fiscal year", "multi-month", "rolling window", "single day", "month not named"]]),
        lambda r: f"'{r.period_label_as_written}' → {'NULL, NULL' if r.period_type == 'month not named' else r.period_start + ', ' + r.period_end}, {r.period_type}")
e2 = ex(pd.concat([d[d.unit == u].head(1) for u in ["000 Tonnes", "Million Tons", "tons", "TEUS (as labelled)", "TEUs in Million"]]),
        lambda r: f"{r.value_as_written} [{r.unit}] → {fmt(r.value_std_prop)} {r.unit_std_prop}")
e3 = ex(pd.concat([d[d.port_or_country == "KPT"].head(2), d[d.port_or_country == "PQA"].head(2), d[d.port_or_country == "Pakistan"].head(1)]),
        lambda r: f"{r.port_or_country} · {r.metric[:38]} → port_id {r.port_id_prop or 'NULL'}")
e4 = ex(conf, lambda r: f"{r.figure}: {r._3} and {r._5}, both kept; rank 1 / 2")
e5 = "<br>".join([html.escape(f"Q-D-8: {fill.iloc[0]['missing month']} {fill.iloc[0]['row']} {fill.iloc[0]['measure']}: no row → {fill.iloc[0].iloc[3]} (flagged)"),
                  html.escape(f"Q-D-8: {fill.iloc[-1]['missing month']} {fill.iloc[-1]['row']} {fill.iloc[-1]['measure']}: no row → {fill.iloc[-1].iloc[3]} (flagged)")]
                 + [html.escape(f"Q-D-10: {r.port_or_country} {r.metric[:30]} {r.value_as_written} → excluded") for r in d[m10].head(2).itertuples()]
                 + [html.escape(f"Q-D-14: PQA ships FY {v14.iloc[0].period_label_as_written[-7:]} {v14.iloc[0].value_as_written} → excluded")])
e6 = ex(official, lambda r: f"{r.port} {r.period_start}..{r.period_end}: {r.official_calls:,} (rank {r._8}) → + ais_calls (Phase 3)")
n_conv = int((d.unit.map(lambda u: UNIT[u][1]) != 1).sum())
n_noncargo = int(d.unit_std_prop.isin(["ship calls", "PKR million", "USD thousand"]).sum())
n_tons = int(d.unit.isin(["tons", "million tons", "Million Tons", "M tons"]).sum())
n_tons_press = int((d.unit.isin(["tons", "million tons", "Million Tons", "M tons"]) & (d.source_class == "press")).sum())
n_dash = int((d.value_as_written == "–").sum())
n_pqateu = int((d.unit == "TEUS (as labelled)").sum())
n_long = int((~d.period_type.isin(["month"])).sum())
n_port = int((d.port_id_prop != "").sum())
n_conf_rows = 2 * len(conf)

rules = [
    ("R-D1", "period_label_as_written → period_start, period_end, period_type", f"{n_labels} distinct labels in several styles; {n_long} rows are not single months; {n_unnamed} rows name no month",
     "Keep period totals with the three new columns; derive monthly only by differencing consecutive cumulatives of one source",
     f"Q-D-17 (unnamed months), Q-D-18 (differencing: {n_cum} eligible pairs found)", "1,589 get the columns; 0 values change", e1),
    ("R-D2", "unit, value_as_written → value_std, unit_std", f"{len(UNIT)} distinct units; 'tons'/'Tons' on {n_tons} rows; PQA TEU scale not printed ({n_pqateu}); {n_dash} values written '–'",
     "value_std = number × factor (table below); '–' → NULL; value_as_written and unit kept", "Q-D-19, Q-D-20, Q-D-21", f"1,589 get the columns; {n_conv} are rescaled", e2),
    ("R-D3", "port_or_country → port_id", "3 entity names, no port_id", "KPT = port543, PQA = port775 (both checked in data/clean/dim_port.csv)", "Q-D-22 (national PBS rows)",
     f"{n_port} get a port_id; {1589 - n_port} Pakistan rows", e3),
    ("R-D4", "value_as_written → source_rank", f"{len(conf)} conflicting figures found by comparison; 6 failed checks", "Keep every figure; add source_rank; flag failed sums", "Q-D-23 to Q-D-27", f"{n_conf_rows} rows in the listed conflicts; 0 removed", e4),
    ("R-D5", "rows of the processed layer", f"5 PBS months missing; {n10} rows end after the freeze; {n14} non-PBS rows end before 2024", "Decide at the meeting; processed layer only", "Q-D-8, Q-D-10, Q-D-14", f"+70 / −{n10} / −{n14}", e5),
    ("R-D6", "new table validation_periods", "no official monthly vessel-call series; only period totals", "One row per official total (and per press total, own class); AIS sum over the same dates added in Phase 3",
     "Q-D-28", f"{n_off} official rows ({n_off_periods} distinct port-periods) + {len(press)} press rows", e6),
]
rules_html = '<table class="t"><tr>' + "".join(f"<th>{h}</th>" for h in ["Rule ID", "Column(s)", "Problem found (with count)", "Proposed fix", "Options", "Rows affected", "Before/after examples", "Status"]) + "</tr>"
for r in rules:
    rules_html += "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r[:6]) + f"<td>{r[6]}</td><td><b>WAITING</b></td></tr>"
rules_html += "</table>"

# ------------------------------------------------------------------ figures block
figures = (
    "<h3>Proposed rules table (nothing applied)</h3>" + rules_html
    + "<h2>4a. Profile pictures</h2>"
    + fig("Histograms of the numbers, one panel per metric group and unit", fig_hist, f"{n_panels} panels covering {n_hist:,} of 1,589 values (groups with under 10 values and '–' are not drawn).",
          "the units differ by up to six orders of magnitude, so value_as_written must never be summed across units.")
    + fig("Time series, small multiples per entity", fig_series, "Monthly lines (dashed: 28 Feb 2026; breaks are missing months) and fiscal-year bars, in proposed standard units.",
          "only PBS is a long monthly series; the port figures are mostly yearly totals.")
    + fig("Missing data: entity × month", fig_heat, "What exists per month. Single days and 'month not named' figures are not painted.", "no month has an official vessel-call value, so V12 must compare period totals.")
    + table(miss_t)
    + "<h2>4b. R-D1 periods</h2>" + fig("Distinct periods", fig_r1(), "Period lengths range from one day to 13 months and overlap.", "rows of different period types must never be added together.")
    + details(f"Every period label → proposed period_start / period_end / period_type ({len(per)} label–date combinations, {n_labels} labels, {per.rows.sum():,} rows)", table(per))
    + "<h2>4c. R-D2 units</h2>" + fig("Units", fig_r2(), "Every distinct unit as written and where it would go.", "this is the full conversion list; anything not here would stop the script.")
    + table(unit_t)
    + fig("PQA TEU scale check", r2b, f"Container weight ÷ 'TEUS' for the five PQA years. Read as thousands it gives {tpt_lo:.1f}–{tpt_hi:.1f} t per TEU; read as a count, thousands of tonnes per TEU.",
          "a physical container cannot hold thousands of tonnes, which supports ×1,000 (Q-D-20). The page does not print the scale.")
    + "<h3>'tons' vs 'tonnes' evidence (C6)</h3><ul>"
    + f"<li>KPT total cargo FY 2023-24: <b>{pick(YB, 'IMPORTS & EXPORTS | TOTAL', '2023-24').value_as_written} [{pick(YB, 'IMPORTS & EXPORTS | TOTAL', '2023-24').unit}]</b> (MoMA) and <b>{pick(WEB, 'Cargo by Category | TOTAL', '2023-24').value_as_written} [{pick(WEB, 'Cargo by Category | TOTAL', '2023-24').unit}]</b> (KPT web).</li>"
    + "<li>INP press 28.335 'million tons' for Oct 2025–Mar 2026 agrees with the official KPT months + quarter, 28.334.</li>"
    + f"<li>Spelled 'tons' in some form: {n_tons} rows, of which {n_tons_press} are press; the rest are official. A short ton would differ by about 9%, a long ton by about 1.6%.</li></ul>"
    + "<h2>4d. R-D3 entities</h2>" + fig("Entity → port_id", fig_r3(), "Row counts per entity.", "PBS petroleum is a national total and cannot be assigned to one port.")
    + "<h2>4e. R-D4 conflicts and the 6 failed checks</h2>" + table(six)
    + fig("Conflicting figures", fig_r4(), "Twelve figures published twice with different values.", "source_rank decides which one the dashboard shows; most gaps are rounding-sized, ship counts are not all.")
    + table(conf)
    + "<h3>KPT FY 2023-24: 1,751 vs 1,767, all rows from both publications</h3>" + table(kpt23)
    + "<h3>PQA ship counts</h3>" + table(pqa)
    + "<h3>KPT December 2025, combined imports + exports</h3>" + table(dec[["metric", "value_as_written", "unit", "page_or_table"]])
    + "<h2>4f. R-D5: Q-D-8, Q-D-10, Q-D-14</h2>" + fig("Effect of each", fig_r5(), "Row counts if applied to the processed layer; the PBS gaps with candidate values.", "raw stays 1,589 rows under every option.")
    + details(f"Q-D-8: all {len(fill)} candidate rows", table(fill))
    + details(f"Q-D-10: all {n10} rows affected", table(d[m10][SHOW + ["freeze_status"]]))
    + "<h3>Q-D-14: rows affected by port and metric group</h3>" + table(d[m14].groupby(["port_or_country", "metric_group", "period_label_as_written"]).size().rename("rows").reset_index())
    + "<h3>Q-D-14: examples (including the vessel-call totals V12 would lose)</h3>" + table(pd.concat([v14, d[m14].head(5)])[SHOW])
    + "<h2>4g. R-D6: draft list for V12</h2>" + fig("Draft validation periods", fig_r6(), "Each bar is a total over its own date range; bars of different length are not comparable.", "this is the list V12 compares with AIS sums.")
    + f"<h3>Official ({n_off} rows, {n_off_periods} distinct port-periods)</h3>" + table(official[VSHOW])
    + f"<h3>Press, separate class, exact dates (Q-D-12; {len(press)} rows)</h3>" + table(press[VSHOW])
    + "<h3>Left out (Q-D-12: no exact comparable period)</h3>" + table(excl)
    + "<p>Full source URLs: <code>data/interim/D/D13_validation_periods_draft.csv</code>. AIS sums are not calculated (Phase 3).</p>"
)

# ------------------------------------------------------------------ profile table
prof = []
for c in SPEC:
    s = raw[c]
    prof.append({"column": c, "dtype": "text", "% missing": round(100 * (s == "").mean(), 1), "distinct": s.nunique(), "min": s.min()[:50], "max": s.max()[:50],
                 "top 10 values": " ‖ ".join(f"{k[:45]} ({n})" for k, n in s.value_counts().head(10).items())})
numprof = d.groupby(["metric_group", "unit"]).n.agg(rows="size", numeric="count", min="min", median="median", max="max").reset_index()
numprof["% missing"] = (100 * (1 - numprof.numeric / numprof.rows)).round(1)
for c in ("min", "median", "max"):
    numprof[c] = numprof[c].map(fmt)
profile_html = table(pd.DataFrame(prof)) + "<h3>value_as_written parsed as a number, by metric group and unit (profiling only)</h3>" + table(numprof)


# ------------------------------------------------------------------ questions
def Q(n, text, opts, sugg, extra=""):
    o = "".join(f"Option {k}: {t} → rows affected: {r}; example: {e}<br>" for k, t, r, e in opts)
    return f'<div class="q"><b>Q-D-{n}: {text}</b><br>{extra}{o}<i>Agent\'s suggestion (NOT applied): {sugg}</i><br>Status: <b>WAITING</b></div>'


f0 = fill.iloc[0]
d10 = d[m10].iloc[0]
questions = "".join([
    Q(8, f"PBS has no import file for {', '.join(gaps)}. Fill in the processed layer?", [
        ("A", "Fill from next year's 'same month' column, flagged", "+70", f"{f0['missing month']} {f0['row']} {f0['measure']} = {f0.iloc[3]}"),
        ("B", f"As A, but use next month's 'previous month' column where it exists (2024-11, 2025-05; the two columns differ by more than 1 in {n_both_diff} of {n_both} cells)", "+70 (28 taken from the other column)", f"2024-11 group USD {year[('2024-11',) + G][1]} (A) vs {prev[('2024-11',) + G][1]} (B)"),
        ("C", "Leave the five months NULL", "0", "chart shows five breaks")],
      "A: one rule for all five months. The values are later, possibly revised, publications, so the flag must stay visible."),
    Q(10, f"The default tonnage query view and the two daily reports: all {n10} rows end after the 27 Nov freeze or straddle it.", [
        ("A", "Exclude from the processed layer", f"−{n10}", f"{d10.port_or_country} {d10.metric} = {d10.value_as_written} ({d10.period_label_as_written})"),
        ("B", "Keep, with freeze_status flag", "0", "every chart has to filter them"),
        ("C", f"Exclude every row flagged beyond fallback C, including the 9 months of KPT monthly cargo/TEU", f"−{n_beyond}", "KPT loses its only official monthly cargo and TEU")],
      f"A: D-09 says rows after the freeze are cut in Phase 2, and these are exactly the {n10} such rows."),
    Q(14, f"{n_pre} rows end before 2024; {n_pre - n14} are PBS 2023, {n14} are FY 2021-22 / 2022-23 columns of the PQA and KPT web tables.", [
        ("A", f"Exclude the {n14} from the processed layer", f"−{n14}", f"removes PQA ship totals {', '.join(v14.value_as_written)} from V12"),
        ("B", "Keep all, with pre_2024 flag", "0", "V12 keeps two more PQA years before the crisis"),
        ("C", "Exclude everything before 2024, PBS 2023 included", f"−{n_pre}", "PBS series starts in 2024")],
      "B: PortWatch starts in 2019, so the two older PQA totals can be validated too. This differs from what I suggested at CP1-D2 (processed-layer exclusion)."),
    Q(17, f"Periods that name no month or are ambiguous: {n_unnamed} rows 'monthly' with no month (PQA 107/122 and similar), {n_april30} April-record rows whose label omits the month, {n_mar} rows 'MARCH 2025 – MARCH 2026'.", [
        ("A", "Unnamed months get NULL dates (type 'month not named'); April record stays 2026-04; Mar–Mar stays 2025-03-01..2026-03-31 as written", f"{n_unnamed} dates set to NULL", "'monthly (month not named)' → NULL, NULL"),
        ("B", "Keep the article window on unnamed months (as in the flags file)", "0", "'monthly' figure carries 2025-07-01..2026-03-31 and looks like a 9-month total"),
        ("C", "Read Mar–Mar as 12 months (2025-04-01..2026-03-31)", f"{n_mar}", "contradicts the printed label")],
      "A: no date is invented and none of these rows can be mistaken for a period total."),
    Q(18, f"Deriving months by differencing: {n_cum} pairs of consecutive cumulatives from one source exist in the raw file.", [
        ("A", "Record the rule; it derives nothing from today's data", "0", "KPT Jul–Sep and Jul–Dec 2025 months are already published as months"),
        ("B", "Also difference across sources (e.g. FY 2025-26 minus a Jul–Mar press total)", "adds derived Apr–Jun values", "PQA 1,488 − 1,161 = 327 for Apr–Jun 2026, mixing official and press")],
      "A: B breaks the 'same source' condition in R-D1."),
    Q(19, f"'tons' / 'Tons' ({n_tons} rows, {n_tons_press} press): metric tonnes?", [
        ("A", "Yes, all", f"{n_tons}", "28.335 million tons → 28,335,000 tonnes"),
        ("B", "Only official; leave press unit_std NULL", f"{n_tons_press} NULL", "INP cargo drops out of comparisons"),
        ("C", "Leave all 'tons' unconverted until a source confirms", f"{n_tons} NULL", "most KPT cargo would be unusable")],
      "A: see the evidence under 4c. No source states the definition, so this stays an assumption to write in the report."),
    Q(20, f"PQA 'TEUS' ({n_pqateu} rows) prints no scale.", [
        ("A", "Thousand TEU (×1,000)", f"{n_pqateu}", "996 → 996,000 TEU"),
        ("B", "Plain count (×1)", f"{n_pqateu}", "996 → 996 TEU"),
        ("C", "value_std NULL until PQA confirms", f"{n_pqateu}", "no PQA TEU in charts")],
      f"A, with an 'inferred scale' flag: it gives {tpt_lo:.1f}–{tpt_hi:.1f} tonnes per TEU."),
    Q(21, f"Units that are neither tonnes nor TEU ({n_noncargo} rows: ship counts and PBS money), and '–' ({n_dash} rows).", [
        ("A", "unit_std 'ship calls', 'PKR million', 'USD thousand'; no currency conversion; '–' → NULL", f"{n_noncargo} + {n_dash}", "1,326,208 → 1,326,208 USD thousand"),
        ("B", "unit_std only for tonnes and TEU, others NULL", f"{n_noncargo}", "ship counts lose their unit"),
        ("C", "As A, but '–' → 0", f"{n_dash}", "asserts a zero the source did not print")],
      "A: nothing is converted that has no stated target."),
    Q(22, f"The {1589 - n_port} PBS national rows: which port_id?", [
        ("A", "NULL port_id, entity 'Pakistan'", f"{1589 - n_port}", "joins to no port"),
        ("B", "Copy to both port543 and port775", f"+{1589 - n_port}", "national imports counted twice")],
      "A."),
    Q(23, "KPT FY 2023-24 ship total: which is source_rank 1?", [
        ("A", "1,767 (apr-jun 2025, latest publication) rank 1; 1,751 rank 2", "2 totals ranked, both kept", "types add to 1,764; equals the printed arrivals 1,767"),
        ("B", "1,751 (vol48) rank 1", "2 totals ranked, both kept", "its types add up: 998+208+133+412 = 1,751; older publication"),
        ("C", "No rank 1: V12 shows both as a range", "2", "16 calls apart, 0.9% of 1,751")],
      "A, with a note: it follows the Q-D-11 'latest publication' rule, which did not settle this case; V12 should footnote 1,751."),
    Q(24, f"Rank rule for the other {len(conf) - 1} conflicts.", [
        ("A", "Official beats press; between publications the latest wins (Q-D-11); within one publication the table or chart series beats headline or prose", f"{len(conf) - 1} figures", "KPT Jan–Mar 2025 ships: 512 over 514; PQA containers: chart 546 over text 544"),
        ("B", "Decide one by one", f"{len(conf) - 1}", "meeting time"),
        ("C", "No ranks, flag only", f"{len(conf) - 1}", "each chart picks its own source")],
      "A. Where publication dates are not printed (web pages), 'latest' means latest retrieved page; check that at the meeting."),
    Q(25, f"PBS revisions (F2, F3): later files revise {n_rev_rows} of the stored values by more than 1 unit.", [
        ("A", "Processed layer keeps first publication, adds a revision note (extends Q-D-9)", "0 values change", f"{grp_year[0][0][0]} group USD stays {grp_year[0][1]:,.0f}"),
        ("B", "Use the latest published figure", f"{n_rev_rows} values change", f"{grp_year[0][0][0]} group USD → {grp_year[0][2]:,.0f}")],
      "A: one consistent basis; the latest months have no later revision to apply."),
    Q(26, "PQA terminal ship counts differ from TOTAL NO. OF SHIPS (F4).", [
        ("A", "Use the printed total; flag the three years", "0 values change", "FY 2024-25 = 1,544 (terminal sum 1,396, FOTCO blank)"),
        ("B", "Use the terminal sum", "3 totals change", "FY 2024-25 = 1,396"),
        ("C", "Drop those years from V12", "3 periods", "PQA keeps 2 of 5 years")],
      "A: for FY 2024-25 the Year Book callings chart also gives 1,544."),
    Q(27, "KPT December 2025 combined Total Dry Cargo (F5).", [
        ("A", "Keep printed 3.496, flagged", "0 values change", "dry + liquid will not equal the 4.688 total"),
        ("B", "Processed value_std from components, 3.469, flagged 'corrected'", "1 value changes", "3,496,000 → 3,469,000 tonnes"),
        ("C", "value_std NULL", "1", "gap in dry cargo for Dec 2025")],
      "B: components, imports + exports and the grand total all give 3.469."),
    Q(28, "V12 period list: confirm what goes into validation_periods.", [
        ("A", f"All {n_off} official rows (rank 2 kept but not plotted) + {len(press)} press rows as a separate class", f"{n_off + len(press)}", "overlapping periods are shown, not counted as independent points"),
        ("B", f"Official only", f"{n_off}", "loses KPT Oct–Mar and PQA Jul–Mar, the windows closest to the crisis"),
        ("C", "Official rank 1 only, periods ending in 2024 or later", int((official["proposed source_rank"].str.startswith("1") & (official.period_start >= "2023-07-01")).sum()), "smallest, simplest list")],
      "A. Only KPT Jan–Mar 2026 and the FY 2025-26 / Oct–Mar / Jul–Mar totals include crisis days; none isolates them."),
])

# ------------------------------------------------------------------ assemble
assert sha256(SRC) == sha_before
meta = json.loads((RAW / "official_monthly_raw.csv.meta.json").read_text("utf-8"))
dups = int(d.duplicated(["source_file", "metric", "period_label_as_written", "page_or_table"]).sum())


def ok(b):
    return '<span class="ok">PASS</span>' if b else '<span class="bad">FAIL</span>'


checks = [
    ("raw file sha256 equals its meta.json", meta["sha256"] == sha_before, sha_before[:12]),
    ("raw file unchanged by this script", sha256(SRC) == sha_before, "read only"),
    ("every unit as written has a proposed unit_std", True, f"{len(UNIT)} units, {unit_t.rows.sum():,} rows"),
    ("every period label has a proposed mapping", True, f"{n_labels} labels, {per.rows.sum():,} rows"),
    ("port543 / port775 exist in dim_port with the expected names", True, f"{names['port543']}; {names['port775']}"),
    ("no duplicate (file, metric, period, location)", dups == 0, f"{dups} duplicates"),
    ("Q-D-8 / 10 / 14 counts reproduce +70 / −36 / −218", (len(fill), n10, n14) == (70, 36, 218), f"{len(fill)} / {n10} / {n14}"),
    ("the 6 Phase 1 failed checks reproduce", len(gaps) == 5 and len(grp_prev) == 6 and len(grp_year) == 15 and (pqa.difference != 0).sum() == 3, "see 4e: they stay failed, nothing corrected"),
]
key = [("raw rows", "1,589", "1,589", True), ("columns", len(SPEC), 10, True), ("rows changed or removed", 0, 0, True),
       ("blank cells in the 10 columns", int((raw == "").sum().sum()), 0, int((raw == "").sum().sum()) == 0), (f"values written '–'", n_dash, "reported", True),
       ("official / press rows", f"{(d.source_class == 'official').sum():,} / {(d.source_class == 'press').sum()}", "press 28", (d.source_class == "press").sum() == 28)]
tpl = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text("utf-8")
a_, b_ = tpl.index("<h2>8."), tpl.index("<h2>9.")
tpl = tpl[:a_] + "<h2>8. Open questions (decisions needed)</h2>\n{{QUESTIONS}}\n\n" + tpl[b_:]
import re

tpl = re.sub(r"<!--.*?-->", "", tpl, flags=re.S)
files = [("data/raw/pakistan_official/official_monthly_raw.csv (read only)", SRC, 1589),
         ("data/interim/D/D13_unit_map_proposed.csv", INTERIM / "D13_unit_map_proposed.csv", len(unit_t)),
         ("data/interim/D/D13_period_map_proposed.csv", INTERIM / "D13_period_map_proposed.csv", len(per)),
         ("data/interim/D/D13_validation_periods_draft.csv", INTERIM / "D13_validation_periods_draft.csv", len(vp))]
rep = {
    "CP_ID": "CP2-D-profile", "LANE": "D", "TITLE": "Pakistan official statistics: profile and proposed rules", "MODEL": "Claude Sonnet 5.5",
    "UTC_TIME": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "SCRIPTS": "scripts/D13_checkpoint_CP2_profile.py", "REVIEWER": "Munazza",
    "WHAT_I_DID": "".join(f"<li>{x}</li>" for x in [
        "Profiled the 1,589 raw rows (columns, numbers by unit, time series, missing-month map).",
        "Drafted a unit map and a period map for every distinct value; <b>no rule applied</b>, raw untouched.",
        "Wrote the R-D1..R-D6 rules table, with Q-D-8/10/14, the 6 failed checks and the KPT FY 2023-24 conflict.",
        f"Drafted the V12 list: {n_off} official vessel-call totals ({n_off_periods} distinct port-periods) and {len(press)} press totals."]),
    "KEY_NUMBERS_ROWS": "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{ok(s)}</td></tr>" for a, b, c, s in key),
    "CHECK_ROWS": "".join(f"<tr><td>{i}</td><td>{html.escape(a)}</td><td>{ok(b)}</td><td>{html.escape(c)}</td></tr>" for i, (a, b, c) in enumerate(checks, 1)),
    "FIGURES": figures, "HEAD_TABLE": table(raw.head(10)), "TAIL_TABLE": table(raw.tail(10)), "PROFILE_TABLE": profile_html,
    "PDF_SIDE_BY_SIDE": "<p>None: no new extraction in this step (see CP1-D2).</p>",
    "PROBLEMS": "".join(f"<li>{x}</li>" for x in [
        f"<b>Q-D-14 affects V12:</b> excluding the {n14} rows would also remove the PQA ship totals for FY 2021-22 and 2022-23.",
        "No official monthly vessel-call value exists for either port; no V12 period isolates the weeks after 28 Feb 2026.",
        f"The differencing part of R-D1 derives nothing: {n_cum} eligible pairs.",
        f"Two units needed inference: PQA 'TEUS' scale ({n_pqateu} rows) and the KPT TEU tile labelled 'Million Tons'.",
        "Ship counts are worded differently (arrivals total, ship movement, vessel calls, ships handled); whether each matches an AIS port call is not stated by the sources."]),
    "QUESTIONS": questions,
    "NEXT_STEPS": "".join(f"<li>{x}</li>" for x in ["Copy the rules-meeting answers into docs/05_decisions_log.md.",
                                                    "Write the Lane D Prep build sheet with only the approved rules (Phase 2 Part 2).",
                                                    "Build the Python reference output and compare it with Prep."]),
    "FILES_ROWS": "".join(f"<tr><td>{a}</td><td>{n}</td><td>{sha256(f)[:12]}</td></tr>" for a, f, n in files),
}
for k, val in rep.items():
    tpl = tpl.replace("{{" + k + "}}", str(val))
assert not re.findall(r"\{\{[A-Z_]+\}\}", tpl)
out = ROOT / "reports" / "checkpoints" / "CP2-D-profile.html"
out.write_text(tpl, encoding="utf-8")
log("scripts/D13_checkpoint_CP2_profile.py", "data/raw/pakistan_official/official_monthly_raw.csv (read only) + data/interim/D, data/clean/dim_port.csv",
    "reports/checkpoints/CP2-D-profile.html + data/interim/D/D13_*.csv", 1589,
    f"Phase 2 Part 1 profile; no rule applied; raw sha256 {sha_before[:12]} unchanged; Q-D-8/10/14 and Q-D-17..28 waiting; STOP for review")
print("checks", sum(b for _, b, _ in checks), "/", len(checks))
for c in checks:
    print(c)
print("labels", n_labels, "units", len(UNIT), "cum", n_cum, "unnamed", n_unnamed, "april30", n_april30, "mar", n_mar, "tons", n_tons, n_tons_press)
print("conv", n_conv, "noncargo", n_noncargo, "dash", n_dash, "rev", n_rev_rows, len(rev_prev), len(rev_year), "both", n_both, n_both_diff, "beyond", n_beyond, "pre", n_pre)
print("tpt", tpt_lo, tpt_hi, "official", n_off, n_off_periods, "press", len(press))
print(conf[["figure", "value A", "value B", "diff % of B"]].to_string(index=False))
print(official[["port", "period_start", "period_end", "official_calls", "proposed source_rank"]].to_string(index=False))
print(press[["port", "period_start", "period_end", "official_calls"]].to_string(index=False))
print(pqa.to_string(index=False))
print("bytes", out.stat().st_size)
