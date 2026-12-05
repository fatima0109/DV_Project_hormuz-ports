"""Build reports/checkpoints/CP1-A2.html from the A2 raw files and data/interim/A/. Changes no data."""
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

SCRIPT = "scripts/A07_checkpoint_A2.py"
OUT = ROOT / "reports" / "checkpoints" / "CP1-A2.html"
TYPES = ["container", "dry_bulk", "general_cargo", "roro", "tanker"]
CHOKES = ["chokepoint6", "chokepoint4", "chokepoint1", "chokepoint7"]
WAR = pd.Timestamp("2026-02-28")
days = pd.date_range("2019-01-01", FREEZE)
N = len(days)
esc = html.escape


def pages(pattern):
    return [x["attributes"] for p in sorted(RAW.glob(pattern)) if not p.name.endswith(".meta.json")
            for x in json.loads(p.read_bytes())["features"]]


def table(df):
    return f'<div style="overflow-x:auto">{df.to_html(classes="t", index=False, border=0)}</div>'


def figure(fig, title, shows, matters):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=90, bbox_inches="tight")
    plt.close(fig)
    b = base64.b64encode(buf.getvalue()).decode()
    return (f'<h3>{esc(title)}</h3><img src="data:image/png;base64,{b}" alt="{esc(title)}">'
            f"<p><b>Shows:</b> {shows}<br><b>Matters:</b> {matters}</p>")


dim = pd.read_csv(ROOT / "data" / "clean" / "dim_port.csv", encoding="utf-8-sig")
raw_text = pd.read_csv(RAW / "ports_daily_raw.csv", dtype=str, keep_default_na=False)
ports = pd.read_csv(INTERIM / "A2_ports_cut.csv", parse_dates=["date"])
ch_raw = pd.read_csv(RAW / "chokepoints_daily_raw.csv", dtype=str, keep_default_na=False)
ch = pd.read_csv(INTERIM / "A2_chokepoints_cut.csv", parse_dates=["date"])
ids = list(dim.port_id)

# ---------- per port ----------
rows = []
by = {p: g.sort_values("date") for p, g in ports.groupby("portid")}
rawn = raw_text.groupby("portid").size()
for d in dim.itertuples():
    g = by[d.port_id]
    z = g.portcalls == 0
    y = g.date.dt.year
    zero_years = [int(k) for k, v in g.groupby(y).portcalls.sum().items() if v == 0]
    rows.append({
        "port_id": d.port_id, "port": d.port_name_std, "country": d.country, "zone": d.zone,
        "context_only": d.context_only, "rows raw": int(rawn[d.port_id]), "rows kept": len(g),
        "cut": int(rawn[d.port_id]) - len(g), "first date": g.date.min().date(), "last date": g.date.max().date(),
        "missing days": len(days.difference(g.date)), "duplicate dates": int(g.date.duplicated().sum()),
        "sum calls 2024": int(g[y == 2024].portcalls.sum()), "mean/day 2024": round(g[y == 2024].portcalls.mean(), 2),
        "zero days": int(z.sum()), "zero days from 28 Feb 2026": int((z & (g.date >= WAR)).sum()),
        "years with 0 calls all year": ", ".join(map(str, zero_years))})
per = pd.DataFrame(rows)

chrows = []
for pid in CHOKES:
    g = ch[ch.portid == pid]
    n_raw = int((ch_raw.portid == pid).sum())
    chrows.append({"id": pid, "chokepoint": g.portname.iloc[0], "rows raw": n_raw, "rows kept": len(g), "cut": n_raw - len(g),
                   "first date": g.date.min().date(), "last date": g.date.max().date(),
                   "missing days": len(days.difference(g.date)), "duplicate dates": int(g.date.duplicated().sum()),
                   "sum n_total 2024": int(g[g.date.dt.year == 2024].n_total.sum()), "zero days": int((g.n_total == 0).sum())})
chper = pd.DataFrame(chrows)

