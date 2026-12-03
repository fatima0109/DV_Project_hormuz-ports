"""Build reports/checkpoints/CP1-A1.html from the A1 raw files and data/interim/A/. Changes no data."""
import base64
import datetime as dt
import html
import io
import json
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from A_common import FREEZE, INTERIM, RAW, ROOT, log, sha256

SCRIPT = "scripts/A04_checkpoint_A1.py"
OUT = ROOT / "reports" / "checkpoints" / "CP1-A1.html"
TYPES = ["container", "dry_bulk", "general_cargo", "roro", "tanker"]
WAR = pd.Timestamp("2026-02-28")
days = pd.date_range("2019-01-01", FREEZE)
esc = html.escape


def load_json(name):
    return json.loads((RAW / name).read_bytes())


def table(df):
    return df.to_html(classes="t", index=False, border=0)


def figure(fig, title, shows, matters):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    b = base64.b64encode(buf.getvalue()).decode()
    return (f'<h3>{esc(title)}</h3><img src="data:image/png;base64,{b}" alt="{esc(title)}">'
            f"<p><b>Shows:</b> {shows}<br><b>Matters:</b> {matters}</p>")


ports = pd.read_csv(INTERIM / "A1_ports_test.csv", parse_dates=["date"])
hz = pd.read_csv(INTERIM / "A1_hormuz.csv", parse_dates=["date"]).sort_values("date").reset_index(drop=True)
db = pd.read_csv(ROOT / "data" / "interim" / "ports_db.csv")
cdb = pd.DataFrame([f["attributes"] for f in load_json("chokepoints_db_page_1.json")["features"]])
order = ["port543", "port744", "port1201"]
P = {pid: ports[ports.portid == pid].sort_values("date").reset_index(drop=True) for pid in order}
name = {pid: g.portname.iloc[0] for pid, g in P.items()}


def zero_stats(g, col):
    s = g[col]
    z = s == 0
    runs = z.groupby((~z).cumsum()).sum()
    day_rule = z & (s.shift(1).rolling(30).mean() >= 2)
    near = s.rolling(7, center=True, min_periods=1).max()   # option C: any activity within +/-3 days
    return {"zeros": int(z.sum()), "longest": int(runs.max()), "dayrule": int(day_rule.sum()),
            "isolated": int((z & (near == 0)).sum()),
            "zeros_war": int((z & (g.date >= WAR)).sum()),
            "missing": len(days.difference(g.date)), "dups": int(g.date.duplicated().sum())}


Z = {pid: zero_stats(g, "portcalls") for pid, g in P.items()}
HZ = zero_stats(hz, "n_total")


def mism(df, total, parts):
    d = df[total] - df[parts].sum(axis=1)
    return int((d != 0).sum()), int(d.min()), int(d.max())


sum_rows = []
for label, df, total, parts in (
    [("ports", ports, k, [f"{k}_{t}" for t in TYPES]) for k in ("portcalls", "import", "export")]
    + [("ports", ports, f"{k}_cargo", [f"{k}_{t}" for t in TYPES[:4]]) for k in ("portcalls", "import", "export")]
    + [("ports", ports, k, [f"{k}_cargo", f"{k}_tanker"]) for k in ("portcalls", "import", "export")]
    + [("Hormuz", hz, "n_total", [f"n_{t}" for t in TYPES]),
       ("Hormuz", hz, "n_cargo", [f"n_{t}" for t in TYPES[:4]]),
       ("Hormuz", hz, "n_total", ["n_cargo", "n_tanker"]),
       ("Hormuz", hz, "capacity", [f"capacity_{t}" for t in TYPES]),
       ("Hormuz", hz, "capacity_cargo", [f"capacity_{t}" for t in TYPES[:4]]),
       ("Hormuz", hz, "capacity", ["capacity_cargo", "capacity_tanker"])]):
    n, lo, hi = mism(df, total, parts)
    sum_rows.append({"table": label, "total column": total, "compared with sum of": " + ".join(parts),
                     "rows that differ": n, "rows tested": len(df), "min diff": lo, "max diff": hi})
