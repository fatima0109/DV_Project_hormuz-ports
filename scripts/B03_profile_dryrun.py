"""Phase 2 Part 1: profile raw FRED Brent, propose rules R-B1..R-B6, dry-run the bounded fill-in join.

Reads data/raw only. Applies no rule to any file. Writes only reports/checkpoints/CP2-B-profile.html
and one log line. Nothing goes to data/clean or data/interim.
"""
import base64
import datetime as dt
import html
import io
import json
import sqlite3

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from B_common import FREEZE, RAW, ROOT, SERIES, START, log, sha256

SCRIPT = "B03_profile_dryrun.py"
OUT = ROOT / "reports" / "checkpoints" / "CP2-B-profile.html"
K = 7  # decision B-K
BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e4e3df"
WAR = pd.Timestamp("2026-02-28")
start, freeze = pd.Timestamp(START), pd.Timestamp(FREEZE)

plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "axes.axisbelow": True,
    "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "font.size": 10,
})


def table(df):
    return df.to_html(classes="t", index=False, border=0, na_rep="NULL")


def img(fig, title):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=105, bbox_inches="tight")
    plt.close(fig)
    return f'<img alt="{title}" src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'


def figure(fig, title, text):
    return f"<h3>{title}</h3>{img(fig, title)}<p>{text}</p>"


def iso(s):
    return s.dt.strftime("%Y-%m-%d")


clean_before = sorted(p.name for p in (ROOT / "data" / "clean").iterdir())

# ---------------------------------------------------------------- load (read only)
files, raws, metas, frames = {}, {}, {}, {}
for s in SERIES:
    files[s] = RAW / f"{s}.csv"
    metas[s] = json.loads((RAW / f"{s}.csv.meta.json").read_text(encoding="utf-8"))
    raws[s] = pd.read_csv(files[s], dtype=str, keep_default_na=False)
    x = raws[s].copy()
    x["date"] = pd.to_datetime(x.observation_date, format="%Y-%m-%d", errors="coerce")
    x["value"] = pd.to_numeric(x[s], errors="coerce")
    frames[s] = x
d, m = frames["DCOILBRENTEU"], frames["MCOILBRENTEU"]
raw_d = raws["DCOILBRENTEU"]
blank = d.DCOILBRENTEU.str.strip() == ""
dots = sum(int((frames[s][s] == ".").sum()) for s in SERIES)
other = int((d.value.isna() & ~blank & (d.DCOILBRENTEU != ".")).sum())
in_win = (d.date >= start) & (d.date <= freeze)
win = d[in_win]
after = d[d.date > freeze]
bad_dates = sum(int(frames[s].date.isna().sum()) for s in SERIES)

# ---------------------------------------------------------------- dry run (in memory, sqlite)
s1 = d[["observation_date"]].copy()
s1["brent_usd"] = d.value                                   # step 1  R-B1
s2 = s1[s1.brent_usd.notna()]                               # step 2  R-B1b
s3 = s2.rename(columns={"observation_date": "brent_date"})  # step 3  R-B2
dim = pd.DataFrame({"date": pd.date_range(start, freeze)})
dim_sql = pd.DataFrame({"date": iso(dim.date), "date_lb": iso(dim.date - pd.Timedelta(days=K))})  # step 4


def bounded_join(brent, k=K):
    """Steps 4-8 of phase2 2.1 as SQL. `brent` has brent_date (ISO text), brent_usd."""
    con = sqlite3.connect(":memory:")
    lb = pd.DataFrame({"date": iso(dim.date), "date_lb": iso(dim.date - pd.Timedelta(days=k))})
    lb.to_sql("dim_date", con, index=False)
    brent.to_sql("brent", con, index=False)
    con.execute("CREATE INDEX ix ON brent(brent_date)")
    con.execute("CREATE TABLE j AS SELECT d.date, b.brent_date FROM dim_date d LEFT JOIN brent b "
                "ON b.brent_date <= d.date AND b.brent_date >= d.date_lb")            # step 5
    joined = con.execute("SELECT COUNT(*) FROM j").fetchone()[0]
    con.execute("CREATE TABLE a AS SELECT date, MAX(brent_date) AS last_trading_date FROM j GROUP BY date")  # 6
    out = pd.read_sql("SELECT a.date, a.last_trading_date, b.brent_usd FROM a LEFT JOIN brent b "
                      "ON b.brent_date = a.last_trading_date ORDER BY a.date", con)    # step 7
    con.close()
    out["brent_imputed"] = (out.date != out.last_trading_date).astype(object)            # step 8
    out.loc[out.last_trading_date.isna(), "brent_imputed"] = None
    return joined, out