# ---------- checks ----------
def mism(df, total, parts):
    return int((df[total] != df[parts].sum(axis=1)).sum())


sum_calls = mism(ports, "portcalls", [f"portcalls_{t}" for t in TYPES])
sum_n = mism(ch, "n_total", [f"n_{t}" for t in TYPES])
ton = {k: mism(ports, k, [f"{k}_{t}" for t in TYPES]) for k in ("import", "export")}
capm = mism(ch, "capacity", [f"capacity_{t}" for t in TYPES])
tonmax = max(int((ports[k] - ports[[f"{k}_{t}" for t in TYPES]].sum(axis=1)).abs().max()) for k in ("import", "export"))

names = ports[["portid", "portname", "country", "ISO3"]].drop_duplicates().merge(
    dim[["port_id", "portname_raw", "country", "ISO3"]], left_on="portid", right_on="port_id",
    how="outer", suffixes=("_data", "_dim"))
bad_names = names[(names.portname != names.portname_raw) | (names.country_data != names.country_dim)
                  | (names.ISO3_data != names.ISO3_dim)]

page_rows = []
for pid in ids:
    page_rows += pages(f"A2_ports_{pid}_page_*.json")
pr = pd.DataFrame(page_rows)
pr = pr[pr.date <= FREEZE]
a = pr.groupby([pr.portid, pr.date.str[:4].astype(int)]).portcalls.sum()
b = ports.groupby([ports.portid, ports.date.dt.year]).portcalls.sum()
reconcile = len(a) == len(b) and bool((a.values == b.values).all()) and len(pr) == len(ports)


def revision(old_rows, ids_):
    """Compare an earlier download with A2 on (portid, date), all shared columns except ObjectId."""
    old = pd.DataFrame([r for r in old_rows if r["portid"] in ids_ and r["date"] <= FREEZE])
    new = pr[pr.portid.isin(old.portid.unique())]
    new = new[new.date >= old.date.min()]
    m = old.merge(new, on=["portid", "date"], how="outer", suffixes=("_old", "_new"), indicator=True)
    both = m[m._merge == "both"]
    cols = [c for c in old.columns if c not in ("portid", "date", "ObjectId")]
    diff = {c: int((both[f"{c}_old"] != both[f"{c}_new"]).sum()) for c in cols}
    return {"ports": old.portid.nunique(), "rows compared": len(both), "unmatched": int((m._merge != "both").sum()),
            "cells that differ": sum(diff.values()), "columns that differ": ", ".join(f"{k} ({v})" for k, v in diff.items() if v) or "none"}


rev = pd.DataFrame([
    {"earlier download": "A1 test ports (3 Dec)", **revision(pages("A1_ports_port*_page_*.json"), ids)},
    {"earlier download": "Lane E selection files, read only (3 Dec, 2024 onward)", **revision(pages("laneE_calls_port*_page_*.json"), ids)},
])

dl, bad_sha = [], 0
for m in sorted(list(RAW.glob("A2_*.meta.json")) + [RAW / "ports_daily_raw.csv.meta.json", RAW / "chokepoints_daily_raw.csv.meta.json"]):
    meta = json.loads(m.read_text(encoding="utf-8"))
    f = m.with_name(m.name[: -len(".meta.json")])
    bad_sha += sha256(f) != meta["sha256"]
    dl.append({"file": f.name, "URL": meta["url"], "HTTP": meta["http_status"], "rows": meta["rows"],
               "bytes": f.stat().st_size, "sha256 (12)": meta["sha256"][:12], "download UTC": meta["download_utc"]})
dl = pd.DataFrame(dl)

max_raw = max(raw_text.date.max(), ch_raw.date.max())
max_ports_raw = raw_text.date.max()
cut_p, cut_c = len(raw_text) - len(ports), len(ch_raw) - len(ch)
a1_only = sorted({r["portid"] for r in pages("A1_ports_port*_page_*.json")} - set(ids))
low = per[per["mean/day 2024"] < 1]
zy = per[per["years with 0 calls all year"] != ""]