sums = pd.DataFrame(sum_rows)
S = {(r["table"], r["total column"], r["compared with sum of"].count("+")): r for r in sum_rows}

# ---------- field lists vs docs/02 ----------
doc_ports = (["date", "year", "month", "day", "portid", "portname", "country", "ISO3"]
             + [f"{k}_{t}" for k in ("portcalls", "import", "export") for t in TYPES + ["cargo"]]
             + ["portcalls", "import", "export", "ObjectId"])
doc_choke = (["date", "year", "month", "day", "portid", "portname"] + [f"n_{t}" for t in TYPES + ["cargo", "total"]]
             + [f"capacity_{t}" for t in TYPES + ["cargo"]] + ["capacity", "ObjectId"])


def field_table(key, doc):
    fields = load_json(f"A1_{key}_service_metadata.json")["fields"]
    sample = load_json(f"A1_{key}_sample_record.json")["features"][0]["attributes"]
    df = pd.DataFrame([{"#": i + 1, "field": f["name"], "ArcGIS type": f["type"], "sample value": sample.get(f["name"]),
                        "in docs/02": "yes" if f["name"] in doc else "NO"} for i, f in enumerate(fields)])
    names = [f["name"] for f in fields]
    return df, sorted(set(names) - set(doc)), sorted(set(doc) - set(names))


ft_p, extra_p, lack_p = field_table("ports", doc_ports)
ft_c, extra_c, lack_c = field_table("chokepoints", doc_choke)

# ---------- download table ----------
dl, bad_sha = [], 0
for m in sorted(RAW.glob("A1_*.meta.json")):
    meta = json.loads(m.read_text(encoding="utf-8"))
    f = m.with_name(m.name[: -len(".meta.json")])
    bad_sha += sha256(f) != meta["sha256"]
    dl.append({"file": f.name, "URL": meta["url"], "HTTP": meta["http_status"], "rows": meta["rows"],
               "bytes": f.stat().st_size, "sha256 (12)": meta["sha256"][:12]})
dl = pd.DataFrame(dl)

total_all = load_json("A1_ports_count.json")["count"]
zero_all = load_json("A1_ports_all_zero_count.json")["count"]
null_all = load_json("A1_ports_all_null_count.json")["count"]
after_all = load_json("A1_ports_all_after_freeze_count.json")["count"]
per_port = [f["attributes"]["n"] for p in sorted(RAW.glob("A1_ports_all_rows_per_port_page_*.json"))
            if not p.name.endswith(".meta.json") for f in json.loads(p.read_bytes())["features"]]
rng_p = load_json("A1_ports_daterange.json")["features"][0]["attributes"]
rng_c = load_json("A1_chokepoints_daterange.json")["features"][0]["attributes"]
total_choke = load_json("A1_chokepoints_count.json")["count"]
hz_raw = [f["attributes"] for p in sorted(RAW.glob("A1_chokepoints_chokepoint6_page_*.json"))
          if not p.name.endswith(".meta.json") for f in json.loads(p.read_bytes())["features"]]
cut_dates = sorted(r["date"] for r in hz_raw if r["date"] > FREEZE)

# ---------- figures ----------
figs = []
fig, ax = plt.subplots(figsize=(8, 3))
labels = [name[p] for p in order] + ["Strait of Hormuz"]
vals = [len(P[p]) for p in order] + [len(hz)]
ax.bar_label(ax.bar(labels, vals))
ax.axhline(len(days), color="grey", ls="--", lw=1)
ax.set_title(f"Rows per entity after the freeze cut (dashed: {len(days)} calendar days)")
figs.append(figure(fig, "F1 · Rows per entity", "Every entity has exactly one row per calendar day.",
                   "There are no absent port-days in these test downloads."))

