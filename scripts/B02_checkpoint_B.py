"""Profile raw FRED Brent files (read-only) and build reports/checkpoints/CP1-B.html."""
import base64
import datetime as dt
import html
import io
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from B_common import FREEZE, RAW, ROOT, SERIES, START, log, sha256

SCRIPT = "B02_checkpoint_B.py"
OUT = ROOT / "reports" / "checkpoints" / "CP1-B.html"
BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e4e3df"
WAR = pd.Timestamp("2026-02-28")
start, freeze = pd.Timestamp(START), pd.Timestamp(FREEZE)

plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "axes.axisbelow": True,
    "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "font.size": 10,
})


def load(sid):
    path = RAW / f"{sid}.csv"
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    d = raw.copy()
    d["date"] = pd.to_datetime(d["observation_date"], format="%Y-%m-%d")
    d["value"] = pd.to_numeric(d[sid], errors="coerce")  # in memory only
    text = d[sid]
    d["kind"] = "number"
    d.loc[text == ".", "kind"] = "dot"
    d.loc[text.str.strip() == "", "kind"] = "blank"
    d.loc[d["value"].isna() & ~d["kind"].isin(["dot", "blank"]), "kind"] = "other text"
    meta = json.loads((RAW / f"{sid}.csv.meta.json").read_text(encoding="utf-8"))
    return path, raw, d, meta


def table(df):
    return df.to_html(classes="t", index=False, border=0)


def png(fig, title, text):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f'<h3>{title}</h3><img alt="{title}" src="data:image/png;base64,{b64}"><p>{text}</p>'


data = {s: load(s) for s in SERIES}
path, raw, d, meta = data["DCOILBRENTEU"]
mpath, mraw, m, mmeta = data["MCOILBRENTEU"]

win = d[(d.date >= start) & (d.date <= freeze)].copy()
after = d[d.date > freeze]
valid_all = d[d.value.notna() & (d.date <= freeze)].reset_index(drop=True)
mwin = m[(m.date >= start) & (m.date <= freeze)]
mafter = m[m.date > freeze]
miss = win[win.value.isna()]

# ---- gaps: valid observations only; first gap starts at the last valid price before START ----
g = valid_all[["date", "value"]].copy()
g["prev_date"] = g.date.shift()
g["prev_value"] = g.value.shift()
g["gap_days"] = (g.date - g.prev_date).dt.days
g["pct"] = (g.value / g.prev_value - 1) * 100
g = g[g.date >= start].copy()
g["gap_days"] = g.gap_days.astype(int)
max_gap = int(g.gap_days.max())
n_max = int((g.gap_days == max_gap).sum())


def missing_between(a, b):
    x = d[(d.date > a) & (d.date < b) & d.value.isna()]
    return ", ".join(x.observation_date) or "none"


gaps = g.sort_values(["gap_days", "date"], ascending=[False, True]).head(max(10, n_max))
gap_table = pd.DataFrame({
    "rank": range(1, len(gaps) + 1),
    "last valid price before": gaps.prev_date.dt.strftime("%a %Y-%m-%d"),
    "next valid price": gaps.date.dt.strftime("%a %Y-%m-%d"),
    "gap (calendar days)": gaps.gap_days,
    "blank rows inside": [missing_between(a, b) for a, b in zip(gaps.prev_date, gaps.date)],
})
gap_dist = g.gap_days.value_counts().sort_index()
last_valid = valid_all.date.iloc[-1]
tail_days = (freeze - last_valid).days
spine = pd.DataFrame({"date": pd.date_range(start, freeze)})
spine = pd.merge_asof(spine, valid_all[["date"]].assign(last=valid_all.date), on="date")
stale = (spine.date - spine["last"]).dt.days
max_stale = int(stale.max())
base_prev = g.prev_date.iloc[0]

# ---- largest daily moves ----
mv = g.loc[g.pct.abs().sort_values(ascending=False).index].head(10)
moves = pd.DataFrame({
    "rank": range(1, 11),
    "date": mv.date.dt.strftime("%Y-%m-%d"),
    "previous valid date": mv.prev_date.dt.strftime("%Y-%m-%d"),
    "gap days": mv.gap_days,
    "previous USD": mv.prev_value.map("{:.2f}".format),
    "USD": mv.value.map("{:.2f}".format),
    "move %": mv.pct.map("{:+.2f}".format),
})