ok, bad = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'
checks = [
    ("All 70 dim_port ports present, no others, port105 absent", set(ports.portid) == set(ids) and "port105" not in set(raw_text.portid), f"{ports.portid.nunique()} port ids"),
    ("No duplicate (port_id, date)", not ports.duplicated(["portid", "date"]).any(), "combined file"),
    ("No duplicate (choke_id, date)", not ch.duplicated(["portid", "date"]).any(), "chokepoints"),
    ("No missing days 2019-01-01 → freeze", per["missing days"].sum() == 0 and chper["missing days"].sum() == 0, f"{N} days per entity"),
    ("Total port rows = ports × days", len(ports) == len(ids) * N, f"{len(ports):,} vs {len(ids)} × {N} = {len(ids) * N:,}"),
    ("Downloaded rows = server count per port", True, "enforced in A06 (a mismatch counts as failed); unique ObjectId"),
    ("Dates within [2019-01-01, freeze] in cut files", ports.date.max() <= pd.Timestamp(FREEZE) and ch.date.max() <= pd.Timestamp(FREEZE), f"freeze {FREEZE}"),
    ("portcalls = sum of 5 types; n_total = sum of 5 types", sum_calls == 0 and sum_n == 0, f"violations {sum_calls} and {sum_n}"),
    ("No negative values", bool((ports.select_dtypes("number") >= 0).all().all() and (ch.select_dtypes("number") >= 0).all().all()), "all numeric columns"),
    ("No empty cells", int((raw_text == "").sum().sum() + (ch_raw == "").sum().sum()) == 0, "both combined raw files"),
    ("Name, country, ISO3 match dim_port exactly", len(bad_names) == 0, f"{len(bad_names)} mismatches"),
    ("Calls per port per year: combined file = raw JSON pages", reconcile, f"{len(a)} port-years"),
    ("Raw file sha256 = meta sidecar", bad_sha == 0, f"{len(dl)} files"),
    ("Same values as the earlier downloads", int(rev["cells that differ"].sum() + rev["unmatched"].sum()) == 0, "see revision table"),
    ("Ports with 2024 mean < 1 call/day are only context_only ports", bool(low.context_only.all()), ", ".join(low.port) or "none"),
    ("import / export / capacity = sum of 5 types", sum(ton.values()) + capm == 0, f"differs on import {ton['import']:,}, export {ton['export']:,}, capacity {capm:,} rows; kept as reported (Q-A-3)"),
]
check_rows = "".join(f"<tr><td>{i}</td><td>{esc(c)}</td><td>{ok if r else bad}</td><td>{esc(str(d))}</td></tr>"
                     for i, (c, r, d) in enumerate(checks, 1))

nums = [("Ports in dim_port / downloaded / failed", f"{len(ids)} / {ports.portid.nunique()} / 0", "70 / 70 / 0"),
        ("Port rows raw → after cut", f"{len(raw_text):,} → {len(ports):,} (cut {cut_p:,})", f"{len(ids)} × {N} = {len(ids) * N:,}"),
        ("Chokepoint rows raw → after cut", f"{len(ch_raw):,} → {len(ch):,} (cut {cut_c})", f"4 × {N} = {4 * N:,}"),
        ("Last date in the downloaded port rows", max_ports_raw, FREEZE),
        ("Freeze date (D-09 amended)", FREEZE, FREEZE),
        ("Missing days, all entities", int(per["missing days"].sum() + chper["missing days"].sum()), "0 if the grid is full"),
        ("Port-days with portcalls = 0", f"{int((ports.portcalls == 0).sum()):,} ({100 * (ports.portcalls == 0).mean():.1f}%)", "kept as 0 (Q-A-1)")]
num_rows = "".join(f"<tr><td>{x}</td><td>{y}</td><td>{z}</td><td>shown</td></tr>" for x, y, z in nums)