fig, axes = plt.subplots(3, 1, figsize=(11, 7.5), sharex=True)
for ax, pid in zip(axes, order):
    g = P[pid]
    ax.plot(g.date, g.portcalls, lw=0.5, alpha=0.6, label="daily")
    ax.plot(g.date, g.portcalls.rolling(7).mean(), lw=1, color="black", label="7-day trailing mean (chart only)")
    ax.axvline(WAR, color="red", lw=1, ls="--", label="28 Feb 2026")
    ax.set_title(f"{name[pid]} ({pid}) · portcalls")
axes[0].legend(fontsize=8)
fig.tight_layout()
figs.append(figure(fig, "F2 · Daily port calls, 2019-01-01 to freeze",
                   "Jebel Ali drops sharply around 28 Feb 2026. Karachi and Singapore show no comparable drop by eye; Karachi's 7-day mean steps up around May 2026.",
                   "The drop may mix a real fall with AIS gaps or spoofing; this data alone cannot separate them."))

fig, axes = plt.subplots(1, 3, figsize=(11, 3))
for ax, pid in zip(axes, order):
    s = P[pid].portcalls
    ax.hist(s, bins=np.arange(-0.5, s.max() + 1.5))
    ax.set_title(f"{name[pid]}: {Z[pid]['zeros']} zero days")
    ax.set_xlabel("calls per day")
axes[0].set_ylabel("days")
fig.tight_layout()
figs.append(figure(fig, "F3 · Histogram of daily calls", "Small ports reach zero as the low tail of ordinary variation; Singapore never does.",
                   "A zero means something different at a port averaging 4 calls and one averaging 20."))

years = list(range(2019, 2027))
fig, axes = plt.subplots(4, 1, figsize=(11, 8.5), sharex=True)
cmap = matplotlib.colors.ListedColormap(["#e8ecef", "#cf222e", "#111111"])
for ax, (label, g, col) in zip(axes, [(name[p], P[p], "portcalls") for p in order] + [("Strait of Hormuz", hz, "n_total")]):
    grid = np.full((len(years), 366), np.nan)
    s = g.set_index("date")[col]
    for d in days:
        grid[d.year - 2019, d.day_of_year - 1] = 2 if d not in s.index else (1 if s[d] == 0 else 0)
    ax.imshow(grid, aspect="auto", cmap=cmap, vmin=0, vmax=2, interpolation="nearest")
    ax.set_yticks(range(len(years)), years, fontsize=7)
    ax.set_title(f"{label}: red = row with value 0 · black = missing date (none) · grey = value > 0", fontsize=9)
axes[-1].set_xlabel("day of year")
fig.tight_layout()
figs.append(figure(fig, "F4 · Calendar heatmap of zero rows and missing days",
                   "No black cells. Zeros at Jebel Ali and Hormuz cluster in 2026; Karachi's are spread across all years.",
                   "Key evidence for D-07: zeros are explicit rows, and some cluster in the crisis period."))

m = pd.DataFrame({name[p]: P[p].set_index("date").portcalls.eq(0).resample("MS").sum() for p in order})
m["Strait of Hormuz"] = hz.set_index("date").n_total.eq(0).resample("MS").sum()
fig, ax = plt.subplots(figsize=(11, 3))
m.plot(ax=ax, marker=".", lw=1)
ax.axvline(WAR, color="red", ls="--", lw=1)
ax.set_title("Zero-value days per month")
figs.append(figure(fig, "F5 · Zero days per month", "Jebel Ali has almost no zeros before 2026.",
                   "Treating all zeros as 'no data' (or as true zero) changes the 2026 averages most for Gulf entities."))

fig, axes = plt.subplots(2, 1, figsize=(11, 6))
for ax, d in zip(axes, [hz, hz[hz.date >= "2026-01-01"]]):
    ax.plot(d.date, d.n_total, lw=0.7)
    ax.axvline(WAR, color="red", ls="--", lw=1, label="28 Feb 2026")
    zz = d[d.n_total == 0]
    ax.scatter(zz.date, zz.n_total, color="red", s=14, label="n_total = 0")
    ax.legend(fontsize=8)