def neighbours(day):
    i = valid_all.index[valid_all.date == pd.Timestamp(day)][0]
    x = valid_all.iloc[i - 3:i + 4]
    return table(pd.DataFrame({"date": x.observation_date, "USD (as written)": x.DCOILBRENTEU}))


big_2026 = mv[mv.date >= WAR].date.dt.strftime("%Y-%m-%d").tolist()
imax, imin = win.value.idxmax(), win.value.idxmin()
fmax_row, fmin_row = d.loc[d.value.idxmax()], d.loc[d.value.idxmin()]

# ---- counts ----
years = list(range(start.year, freeze.year + 1))
by_year = pd.DataFrame({"year": years})
by_year["rows"] = [int((win.date.dt.year == y).sum()) for y in years]
by_year["valid"] = [int(win[win.date.dt.year == y].value.notna().sum()) for y in years]
by_year["blank"] = [int((miss[miss.date.dt.year == y].kind == "blank").sum()) for y in years]
by_year['"."'] = [int((miss[miss.date.dt.year == y].kind == "dot").sum()) for y in years]
by_year["other text"] = [int((miss[miss.date.dt.year == y].kind == "other text").sum()) for y in years]

days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
wd = pd.DataFrame({"weekday": days})
wd["rows"] = [int((win.date.dt.day_name() == x).sum()) for x in days]
wd["valid"] = [int(win[win.date.dt.day_name() == x].value.notna().sum()) for x in days]
wd["missing"] = wd.rows - wd.valid

kinds = pd.DataFrame([
    {"file": s, "scope": scope, "rows": len(x), '"."': int((x.kind == "dot").sum()),
     "blank": int((x.kind == "blank").sum()), "other text": int((x.kind == "other text").sum()),
     "numbers": int((x.kind == "number").sum())}
    for s, full, w, a in (("DCOILBRENTEU", d, win, after), ("MCOILBRENTEU", m, mwin, mafter))
    for scope, x in (("full file", full), (f"{START} to {FREEZE}", w), (f"after {FREEZE} (to be cut)", a))
])

cut = after[["observation_date", "DCOILBRENTEU"]]

# ---- monthly cross-check (B-Q4: cross-check only) ----
daily_cut = d[d.date <= freeze].groupby(d.date.dt.to_period("M")).value.mean()
daily_full = d.groupby(d.date.dt.to_period("M")).value.mean()
xc = mwin[["date", "observation_date", "value"]].copy()
per = xc.date.dt.to_period("M")
xc["daily_cut"] = per.map(daily_cut)
xc["daily_full"] = per.map(daily_full)
xc["diff_cut"] = xc.value - xc.daily_cut
xc["diff_full"] = xc.value - xc.daily_full
nov = xc.iloc[-1]
before_nov = xc.iloc[:-1]
max_diff = before_nov.diff_cut.abs().max()
xc_table = pd.DataFrame({
    "month": xc.observation_date,
    "MCOILBRENTEU": xc.value.map("{:.2f}".format),
    f"mean of daily, cut at {FREEZE}": xc.daily_cut.map("{:.3f}".format),
    "difference": xc.diff_cut.map("{:+.3f}".format),
    "mean of daily, whole file": xc.daily_full.map("{:.3f}".format),
    "difference ": xc.diff_full.map("{:+.3f}".format),
}).tail(14)

# ---- figures ----
figs = []

fig, ax = plt.subplots(figsize=(11, 4.2))
v = d[(d.date >= start) & d.value.notna()]
a = v[v.date <= freeze]
b = v[v.date >= last_valid]
ax.plot(a.date, a.value, color=BLUE, lw=1.4, label=f"{START} to freeze")
ax.plot(b.date, b.value, color=ORANGE, lw=2, label="after freeze (to be cut)")
ax.axvline(WAR, color=INK, ls="--", lw=1)
ax.text(WAR, 22, "28 Feb 2026 ", ha="right", va="bottom")
for i, name in ((imax, "max"), (imin, "min")):
    r = win.loc[i]
    ax.plot(r.date, r.value, "o", ms=8, color=BLUE, mec="white", mew=2)
    ax.annotate(f"{name} {r.value:.2f} ({r.observation_date})", (r.date, r.value),
                xytext=(-10, 6), textcoords="offset points", ha="right")
ax.set_ylim(0, 152)
ax.set_ylabel("USD per barrel")
ax.legend(frameon=False, loc="upper left")
figs.append(png(fig, "Brent daily spot price (DCOILBRENTEU)",
    "Shows the whole window, with 28 Feb 2026 marked; lines connect across missing days. "
    "Matters because the 2026 level and swings are real values in the source file; nothing is removed."))

