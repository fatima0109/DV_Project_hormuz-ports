"""Build reports/checkpoints/CP2-A-profile.html (protocol §3 Profiling + proposed rules). Applies no rule."""
import base64
import datetime as dt
import html
import io
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from A_common import INTERIM, ROOT, log, sha256
import A08_p2_analysis as a

SCRIPT = "scripts/A09_checkpoint_CP2A.py"
OUT = ROOT / "reports" / "checkpoints" / "CP2-A-profile.html"
p, c, c_all, dim, info, name, runs, active, dist, xt, eff, c1, out_tbl, c_out = (
    a.p, a.c, a.c_all, a.dim, a.info, a.name, a.runs, a.active, a.dist, a.xt, a.eff, a.c1, a.out_tbl, a.c_out)
TYPES, WAR, END = a.TYPES, a.WAR, a.END
CHOKES = ["chokepoint6", "chokepoint4", "chokepoint1", "chokepoint7"]
esc = html.escape
a.save()


def table(df, na="–"):
    return f'<div style="overflow-x:auto">{df.to_html(classes="t", index=False, border=0, na_rep=na)}</div>'


def figure(fig, title, shows, matters, dpi=85):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    b = base64.b64encode(buf.getvalue()).decode()
    return (f'<h3>{esc(title)}</h3><img src="data:image/png;base64,{b}" alt="{esc(title)}">'
            f"<p><b>Shows:</b> {shows}<br><b>Matters:</b> {matters}</p>")


def details(summary, body):
    return f"<details><summary>{esc(summary)}</summary>{body}</details>"


def d10(s):
    return s.dt.date


# ================= numbers used in rules =================
raw_p, raw_c = a.raw_p, a.raw_c
ni_p, ni_c = sum(a.non_integer(raw_p).values()), sum(a.non_integer(raw_c).values())
dp, dc = a.date_check(raw_p), a.date_check(raw_c)
nmis = int((p.portname != p.portid.map(info.portname_raw)).sum())
nstd = int((p.portname != p.portid.map(info.port_name_std)).sum())
viol = int((p.portcalls != p[[f"portcalls_{t}" for t in TYPES]].sum(axis=1)).sum())
tonm = {k: int((p[k] != p[[f"{k}_{t}" for t in TYPES]].sum(axis=1)).sum()) for k in ("import", "export")}
numeric_p = [x for x in p.columns if x in raw_p.columns and x not in ("date", "portid", "portname", "country", "ISO3")]
numeric_c = [x for x in c_all.columns if x not in ("date", "portid", "portname")]
neg_p, neg_c = int((p[numeric_p] < 0).sum().sum()), int((c_all[numeric_c] < 0).sum().sum())
z_trade = int(((p.portcalls == 0) & ((p["import"] > 0) | (p["export"] > 0))).sum())
call_notrade = (p.portcalls > 0) & (p["import"] == 0) & (p["export"] == 0)
null_trade = int(((p.portcalls > 0) & (raw_p.reindex(p.index)[["import", "export"]] == "").any(axis=1)).sum())
dup_p = int(raw_p.duplicated(["portid", "date"]).sum())
dup_c = int(raw_c.duplicated(["portid", "date"]).sum())
out_p = int(((pd.to_datetime(raw_p.date) < "2019-01-01") | (pd.to_datetime(raw_p.date) > END)).sum())
cut_c = len(c_all) - len(c)
ctx = p.portid.map(info.context_only).astype(bool)
n_out, n_out_alt = int(p.outlier.sum()), int(p.outlier_alt.sum())
hz_low = int(((c.portid == "chokepoint6") & (c.date >= WAR)).sum())
sumn = int((c.n_total != c[[f"n_{t}" for t in TYPES]].sum(axis=1)).sum())
capm = int((c.capacity != c[[f"capacity_{t}" for t in TYPES]].sum(axis=1)).sum())
post = p.date >= WAR
x300 = xt[xt["X km"] == 300].iloc[0]
active_days = int(active.length_days.sum())
region300 = post & p.portid.isin(set(dim.port_id[(dim.zone == "Z1") | (dim.dist_hormuz_km <= 300)]))
in_active = a.run_mask(active)
new_b = int((in_active & ~region300 & ~p.day_excl).sum())
pre2026 = (p.date.dt.year == 2026) & (p.date < WAR)
out_pre = int((p.outlier & pre2026).sum())
top20 = out_tbl.head(20)
top20_pre = int(((top20.date.dt.year == 2026) & (top20.date < WAR)).sum())


def split_flags(df, col):
    key = [df.portid, df.date.dt.year, df.date >= WAR]
    med = df.groupby(key)[col].transform("median")
    dev = (df[col] - med).abs()
    mad = dev.groupby(key).transform("median")
    return ((df[col] - med) / (1.4826 * mad)).where(mad > 0).abs() > 4


split_p = split_flags(p, "portcalls")
split_c = split_flags(c, "n_total")
c_flag = pd.Series(False, index=c.index)
c_flag.loc[c_out.index] = True
c_out_pre = int(((c_out.date.dt.year == 2026) & (c_out.date < WAR)).sum())
split_changed = int((split_p != p.outlier).sum())

# ================= rules table =================
R = []


def rule(rid, cols, problem, fix, options, rows, status):
    R.append({"Rule": rid, "Column(s)": cols, "Problem found (count)": problem, "Proposed fix": fix, "Options": options,
              "Rows affected": rows, "Examples": f"below: {rid}", "Status": status})