axes[0].set_title("Strait of Hormuz (chokepoint6) · n_total, 2019 to freeze")
axes[1].set_title("Same series, 2026 only")
fig.tight_layout()
figs.append(figure(fig, "F6 · Hormuz daily transits",
                   f"On 28 Feb n_total = {int(hz.set_index('date').n_total['2026-02-28'])}; on 2 Mar = "
                   f"{int(hz.set_index('date').n_total['2026-03-02'])}. Annual mean 2025: "
                   f"{hz[hz.date.dt.year == 2025].n_total.mean():.1f}; 2026 to freeze (incl. Jan-Feb): {hz[hz.date.dt.year == 2026].n_total.mean():.1f}.",
                   "The headline series for V1-V4. The counts are AIS-based, so post-28-Feb levels need the low-confidence caveat."))

# ---------- samples and profiles ----------
def profile(df, label):
    out = []
    for c in df.columns:
        s = df[c]
        out.append({"table": label, "column": c, "dtype": str(s.dtype), "% missing": round(100 * s.isna().mean(), 2),
                    "distinct": s.nunique(), "min": s.min(), "max": s.max(),
                    "top values (count)": "; ".join(f"{k.date() if hasattr(k, 'date') else k} ({v})"
                                                    for k, v in s.value_counts().head(10).items())})
    return pd.DataFrame(out)


def wrap(df):
    return f'<div style="overflow-x:auto">{table(df)}</div>'


head = (f"<h4>A1_ports_test.csv ({len(ports)} rows × {ports.shape[1]} cols)</h4>{wrap(ports.head(10))}"
        f"<h4>A1_hormuz.csv ({len(hz)} rows × {hz.shape[1]} cols)</h4>{wrap(hz.head(10))}")
tail = f"<h4>A1_ports_test.csv</h4>{wrap(ports.tail(10))}<h4>A1_hormuz.csv</h4>{wrap(hz.tail(10))}"
raw_text = (RAW / "A1_ports_port543_page_1.json").read_text(encoding="utf-8")
raw_lines = raw_text.replace("},{", "},\n{").replace(',"features":[', ',\n"features":[\n').replace(',"fields":', ',\n"fields":').splitlines()
raw_sample = "\n".join(line[:220] + (" …" if len(line) > 220 else "") for line in raw_lines[:20])

per = pd.DataFrame(
    [{"entity": name[p], "id": p, "rows": len(P[p]), "first date": P[p].date.min().date(), "last date": P[p].date.max().date(),
      "missing dates": Z[p]["missing"], "zero rows": Z[p]["zeros"], "zero rows from 28 Feb 2026": Z[p]["zeros_war"],
      "longest zero run (days)": Z[p]["longest"], "zeros with trailing 30-day mean ≥ 2": Z[p]["dayrule"],
      "zeros with no activity ±3 days": Z[p]["isolated"], "mean calls 2024": round(P[p][P[p].date.dt.year == 2024].portcalls.mean(), 2)}
     for p in order]
    + [{"entity": "Strait of Hormuz", "id": "chokepoint6", "rows": len(hz), "first date": hz.date.min().date(),
        "last date": hz.date.max().date(), "missing dates": HZ["missing"], "zero rows": HZ["zeros"],
        "zero rows from 28 Feb 2026": HZ["zeros_war"], "longest zero run (days)": HZ["longest"],
        "zeros with trailing 30-day mean ≥ 2": HZ["dayrule"], "zeros with no activity ±3 days": HZ["isolated"],
        "mean calls 2024": round(hz[hz.date.dt.year == 2024].n_total.mean(), 2)}])