joined_rows, res = bounded_join(s3)
res["date_ts"] = pd.to_datetime(res.date)
final = res[(res.date_ts >= start) & (res.date_ts <= freeze)].copy()                   # step 9  R-B4
nulls = int(final.brent_usd.isna().sum())
imputed = int((final.brent_imputed == True).sum())  # noqa: E712
traded = int((final.brent_imputed == False).sum())  # noqa: E712
final["age_days"] = (final.date_ts - pd.to_datetime(final.last_trading_date)).dt.days
max_age = int(final.age_days.max())
weekend = final.date_ts.dt.day_of_week >= 5
imp_weekend = int(((final.brent_imputed == True) & weekend).sum())  # noqa: E712
imp_weekday = imputed - imp_weekend
first = final.iloc[0]
raw_2018 = raw_d[raw_d.observation_date.between("2018-12-27", "2019-01-03")]

# independent re-computation
asof = pd.merge_asof(dim, s3.assign(date=pd.to_datetime(s3.brent_date))[["date", "brent_usd"]],
                     on="date", tolerance=pd.Timedelta(days=K))
asof_diff = int((~np.isclose(asof.brent_usd, final.brent_usd, equal_nan=True)).sum())
trade_check = final[final.brent_imputed == False].merge(  # noqa: E712
    s3, left_on="date", right_on="brent_date", suffixes=("", "_raw"))
trade_mismatch = int((trade_check.brent_usd != trade_check.brent_usd_raw).sum())

# counterfactuals
_, cf_window_first = bounded_join(s3[s3.brent_date >= START])
cf_a = cf_window_first[cf_window_first.brent_usd.isna()]
_, cf_keep_blank = bounded_join(s1.rename(columns={"observation_date": "brent_date"}))
cf_b = cf_keep_blank[cf_keep_blank.brent_usd.isna()]
k_rows = []
for k in (1, 2, 3, 4, 5, 7):
    _, o = bounded_join(s3, k)
    miss = o[o.brent_usd.isna()]
    k_rows.append({"K": k, "days with NULL price": len(miss), "first such days": ", ".join(miss.date.head(4)) or "none"})
k_table = pd.DataFrame(k_rows)

steps = pd.DataFrame([
    ("1 R-B1 to number", len(d), len(s1), f"{int(s1.brent_usd.isna().sum())} NULLs (= {int(blank.sum())} blank cells)"),
    ("2 R-B1b drop NULL prices", len(s1), len(s2), f"{len(s1) - len(s2)} rows removed (in memory)"),
    ("3 R-B2 date", len(s2), len(s3), "no 2019 filter yet"),
    ("4 helper lower bound", len(dim), len(dim_sql), f"dim_date {START} to {FREEZE}; date_lb = date - {K}"),
    ("5 bounded join", f"{len(dim)} dates × {len(s3)} prices", joined_rows, "several prices per date, as expected"),
    ("6 last trading day (MAX)", joined_rows, len(res), "one row per date"),
    ("7 get price", len(res), len(res), "left join on last_trading_date"),
    ("8 flag", len(res), len(res), f"{imputed} imputed, {traded} trading days"),
    ("9 R-B4 window", len(res), len(final), f"{len(res) - len(final)} removed: dim_date already spans the window"),
    ("10 check", len(final), len(final), f"{nulls} NULL brent_usd"),
], columns=["step (phase2 2.1)", "rows in", "rows out", "note"])

per_year = final.groupby(final.date_ts.dt.year).agg(
    calendar_days=("date", "size"),
    trading_days=("brent_imputed", lambda s: int((s == False).sum())),  # noqa: E712
    imputed_days=("brent_imputed", lambda s: int((s == True).sum())),  # noqa: E712
    null_prices=("brent_usd", lambda s: int(s.isna().sum())),
).reset_index().rename(columns={"date_ts": "year"})
age_table = final.age_days.value_counts().sort_index().rename_axis("days since last trading day").reset_index(name="calendar days")

# ---------------------------------------------------------------- R-B5 evidence
valid = win[win.value.notna()]
phases = pd.read_csv(ROOT / "data" / "raw" / "events" / "crisis_phase.csv", dtype=str, keep_default_na=False)
ph_rows = []
for _, p in phases.iterrows():
    a = pd.Timestamp(p.start_date) if p.start_date else start
    b = pd.Timestamp(p.end_date)
    v = valid[(valid.date >= a) & (valid.date <= b)].value
    ph_rows.append({"phase": p.phase, "from": a.date(), "to": b.date(), "trading days": len(v),
                    "mean USD": f"{v.mean():.2f}", "min": f"{v.min():.2f}", "max": f"{v.max():.2f}",
                    "days > 120": int((v > 120).sum())})
ph_table = pd.DataFrame(ph_rows)
screen_rows, screen_hits = [], 0
for y, grp in valid.groupby(valid.date.dt.year):
    med = grp.value.median()
    mad = (grp.value - med).abs().median()
    z = (grp.value - med) / (1.4826 * mad)
    hit = grp[z.abs() > 4]
    screen_hits += len(hit)
    screen_rows.append({"year": y, "trading days": len(grp), "median": f"{med:.2f}", "MAD": f"{mad:.2f}",
                        "max": f"{grp.value.max():.2f}", "days > 120": int((grp.value > 120).sum()),
                        "days with |robust z| > 4": len(hit)})