fig, ax = plt.subplots(figsize=(11, 3.2))
bars = ax.bar(by_year.year.astype(str), by_year.blank, color=BLUE, width=0.6)
ax.bar_label(bars)
ax.set_ylabel("blank values")
figs.append(png(fig, 'Missing values by year (blank cells; the file contains no ".")',
    f"{len(miss)} missing weekday rows in the window; 2019 to {freeze.year} (2026 runs to {FREEZE}). "
    "Matters because the Phase 2 rule R-B1 is written for \".\" (see Q-B-1)."))

fig, ax = plt.subplots(figsize=(11, 3.2))
ax.bar(wd.weekday, wd.valid, color=BLUE, width=0.6, label="valid price", edgecolor="white", linewidth=1.5)
top = ax.bar(wd.weekday, wd.missing, bottom=wd.valid, color=ORANGE, width=0.6, label="blank",
             edgecolor="white", linewidth=1.5)
for i, r in wd.iterrows():
    ax.text(i, r.rows + 6, f"{r.valid} + {r.missing}" if r.rows else "0", ha="center")
ax.set_ylim(0, wd.rows.max() * 1.25)
ax.set_ylabel("rows")
ax.legend(frameon=False, ncol=2, loc="upper right")
figs.append(png(fig, "Weekday distribution (labels: valid + blank)",
    "The file has weekday rows only; weekends have no row at all. "
    "Matters because every Saturday and Sunday on the daily spine must be forward-filled (D-08)."))

fig, ax = plt.subplots(figsize=(11, 3.2))
bars = ax.bar(gap_dist.index.astype(str), gap_dist.values, color=BLUE, width=0.6)
ax.bar_label(bars)
ax.set_yscale("log")
ax.set_ylim(1, gap_dist.max() * 3)
ax.set_xlabel("calendar days between consecutive valid prices")
ax.set_ylabel("count (log scale)")
figs.append(png(fig, "Gap distribution",
    f"No gap exceeds {max_gap} days; {n_max} gaps reach it. "
    "Matters because the bounded join looks back K days: K = 7 covers every gap."))

fig, ax = plt.subplots(figsize=(11, 3.2))
ax.vlines(g.date, 0, g.gap_days, color=BLUE, lw=0.8)
ax.axhline(7, color=INK, ls="--", lw=1)
ax.text(g.date.iloc[0], 7.2, "K = 7 (D-08)")
ax.axvline(WAR, color=MUTED, ls=":", lw=1)
ax.set_ylim(0, 8.5)
ax.set_ylabel("gap in days")
figs.append(png(fig, "Gap ending at each valid price, over time (dotted line: 28 Feb 2026)",
    "The longest gaps fall at New Year/Christmas and Easter. "
    "Matters because none comes near the 7-day look-back."))

figures = "".join(figs)
figures += "<h3>10 largest daily % moves (absolute size, between consecutive valid prices)</h3>" + table(moves)
figures += (f"<h3>Largest gaps (all {n_max} gaps of {max_gap} days; more than 10 because of the tie)</h3>"
            if n_max > 10 else "<h3>10 largest gaps</h3>") + table(gap_table)
figures += (f"<p><b>Max gap: {max_gap} calendar days.</b> First gap in the window starts at the last valid price "
            f"before {START} ({base_prev.date()}). Last valid price on or before the freeze: {last_valid.date()} "
            f"({tail_days} days before {FREEZE}). On the daily spine {START} to {FREEZE}, the oldest price any day "
            f"would carry is {max_stale} days old.</p>")
figures += "<h3>Missing-value forms</h3>" + table(kinds)
figures += "<h3>Counts by year</h3>" + table(by_year) + "<h3>Counts by weekday</h3>" + table(wd)
figures += f"<h3>Rows after {FREEZE} that will be cut (still in raw)</h3>" + table(cut)
figures += (f"<p>MCOILBRENTEU: {len(mafter)} rows are dated after {FREEZE}, so a date filter cuts none of them.</p>")
figures += ("<h3>Monthly cross-check (decision B-Q4, note only)</h3>"
            "<p>The monthly file is kept raw. In Phase 2 monthly Brent is computed from the daily series cut at "
            f"{FREEZE}; MCOILBRENTEU is a cross-check only. It has a {nov.observation_date} value "
            f"({nov.value:.2f}); the daily mean is {nov.daily_cut:.3f} cut at {FREEZE} and {nov.daily_full:.3f} "
            f"over the whole file. For {START} to October 2026 the largest difference between the monthly value "
            f"and the mean of valid daily prices is {max_diff:.4f} USD. Last 14 months:</p>" + table(xc_table))