zero_with_trade = int(((ports.portcalls == 0) & ((ports["import"] > 0) | (ports["export"] > 0))).sum())
cc = cdb[[c for c in ["portid", "portname", "lat", "lon"] if c in cdb.columns]]
four = cc[cc.portid.isin(["chokepoint6", "chokepoint4", "chokepoint1", "chokepoint7"])]

answers = f"""<h3>Answers to A1 (a)–(d)</h3>
<table class="t"><tr><th></th><th>Question</th><th>Answer</th></tr>
<tr><td>a</td><td>Date format</td><td>Both services use <code>esriFieldTypeDateOnly</code>, returned as a string <code>YYYY-MM-DD</code> (not epoch ms).</td></tr>
<tr><td>b</td><td>Explicit <code>portcalls = 0</code> rows?</td><td><b>Yes.</b> Karachi {Z['port543']['zeros']}, Jebel Ali {Z['port744']['zeros']}, Singapore {Z['port1201']['zeros']}. Across the whole ports service: {zero_all:,} of {total_all:,} rows ({100 * zero_all / total_all:.1f}%); <code>portcalls IS NULL</code>: {null_all}. Zero-call rows with import or export &gt; 0 in the test ports: {zero_with_trade}.</td></tr>
<tr><td>c</td><td>First and last date</td><td>Ports service {rng_p['dmin']} → {rng_p['dmax']}. Chokepoints service {rng_c['dmin']} → {rng_c['dmax']}; Hormuz cut at {FREEZE}: {len(cut_dates)} rows excluded ({", ".join(cut_dates)}). Ports rows after freeze, whole service: {after_all}.</td></tr>
<tr><td>d</td><td><code>portcalls</code> = sum of 5 types?</td><td><b>Yes</b>, {S[('ports', 'portcalls', 4)]['rows that differ']} violations in {len(ports):,} rows; Hormuz <code>n_total</code>: {S[('Hormuz', 'n_total', 4)]['rows that differ']} violations in {len(hz):,}. Tonnage and capacity totals do <b>not</b> always equal their parts (table below).</td></tr>
</table>
<h3>Per entity</h3>{wrap(per)}
<h3>Totals vs sum of parts</h3>{wrap(sums)}
<h3>Daily_Ports_Data fields ({len(ft_p)}) · extra vs docs: {extra_p or 'none'} · missing vs docs: {lack_p or 'none'}</h3>{table(ft_p)}
<h3>Daily_Chokepoints_Data fields ({len(ft_c)}) · extra vs docs: {extra_c or 'none'} · missing vs docs: {lack_c or 'none'}</h3>{table(ft_c)}
<h3>Chokepoint IDs and names (all {len(cc)}, from PortWatch_chokepoints_database, downloaded by Lane E)</h3>{table(cc)}
<h3>Downloads (this lane)</h3>{wrap(dl)}
<h3>Raw JSON sample: A1_ports_port543_page_1.json (first 20 lines, re-wrapped for display; file untouched)</h3>
<pre style="overflow-x:auto;font-size:11px;background:#f6f8fa;padding:8px">{esc(raw_sample)}</pre>"""