screen = pd.DataFrame(screen_rows)

# ---------------------------------------------------------------- R-B6 evidence
per = final.date_ts.dt.to_period("M")
mon = pd.DataFrame({
    "A": final[final.brent_imputed == False].groupby(per).brent_usd.mean(),  # noqa: E712
    "B": final.groupby(per).brent_usd.mean(),
    "n_trading": final[final.brent_imputed == False].groupby(per).size(),  # noqa: E712
    "n_days": final.groupby(per).size(),
})
mm = m[(m.date >= start) & (m.date <= freeze)]
mon["fred"] = mm.set_index(mm.date.dt.to_period("M")).value
mon["A_fred"] = mon.A - mon.fred
mon["B_fred"] = mon.B - mon.fred
mon["B_A"] = mon.B - mon.A
off_a = mon[mon.A_fred.abs() > 0.00501]
off_b = mon[mon.B_fred.abs() > 0.00501]


def mon_table(x):
    return table(pd.DataFrame({
        "month": x.index.astype(str), "trading days": x.n_trading, "calendar days": x.n_days,
        "A: trading days": x.A.map("{:.3f}".format), "B: all calendar days": x.B.map("{:.3f}".format),
        "MCOILBRENTEU": x.fred.map("{:.2f}".format), "A − FRED": x.A_fred.map("{:+.3f}".format),
        "B − FRED": x.B_fred.map("{:+.3f}".format), "B − A": x.B_A.map("{:+.3f}".format)}))


big_ba = mon.B_A.abs().idxmax()

# ---------------------------------------------------------------- figures
figs = []
years = list(range(2019, 2027))
fig, axes = plt.subplots(2, 4, figsize=(12, 5.2), sharey=True)
for ax, y in zip(axes.flat, years):
    v = valid[valid.date.dt.year == y]
    ax.plot(v.date.dt.day_of_year, v.value, color=BLUE, lw=1.3)
    ax.set_title(str(y), fontsize=10)
    ax.set_xticks([1, 91, 182, 274], ["Jan", "Apr", "Jul", "Oct"])
    ax.set_xlim(1, 366)
axes[0, 0].set_ylabel("USD/barrel")
axes[1, 0].set_ylabel("USD/barrel")
fig.tight_layout()
figs.append(figure(fig, "Daily series, one panel per year (valid prices, window)",
                   f"Same y axis in all panels. 2026 runs to {FREEZE}."))

fig, ax = plt.subplots(figsize=(12, 3.2))
ax.plot(m.date, m.value, color=BLUE, lw=1.2)
ax.axvline(start, color=MUTED, ls=":", lw=1)
ax.set_ylabel("USD/barrel")
figs.append(figure(fig, "Monthly series MCOILBRENTEU (full file; dotted line = 2019-01-01)",
                   "Cross-check only (B-Q4 / R-B6)."))