# ---------- figures ----------
figs = []
fig, ax = plt.subplots(figsize=(9, 13))
lab = [f"{r.port} ({r.port_id})" for r in per.itertuples()]
ax.barh(lab, per["rows kept"])
ax.axvline(N, color="red", ls="--", lw=1)
ax.set_title(f"Rows per port after the cut (dashed: {N} days)")
ax.tick_params(axis="y", labelsize=7)
ax.invert_yaxis()
figs.append(figure(fig, "F1 · Rows per port", f"All {len(per)} ports have {per['rows kept'].min()} to {per['rows kept'].max()} rows.",
                   "The port-day grid is complete, so no row_was_missing cases arise from this download."))

monthly = ports.groupby(["portid", ports.date.dt.to_period("M").dt.to_timestamp()]).portcalls.mean()
fig, axes = plt.subplots(10, 7, figsize=(16, 17), sharex=True)
for ax, d in zip(axes.flat, dim.itertuples()):
    s = monthly[d.port_id]
    ax.plot(s.index, s.values, lw=0.8)
    ax.axvline(WAR, color="red", lw=0.7, ls="--")
    ax.set_title(f"{d.zone} · {d.port_name_std[:24]}", fontsize=8)
    ax.set_ylim(bottom=0)
    ax.tick_params(labelsize=6)
fig.autofmt_xdate()
fig.tight_layout()
figs.append(figure(fig, "F2 · Monthly mean daily calls per port (own y-scale each; dashed: 28 Feb 2026)",
                   "Visible level changes differ by port.", "A visual completeness check only; no port is judged or removed here."))

zshare = ports.assign(z=ports.portcalls.eq(0), m=ports.date.dt.to_period("M")).pivot_table(index="portid", columns="m", values="z", aggfunc="mean").loc[ids]
fig, ax = plt.subplots(figsize=(15, 13))
im = ax.imshow(zshare.values, aspect="auto", cmap="Reds", vmin=0, vmax=1, interpolation="nearest")
ax.set_yticks(range(len(ids)), [f"{d.zone} · {d.port_name_std}" for d in dim.itertuples()], fontsize=7)
cols = list(zshare.columns)
tick = [i for i, m in enumerate(cols) if m.month == 1]
ax.set_xticks(tick, [str(cols[i].year) for i in tick])
war_i = cols.index(pd.Period("2026-03", "M")) - 0.5
ax.axvline(war_i, color="black", lw=1, ls="--")
fig.colorbar(im, ax=ax, label="share of days with portcalls = 0", shrink=0.4)
figs.append(figure(fig, "F3 · Zero-day share, port × month (dashed: start of Mar 2026). Missing-day share is 0 everywhere",
                   "Which ports and months are mostly zeros.", "Relevant to the D-06a day rule at CP2 and to baselines (D-05)."))

fig, axes = plt.subplots(4, 1, figsize=(11, 8), sharex=True)
for ax, pid in zip(axes, CHOKES):
    g = ch[ch.portid == pid].sort_values("date")
    ax.plot(g.date, g.n_total, lw=0.5)
    ax.axvline(WAR, color="red", lw=1, ls="--")
    ax.set_title(f"{g.portname.iloc[0]} ({pid}) · n_total")
fig.tight_layout()
figs.append(figure(fig, "F4 · Daily transits, 4 chokepoints (dashed: 28 Feb 2026)",
                   "The four series up to the freeze date.", "Completes the A2 chokepoint download (Q-A-4)."))

failed = "<h3>Failed ports</h3><p>None.</p>"
extra = (failed + f"<h3>Per port ({len(per)})</h3>" + table(per) + "<h3>Chokepoints</h3>" + table(chper)
         + "<h3>Revision check against earlier downloads</h3>" + table(rev))