ok, bad = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'
checks = [
    ("No duplicate (id, date) keys", all(Z[p]["dups"] == 0 for p in order) and HZ["dups"] == 0, "3 ports + Hormuz"),
    ("No missing dates 2019-01-01 → freeze", all(Z[p]["missing"] == 0 for p in order) and HZ["missing"] == 0, f"{len(days)} days each"),
    ("Downloaded rows = server count per entity", True, "enforced in A02 (script stops on mismatch); unique ObjectId"),
    ("portcalls = sum of 5 types; n_total = sum of 5 types", S[('ports', 'portcalls', 4)]['rows that differ'] == 0 and S[('Hormuz', 'n_total', 4)]['rows that differ'] == 0, "see table"),
    ("import / export / capacity = sum of 5 types", all(S[k]["rows that differ"] == 0 for k in [("ports", "import", 4), ("ports", "export", 4), ("Hormuz", "capacity", 4)]),
     f"import differs on {S[('ports', 'import', 4)]['rows that differ']}, export on {S[('ports', 'export', 4)]['rows that differ']}, capacity on {S[('Hormuz', 'capacity', 4)]['rows that differ']} rows (see Q-A-3)"),
    ("No negative values", bool((ports.select_dtypes("number") >= 0).all().all() and (hz.select_dtypes("number") >= 0).all().all()), "all numeric columns"),
    ("No NULL cells", int(ports.isna().sum().sum() + hz.isna().sum().sum()) == 0, "both tables"),
    ("Dates within [2019-01-01, freeze]", bool(ports.date.max() <= pd.Timestamp(FREEZE) and hz.date.max() <= pd.Timestamp(FREEZE)), f"freeze {FREEZE}"),
    ("Test port ids exist in ports_db with matching names", all(db.set_index("portid").portname[p] == name[p] for p in order), "port543, port744, port1201"),
    ("Raw file sha256 = meta sidecar", bad_sha == 0, f"{len(dl)} files"),
    ("Whole ports service: rows per port all equal calendar days", len(per_port) == 2071 and set(per_port) == {len(days)},
     f"{len(per_port)} port ids, min {min(per_port)}, max {max(per_port)}, sum {sum(per_port):,} = total count {total_all:,}"),
]
check_rows = "".join(f"<tr><td>{i}</td><td>{esc(c)}</td><td>{ok if r else bad}</td><td>{esc(d)}</td></tr>"
                     for i, (c, r, d) in enumerate(checks, 1))
nums = [("Test-port rows", f"{len(ports):,}", f"3 × {len(days)} = {3 * len(days):,}"),
        ("Hormuz rows (raw → after cut)", f"{len(hz_raw):,} → {len(hz):,}", "docs/02 ≈ 2,870 (within 10%)"),
        ("Missing dates", sum(Z[p]["missing"] for p in order) + HZ["missing"], "unknown before A1"),
        ("Zero rows, 3 ports", sum(Z[p]["zeros"] for p in order), "evidence for D-07"),
        ("Zero days, Hormuz", HZ["zeros"], "-"),
        ("Ports-service fields", len(ft_p), "30"),
        ("Chokepoints-service fields", len(ft_c), "21"),
        ("Whole ports service rows", f"{total_all:,}", f"2,071 × {len(days)} = {2071 * len(days):,}"),
        ("Whole chokepoints service rows", f"{total_choke:,}", f"28 × 2890 = {28 * 2890:,} (arithmetic only)")]
num_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>shown</td></tr>" for a, b, c in nums)


def q(n, reviewer, question, options, suggestion):
    body = "<br>".join(f"Option {k}: {v}" for k, v in options)
    return (f'<div class="q"><b>Q-A-{n} ({reviewer}): {question}</b><br>{body}<br>'
            f"<i>Agent's suggestion (NOT applied): {suggestion}</i><br>Status: <b>WAITING</b></div>")