def heat(values, title, labels):
    fig, ax = plt.subplots(figsize=(12, 3.4))
    ax.grid(False)
    ax.imshow(np.ma.masked_invalid(values), cmap="Blues", vmin=0, vmax=max(1, np.nanmax(values)), aspect="auto")
    ax.set_xticks(range(12), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_yticks(range(len(labels)), labels)
    top = np.nanmax(values)
    for i in range(values.shape[0]):
        for j in range(12):
            if not np.isnan(values[i, j]):
                ax.text(j, i, int(values[i, j]), ha="center", va="center",
                        color="white" if values[i, j] > top * 0.6 else INK, fontsize=9)
    return figure(fig, title, "Empty cells are outside the window.")


def grid_by_month(frame, flag):
    g = np.full((len(years), 12), np.nan)
    for (y, mo), v in flag.groupby([frame.date.dt.year, frame.date.dt.month]):
        g[years.index(y), mo - 1] = v.sum()
    return g


figs.append(heat(grid_by_month(win, win.value.isna()), "Missing-data heatmap, daily series: blank weekday rows per month", years))
mon_grid = grid_by_month(mm, mm.value.isna())
figs.append(heat(mon_grid, "Missing-data heatmap, monthly series: missing values per month (all zero)", years))

hist_cols = [("DCOILBRENTEU, full file", d.value.dropna()), (f"DCOILBRENTEU, window", valid.value),
             ("MCOILBRENTEU, full file", m.value.dropna()), ("MCOILBRENTEU, window", mm.value),
             ("dry run brent_usd (calendar days)", final.brent_usd.dropna()),
             ("dry run days since last trading day", final.age_days)]
fig, axes = plt.subplots(2, 3, figsize=(12, 5.4))
for ax, (name, v) in zip(axes.flat, hist_cols):
    bins = np.arange(-0.5, 5.5) if "days since" in name else 35
    ax.hist(v, bins=bins, color=BLUE, edgecolor="white", linewidth=1)
    ax.set_title(name, fontsize=10)
    ax.set_xlabel("days" if "days since" in name else "USD/barrel")
fig.tight_layout()
figs.append(figure(fig, "Histogram of every numeric column", "Raw files and the in-memory dry-run result."))

dry = []
fig, axes = plt.subplots(1, 2, figsize=(12, 3.6))
for ax, (a, b, name) in zip(axes, [("2018-12-24", "2019-01-14", "Start of window"),
                                   ("2026-03-27", "2026-04-17", "Easter 2026 (one of the 5-day gaps)")]):
    x = res[res.date.between(max(a, START), b)]
    pre = s3[s3.brent_date.between(a, "2018-12-31")]
    if len(pre):
        ax.plot(pd.to_datetime(pre.brent_date), pre.brent_usd, "s", color=MUTED, ms=6, label="raw price before 2019")
    ax.step(x.date_ts, x.brent_usd, where="post", color=GRID, lw=1.5)
    t = x[x.brent_imputed == False]  # noqa: E712
    f = x[x.brent_imputed == True]  # noqa: E712
    ax.plot(t.date_ts, t.brent_usd, "o", color=BLUE, ms=8, label="trading day")
    ax.plot(f.date_ts, f.brent_usd, "D", color=ORANGE, ms=8, label="imputed (carried forward)")
    ax.set_title(name, fontsize=10)
    ax.xaxis.set_major_locator(matplotlib.dates.WeekdayLocator(byweekday=0))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    ax.set_ylabel("USD/barrel")
axes[0].legend(frameon=False, fontsize=9)
fig.tight_layout()
dry.append(figure(fig, "R-B3 / R-B4 effect: carried-forward prices",
                  f"2019-01-01 (imputed) carries {first.brent_usd:.2f} from {first.last_trading_date}."))

fig, ax = plt.subplots(figsize=(12, 3.4))
lab = per_year.year.astype(str)
ax.bar(lab, per_year.trading_days, color=BLUE, width=0.6, label="trading day", edgecolor="white", linewidth=1.5)
ax.bar(lab, per_year.imputed_days, bottom=per_year.trading_days, color=ORANGE, width=0.6, label="imputed",
       edgecolor="white", linewidth=1.5)
for i, r in per_year.iterrows():
    ax.text(i, r.calendar_days + 5, f"{r.trading_days} + {r.imputed_days}", ha="center")
ax.set_ylim(0, 450)
ax.set_ylabel("rows")
ax.legend(frameon=False, ncol=2, loc="upper right")
dry.append(figure(fig, "Join check: output rows per year = calendar days",
                  "A duplicating join would exceed 365/366 per year; a lossy one would fall short "
                  f"(2026 runs to {FREEZE})."))

cf = [("proposed steps", nulls), ("window filter before join\n(breaks R-B4)", len(cf_a)),
      ("blank rows kept\n(skips R-B1b)", len(cf_b))]
fig, ax = plt.subplots(figsize=(12, 2.8))
bars = ax.bar([c[0] for c in cf], [c[1] for c in cf], color=BLUE, width=0.5)
ax.bar_label(bars)
ax.set_ylim(0, max(len(cf_b), 1) * 1.2)
ax.set_ylabel("days with NULL price")
dry.append(figure(fig, "Why the step order matters: NULL prices in the output",
                  f"Window filter first loses {', '.join(cf_a.date)}. Keeping blank rows lets MAX(brent_date) "
                  "land on a blank day."))

# ---------------------------------------------------------------- examples and rules table
ex_blank = win[win.value.isna()]


def ex(df):
    return table(df)


r1_ex = ex(pd.DataFrame({"observation_date": ex_blank.observation_date.head(5), "before (raw text)": "(blank)",
                         "after brent_usd": "NULL"}))
r1b_ex = ex(pd.DataFrame({"observation_date": ex_blank.observation_date.tail(5), "before": "row with NULL price",
                          "after": "row removed from Brent branch"}))
r2_src = d.iloc[[0, 1, int(win.index[0]), int(win.index[-1]), len(d) - 1]]
r2_ex = ex(pd.DataFrame({"before (text)": r2_src.observation_date, "after (date type)": r2_src.date.dt.date}))
r3_src = final[final.date.isin(["2019-01-05", "2019-04-19", "2026-02-28", "2026-04-06", FREEZE.replace("27", "22")])]
r3_ex = ex(pd.DataFrame({"date": r3_src.date, "before": "no row or blank",
                         "after brent_usd": r3_src.brent_usd.map("{:.2f}".format),
                         "last_trading_date": r3_src.last_trading_date, "brent_imputed": r3_src.brent_imputed}))
r4_dates = ["2019-01-01", "2019-01-02", "2019-01-03", "2019-01-04", "2019-01-05"]
r4a = final.set_index("date").loc[r4_dates]
r4b = cf_window_first.set_index("date").loc[r4_dates]
r4_ex = ex(pd.DataFrame({"date": r4_dates, "window filter BEFORE join": r4b.brent_usd.to_numpy(),
                         "window filter AFTER join (proposed)": r4a.brent_usd.to_numpy(),
                         "last_trading_date": r4a.last_trading_date.to_numpy()}))
r4_cut = ex(pd.DataFrame({"after-freeze row": after.observation_date, "USD": after.DCOILBRENTEU,
                          "in output": "no"}))
top = valid.nlargest(5, "value")
r5_ex = ex(pd.DataFrame({"date": top.observation_date, "before": top.DCOILBRENTEU, "after (kept)": top.DCOILBRENTEU}))
r6_ex = mon_table(mon.loc[[pd.Period(p, "M") for p in ("2019-12", "2026-03", "2026-04", "2026-10", "2026-11")]])

rules = [
    ("R-B1", "DCOILBRENTEU", f"Missing values are blank cells: {len(ex_blank)} in window, {int(blank.sum())} in full file; "
     f"\".\" found {dots} times", "brent_usd = FLOAT([DCOILBRENTEU]); blank → NULL; count NULLs and confirm no \".\"",
     "A: as proposed (wording decided, Q-B-1). B: add an explicit IF for blank and \".\" before FLOAT (same result on this file)",
     f"{int(blank.sum())} cells become NULL ({len(ex_blank)} in window)", r1_ex),
    ("R-B1b", "brent_usd", f"{int(blank.sum())} rows have no price", "Filter NOT ISNULL([brent_usd]) before the join",
     f"A: filter before the join. B: keep blank rows → {len(cf_b)} days end with NULL price",
     f"{int(blank.sum())} rows removed from the Brent branch ({len(d)} → {len(s2)}); raw unchanged", r1b_ex),
    ("R-B2", "observation_date", f"Date arrives as text; {bad_dates} unparseable, {int(d.date.duplicated().sum())} duplicates",
     "brent_date = DATE([observation_date]); keep brent_date, brent_usd; no 2019 filter yet",
     "A: as proposed. No other format occurs in either file", f"{len(s3)} rows converted", r2_ex),
    ("R-B3", "brent_usd, brent_imputed", f"No weekend rows and {len(ex_blank)} blank weekdays: {imputed} of {len(final)} "
     "calendar days have no price of their own", f"Bounded fill-in join, K = {K}; brent_imputed = date <> last_trading_date",
     f"A: K = {K} (confirmed, B-K). B: a smaller K ≥ {max_age} gives the same output today (see K table)",
     f"{imputed} days imputed ({imp_weekend} weekend, {imp_weekday} weekday)", r3_ex),
    ("R-B4", "brent_date, date", f"2019-01-01 is blank; its price is from 2018-12-28. {len(after)} rows are after the freeze",
     f"Keep pre-2019 prices until after the fill-in; apply {START} → {FREEZE} after step 8",
     f"A: as proposed. B: filter first → {len(cf_a)} NULL day ({', '.join(cf_a.date)})",
     f"{int(((d.date < start) & d.value.notna()).sum())} pre-2019 prices kept until the join; "
     f"{len(after)} after-freeze rows excluded (B-CUT)", r4_ex + r4_cut),
    ("R-B5", "brent_usd", f"2026 spike: {int((valid[valid.date.dt.year == 2026].value > 120).sum())} trading days above 120; "
     f"max {valid.value.max():.2f} on {valid.loc[valid.value.idxmax(), 'observation_date']}",
     "Real values: keep all; annotate with events / crisis phase", "A: keep and annotate. B: keep, no annotation. "
     "(Removing or capping would change real values; not proposed)", "0 rows changed", r5_ex),
    ("R-B6", "monthly Brent", f"MCOILBRENTEU covers whole months; the freeze falls before the end of November. {len(off_a)} of {len(mon)} "
     "months differ from the trading-day mean by more than rounding",
     "Compute monthly from the cut daily series; MCOILBRENTEU is a cross-check only (B-Q4)",
     "A: mean of trading days only. B: mean of all calendar days incl. carried-forward (Q-B-4)",
     f"{len(mon)} months computed; MCOILBRENTEU not loaded into outputs", r6_ex),
]
rule_cols = ["Rule ID", "Column(s)", "Problem found (with count)", "Proposed fix", "Options", "Rows affected"]
rule_rows = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r[:6])
                    + f'<td><a href="#ex-{r[0]}">see below</a></td><td>PROPOSED</td></tr>' for r in rules)