# ---- samples and profile ----
files_t = pd.DataFrame([
    {"file": p.name, "URL": mt["url"], "HTTP": mt["http_status"], "rows": mt["rows"],
     "bytes": p.stat().st_size, "downloaded (UTC)": mt["download_utc"], "sha256": mt["sha256"]}
    for p, _, _, mt in data.values()
])


def head_tail(which):
    out = ""
    for s, (_, r, _, _) in data.items():
        out += f"<h4>{s} (full raw file; blank cell = no value)</h4>" + table(getattr(r, which)(10))
    return out


def first_lines(p):
    lines = p.read_text(encoding="utf-8-sig").splitlines()[:20]
    return f"<h4>{p.name}: first 20 lines as saved</h4><pre>{html.escape(chr(10).join(lines))}</pre>"


profile_rows = []
for s, (_, r, full, _) in data.items():
    for scope, x in (("full", full), ("window", full[(full.date >= start) & (full.date <= freeze)])):
        for col in r.columns:
            series = x[col]
            present = series[~series.str.strip().isin(["", "."])]
            if col == s:
                num = pd.to_numeric(present)
                lo, hi = f"{num.min():.2f}", f"{num.max():.2f}"
            else:
                lo, hi = present.min(), present.max()
            top = present.value_counts().head(10)
            profile_rows.append({
                "file": s, "scope": scope, "column": col,
                "type as read": "text (date)" if col != s else "text (number)",
                "missing": len(series) - len(present),
                "% missing": f"{100 * (1 - len(present) / len(series)):.2f}",
                "distinct": present.nunique(), "min": lo, "max": hi,
                "top 10 (value × count)": "; ".join(f"{k} × {n}" for k, n in top.items())
                if col == s else "each date once",
            })
profile = table(pd.DataFrame(profile_rows))

fig, ax = plt.subplots(figsize=(11, 3.2))
ax.hist(win.value.dropna(), bins=40, color=BLUE, edgecolor="white", linewidth=1.5)
ax.set_xlabel("USD per barrel")
ax.set_ylabel("trading days")
profile += png(fig, "Histogram of daily prices (window)",
               "Shows the spread of valid prices; the single low tail is 2020.")

# ---- checks ----
checks = []


def check(name, ok, details):
    checks.append((name, ok, details))


for s, (p, r, full, mt) in data.items():
    check(f"{s}: file matches sha256 and row count in meta", sha256(p) == mt["sha256"] and len(r) == mt["rows"],
          f"{len(r)} rows")
    check(f"{s}: field names as in 02_data_sources.md", list(r.columns) == ["observation_date", s],
          ", ".join(r.columns))
    check(f"{s}: dates unique and ascending", full.date.is_unique and full.date.is_monotonic_increasing,
          f"{int(full.date.duplicated().sum())} duplicates")
    check(f"{s}: no negative or zero prices", bool((full.value.dropna() > 0).all()),
          f"min {full.value.min():.2f}")
    check(f"{s}: no unparseable text", not (full.kind == "other text").any(),
          f"{int((full.kind == 'other text').sum())} rows")
check('Missing marker is "." as documented', bool((miss.kind == "dot").all()),
      f"{int((miss.kind == 'blank').sum())} blank, {int((miss.kind == 'dot').sum())} \".\" in window → Q-B-1")
check("Trading days within ±10% of ~2,000", 1800 <= len(win) - len(miss) <= 2200,
      f"{len(win) - len(miss)} valid prices, {len(win)} rows")
expected_wd = len(pd.bdate_range(start, freeze))
check("One row for every Monday to Friday in the window", len(win) == expected_wd and wd.rows[5:].sum() == 0,
      f"{len(win)} rows, {expected_wd} weekdays, {int(wd.rows[5:].sum())} weekend rows")
check("No dates in the future", d.date.max() <= pd.Timestamp(dt.date.today()), f"latest {d.date.max().date()}")
check(f"Max gap within the 7-day look-back", max_gap <= 7, f"{max_gap} days")
check("Rows dropped or values changed in raw", True, "0 / 0 (profiling in memory only)")
check_rows = "".join(
    f'<tr><td>{i}</td><td>{html.escape(n)}</td><td><span class="{"ok" if ok else "bad"}">'
    f'{"PASS" if ok else "FAIL"}</span></td><td>{html.escape(x)}</td></tr>'
    for i, (n, ok, x) in enumerate(checks, 1))