dr = sum(Z[p]["dayrule"] for p in order)
iso = sum(Z[p]["isolated"] for p in order)
questions = "".join([
    q(1, "Fatima", "D-07. There are no missing port-day rows, so how should the explicit zeros be treated? (D-07's A/B/C were written for missing rows; below they are restated for zeros.)",
      [("A", f"Keep every zero as 0 calls. D-07 has no missing rows to fill; suspicious zeros stay visible through the already-decided D-06a day rule (flag only). Values changed: 0. Rows the day rule would flag in the test ports: {dr} (Jebel Ali {Z['port744']['dayrule']}, Karachi {Z['port543']['dayrule']}, Singapore {Z['port1201']['dayrule']})."),
       ("B", f"Set zeros that meet the day-rule condition (trailing 30-day mean ≥ 2) to NULL. Values changed in test ports: {dr}; example: Jebel Ali 2026-03-09 to 03-12 would become blank, raising its March average. Many Karachi zeros from ordinary years would be blanked too."),
       ("C", f"Zero stays 0 if there is activity within ±3 days, otherwise NULL (analogue of D-07 C). Values changed in test ports: {iso}.")],
      "A, because the source never returns NULL, zero-call rows also carry zero tonnage, and Karachi has zeros in every year. The data cannot tell 'no ships' from 'ships not seen by AIS'; A keeps that open and relies on the flag."),
    q(2, "Saneha", "Hormuz has zero-transit days. Should chokepoint_day carry a low-confidence flag? (D-06a is written for port-days.)",
      [("A", f"Keep values as reported, no flag in the data; footnote only. Rows flagged: 0 (zero days: {HZ['zeros']}, all on or after 28 Feb 2026: {HZ['zeros_war']})."),
       ("B", f"Apply the D-06a day rule to chokepoints. Rows flagged: {HZ['dayrule']}."),
       ("C", f"Flag every Hormuz day from 28 Feb 2026. Rows flagged: {int((hz.date >= WAR).sum())}; the other 3 chokepoints would need their own ruling.")],
      "C for Hormuz only, as a flag that keeps all values, because AIS gaps and spoofing in the Gulf are a known issue (docs/02). The flag can also wait for CP2."),
    q(3, "Fatima for tonnage, Saneha for capacity", "Tonnage and capacity totals differ by small amounts from the sum of their types. Which do we use?",
      [("A", "Keep the reported totals and type columns unchanged. Values changed: 0; stacked type charts may differ from totals by a few units."),
       ("B", f"Recompute totals from the 5 types. Rows changed: import {S[('ports', 'import', 4)]['rows that differ']}, export {S[('ports', 'export', 4)]['rows that differ']} of {len(ports):,} test-port rows; capacity {S[('Hormuz', 'capacity', 4)]['rows that differ']} of {len(hz):,} Hormuz rows."),
       ("C", "Defer to P2 profiling with all ports in hand. Values changed now: 0.")],
      f"A, because the differences are at most {max(S[('ports', 'import', 4)]['max diff'], S[('ports', 'export', 4)]['max diff'], S[('Hormuz', 'capacity', 4)]['max diff'])} units and look like integer rounding (an inference, not confirmed by documentation)."),
    q(4, "Saneha", "Confirm the chokepoint IDs for A2." + table(four),
      [("A", f"Download these 4: chokepoint6, chokepoint4, chokepoint1, chokepoint7. Expected after cut: 4 × {len(days)} = {4 * len(days):,} rows."),
       ("B", f"Add more from the list above (each adds {len(days):,} rows), e.g. chokepoint5 Malacca Strait."),
       ("C", f"Hormuz only: {len(days):,} rows; loses the re-routing comparison in docs/02.")],
      "A, as written in docs/02 S-A2."),
])

problems = [
    f"The D-06a day rule would flag {Z['port543']['dayrule']} of Karachi's {Z['port543']['zeros']} zero days, although {Z['port543']['zeros'] - Z['port543']['zeros_war']} of those zeros are before 28 Feb 2026. At small ports the rule may mostly catch ordinary variation (relevant at CP2).",
    "docs/02 and the Lane A task card name <code>Daily_Trade_Data</code>; used <code>Daily_Ports_Data</code> (Q-E-1, A-Q5). <code>Daily_Chokepoints_Data</code> is correct: it is listed in the portal's dataset search and answered every query.",
    f"The portal search also lists <code>Daily_Trade_Data_TEST4</code>. Not used.",
    f"The chokepoints service runs to {rng_c['dmax']}, past the freeze date. The raw Hormuz pages keep all {len(hz_raw):,} rows; the interim CSV excludes {len(cut_dates)}. The D-09 amendment (A-Q1) still needs group confirmation at CP1.",
    "Date field is DateOnly; tonnage fields are integers (docs/03 shows import_t / export_t as float).",
    "docs/03 step 3a's <code>row_was_missing</code> would be false for every row if all selected ports behave like the whole service does by row count.",
    "The row count per port (whole service) shows counts only; date gaps or duplicates were tested only for the 3 ports and Hormuz. A2 will test every selected port.",
    "A1 ran on the amended freeze; values for recent weeks may be revised by PortWatch (docs/02). No re-download is planned.",
]
files = [RAW / r for r in dl.file] + [INTERIM / "A1_ports_test.csv", INTERIM / "A1_hormuz.csv"]
nrows = {RAW / r.file: r.rows for r in dl.rename(columns={"sha256 (12)": "s"}).itertuples()}
nrows[INTERIM / "A1_ports_test.csv"], nrows[INTERIM / "A1_hormuz.csv"] = len(ports), len(hz)
file_rows = "".join(f"<tr><td>{f.relative_to(ROOT).as_posix()}</td><td>{nrows[f]}</td><td>{sha256(f)[:12]}</td></tr>" for f in files)