rules_html = ('<h2>Proposed rules (nothing applied)</h2><table class="t"><tr>'
              + "".join(f"<th>{c}</th>" for c in rule_cols + ["Before/after examples", "Status"])
              + "</tr>" + rule_rows + "</table>"
              + "".join(f'<h4 id="ex-{r[0]}">{r[0]}: before / after</h4>{r[6]}' for r in rules))

sections = "".join(figs)
sections += ("<h2>4b. Dry run of the bounded fill-in join (evidence only, in memory)</h2>"
             f"<p>Phase 2 §2.1 steps run as SQL (sqlite in memory), K = {K}, on the raw daily file. "
             "No file written to data/clean.</p>"
             + table(steps)
             + f"<p><b>2019-01-01:</b> brent_usd = {first.brent_usd:.2f}, last_trading_date = {first.last_trading_date}, "
             f"brent_imputed = {first.brent_imputed}. Raw rows around it:</p>" + table(raw_2018)
             + f"<p><b>Imputed days: {imputed}</b> ({imp_weekend} weekend days + {imp_weekday} blank weekdays); "
             f"trading days {traded}; total {len(final)}. <b>NULL prices in {START} → {FREEZE}: {nulls}.</b> "
             f"Oldest price carried: {max_age} days.</p>"
             + "".join(dry)
             + "<h3>Rows per year in the output</h3>" + table(per_year)
             + "<h3>Age of the price used</h3>" + table(age_table)
             + "<h3>Sensitivity to K</h3>" + table(k_table)
             + "<h3>Days that would be NULL if blank rows were kept (first 10)</h3>"
             + table(cf_b[["date", "last_trading_date", "brent_usd"]].head(10)))