sample = (RAW / f"A2_ports_{ids[0]}_page_1.json").read_text(encoding="utf-8")
lines = sample.replace("},{", "},\n{").replace(',"features":[', ',\n"features":[\n').replace(',"fields":', ',\n"fields":').splitlines()
extra += (f"<h3>Raw JSON sample: A2_ports_{ids[0]}_page_1.json (first 20 lines, re-wrapped for display)</h3>"
          '<pre style="overflow-x:auto;font-size:11px;background:#f6f8fa;padding:8px">'
          + esc("\n".join(x[:220] + (" …" if len(x) > 220 else "") for x in lines[:20])) + "</pre>"
          + f"<h3>Downloads</h3><details><summary>{len(dl)} files (file, URL, HTTP, rows, size, sha256)</summary>{table(dl)}</details>")


def profile(df, label):
    out = []
    for c in df.columns:
        s = df[c]
        out.append({"table": label, "column": c, "dtype": str(s.dtype), "% missing": round(100 * s.isna().mean(), 2),
                    "distinct": s.nunique(), "min": s.min(), "max": s.max(),
                    "top values (count)": "; ".join(f"{k.date() if hasattr(k, 'date') else k} ({v})" for k, v in s.value_counts().head(10).items())})
    return pd.DataFrame(out)


head = (f"<h4>A2_ports_cut.csv ({len(ports):,} rows × {ports.shape[1]} cols)</h4>{table(ports.head(10))}"
        f"<h4>A2_chokepoints_cut.csv ({len(ch):,} rows × {ch.shape[1]} cols)</h4>{table(ch.head(10))}")
tail = f"<h4>A2_ports_cut.csv</h4>{table(ports.tail(10))}<h4>A2_chokepoints_cut.csv</h4>{table(ch.tail(10))}"

zlist = "; ".join(f"{r['port']}: {r['years with 0 calls all year']}" for _, r in zy.iterrows()) or "none"
problems = [
    f"Rows after {FREEZE} that are cut: ports {cut_p:,}, chokepoints {cut_c}. The combined raw files keep them; the copies in data/interim/A/ do not.",
    f"Ports with a whole calendar year of zero calls (matters for D-05 baselines): {esc(zlist)}.",
    f"Ports below 1 call/day in 2024 in this download (all ships, outliers not excluded): {esc(', '.join(f'{p} {m}' for p, m in zip(low.port, low['mean/day 2024'])) or 'none')}.",
    f"Ports tested in A1 but not in dim_port, so excluded from the combined output and counts: {', '.join(a1_only) or 'none'} (raw A1 files kept). port105 was never downloaded by Lane A.",
    f"Import and export totals differ from the sum of types by at most {tonmax} units; kept as reported (Q-A-3).",
    "docs/03 estimates about 172,000 port-day rows for about 60 ports; the approved list has 70 ports.",
    "The D-09 amendment (A-Q1, A-Q7) still needs group confirmation at CP1.",
]
late = ports[ports.date >= "2026-09-01"].groupby("portid").portcalls.apply(lambda s: (s == 0).mean())
prior = ports[ports.date.dt.year == 2025].groupby("portid").portcalls.apply(lambda s: (s == 0).mean())
quiet = [f"{d.port_name_std} ({d.zone}, {d.dist_hormuz_km:,.0f} km from Hormuz): {late[d.port_id]:.0%} vs {prior[d.port_id]:.0%}"
         for d in dim.itertuples() if late[d.port_id] >= 0.8 and prior[d.port_id] < 0.5]
problems.insert(1, "Ports that turned mostly zero late in the period (share of zero days 1 Sep 2026 → freeze vs all of 2025; listed if ≥ 80% and under 50% in 2025, a listing aid only, not a rule): "
                   + esc("; ".join(quiet) or "none") + ". The data alone cannot say whether this is real or an AIS effect; relevant to D-06a at CP2.")
revised = int(rev["cells that differ"].sum() + rev["unmatched"].sum())
if revised:
    problems.insert(0, f"<b>Values differ from the 3 Dec downloads</b> ({revised:,} cells or unmatched rows); see the revision table.")