P = "PROPOSED (not applied)"
rule("R-A1", "date, year, month, day", f"date is text; bad format {dp[0]}, year/month/day disagree {dp[1]}", "parse to date type (no time zone shift)", "A parse · B build from year/month/day (same result)", f"{len(p):,} typed", P)
rule("R-A2", f"{len(numeric_p)} numeric columns", f"stored as text; non-integer or blank cells {ni_p}", "counts → integer, tonnes → float", "A tonnes float (phase doc) · B tonnes integer (source type)", f"{len(p):,} typed", P)
rule("R-A3", "portname", f"mismatch with dim_port.portname_raw {nmis}; differs from port_name_std {nstd} rows", "take the name from dim_port by port_id", "A port_name_std via join · B keep source portname", f"{len(p):,} joined; {nstd} names change", P)
rule("R-A4", "portcalls", f"violations of sum of 5 types: {viol}; tonnage differences import {tonm['import']:,} / export {tonm['export']:,} (decided Q-A-3: keep)", "confirm; flag any violation", "A confirm only", "0", P)
rule("R-A5", "all numeric", f"negative {neg_p}; calls = 0 with trade > 0: {z_trade}; calls > 0 with import = export = 0: {int(call_notrade.sum()):,}", "flag negatives (none); change nothing", "A no action · B add info flag to calls-without-trade rows", f"A 0 · B {int(call_notrade.sum()):,}", P)
rule("R-A6", "port_id, date", f"duplicate keys {dup_p}", "confirm", "A confirm only", "0", P)
rule("R-A7", "portcalls", f"|robust z| > 4 per port-year: {n_out:,} days ({int((p.outlier & (p.rz < 0)).sum())} low); MAD = 0 in {a.n_mad0} of {a.n_portyears} port-years", "add outlier_flag, keep values", "see Q-A-10, Q-A-11", f"{n_out:,} flagged ({n_out_alt:,} with MAD=0 fallback)", P + "; method decided D-06b")
rule("R-A8", "low_confidence (new)", f"region rule needs X; day rule meets {int(p.day_excl.sum()):,} port-days ({int((p.day_excl & ~post).sum()):,} before 28 Feb 2026)", "add low_confidence; rows stay", "see Q-A-6, Q-A-7", f"X=300: {int(x300['low_confidence rows (union)']):,}", P)
rule("R-A9", "import, export", f"NULL/blank while calls > 0: {null_trade}", "keep NULL if any appears", "A keep", "0", P)
rule("R-A10", "date", f"outside 2019-01-01 → 2026-11-27: {out_p}", "filter (nothing to remove)", "A keep filter as a guard", "0", P)
rule("R-A11", "portcalls", f"zero-runs ≥ 14 days: {len(runs)} (after ≥ 1 call/day in prior 90 days: {len(active)} runs, {active_days} days)", "mark; treatment undecided", "see Q-A-8, Q-A-9", f"{active_days} run days (at ≥ 1/day)", P)
rule("R-A12", "context_only (from dim_port)", f"{', '.join(dim.port_id[dim.context_only].map(name))}", "carry flag; exclude from % change and rankings", "A as decided Q-E-23", f"{int(ctx.sum()):,}", P + "; decided Q-E-23")
rule("R-K1", "date", f"bad format {dc[0]}, parts disagree {dc[1]}", "parse to date type", "A parse", f"{len(c_all):,}", P)
rule("R-K2", f"{len(numeric_c)} numeric columns", f"stored as text; non-integer or blank {ni_c}", "counts and capacity → integer", "A integer · B capacity float", f"{len(c_all):,}", P)
rule("R-K4", "n_total, capacity", f"n_total ≠ sum of types: {sumn}; capacity differs {capm:,} (kept, Q-A-3)", "confirm", "A confirm only", "0", P)
rule("R-K5", "all numeric", f"negative {neg_c}", "flag if any", "A confirm only", "0", P)
rule("R-K6", "portid, date", f"duplicate keys {dup_c}", "confirm", "A confirm only", "0", P)
rule("R-K7", "n_total", f"|robust z| > 4 per chokepoint-year: {len(c_out)} days ({c_out_pre} are 2026 days before 28 Feb)", "add outlier_flag, keep", "see Q-A-11", f"{len(c_out)} flagged", P)
rule("R-K8", "low_confidence", "Hormuz AIS reliability from 28 Feb 2026", "Hormuz low_confidence = true from 28 Feb; footnote on V1", "decided", f"{hz_low}", "DECIDED Q-A-2 (not yet applied)")
rule("R-K10", "date", f"rows after 2026-11-27: {cut_c}", "cut", "decided D-09", f"{cut_c}", "DECIDED D-09 (not yet applied)")
rules = pd.DataFrame(R)
rules.to_csv(INTERIM / "CP2_rules_proposed.csv", index=False, encoding="utf-8")

# ================= examples per rule =================
rp = raw_p
rc = raw_c


def five(df):
    return table(df.head(5))


ex = {}
s = rp.iloc[[0, 1, 2888, 100000, len(rp) - 1]]
ex["R-A1"] = five(pd.DataFrame({"portid": s.portid, "before (text)": s.date, "after (date)": pd.to_datetime(s.date).dt.date}))
ex["R-A2"] = five(pd.DataFrame({"portid": s.portid, "date": s.date, "portcalls before": s.portcalls.map(repr), "portcalls after": s.portcalls.astype(int),
                                "import before": s["import"].map(repr), "import after (A float)": s["import"].astype(float)}))