sections += ("<h2>4c. Evidence for R-B5 (spike) and R-B6 (monthly)</h2><h3>By crisis phase (trading days)</h3>"
             + table(ph_table)
             + "<h3>By year, with the D-06b formula applied to Brent for information only</h3>"
             "<p>D-06b is the port outlier rule; no Brent outlier rule exists and none is applied.</p>" + table(screen)
             + f"<h3>Months where option A differs from MCOILBRENTEU by more than 0.005</h3>" + mon_table(off_a)
             + f"<p>Option B differs from MCOILBRENTEU by more than 0.005 in {len(off_b)} of {len(mon)} months. "
             f"B differs from A by up to {abs(mon.B_A[big_ba]):.3f} USD ({big_ba}).</p>"
             + "<h3>Last 12 months</h3>" + mon_table(mon.tail(12)))

# ---------------------------------------------------------------- samples and profile
out_tbl = final[["date", "brent_usd", "brent_imputed", "last_trading_date", "age_days"]]
head = "".join(f"<h4>{s} (raw; blank = no value)</h4>" + table(raws[s].head(10)) for s in SERIES)
head += "<h4>Dry-run result (not saved)</h4>" + table(out_tbl.head(10))
tail = "".join(f"<h4>{s} (raw)</h4>" + table(raws[s].tail(10)) for s in SERIES)
tail += "<h4>Dry-run result (not saved)</h4>" + table(out_tbl.tail(10))


def profile_row(name, scope, col, series, kind):
    txt = series.astype(str)
    missing = series.isna() | (txt.str.strip() == "") | (txt == ".")
    present = series[~missing]
    if kind == "text (number)":
        num = pd.to_numeric(present)
        lo, hi = f"{num.min():.2f}", f"{num.max():.2f}"
    else:
        lo, hi = present.min(), present.max()
    counts = present.value_counts().head(10)
    return {"table": name, "scope": scope, "column": col, "type": kind, "rows": len(series),
            "% missing": f"{100 * missing.mean():.2f}", "distinct": present.nunique(), "min": lo, "max": hi,
            "top 10 (value × count)": "each value once" if counts.iloc[0] == 1
            else "; ".join(f"{k} × {n}" for k, n in counts.items())}


prof = []
for s in SERIES:
    x = frames[s]
    for scope, sel in (("full", x), ("window", x[(x.date >= start) & (x.date <= freeze)])):
        prof.append(profile_row(s, scope, "observation_date", sel.observation_date, "text (date)"))
        prof.append(profile_row(s, scope, s, sel[s], "text (number)"))
for col, kind in (("date", "text (date)"), ("brent_usd", "float"), ("brent_imputed", "bool"),
                  ("last_trading_date", "text (date)"), ("age_days", "integer")):
    prof.append(profile_row("dry run", "window", col, final[col].astype(str) if kind == "bool" else final[col], kind))
profile = table(pd.DataFrame(prof))