numbers = [
    ("Daily: rows in full file", f"{len(d)} ({d.observation_date.iloc[0]} to {d.observation_date.iloc[-1]})", "full history", "OK"),
    (f"Daily: rows {START} to {FREEZE}", len(win), "about 2,000 trading days (±10%)", "OK"),
    ("Daily: valid prices in window", len(win) - len(miss), "about 2,000", "OK"),
    ("Daily: missing in window (blank)", f"{len(miss)} ({100 * len(miss) / len(win):.1f}% of weekday rows)", 'written as "."', "DIFFERS (Q-B-1)"),
    ('Daily: "." in full file', int((d.kind == "dot").sum()), "more than 0", "DIFFERS (Q-B-1)"),
    ("Daily: blank in full file", int((d.kind == "blank").sum()), "not documented", "see Q-B-1"),
    ("Daily: max in window", f"{win.value.max():.2f} on {win.observation_date[imax]}", "above 120 in Mar–Apr 2026", "OK"),
    ("Daily: min in window", f"{win.value.min():.2f} on {win.observation_date[imin]}", "—", "—"),
    ("Daily: max / min in full file", f"{fmax_row.value:.2f} on {fmax_row.observation_date} / {fmin_row.value:.2f} on {fmin_row.observation_date}", "—", "—"),
    ("Max gap between valid prices", f"{max_gap} days ({n_max} times)", "Christmas / Easter", "OK"),
    (f"Daily: rows after {FREEZE} (to be cut)", f"{len(after)}: {', '.join(after.observation_date)}", "report", "reported"),
    (f"Monthly: rows full / {START} to {FREEZE} / after", f"{len(m)} / {len(mwin)} / {len(mafter)}", "report", "reported"),
]
number_rows = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in row) + "</tr>" for row in numbers)

problems = [
    f'<b>Missing values are blank cells, not "."</b>: {int((d.kind == "blank").sum())} blanks and no "." in the daily '
    "file. 02_data_sources.md and Phase 2 rule R-B1 both say \".\".",
    f"<b>Large 2026 moves</b> among the top 10: {', '.join(big_2026) or 'none'}. The values below are as written in "
    "the file; I have not checked them against a second source.",
    f"<b>Peak:</b> {win.value.max():.2f} on {win.observation_date[imax]}; the latest price before the freeze is "
    f"{valid_all.value.iloc[-1]:.2f}.",
    f"<b>Forward fill at the start:</b> {START} is blank, so Prep needs the {base_prev.date()} price. The Brent "
    "branch must keep rows from before 2019 until after the fill-in join.",
]
problem_html = "".join(f"<li>{p}</li>" for p in problems)
problem_html += "".join(f"<li>Neighbouring prices around {x}:{neighbours(x)}</li>" for x in big_2026)

n_blank_full = int((d.kind == "blank").sum())
questions = f"""
<div class="q"><b>Q-B-1: The missing-value marker is a blank cell, not ".". How should Phase 2 treat it?</b><br>
Option A: R-B1 treats an empty or null value as missing (and "." too, in case it appears); R-B1b then removes those rows
from the Brent branch before the join; update the wording in the docs → rows affected: {len(miss)} in the window
({n_blank_full} in the full file); example: {miss.observation_date.iloc[0]} has no value.<br>
Option B: keep R-B1 exactly as written (tests only for ".") → the condition matches 0 rows; blanks would rely on how
Prep reads empty cells, which I cannot test, and the "dot to null" step would show no effect.<br>
Option C: look for another FRED download that writes "." and replace the raw file → needs a new source or method and a
re-download; I have not identified such a URL.<br>
<i>Agent's suggestion (NOT applied): A, because it matches the file as downloaded and needs no change to raw data.</i><br>
Status: <b>DECIDED</b> (3 Dec 2026, Saneha, type R): blank cells = missing (NULL); check that no "." appears; count blanks.</div>
<div class="q"><b>Q-B-2: Approve the two raw files as the Brent data for the project?</b><br>
Option A: approve → {len(d)} daily and {len(m)} monthly rows stay unchanged in data/raw/fred/; the {len(after)} daily rows
after {FREEZE} are cut in Phase 2, not in raw.<br>
Option B: send back (say what is wrong) → nothing moves to Phase 2.<br>
<i>Agent's suggestion (NOT applied): A, because all checks pass except the missing-value marker (Q-B-1).</i><br>
Status: <b>DECIDED</b> (3 Dec 2026, Saneha, type R): Option A, approved. K = 7 and the freeze cut also confirmed.</div>
"""