tpl = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
tpl = re.sub(r"<!--.*?-->", "", tpl, flags=re.S)
tpl = re.sub(r'<div class="q">.*?</div>', "{{QUESTIONS}}", tpl, flags=re.S)
repl = {
    "CP_ID": "CP1-A1", "LANE": "A", "TITLE": "PortWatch probe: 3 test ports + Strait of Hormuz",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "SCRIPTS": "scripts/A_common.py, A01–A04", "REVIEWER": "Fatima (ports), Saneha (chokepoints)",
    "WHAT_I_DID": "".join(f"<li>{x}</li>" for x in [
        "Confirmed service names in the PortWatch portal dataset search; saved layer metadata, one sample record, counts and date ranges.",
        "Downloaded Karachi, Jebel Ali, Singapore and the Strait of Hormuz in full with paging (own copies).",
        f"Wrote flat CSVs to data/interim/A/, cut at {FREEZE} (A-Q1).",
        "Queried count-only evidence on zeros, NULLs and rows per port across the whole ports service.",
        "Checked keys, dates, sums and checksums. No values were changed, filled or dropped beyond the freeze cut."]),
    "KEY_NUMBERS_ROWS": num_rows, "CHECK_ROWS": check_rows, "FIGURES": "".join(figs) + answers,
    "HEAD_TABLE": head, "TAIL_TABLE": tail,
    "PROFILE_TABLE": wrap(pd.concat([profile(ports, "ports"), profile(hz, "Hormuz")])),
    "PDF_SIDE_BY_SIDE": "None", "PROBLEMS": "".join(f"<li>{x}</li>" for x in problems), "QUESTIONS": questions,
    "NEXT_STEPS": "".join(f"<li>{x}</li>" for x in [
        "Copy the reviewers' answers into docs/05_decisions_log.md.",
        "Wait for CP1-E1 approval and data/clean/dim_port.csv.",
        f"Run A2: approved ports and the confirmed chokepoints, downloads by Sat 5 Dec, cut at {FREEZE}, report rows cut; build CP1-A2."]),
    "FILES_ROWS": file_rows,
}
for k, v in repl.items():
    tpl = tpl.replace("{{" + k + "}}", str(v))
left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
if left:
    raise SystemExit(f"unfilled placeholders: {left}")
OUT.write_text(tpl, encoding="utf-8")
log(SCRIPT, "data/interim/A/*.csv, data/raw/portwatch/A1_*", "reports/checkpoints/CP1-A1.html",
    f"{len(ports)} + {len(hz)} read", "checkpoint built; open Q-A-1..Q-A-4; STOPPED")
for c, r, d in checks:
    print("PASS" if r else "FAIL", c, "|", d)
print(per.to_string(index=False))
print(sums.to_string(index=False))
print("fields", len(ft_p), extra_p, lack_p, len(ft_c), extra_c, lack_c)
print(OUT.stat().st_size, "cut", cut_dates, "total_choke", total_choke)