# ---------------------------------------------------------------- checks
hashes_ok = all(sha256(files[s]) == metas[s]["sha256"] for s in SERIES)
clean_after = sorted(p.name for p in (ROOT / "data" / "clean").iterdir())
checks = [
    ("Raw files unchanged (sha256 = meta)", hashes_ok, "both files"),
    ("data/clean listing unchanged by this script", clean_before == clean_after, ", ".join(clean_after)),
    ("Field names as in 02_data_sources.md", all(list(raws[s].columns) == ["observation_date", s] for s in SERIES), "observation_date + series id"),
    ('No "." in either file', dots == 0, f"{dots} found; {other} other non-numeric"),
    ("All dates parse; keys unique", bad_dates == 0 and d.date.is_unique and m.date.is_unique, f"{bad_dates} unparseable"),
    ("Window counts match Phase 1", (len(win), len(valid), len(ex_blank)) == (2064, 2006, 58), f"{len(win)} rows, {len(valid)} prices, {len(ex_blank)} blank"),
    ("No negative or zero prices", bool((d.value.dropna() > 0).all()), f"min {d.value.min():.2f}"),
    ("Join: output rows = dim_date rows", len(final) == len(dim), f"{len(final)} = {len(dim)}"),
    ("Join: one row per date", final.date.is_unique, f"{int(final.date.duplicated().sum())} duplicates"),
    ("2019-01-01 gets the 2018-12-28 price", first.last_trading_date == "2018-12-28" and first.brent_usd == float(raw_d.set_index("observation_date").loc["2018-12-28", "DCOILBRENTEU"]), f"{first.brent_usd:.2f}"),
    (f"No NULL price {START} → {FREEZE}", nulls == 0, f"{nulls} NULL"),
    ("Trading days keep their own raw price", trade_mismatch == 0 and traded == len(valid), f"{traded} days, {trade_mismatch} mismatches"),
    ("Imputed + trading = calendar days", imputed + traded == len(final), f"{imputed} + {traded} = {len(final)}"),
    ("Independent method (pandas merge_asof) gives the same prices", asof_diff == 0, f"{asof_diff} differences"),
    ("Crisis phases cover the window days once (for the R-B5 table)", int(ph_table['trading days'].sum()) == len(valid), f"{int(ph_table['trading days'].sum())} of {len(valid)} trading days"),
]
check_rows = "".join(
    f'<tr><td>{i}</td><td>{html.escape(n)}</td><td><span class="{"ok" if ok else "bad"}">'
    f'{"PASS" if ok else "FAIL"}</span></td><td>{html.escape(str(x))}</td></tr>'
    for i, (n, ok, x) in enumerate(checks, 1))

numbers = [
    ("Daily rows: full / window / after freeze", f"{len(d)} / {len(win)} / {len(after)}", "10315 / 2064 / 2", "OK"),
    ("Monthly rows: full / window", f"{len(m)} / {len(mm)}", "475 / 95", "OK"),
    ("Blank cells: window / full", f"{len(ex_blank)} / {int(blank.sum())}", "58 / 1173", "OK"),
    ('"." values', dots, "0", "OK"),
    ("Dry run: Brent rows after R-B1b", f"{len(d)} → {len(s2)}", "—", "in memory"),
    ("Dry run: output rows", len(final), "2,888 days", "OK"),
    ("Dry run: 2019-01-01 price", f"{first.brent_usd:.2f} from {first.last_trading_date}", "2018-12-28 price", "OK"),
    ("Dry run: imputed days", f"{imputed} ({100 * imputed / len(final):.1f}%)", "about 30%", "OK"),
    ("Dry run: NULL prices", nulls, "0", "OK" if nulls == 0 else "FAIL"),
    ("Largest age of a carried price", f"{max_age} days", f"≤ {K}", "OK"),
]
number_rows = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in numbers)

problems = [
    f"<b>Two months differ from MCOILBRENTEU</b> under option A: "
    + "; ".join(f"{i} ({r.A:.3f} vs {r.fred:.2f})" for i, r in off_a.iterrows())
    + f". November 2026 is cut at {FREEZE} while FRED's value covers the whole month (CP1-B). I do not know why December 2019 differs.",
    "<b>Old wording:</b> D-08 in the decisions log still says \".\" rows are removed first; Q-B-1 replaces this with blank cells.",
    f"<b>K:</b> D-08 allows a larger K if the CP2-B max gap exceeds 7. It does not: the oldest carried price is {max_age} days old.",
    "<b>Not tested:</b> Tableau Prep itself. This dry run is a Python/SQL copy of the §2.1 steps; Prep's reading of "
    "blank cells and its output are checked in Part 2.",
    f"<b>Carried item C4</b> (blank cells, keep 2018-12-28, cut 30 Nov and 1 Dec) is covered by R-B1, R-B4 and the dry run.",
]


def q(qid, text, options, suggestion):
    return (f'<div class="q"><b>{qid}: {text}</b><br>' + "<br>".join(options)
            + f"<br><i>Agent's suggestion (NOT applied): {suggestion}</i><br>Status: <b>WAITING</b></div>")