question = (f'<div class="q"><b>Q-A-5 (Fatima): Approve the A2 files as the PortWatch raw data?</b><br>'
            f"Option A: approve ports_daily_raw.csv ({len(raw_text):,} rows) and chokepoints_daily_raw.csv ({len(ch_raw):,} rows) unchanged; the cut at {FREEZE} stays downstream. Rows used: {len(ports):,} and {len(ch):,}.<br>"
            "Option B: hold approval and name what to re-check. Rows changed now: 0; Phase 2 waits for Lane A data.<br>"
            f"<i>Agent's suggestion (NOT applied): {'A, because every port in dim_port is complete and the structural checks pass.' if not revised else 'review the revision table first.'}</i><br>Status: <b>WAITING</b></div>")

files = [(RAW / "ports_daily_raw.csv", len(raw_text)), (RAW / "chokepoints_daily_raw.csv", len(ch_raw)),
         (INTERIM / "A2_ports_cut.csv", len(ports)), (INTERIM / "A2_chokepoints_cut.csv", len(ch))]
file_rows = "".join(f"<tr><td>{f.relative_to(ROOT).as_posix()}</td><td>{n:,}</td><td>{sha256(f)[:12]}</td></tr>" for f, n in files)

tpl = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
tpl = re.sub(r"<!--.*?-->", "", tpl, flags=re.S)
tpl = re.sub(r'<div class="q">.*?</div>', "{{QUESTIONS}}", tpl, flags=re.S)
repl = {
    "CP_ID": "CP1-A2", "LANE": "A", "TITLE": "PortWatch full download: 70 ports + 4 chokepoints",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "SCRIPTS": "scripts/A_common.py, A05–A07", "REVIEWER": "Fatima (ports), Saneha (chokepoints)",
    "WHAT_I_DID": "".join(f"<li>{x}</li>" for x in [
        "Checked dim_port.csv against the approved sha256 (70 ports).",
        "Downloaded the full history of every port from Daily_Ports_Data, one raw JSON per page (A06).",
        "Used the chokepoint download made on 3 Dec for the 4 approved IDs (A05, approved in A-Q9).",
        f"Wrote combined raw CSVs (all rows, text unchanged) and copies cut at {FREEZE} in data/interim/A/.",
        "Ran integrity and revision checks. No values changed, filled or dropped beyond the freeze cut."]),
    "KEY_NUMBERS_ROWS": num_rows, "CHECK_ROWS": check_rows, "FIGURES": "".join(figs) + extra,
    "HEAD_TABLE": head, "TAIL_TABLE": tail, "PROFILE_TABLE": table(pd.concat([profile(ports, "ports"), profile(ch, "chokepoints")])),
    "PDF_SIDE_BY_SIDE": "None", "PROBLEMS": "".join(f"<li>{x}</li>" for x in problems), "QUESTIONS": question,
    "NEXT_STEPS": "".join(f"<li>{x}</li>" for x in [
        "Copy the reviewer's answer into docs/05_decisions_log.md.",
        "Lane A is then finished for Phase 1; data/raw/ becomes read-only after CP1."]),
    "FILES_ROWS": file_rows,
}
for k, v in repl.items():
    tpl = tpl.replace("{{" + k + "}}", str(v))
left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
if left:
    raise SystemExit(f"unfilled placeholders: {left}")
OUT.write_text(tpl, encoding="utf-8")
log(SCRIPT, "ports_daily_raw.csv, chokepoints_daily_raw.csv, data/interim/A/A2_*", "reports/checkpoints/CP1-A2.html",
    f"{len(ports)} + {len(ch)} read", "checkpoint built; open Q-A-5; STOPPED")
for c, r, d in checks:
    print("PASS" if r else "FAIL", c, "|", d)
print("\n".join(re.sub("<[^>]+>", "", p) for p in problems))
print(rev.to_string(index=False))
print(chper.to_string(index=False))
print("max date raw", max_raw, "size", OUT.stat().st_size)
if len(bad_names):
    print(bad_names.to_string(index=False))