nm = p[["portid", "portname"]].drop_duplicates()
nm = nm.assign(after=nm.portid.map(info.port_name_std), changed=lambda d: d.portname != d.after).sort_values("changed", ascending=False)
ex["R-A3"] = five(nm.rename(columns={"portname": "before (source)", "after": "after (dim_port)"}))
cols5 = ["portid", "date"] + [f"portcalls_{t}" for t in TYPES] + ["portcalls"]
ex["R-A4"] = "<p>No violating row. Five rows that pass:</p>" + five(p[p.portcalls > 5].iloc[::9000][cols5])
ex["R-A5"] = "<p>No negative value. Rows with calls but zero tonnage (unchanged by option A):</p>" + five(p[call_notrade].iloc[::max(int(call_notrade.sum()) // 5, 1)][["portid", "date", "portcalls", "import", "export"]])
ex["R-A6"] = f"<p>{len(rp):,} rows, {len(rp[['portid', 'date']].drop_duplicates()):,} distinct (portid, date) keys. No example to show.</p>"
e = top20.head(5)
ex["R-A7"] = five(pd.DataFrame({"port": e.port, "date": e.date.dt.date, "portcalls (unchanged)": e.portcalls, "z": e.rz.round(1), "outlier_flag before": "(none)", "after": True}))
e = pd.concat([p[(p.portid == "port988") & post].head(2), p[p.day_excl & (p.portid == "port543")].head(2), p[(p.portid == "port543") & post].head(1)])
ex["R-A8"] = five(pd.DataFrame({"port": e.portid.map(name), "date": e.date.dt.date, "portcalls": e.portcalls, "trailing 30-day mean": e.trail30.round(2),
                                "region rule (X=300)": region300[e.index], "day rule": e.day_excl, "low_confidence after": region300[e.index] | e.day_excl}))
ex["R-A9"] = "<p>No blank import/export cell. Nothing would change.</p>" + five(p[p.portcalls > 0].iloc[::20000][["portid", "date", "portcalls", "import", "export"]])
ex["R-A10"] = f"<p>Min date {p.date.min().date()}, max {p.date.max().date()}; 0 rows removed. No example to show.</p>"
e = active.sort_values("length_days", ascending=False).head(5)
ex["R-A11"] = five(e[["port", "start", "end", "length_days", "mean_90d_before", "mean_90d_after"]].assign(**{"run flag before": "(none)", "after": True}))
e = dist[dist.context_only]
ex["R-A12"] = five(pd.DataFrame({"port": e.port_name_std, "mean 2022-24 window": e.mean_base_2022_24, "mean 2026 window": e.mean_2026,
                                 "% change if not excluded": (100 * (e.mean_2026 - e.mean_base_2022_24) / e.mean_base_2022_24).round(1), "after R-A12": "not shown"}))
s = rc.iloc[[0, 2890, 5000, 9000, len(rc) - 1]]
ex["R-K1"] = five(pd.DataFrame({"portid": s.portid, "before": s.date, "after": pd.to_datetime(s.date).dt.date}))
ex["R-K2"] = five(pd.DataFrame({"portid": s.portid, "date": s.date, "n_total before": s.n_total.map(repr), "after": s.n_total.astype(int), "capacity before": s.capacity.map(repr), "capacity after": s.capacity.astype(int)}))
ex["R-K4"] = "<p>No n_total violation. Capacity rows that differ (kept):</p>" + five(c.assign(sum_types=c[[f"capacity_{t}" for t in TYPES]].sum(axis=1)).query("capacity != sum_types")[["portid", "date", "capacity", "sum_types"]])
ex["R-K5"] = "<p>No negative value. No example to show.</p>"
ex["R-K6"] = f"<p>{len(rc):,} rows, {len(rc[['portid', 'date']].drop_duplicates()):,} distinct keys. No example to show.</p>"
ex["R-K7"] = five(c_out.head(5).assign(date=lambda d: d.date.dt.date, z=lambda d: d.z.round(1))[["portname", "date", "n_total", "median", "mad", "z"]].assign(outlier_flag=True))
e = c[(c.portid == "chokepoint6") & (c.date >= "2026-02-26")].head(5)
ex["R-K8"] = five(pd.DataFrame({"date": e.date.dt.date, "n_total (unchanged)": e.n_total, "low_confidence after": e.date >= WAR}))
e = c_all[c_all.date > END]
ex["R-K10"] = five(e[["portid", "date", "n_total"]].assign(date=lambda d: d.date.dt.date, after="row cut"))
examples_html = "".join(f"<h4>{k}</h4>{v}" for k, v in ex.items())

# ================= figures =================
F = []
affected = {"R-A5 (B)": int(call_notrade.sum()), "R-A7": n_out, "R-A8 (X=300)": int(x300["low_confidence rows (union)"]), "R-A11": active_days,
            "R-A12": int(ctx.sum()), "R-K7": len(c_out), "R-K8": hz_low, "R-K10": cut_c}
fig, ax = plt.subplots(figsize=(9, 3.5))
ax.bar_label(ax.bar(list(affected), list(affected.values())), fmt="{:,.0f}")
ax.set_yscale("log")
ax.set_title("Rows that would be flagged / excluded / cut, per rule (log scale)")
ax.tick_params(axis="x", labelsize=8)
F.append(figure(fig, "F1 · Rows affected per rule", "R-A1/A2/A3 change types or names on all rows and are not drawn; R-A4, A6, A9, A10, K4–K6 affect 0 rows.", "Only R-A8, R-A5(B), R-A12, R-A7 and R-A11 touch many rows, all as flags."))
rule_block = ("<h2>Proposed rules table (nothing applied)</h2>" + table(rules) + F.pop() + "<h3>Before / after examples (up to 5 per rule)</h3>" + details("show examples for every rule", examples_html))

# ----- C2 / R-A8 -----
C2 = "<h2>C2 / R-A8 · Distance, post-war change and candidate X</h2>"
fig, ax = plt.subplots(figsize=(12, 6))
colors = dict(zip(["Z1", "Z2", "Z3", "Z4", "Z5", "Z6"], plt.cm.tab10.colors))
for z, g in dist[~dist.context_only].groupby("zone"):
    ax.scatter(g.dist_hormuz_km, g.pct_vs_base, label=z, color=colors[z])
for r in dist[(~dist.context_only) & (dist.dist_hormuz_km < 1120)].itertuples():
    ax.annotate(r.port_name_std[:18], (r.dist_hormuz_km, r.pct_vs_base), fontsize=6)
for x in [150, 300, 600, 1100]:
    ax.axvline(x, color="grey", ls=":", lw=1)
    ax.text(x, ax.get_ylim()[1], f"{x} km", fontsize=7, va="top")
ax.axhline(0, color="black", lw=0.6)
ax.set_xscale("log")
ax.set_xlabel("distance to Hormuz point, km (log)")
ax.set_ylabel("% change in mean daily calls, 1 Mar–27 Nov 2026 vs pooled 2022–24")
ax.legend()
C2 += figure(fig, "F2 · Distance vs post-war change", "Most Z1 ports fell sharply at all distances up to ~975 km; Abu Dhabi (Z1) rose and Khor Fakkan (116 km, Z2) rose.",
             "A radius alone does not separate ports that fell from ports that did not. A fall is not by itself proof of an AIS problem.", dpi=95)
fig, ax = plt.subplots(figsize=(9, 3.5))
lab = [str(x) for x in xt["X km"]]
ax.bar(lab, xt["region-rule rows"], label="region rule")
ax.bar(lab, xt["low_confidence rows (union)"] - xt["region-rule rows"], bottom=xt["region-rule rows"], label="added by day rule")
ax.set_title("low_confidence port-days by candidate X (km)")
ax.legend()
C2 += figure(fig, "F3 · Flagged rows by candidate X", "250, 300 and 400 km give identical sets: no port in dim_port lies between 200 and 564 km outside Z1.", "The real choice is between 150, 200–560, 600 and ≥ 1,100 km.")
C2 += "<h3>Candidate X values (Z1 is always flagged from 28 Feb; 273 days)</h3>" + table(xt)
mon = pd.DataFrame({"excluding today (30 days before)": p[p.day_excl].set_index("date").resample("MS").size(),
                    "including today": p[p.day_incl].set_index("date").resample("MS").size()}).fillna(0)
fig, ax = plt.subplots(figsize=(12, 3.5))
mon.plot(ax=ax, lw=1)
ax.axvline(WAR, color="red", ls="--", lw=1)
ax.set_title("Day-rule flags per month, all 70 ports")
C2 += figure(fig, "F4 · Day rule (zero while trailing 30-day mean ≥ 2)", f"{int(p.day_excl.sum()):,} flags excluding today, {int(p.day_incl.sum()):,} including it; most are before the war.", "The day rule fires on ordinary zero days at small ports, and stops firing once a long zero-run pulls the 30-day mean below 2.")
dz = pd.DataFrame({"zero days": p[p.portcalls == 0].portid.map(info.zone).value_counts(), "day rule, all": p[p.day_excl].portid.map(info.zone).value_counts(),
                   "day rule, from 28 Feb": p[p.day_excl & post].portid.map(info.zone).value_counts()}).fillna(0).astype(int).sort_index().reset_index(names="zone")
C2 += "<h3>Day rule by zone</h3>" + table(dz)
zm = dist[~dist.context_only].groupby("zone")[["pct_vs_base", "pct_vs_2025", "tanker_pct_vs_base"]].median().round(1).reset_index()
C2 += "<h3>Median port change by zone (context-only ports excluded)</h3>" + table(zm)
C2 += f"<h3>Distance table, all {len(dist)} ports (window 1 Mar → 27 Nov, D-05; % blank for context-only ports)</h3>" + table(dist)

# ----- C1 / R-A11 -----
C1 = "<h2>C1 / R-A11 · Zero-runs</h2><h3>The ports carried from CP1-A2 (" + str(len(c1)) + ")</h3>" + table(c1)
ids = list(c1.port_id)
fig, axes = plt.subplots(len(ids), 1, figsize=(12, 1.9 * len(ids)), sharex=True)
for ax, pid in zip(axes, ids):
    s = p[(p.portid == pid) & (p.date >= "2025-01-01")]
    ax.plot(s.date, s.portcalls, lw=0.6)
    for r in runs[runs.port_id == pid].itertuples():
        if pd.Timestamp(r.end) >= pd.Timestamp("2025-01-01"):
            ax.axvspan(pd.Timestamp(r.start), pd.Timestamp(r.end), color="red", alpha=0.18)
    ax.axvline(WAR, color="red", ls="--", lw=1)
    ax.set_title(f"{name[pid]} ({info.zone[pid]}, {info.country[pid]}) · daily portcalls; shaded: zero-runs ≥ 14 days", fontsize=9)
fig.tight_layout()
C1 += figure(fig, "F5 · The September 2026 ports, 2025 → freeze", "Gulf ports in this list fell after 28 Feb and have long zero stretches. Yanbu (up from April to July) and Rabigh are Red Sea ports that dropped abruptly about 23–24 July 2026. Juaymah has a one-day spike on 12 March.",
             "Neither 'real stop' nor 'AIS effect' can be established from these files: calls and tonnage come from the same AIS source, so tonnage falling with calls is not independent evidence.")
rr = active.sort_values(["start", "port_id"]).reset_index(drop=True)
ncol = 3
nrow = int(np.ceil(len(rr) / ncol))
fig, axes = plt.subplots(nrow, ncol, figsize=(14, 2.4 * nrow))
for ax in axes.flat[len(rr):]:
    ax.axis("off")
for ax, r in zip(axes.flat, rr.itertuples()):
    a0, b0 = pd.Timestamp(r.start), pd.Timestamp(r.end)
    s = p[(p.portid == r.port_id) & (p.date >= a0 - pd.Timedelta(days=120)) & (p.date <= b0 + pd.Timedelta(days=120))]
    ax.plot(s.date, s.portcalls, lw=0.7)
    ax.axvspan(a0, b0, color="red", alpha=0.18)
    ax.set_title(f"{r.port[:22]} · {r.start} · {r.length_days} d · before {r.mean_90d_before}", fontsize=8)
    ax.tick_params(labelsize=6)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %y"))
fig.tight_layout()
C1 += figure(fig, f"F6 · Every run ≥ 14 days with ≥ 1 call/day in the 90 days before ({len(rr)})", "Daily calls 120 days either side of each run.", "These are the runs that options B and C of Q-A-9 would act on at the ≥ 1/day threshold.")
th = pd.DataFrame([{"'previously active' = mean calls/day in prior 90 days": f"≥ {t}", "runs": int(runs[f"active_ge_{t}"].sum()),
                    "ports": runs[runs[f"active_ge_{t}"]].port_id.nunique(), "run days": int(runs[runs[f"active_ge_{t}"]].length_days.sum())} for t in (0.5, 1, 2)]
                  + [{"'previously active' = mean calls/day in prior 90 days": "no condition", "runs": len(runs), "ports": runs.port_id.nunique(), "run days": int(runs.length_days.sum())}])
C1 += "<h3>Effect of the 'previously active' definition</h3>" + table(th)
shown = ["port_id", "port", "zone", "start", "end", "length_days", "ongoing_at_freeze", "phase_at_start", "mean_90d_before", "days_before", "mean_365d_before", "mean_90d_after", "days_after", "tanker_share_365d_before_pct", "day_rule_rows_in_run"]
C1 += f"<h3>Runs at previously active ports (≥ 1/day): {len(active)}</h3>" + table(active[shown]) + details(f"All {len(runs)} zero-runs ≥ 14 days, with every activity criterion", table(runs))
e = eff[~eff.context_only].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(11, 4))
x = np.arange(len(e))
ax.bar(x - 0.2, e["% change, all days"], 0.4, label="all days (options A, B)")
ax.bar(x + 0.2, e["% change, run days excluded"], 0.4, label="run days excluded (option C)")
ax.set_xticks(x, e.port, rotation=30, ha="right", fontsize=8)
ax.axhline(0, color="black", lw=0.6)
ax.legend()
ax.set_title("% change 1 Mar–27 Nov 2026 vs pooled 2022–24")
C1 += figure(fig, "F7 · Effect of excluding run days from % change", "Excluding run days raises the 2026 figure at every affected port.", "Option C removes exactly the lowest days, so it understates any real stoppage.")
C1 += "<h3>Numbers for F7</h3>" + table(eff)

# ----- outliers -----
O = f"<h2>R-A7 · Top 20 outliers (robust z &gt; 4, portcalls, per port-year)</h2><p>{top20_pre} of the top 20 and {out_pre:,} of all {n_out:,} flags are 2026 days <b>before</b> 28 Feb: the post-war collapse lowers the 2026 median, so normal pre-war days look extreme.</p>"
fig, axes = plt.subplots(5, 4, figsize=(15, 13))
for ax, (idx, r) in zip(axes.flat, top20.iterrows()):
    s = p[(p.portid == r.portid) & (p.date >= r.date - pd.Timedelta(days=30)) & (p.date <= r.date + pd.Timedelta(days=30))]
    ax.plot(s.date, s.portcalls, lw=0.8)
    ax.scatter([r.date], [r.portcalls], color="red", zorder=3)
    ax.axhline(r.rz_median, color="grey", ls=":", lw=1)
    ax.set_title(f"{r.port[:20]} {r.date.date()}\n{r.portcalls} calls, median {r.rz_median:g}, z {r.rz:.1f}", fontsize=8)
    ax.tick_params(labelsize=6)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
fig.tight_layout()
O += figure(fig, "F8 · ±30 days around each of the top 20 (dotted: port-year median)", "Red dot is the flagged day.", "These are the rows to justify in report §d; all values are kept (D-06b).")
O += table(top20.assign(date=top20.date.dt.date, rz=top20.rz.round(2)))
by_year = pd.DataFrame({"flagged days": p[p.outlier].date.dt.year.value_counts().sort_index(), "with 2026 split at 28 Feb (Q-A-11 B)": p[split_p].date.dt.year.value_counts().sort_index()}).fillna(0).astype(int).reset_index(names="year")
O += "<h3>Flags per year</h3>" + table(by_year)
ton = pd.DataFrame([{"column": "portcalls", "flagged days": n_out}, {"column": "import", "flagged days": a.ton_out["import"]}, {"column": "export", "flagged days": a.ton_out["export"]},
                    {"column": "portcalls with mean-absolute-deviation fallback where MAD = 0", "flagged days": n_out_alt}])
O += "<h3>Flags by column / method</h3>" + table(ton)

# ----- chokepoints -----
K = f"<h2>R-K · Chokepoints ({len(c_all):,} raw rows; {len(c):,} up to the freeze)</h2>"
fig, axes = plt.subplots(4, 1, figsize=(12, 9), sharex=True)
for ax, pid in zip(axes, CHOKES):
    g = c[c.portid == pid]
    ax.plot(g.date, g.n_total, lw=0.5)
    o = c_out[c_out.portid == pid]
    ax.scatter(o.date, o.n_total, s=10, color="red", label=f"outlier flags: {len(o)}")
    if pid == "chokepoint6":
        ax.axvspan(WAR, END, color="orange", alpha=0.2, label=f"low_confidence (decided): {hz_low} days")
    ax.axvline(WAR, color="red", ls="--", lw=0.8)
    ax.legend(fontsize=8, loc="upper left")
    ax.set_title(f"{g.portname.iloc[0]} ({pid}) · n_total")
fig.tight_layout()
K += figure(fig, "F9 · Time series per chokepoint with outliers and the decided Hormuz flag", "Hormuz flags include normal pre-war days of 2026.", "Saneha: affects any outlier footnote on V1.")
t10 = c_out.head(10)
fig, axes = plt.subplots(2, 5, figsize=(15, 5))
for ax, r in zip(axes.flat, t10.itertuples()):
    s = c[(c.portid == r.portid) & (c.date >= r.date - pd.Timedelta(days=30)) & (c.date <= r.date + pd.Timedelta(days=30))]
    ax.plot(s.date, s.n_total, lw=0.8)
    ax.scatter([r.date], [r.n_total], color="red")
    ax.set_title(f"{r.portname[:18]} {r.date.date()}\nz {r.z:.1f}", fontsize=8)
    ax.tick_params(labelsize=6)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
fig.tight_layout()
K += figure(fig, "F10 · Top 10 chokepoint outliers ±30 days", "Red dot is the flagged day.", "Kept, flag only.")
by_c = c_out.assign(pre_war_2026=(c_out.date.dt.year == 2026) & (c_out.date < WAR)).groupby("portname").agg(flags=("z", "size"), of_which_2026_before_28_Feb=("pre_war_2026", "sum")).reset_index()
K += table(by_c)

# ----- profiling -----
G = "<h2>Profile pictures (protocol §3)</h2>"
months = p.date.dt.to_period("M")
allm = pd.period_range("2019-01", "2026-11", freq="M")
expected = pd.Series({m: len(pd.date_range(m.start_time, min(m.end_time.normalize(), END))) for m in allm})
cm = c.assign(m=c.date.dt.to_period("M"))
cnt = pd.concat([p.assign(m=months).groupby(["portid", "m"]).size(), cm.groupby(["portid", "m"]).size()]).unstack().reindex(index=list(dim.port_id) + CHOKES, columns=allm).fillna(0)
miss = 100 * (1 - cnt / expected)
fig, ax = plt.subplots(figsize=(14, 11))
im = ax.imshow(miss.values, aspect="auto", cmap="Reds", vmin=0, vmax=100, interpolation="nearest")
labels = [name.get(i, "") or c[c.portid == i].portname.iloc[0] for i in miss.index]
ax.set_yticks(range(len(labels)), labels, fontsize=6)
ticks = [k for k, m in enumerate(allm) if m.month == 1]
ax.set_xticks(ticks, [str(allm[k].year) for k in ticks])
fig.colorbar(im, ax=ax, label="% of days missing", shrink=0.4)
G += figure(fig, "F11 · Missing-data heatmap, entity × month (70 ports + 4 chokepoints)", f"Maximum missing share: {miss.values.max():.1f}%.", "No missing rows; D-07 'missing' cases do not arise.")
zs = p.assign(m=months, z=p.portcalls.eq(0)).pivot_table(index="portid", columns="m", values="z", aggfunc="mean").loc[list(dim.port_id)]
fig, ax = plt.subplots(figsize=(14, 11))
im = ax.imshow(zs.values, aspect="auto", cmap="Reds", vmin=0, vmax=1, interpolation="nearest")
ax.set_yticks(range(len(dim)), [f"{d.zone} · {d.port_name_std}" for d in dim.itertuples()], fontsize=6)
ax.set_xticks(ticks, [str(allm[k].year) for k in ticks])
fig.colorbar(im, ax=ax, label="share of days with portcalls = 0", shrink=0.4)
G += figure(fig, "F12 · Zero-share heatmap, port × month", "Zeros, not missing rows, carry the gaps.", "Context for R-A8 and R-A11.")


def hists(df, cols, ncol, title):
    nrow = int(np.ceil(len(cols) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(15, 2.2 * nrow))
    for ax in axes.flat[len(cols):]:
        ax.axis("off")
    for ax, col in zip(axes.flat, cols):
        ax.hist(df[col], bins=40)
        ax.set_yscale("log")
        ax.set_title(col, fontsize=8)
        ax.tick_params(labelsize=6)
        ax.xaxis.get_offset_text().set_fontsize(6)
    fig.suptitle(title)
    fig.tight_layout()
    return fig


G += figure(hists(p, numeric_p, 5, "ports_daily_raw.csv, 202,160 rows (log count)"), f"F13 · Histogram per numeric column, ports ({len(numeric_p)})", "Counts and tonnes are strongly right-skewed with a large spike at zero.", "Supports using median/MAD rather than mean/standard deviation.")
G += figure(hists(c_all, numeric_c, 5, "chokepoints_daily_raw.csv, 11,560 rows (log count)"), f"F14 · Histogram per numeric column, chokepoints ({len(numeric_c)})", "Hormuz and the three comparison chokepoints pooled.", "Same scale caveat: entities differ in size.")
sm = p.groupby("portid").portcalls.transform(lambda s: s.rolling(7, min_periods=1).mean())
fig, axes = plt.subplots(14, 5, figsize=(15, 22), sharex=True)
for ax, d in zip(axes.flat, dim.itertuples()):
    m = p.portid == d.port_id
    ax.plot(p.date[m], sm[m], lw=0.5)
    for r in active[active.port_id == d.port_id].itertuples():
        ax.axvspan(pd.Timestamp(r.start), pd.Timestamp(r.end), color="red", alpha=0.3)
    ax.axvline(WAR, color="red", ls="--", lw=0.6)
    ax.set_title(f"{d.zone} · {d.port_name_std[:26]}", fontsize=8)
    ax.set_ylim(bottom=0)
    ax.tick_params(labelsize=6)
fig.autofmt_xdate()
fig.tight_layout()
G += figure(fig, "F15 · Time series per port (7-day trailing mean; shaded: zero-runs at previously active ports; dashed: 28 Feb 2026)", "Own y-scale per port. Chokepoint series are in F9.", "Level shifts before the war (e.g. Magdalla) also matter for baselines.", dpi=80)
za = pd.DataFrame([{"zone": z, "ports": label, "% change": round(100 * (p[m & p.w_2026].portcalls.sum() / p[m & p.w_2026].date.nunique() / (p[m & p.w_base].portcalls.sum() / p[m & p.w_base].date.nunique()) - 1), 2)}
                   for z in ("Z1", "Z3") for label, m in (("with context-only", p.portid.map(info.zone) == z), ("without (R-A12)", (p.portid.map(info.zone) == z) & ~ctx))])
fig, ax = plt.subplots(figsize=(7, 3))
za.pivot(index="zone", columns="ports", values="% change").plot.bar(ax=ax, rot=0)
ax.axhline(0, color="black", lw=0.6)
ax.set_title("Zone total calls/day, % change vs pooled 2022–24")
G += figure(fig, "F16 · Effect of R-A12 on zone totals", "Removing the two context-only ports barely moves the zone totals.", "R-A12 matters for rankings and per-port % change, not zone totals.") + table(za)


def profile(df, label):
    rows = []
    for col in df.columns:
        s = df[col]
        rows.append({"file": label, "column": col, "type after parsing": str(s.dtype), "% missing": round(100 * s.isna().mean(), 2), "distinct": s.nunique(),
                     "min": s.min(), "max": s.max(), "top-10 values (count)": "; ".join(f"{k.date() if hasattr(k, 'date') else k} ({v})" for k, v in s.value_counts().head(10).items())})
    return pd.DataFrame(rows)


prof = pd.concat([profile(p[list(raw_p.columns)], "ports_daily_raw.csv"), profile(c_all[list(raw_c.columns)], "chokepoints_daily_raw.csv")])

# ================= samples =================
produced = [("CP2_rules_proposed.csv", rules), ("CP2_distance_table.csv", dist), ("CP2_x_candidates.csv", xt), ("CP2_zero_runs.csv", runs),
            ("CP2_zero_run_pct_effect.csv", eff), ("CP2_c1_ports.csv", c1), ("CP2_outliers_ports.csv", out_tbl), ("CP2_outliers_chokepoints.csv", c_out)]
rawv = [("ports_daily_raw.csv", raw_p), ("chokepoints_daily_raw.csv", raw_c)]
head = "".join(details(f"{n} ({len(d):,} rows × {d.shape[1]} cols)", table(d.head(10))) for n, d in rawv + produced)
tail = "".join(details(n, table(d.tail(10))) for n, d in rawv + produced)

# ================= checks, numbers, questions =================
ok, bad = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'
checks = [("Rows: ports 70 × 2,888; chokepoints 4 × 2,890", len(raw_p) == 202160 and len(raw_c) == 11560, f"{len(raw_p):,}; {len(raw_c):,}"),
          ("Raw files unchanged since CP1 (sha256 = sidecar)", all(sha256(ROOT / "data" / "raw" / "portwatch" / f) == __import__("json").loads((ROOT / "data" / "raw" / "portwatch" / (f + ".meta.json")).read_text())["sha256"] for f, _ in rawv), "both combined files"),
          ("dim_port.csv is the approved file", sha256(ROOT / "data" / "clean" / "dim_port.csv").startswith("74d4dea1"), "sha256 74d4dea1… (Q-E-39 A)"),
          ("No duplicate keys", dup_p + dup_c == 0, f"{dup_p}, {dup_c}"),
          ("portcalls and n_total = sum of 5 types", viol + sumn == 0, f"{viol}, {sumn}"),
          ("No negative values", neg_p + neg_c == 0, f"{neg_p}, {neg_c}"),
          ("No blank or non-integer numeric cells", ni_p + ni_c == 0, f"{ni_p}, {ni_c}"),
          ("Import/export/capacity = sum of types", sum(tonm.values()) + capm == 0, "known rounding differences, kept (Q-A-3)"),
          ("dim_port distance reproduces from the Hormuz point", a.dist_gap < 0.1, f"largest gap {a.dist_gap:.3f} km"),
          ("Every port_id in facts is in dim_port", set(p.portid) == set(dim.port_id), "70"),
          ("Hormuz low_confidence day count = 273 (Q-A-2)", hz_low == 273, str(hz_low))]
check_rows = "".join(f"<tr><td>{i}</td><td>{esc(n)}</td><td>{ok if r else bad}</td><td>{esc(d)}</td></tr>" for i, (n, r, d) in enumerate(checks, 1))
nums = [("Port rows profiled", f"{len(p):,}", "202,160"), ("Chokepoint rows (raw / up to freeze)", f"{len(c_all):,} / {len(c):,}", "11,560 / 11,552"),
        ("Zero port-days", f"{int((p.portcalls == 0).sum()):,}", "-"), ("Outlier days, ports (D-06b)", f"{n_out:,}", "-"), ("Zero-runs ≥ 14 d (all / previously active ≥ 1)", f"{len(runs)} / {len(active)}", "-"),
        ("Day-rule port-days", f"{int(p.day_excl.sum()):,}", "-"), ("low_confidence port-days at X=300", f"{int(x300['low_confidence rows (union)']):,}", "X undecided"),
        ("Values changed by this checkpoint", "0", "0")]
num_rows = "".join(f"<tr><td>{x}</td><td>{y}</td><td>{z}</td><td>shown</td></tr>" for x, y, z in nums)


def q(qid, who, question, options, suggestion):
    return (f'<div class="q"><b>{qid} ({who}): {question}</b><br>' + "<br>".join(f"Option {k}: {v}" for k, v in options)
            + f"<br><i>Agent's suggestion (NOT applied): {suggestion}</i><br>Status: <b>WAITING</b></div>")


def xr(x):
    r = xt[xt["X km"] == x].iloc[0]
    return f"non-Z1 added: {r['non-Z1 ports added']}; region rows {r['region-rule rows']:,}; union with day rule {r['low_confidence rows (union)']:,}"


def th_txt(t):
    s = runs[runs[f"active_ge_{t}"]]
    return f"{len(s)} runs, {s.port_id.nunique()} ports, {int(s.length_days.sum())} days"


sohar = dist.set_index("port_id").loc["port988"]
day_diff = int((p.day_excl != p.day_incl).sum())
jy = p[(p.portid == "port526") & (p.date == "2026-03-12")].iloc[0]
jy_txt = (f"Juaymah's {jy.portcalls} calls on 2026-03-12 ({jy.portcalls_tanker} tanker; 2026 median {jy.rz_median:g}, MAD {jy.rz_mad:g}) "
          f"are not flagged under A; the fallback in B flags it ({'yes' if jy.outlier_alt else 'no'}).")
questions = "".join([
    q("Q-A-6", "Fatima", "D-06a: which distance X? (Z1 is flagged from 28 Feb whatever X is.)",
      [("A", f"X = 300 km (250 and 400 give the same set). {xr(300)}."), ("B", f"X = 150 km. {xr(150)}; Port of Sohar is left out."),
       ("C", f"X = 600 km. {xr(600)}; Gwadar is context-only."), ("D", f"X = 1,100 km. {xr(1100)}.")],
      f"A. It covers the three non-Z1 ports within 200 km; Sohar is down {abs(sohar.pct_vs_base)}% against 2022–24. Caveat: Khor Fakkan (inside any of these radii) rose, so the flag states reduced confidence, not a measured AIS fault."),
    q("Q-A-7", "Fatima", "Day rule: does the 'trailing 30-day mean' include the day being tested?",
      [("A", f"No, the 30 days before it. Flags {int(p.day_excl.sum()):,} port-days."), ("B", f"Yes, the 30 days ending that day. Flags {int(p.day_incl.sum()):,}; {day_diff} rows differ from A.")],
      "A: the zero being tested should not lower its own threshold. In both readings no day in the first 30 days of 2019 can be flagged."),
    q("Q-A-8", "Fatima", "R-A11: what counts as 'previously active' before a zero-run of ≥ 14 days?",
      [("A", f"Mean ≥ 1 call/day in the 90 days before: {th_txt(1)}."), ("B", f"≥ 0.5: {th_txt(0.5)}."), ("C", f"≥ 2: {th_txt(2)} (drops Mina Al Ahmadi and others with small traffic)."),
       ("D", f"No condition: {len(runs)} runs, {runs.port_id.nunique()} ports, {int(runs.length_days.sum())} days.")],
      "A: it matches the ≥ 1 call/day idea of D-02. Note it lists a run only if the 90 days before were still active, so a later run at an already-collapsed port can be left out; the C1 table shows those ports regardless."),
    q("Q-A-9", "Fatima (escalate: affects V5–V8)", "C1: what happens to qualifying zero-runs? (Thresholds from Q-A-8; counts below use ≥ 1/day.)",
      [("A", f"Flag only (new zero_run column) and footnote. Rows flagged: {active_days}; no figure changes."),
       ("B", f"Also set low_confidence on run days. {active_days} run days, of which {new_b} are not already covered by the region rule at X=300 or the day rule. Rows stay in calculations (consistent with D-06a)."),
       ("C", f"Exclude run days from % change. Rows excluded from the 2026 window: {int(eff['run days in 2026 window'].sum())}; example: Das Island % change moves from {eff.set_index('port_id').loc['port2237', '% change, all days']} to {eff.set_index('port_id').loc['port2237', '% change, run days excluded']}.")],
      "B. The data cannot tell a stoppage from an AIS gap, so keep the values and show the doubt. C would remove the very days that may be the real effect. Separately, someone could look for sources on the listed ports; I have not searched."),
    q("Q-A-10", "Fatima", "R-A7: how to apply D-06b where MAD = 0, and to which columns?",
      [("A", f"portcalls only; where MAD = 0 flag nothing (as Lane E's cutoff re-run did). Flags {n_out:,}; {a.n_mad0} of {a.n_portyears} port-years have MAD = 0."),
       ("B", f"portcalls only; mean-absolute-deviation fallback where MAD = 0. Flags {n_out_alt:,}."),
       ("C", f"A plus separate flags on import ({a.ton_out['import']:,}) and export ({a.ton_out['export']:,}) tonnes.")],
      f"A: consistent with how the approved port list was built; tonnage is zero-heavy and model-estimated, so it produces very many flags. Cost of A: {jy_txt}"),
    q("Q-A-11", "Fatima and Saneha (Hormuz)", "2026 mixes two regimes, so per-year z flags normal pre-war days. Keep D-06b as written?",
      [("A", f"Keep per port-year. Ports: {out_pre:,} of {n_out:,} flags are 2026 days before 28 Feb; chokepoints: {c_out_pre} of {len(c_out)}. Explain in report §d."),
       ("B", f"Amend D-06b: compute 2026 separately before and from 28 Feb. Ports: {int(split_p.sum()):,} flags ({split_changed:,} rows change); chokepoints: {int(split_c.sum())} (from {len(c_out)})."),
       ("C", "Keep A's flag and add a second column with B's flag, so both can be shown. Values changed: 0.")],
      "B, because a flag meant to mark unusual days should not mark ordinary pre-war traffic. It amends a decided rule, so it belongs at the rules meeting."),
])
problems = [
    f"Under D-06b with MAD = 0 nothing is flagged, so {jy_txt}",
    f"{int((p.day_excl & ~post).sum()):,} of {int(p.day_excl.sum()):,} day-rule flags are before 28 Feb 2026: at small ports the rule mostly marks ordinary zero days.",
    "During a long zero-run the day rule fires only at the start, or not at all, because the trailing mean falls below 2. It does not cover C1.",
    f"Outliers: {out_pre:,} of {n_out:,} port flags and {c_out_pre} of {len(c_out)} chokepoint flags are ordinary-looking 2026 pre-war days (Q-A-11).",
    f"The phase doc names 'Yanbu, Rabigh, Mina Al Ahmadi + 6 Gulf ports' (docs/02: '6 other Gulf ports'). The CP1-A2 listing criterion gives {len(c1)} ports: 6 Gulf ports including Mina Al Ahmadi, plus Yanbu and Rabigh. Docs not edited.",
    "Magdalla (India) has zero-runs starting 2025-12-08 and 2026-01-11, before the war: zero-runs are not only a Gulf or post-war pattern.",
    "dim_port.csv was read from data/clean (read only) because R-A3, R-A8 and R-A12 need its names, zones, distances and context_only; nothing was written to data/clean.",
    "The D-06a note mentions Muscat and Chabahar; neither is in dim_port, so no X in this list affects them.",
    "The D-07 section header in the decisions log still reads open, although Q-A-1 answered it (rows are only appended).",
    "No external sources were searched about the zero-run ports.",
]
files = [(INTERIM / n, len(d)) for n, d in produced]
file_rows = "".join(f"<tr><td>{f.relative_to(ROOT).as_posix()}</td><td>{n:,}</td><td>{sha256(f)[:12]}</td></tr>" for f, n in files)

tpl = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
tpl = re.sub(r"<!--.*?-->", "", tpl, flags=re.S)
tpl = re.sub(r'<div class="q">.*?</div>', "{{QUESTIONS}}", tpl, flags=re.S)
repl = {"CP_ID": "CP2-A-profile", "LANE": "A", "TITLE": "PortWatch profiling and proposed rules R-A1–R-A12, R-K", "MODEL": "Claude Sonnet 5.5",
        "UTC_TIME": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "SCRIPTS": "scripts/A08_p2_analysis.py, A09_checkpoint_CP2A.py",
        "REVIEWER": "Fatima (ports), Saneha (Hormuz items)",
        "WHAT_I_DID": "".join(f"<li>{x}</li>" for x in ["Profiled both combined raw files (every column, histograms, series, missing and zero heatmaps).",
                                                       "Counted every rule R-A1–R-A12 and R-K with before/after examples.", "C1: measured every zero-run ≥ 14 days; C2: distance table, post-war change, candidate X, day rule.",
                                                       "Listed the top 20 outliers with charts; chokepoint outliers too.", "Applied no rule; wrote evidence tables only to data/interim/A/."]),
        "KEY_NUMBERS_ROWS": num_rows, "CHECK_ROWS": check_rows, "FIGURES": rule_block + C1 + C2 + O + K + G,
        "HEAD_TABLE": head, "TAIL_TABLE": tail, "PROFILE_TABLE": table(prof), "PDF_SIDE_BY_SIDE": "None",
        "PROBLEMS": "".join(f"<li>{x}</li>" for x in problems), "QUESTIONS": questions,
        "NEXT_STEPS": "".join(f"<li>{x}</li>" for x in ["Copy the reviewers' answers into docs/05_decisions_log.md.", "Take the rules table to the rules approval meeting (type G).", "After approval: write the ports and chokepoints Prep build sheets (Part 2)."]),
        "FILES_ROWS": file_rows}
for k, v in repl.items():
    tpl = tpl.replace("{{" + k + "}}", str(v))
left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
if left:
    raise SystemExit(f"unfilled placeholders: {left}")
OUT.write_text(tpl, encoding="utf-8")
log(SCRIPT, "data/raw/portwatch/*_daily_raw.csv, data/clean/dim_port.csv (read only)", "reports/checkpoints/CP2-A-profile.html, data/interim/A/CP2_rules_proposed.csv",
    f"{len(p)} + {len(c_all)} read", "profile built; no rule applied; open Q-A-6..Q-A-11; STOPPED")
for n, r, d in checks:
    print("PASS" if r else "FAIL", n, "|", d)
print(rules[["Rule", "Rows affected"]].to_string(index=False))
print("new_b", new_b, "out_pre", out_pre, "top20_pre", top20_pre, "c_out_pre", c_out_pre, "split", int(split_p.sum()), split_changed, int(split_c.sum()), "day_diff", day_diff)
print(th.to_string(index=False))
print(za.to_string(index=False))
print(zm.to_string(index=False))
print(eff.to_string(index=False))
print("miss max", miss.values.max(), "size", OUT.stat().st_size)
for i, f in enumerate(re.findall(r"base64,([A-Za-z0-9+/=]+)", tpl), 1):
    pass