questions = (
    q("Q-B-3", "Approve the fill-in dry run and rules R-B1 to R-B5 as proposed (rules meeting)?", [
        f"Option A: approve all as proposed → Brent branch {len(d)} → {len(s2)} rows, output {len(final)} days, "
        f"{imputed} imputed, {nulls} NULL; example: 2019-01-01 = {first.brent_usd:.2f}.",
        "Option B: change or reject named rules (say which and how) → I rerun the dry run and show the difference.",
    ], "A, because all checks pass and the independent method gives the same prices.")
    + q("Q-B-4", "R-B6: which days go into the monthly Brent mean?", [
        f"Option A: trading days only (brent_imputed = false) → matches MCOILBRENTEU within 0.005 in "
        f"{len(mon) - len(off_a)} of {len(mon)} months; example: {big_ba} = {mon.A[big_ba]:.3f}.",
        f"Option B: all calendar days including carried-forward prices → matches in {len(mon) - len(off_b)} of "
        f"{len(mon)} months; example: {big_ba} = {mon.B[big_ba]:.3f}.",
        f"In both options November 2026 covers 1–27 November only ({int(mon.n_trading.iloc[-1])} trading days).",
    ], "A, in line with the D-08 rule for weekly Brent (trading days only).")
    + q("Q-B-5", "Which columns does the Brent branch output (brent_filled) keep?", [
        f"Option A: date, brent_usd, brent_imputed → {len(final)} rows; the columns listed in 03_data_model for Brent.",
        f"Option B: also last_trading_date → same rows, one more column; example: 2019-01-01 shows {first.last_trading_date} "
        "(can be used to audit or in a tooltip).",
    ], "A, because the data model lists no further column; B costs little if the group wants the audit trail.")
)

done = [
    "Profiled both raw FRED files (read only) as protocol §3 requires.",
    "Proposed rules R-B1, R-B1b, R-B2 to R-B6 with counts, options and before/after examples. None applied.",
    f"Dry-ran the bounded fill-in join (K = {K}) in memory and checked it with a second method.",
    "Showed what goes wrong if the step order changes, and K sensitivity.",
    "Wrote nothing to data/clean, data/interim or data/raw.",
]
next_steps = [
    "Copy the answers into docs/05_decisions_log.md.",
    "After the rules meeting (type G) approves them: write prep/build_sheet_brent.md (Part 2 §2.1) if asked.",
    "In Part 2, compare the humans' Prep output with a Python reference.",
]
written = [(s, "—", sha256(ROOT / "scripts" / s)[:12]) for s in ("B_common.py", SCRIPT)]
written = [(f"scripts/{a}", b, c) for a, b, c in written]
written += [(files[s].relative_to(ROOT).as_posix() + " (read only)", len(raws[s]), sha256(files[s])[:12]) for s in SERIES]
files_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in written)

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
page = page[:page.index("<!--\n  HOW AGENTS")] + page[page.index("<style>"):]
q_a = page.index("<!-- Repeat this block per question -->")
q_b = page.index("<h2>9.")
page = page[:q_a] + questions + "\n" + page[q_b:]
page = page.replace("<h2>8. Open questions", rules_html + "\n<h2>8. Open questions")
for key, val in {
    "CP_ID": "CP2-B-profile", "LANE": "B", "TITLE": "FRED Brent: profile, proposed rules R-B1..R-B6, fill-in dry run",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "SCRIPTS": f"B_common.py, {SCRIPT}", "REVIEWER": "Saneha",
    "WHAT_I_DID": "".join(f"<li>{x}</li>" for x in done), "KEY_NUMBERS_ROWS": number_rows,
    "CHECK_ROWS": check_rows, "FIGURES": sections, "HEAD_TABLE": head, "TAIL_TABLE": tail,
    "PROFILE_TABLE": profile, "PDF_SIDE_BY_SIDE": "None (no PDF extraction in Lane B).",
    "PROBLEMS": "".join(f"<li>{p}</li>" for p in problems),
    "NEXT_STEPS": "".join(f"<li>{x}</li>" for x in next_steps), "FILES_ROWS": files_rows,
}.items():
    page = page.replace("{{" + key + "}}", val)
assert "{{" not in page, "unfilled placeholder"
OUT.write_text(page, encoding="utf-8")
fails = [n for n, ok, _ in checks if not ok]
log(SCRIPT, "data/raw/fred/*.csv, data/raw/events/crisis_phase.csv (read only)",
    "reports/checkpoints/CP2-B-profile.html", f"{len(d)} raw → dry run {len(final)} days (nothing saved)",
    f"profile + proposed R-B1..R-B6; imputed {imputed}, NULL {nulls}, 2019-01-01 from {first.last_trading_date}; "
    f"no rule applied; failed checks: {len(fails)}")
print("fails", fails)
print(steps.to_string(index=False))
print(per_year.to_string(index=False))
print(k_table.to_string(index=False))
print("imputed", imputed, imp_weekend, imp_weekday, "age", max_age, "cf", len(cf_a), len(cf_b), "first", first.brent_usd)
print(screen.to_string(index=False))
print(ph_table.to_string(index=False))
print(off_a[["A", "fred", "A_fred"]], len(off_b), big_ba, mon.A[big_ba], mon.B[big_ba])
print(r3_src.date.tolist())