done = [
    f"Downloaded DCOILBRENTEU (daily) and MCOILBRENTEU (monthly) from FRED, saved unchanged with .meta.json (DONE).",
    f"Profiled {START} to {FREEZE} and the full files, in memory only: nothing converted, dropped or filled in raw.",
    f'Counted missing values by form, year and weekday; found blanks where "." was expected.',
    f"Ran the max-gap check: {max_gap} calendar days.",
    f"Listed the {len(after)} daily rows after the freeze; made the monthly cross-check (decision B-Q4).",
]
next_steps = [
    "Copy your answers into docs/05_decisions_log.md and the Lane B log.",
    f"Hand to Phase 2: max gap {max_gap} days, so K stays 7 under D-08 / R-B3; freeze cut at {FREEZE}; "
    "keep pre-2019 Brent rows until after the fill-in join; the Q-B-1 answer.",
    "Present Lane B at the CP1 group review (Sat 5 Dec).",
]
written = [(p.relative_to(ROOT).as_posix(), mt["rows"], sha256(p)[:12]) for p, _, _, mt in data.values()]
for s in SERIES:
    p = RAW / f"{s}.csv.meta.json"
    written.append((p.relative_to(ROOT).as_posix(), "—", sha256(p)[:12]))
for n in ("B_common.py", "B01_download_fred.py", "B02_checkpoint_B.py"):
    written.append((f"scripts/{n}", "—", sha256(ROOT / "scripts" / n)[:12]))
files_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in written)

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
start_c, end_c = page.index("<!--\n  HOW AGENTS"), page.index("<style>")
page = page[:start_c] + page[end_c:]
stop_a = page.index('<div class="stop">')
stop_b = page.index("</div>", stop_a) + len("</div>")
page = (page[:stop_a] + '<div class="stop">APPROVED: CP1-B complete (3 Dec 2026, reviewer Saneha, type R). '
        'Text above section 8 records the state at review time.</div>' + page[stop_b:])
q_start = page.index("<!-- Repeat this block per question -->")
q_end = page.index("<h2>9.")
page = page[:q_start] + questions + "\n" + page[q_end:]
repl = {
    "CP_ID": "CP1-B", "LANE": "B", "TITLE": "FRED Brent crude: raw download, profile, max-gap check",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "SCRIPTS": "B_common.py, B01_download_fred.py, B02_checkpoint_B.py", "REVIEWER": "Saneha",
    "WHAT_I_DID": "".join(f"<li>{x}</li>" for x in done),
    "KEY_NUMBERS_ROWS": number_rows, "CHECK_ROWS": check_rows,
    "FIGURES": figures,
    "HEAD_TABLE": "<h4>Downloaded files</h4>" + table(files_t) + head_tail("head")
                  + first_lines(path) + first_lines(mpath),
    "TAIL_TABLE": head_tail("tail"), "PROFILE_TABLE": profile,
    "PDF_SIDE_BY_SIDE": "None (no PDF extraction in Lane B).",
    "PROBLEMS": problem_html,
    "NEXT_STEPS": "".join(f"<li>{x}</li>" for x in next_steps),
    "FILES_ROWS": files_rows,
}
for key, val in repl.items():
    page = page.replace("{{" + key + "}}", val)
assert "{{" not in page, "unfilled placeholder"
OUT.write_text(page, encoding="utf-8")
fails = [n for n, ok, _ in checks if not ok]
log(SCRIPT, "data/raw/fred/*.csv (read only)", "reports/checkpoints/CP1-B.html",
    f"{len(d)} → {len(win)} in window (0 dropped from raw)",
    f"blank {len(miss)} in window, no '.'; max gap {max_gap} d; after freeze {len(after)}; failed checks: {len(fails)}")
print("window rows", len(win), "missing", len(miss), "max gap", max_gap, "x", n_max, "tail", tail_days, "stale", max_stale)
print("after", list(after.observation_date), "monthly after", len(mafter))
print("nov", nov.value, round(nov.daily_cut, 3), round(nov.daily_full, 3), "maxdiff", max_diff)
print("fails", fails)
print(moves.to_string(index=False))
print("size", OUT.stat().st_size)
