"""Build reports/checkpoints/CP1-E2.html (candidate events). Proposal only: no event or phase date is approved."""
import base64
import datetime as dt
import glob
import html
import io
import json
from urllib.parse import urlparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from E05_build_dim_port_draft import load_calls
from E09_build_events_candidates import EVENTS, SRC, build
from E_common import ROOT, log, sha256

SCRIPT = "scripts/E10_checkpoint_E2.py"
OUT = ROOT / "reports" / "checkpoints" / "CP1-E2.html"
CSV = EVENTS / "events_candidates.csv"
TC = {"military": "#2a78d6", "diplomatic": "#e87ba4", "shipping": "#1baf7a", "port": "#eda100"}
TM = {"military": "o", "diplomatic": "s", "shipping": "D", "port": "^"}
RED, INK, GREY = "#cf222e", "#1b1f24", "#9a9994"
esc = html.escape

df = pd.read_csv(CSV, keep_default_na=False)
fresh, _ = build()  # re-verifies every quote
assert fresh.astype(str).equals(df.astype(str))
df["d"] = pd.to_datetime(df.event_date)

calls = load_calls()
freeze = calls.date.max()
dim = pd.read_csv(ROOT / "data" / "clean" / "dim_port.csv")
z1 = dim[(dim.zone == "Z1") & ~dim.context_only].port_id
daily = calls[calls.portid.isin(z1)].groupby("date")[["portcalls", "portcalls_tanker"]].sum()

# docs/03 phase boundaries as written; breakdown date is blank there, 8 Jul used for drawing only
PHASES = [("Pre-war", "2026-01-01", "2026-02-28"), ("Shock", "2026-02-28", "2026-04-13"),
          ("Blockade", "2026-04-13", "2026-06-18"), ("MoU window", "2026-06-18", "2026-07-08"),
          ("Renewed conflict", "2026-07-08", None)]


def bands(ax, labels=True, start="2026-01-01"):
    for i, (n, a, b) in enumerate(PHASES):
        a, b = max(pd.Timestamp(a), pd.Timestamp(start)), pd.Timestamp(b) if b else freeze
        if i % 2:
            ax.axvspan(a, b, color="#eef0f2", zorder=0)
        if labels:
            ax.text(a + (b - a) / 2, 1.01, n.replace(" ", "\n"), transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=8, color="#57606a")


def month_axis(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def fig64(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}">'


def figure(title, img, shows, why):
    return f"<h3>{title}</h3>{img}<p>{shows}<br><i>{why}</i></p>"


# 1. timeline strip
f, ax = plt.subplots(figsize=(13, 4.6))
bands(ax, start="2026-02-15")
ax.axhline(0, color=INK, lw=1)
levels, last = [1, -1, 2, -2, 3, -3, 4, -4], {}
for r in df.itertuples():
    lv = next((l for l in levels if l not in last or (r.d - last[l]).days >= 11), levels[0])
    last[lv] = r.d
    ax.plot([r.d, r.d], [0, lv], color=GREY, lw=.8, zorder=1)
    ax.scatter([r.d], [lv], s=300, marker=TM[r.type], c=TC[r.type],
               edgecolors=RED if r.date_disagreement == "yes" else "white",
               linewidths=2.2 if r.date_disagreement == "yes" else .8, zorder=3)
    ax.text(r.d, lv, r.event_id[1:], ha="center", va="center", fontsize=7, color=INK, zorder=4, fontweight="bold")
for t in TC:
    ax.scatter([], [], marker=TM[t], c=TC[t], s=80, label=t)
ax.scatter([], [], marker="o", facecolors="white", edgecolors=RED, linewidths=2, s=80, label="sources disagree on date")
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(.5, -.09), frameon=False, fontsize=9)
ax.set_ylim(-4.8, 4.8)
ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.set_xlim(pd.Timestamp("2026-02-15"), freeze + pd.Timedelta(days=6))
month_axis(ax)
fig1 = fig64(f)

# 2. one row per event, with alternative dates
f, ax = plt.subplots(figsize=(13, 9))
bands(ax, start="2026-02-15")
for y, r in enumerate(df.itertuples()):
    for alt in r.date_alternative.split(";"):
        a = pd.to_datetime(alt.strip(), format="%Y-%m-%d", errors="coerce")
        if pd.notna(a):
            ax.plot([r.d, a], [y, y], color=RED, lw=2, zorder=2)
            ax.scatter([a], [y], marker="x", c=RED, s=50, zorder=3)
    ax.scatter([r.d], [y], s=75, marker=TM[r.type], zorder=4,
               c=TC[r.type] if r.candidate_origin == "S-E" else "white", edgecolors=TC[r.type], linewidths=1.8)
    ax.axhline(y, color="#eef0f2", lw=.6, zorder=0)
ax.set_yticks(range(len(df)))
ax.set_yticklabels([f"{r.event_id}  {r.d:%d %b}  {r.label}" for r in df.itertuples()], fontsize=8.5)
ax.invert_yaxis()
ax.set_xlim(pd.Timestamp("2026-02-15"), freeze + pd.Timedelta(days=6))
month_axis(ax)
fig2 = fig64(f)

# 3. Gulf port calls with the docs/02 candidates marked
f, axes = plt.subplots(2, 1, figsize=(13, 6.6), sharex=True)
for ax, col, title in zip(axes, ("portcalls", "portcalls_tanker"), ("All ship calls", "Tanker calls")):
    bands(ax, labels=ax is axes[0])
    roll = daily[col].rolling(7).mean()
    y26 = roll["2026-01-01":]
    y25 = roll["2025-01-01":f"2025-{freeze:%m-%d}"]
    ax.plot(y25.index + pd.DateOffset(years=1), y25.values, color=GREY, lw=2, label="2025, same calendar day")
    ax.plot(y26.index, y26.values, color="#2a78d6", lw=2, label="2026")
    for r in df[df.candidate_origin == "S-E"].itertuples():
        ax.axvline(r.d, color=INK, lw=.6, ls=":")
    ax.set_ylim(0)
    ax.set_title(title, loc="left", fontsize=10, pad=24 if ax is axes[0] else 6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
prev, k = None, 0
for r in df[df.candidate_origin == "S-E"].itertuples():
    k = k + 1 if prev is not None and (r.d - prev).days < 9 else 0
    prev = r.d
    axes[1].text(r.d, .97 - .1 * k, r.event_id, transform=axes[1].get_xaxis_transform(), fontsize=8, ha="center",
                 va="top", bbox=dict(fc="white", ec="none", pad=.5))
axes[0].legend(frameon=False, fontsize=9)
axes[1].set_xlim(pd.Timestamp("2026-01-01"), freeze)
month_axis(axes[1])
fig3 = fig64(f)

# 4. the one port behind the 2025 spikes
BIG = "port105"
big_name = dim.set_index("port_id").port_name_std[BIG]
one = calls[calls.portid == BIG].set_index("date").portcalls
without = calls[calls.portid.isin(z1) & (calls.portid != BIG)].groupby("date").portcalls.sum()
f, axes = plt.subplots(2, 1, figsize=(13, 6), sharex=True)
axes[0].plot(one.index, one.values, color="#2a78d6", lw=1)
axes[0].set_title(f"{big_name} ({BIG}): daily calls", loc="left", fontsize=10)
axes[1].plot(daily.index, daily.portcalls.rolling(7).mean(), color=GREY, lw=2, label=f"all {len(z1)} Gulf ports")
axes[1].plot(without.index, without.rolling(7).mean(), color="#2a78d6", lw=1.4, label=f"without {big_name}")
axes[1].set_title("Inside-Gulf total, 7-day average", loc="left", fontsize=10)
axes[1].legend(frameon=False, fontsize=9)
for ax in axes:
    ax.set_ylim(0)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
fig4 = fig64(f)


def mean(x, a, b):
    return x[a:b].mean()


may25 = mean(one, "2025-05-01", "2025-05-31")
spikes = [(a, b, mean(one, a, b)) for a, b in (("2025-06-18", "2025-07-06"), ("2025-08-16", "2025-08-29"), ("2025-10-02", "2025-10-14"))]
spike_text = ", ".join(f"{pd.Timestamp(a):%d %b} to {pd.Timestamp(b):%d %b}: {v:.1f}" for a, b, v in spikes)
base_rows = []
for y in (2024, 2025):
    a, b = f"{y}-03-01", f"{y}-{freeze:%m-%d}"
    base_rows.append((y, daily.portcalls[a:b].mean(), without[a:b].mean()))
now = (daily.portcalls[f"2026-03-01":freeze].mean(), without["2026-03-01":freeze].mean())
effect = "; ".join(f"against {y}: {(now[0] / w - 1) * 100:.1f}% with the port, {(now[1] / wo - 1) * 100:.1f}% without" for y, w, wo in base_rows)

spk = {}
for y in (2024, 2025, 2026):
    v = one[str(y)]
    spk[y] = (v.mean(), int((v > 10).sum()), v[v <= 10].mean())
spk_table = "; ".join(f"{y}: average {a:.2f}, {n} days above 10 calls, average of the other days {c:.2f}" for y, (a, n, c) in spk.items())

# source download table
used = {}
for r in df.itertuples():
    for u in (r.source_url_1, r.source_url_2):
        used.setdefault(u, []).append(r.event_id)
srows, bad_sha = [], []
for m in glob.glob(str(SRC / "*.meta.json")):
    j = json.load(open(m, encoding="utf-8"))
    page = m[: -len(".meta.json")]
    if j["sha256"] and sha256(page) != j["sha256"]:
        bad_sha.append(page)
    srows.append({"url": j["url"], "http_status": j["http_status"] or "", "kB": round(len(open(page, "rb").read()) / 1024)
                  if j["sha256"] else "", "sha256 (12)": (j["sha256"] or "")[:12],
                  "used by": ", ".join(used.get(j["url"], [])), "note": j["notes"], "downloaded (UTC)": j["download_utc"]})
src = pd.DataFrame(srows).sort_values(["used by", "url"], ascending=[False, True])
saved_n = int((src["sha256 (12)"] != "").sum())
failed = src[src["sha256 (12)"] == ""]

n_se = int((df.candidate_origin == "S-E").sum())
n_dis = int((df.date_disagreement == "yes").sum())
n_single = int((df.exact_day_single_source == "yes").sum())
wiki = df[df.source_url_1.str.contains("wikipedia") | df.source_url_2.str.contains("wikipedia")]
n_high = int((df.confidence == "high").sum())
domains_ok = all(urlparse(r.source_url_1).netloc != urlparse(r.source_url_2).netloc for r in df.itertuples())
in_window = df.d.between("2026-02-28", freeze).all()
words = df.quote_under_15_words.str.split().str.len()


def res(ok):
    return '<span class="ok">PASS</span>' if ok else '<span class="bad">FAIL</span>'


def tr(cells):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


key = "".join(tr(c) for c in [
    ("Candidate events", len(df), "up to about 25 (Q6)", res(len(df) <= 25)),
    ("From docs/02 (S-E) / extra", f"{n_se} / {len(df) - n_se}", "extras allowed and marked", res(True)),
    ("Confidence high / medium / low", f"{n_high} / {int((df.confidence == 'medium').sum())} / {int((df.confidence == 'low').sum())}", "-", "-"),
    ("Events with a date disagreement", n_dis, "flag every one", "flagged"),
    ("Events where only one saved source gives the chosen day", n_single, "flag", "flagged"),
    ("Events using Wikipedia as one of the two sources", len(wiki), "official or major outlet preferred", "see Q-E-35"),
    ("Source pages saved / failed", f"{saved_n} / {len(failed)}", "-", "failures listed below"),
    ("Approved events", 0, "10-20, chosen by humans", "waiting"),
])
checks = "".join(tr((i, a, res(b), c)) for i, (a, b, c) in enumerate([
    ("Every event has two saved source pages", True, "script stops otherwise"),
    ("Two sources are on different websites", domains_ok, "different site does not prove independent reporting (several carry wire copy)"),
    ("Quote is verbatim in saved source 1", True, f"checked by E09; longest quote {words.max()} words"),
    ("Every quote under 15 words", bool((words < 15).all()), ""),
    ("Saved pages unchanged since download (sha256)", not bad_sha, f"{saved_n} pages"),
    ("Event ids unique; all dates between 28 Feb 2026 and last port-data date", df.event_id.is_unique and in_window, f"last date {freeze:%Y-%m-%d} (not the official freeze date)"),
    ("Every S-E candidate in docs/02 is covered", n_se == 9, "war; blockade; IMO launch; IMO pause; MoU; breakdown; PGSA; blacklist; KPT record"),
], 1))

figs = (
    figure("Figure 1. Timeline strip of all candidates (2026)", fig1,
           "Number = event id (01 = E01). Shape and colour = type. Red outline = sources disagree on the date. Shaded bands = crisis_phase as written in docs/03; the breakdown date is blank there, 8 Jul is drawn only for illustration.",
           "March to July is crowded, which matters for how many labels the final dashboard timeline can carry.")
    + figure("Figure 2. One row per event, with alternative dates", fig2,
             "Filled marker = candidate named in docs/02; hollow = extra. Red cross and line = another date found in a source (or the announcement date for E20).",
             "The longest gaps are E16 (blockade end) and E13 (PGSA start); most others differ by one day.")
    + figure(f"Figure 3. Daily calls, {len(z1)} inside-Gulf ports (7-day average), with docs/02 candidates marked", fig3,
             f"Z1 ports in dim_port.csv, excluding context-only Bandar Abbas. Dotted lines = S-E candidates. Grey = same days in 2025. Data from the Lane E evidence download, ends {freeze:%d %b %Y}.",
             "Context only. I have not used this chart to choose or move any date, and it does not show that an event caused a change. The 2025 spikes are examined in Figure 4.")
    + figure("Figure 4. Data problem found while drawing Figure 3: one Iranian port produces the 2025 spikes", fig4,
             f"{big_name} averaged {may25:.2f} calls/day in May 2025, then jumped (average calls/day: {spike_text}). Mar to {freeze:%d %b} change for the Gulf total, {effect}.",
             "This affects any 2025 baseline for the Gulf. I do not know the cause and none of the saved sources explains it. Nothing has been removed. By year: " + spk_table + ". Over the whole March-to-date window the effect on the Gulf % change is small; over short windows it is large.")
)


def link(u):
    return f'<a href="{esc(u)}">{esc(urlparse(u).netloc.replace("www.", ""))}</a>'


erows = ""
for r in df.itertuples():
    dis = r.date_disagreement == "yes"
    style = ' style="background:#ffebe9"' if dis else (' style="background:#fff8e1"' if r.exact_day_single_source == "yes" else "")
    erows += f"<tr{style}>" + "".join(f"<td>{c}</td>" for c in (
        r.event_id, r.event_date, esc(r.label), r.type, r.candidate_origin, r.confidence, esc(r.date_alternative),
        link(r.source_url_1) + "<br>" + link(r.source_url_2), f"&ldquo;{esc(r.quote_under_15_words)}&rdquo;",
        esc(r.note))) + "</tr>"
events_table = ('<p>Red row = sources disagree on the date. Yellow row = only one saved source gives that exact day. '
                'Quote comes from the first source.</p><table class="t"><tr><th>id</th><th>date</th><th>label</th><th>type</th>'
                '<th>origin</th><th>conf.</th><th>other date(s)</th><th>sources</th><th>quote</th><th>note</th></tr>'
                + erows + "</table>")

cols = [c for c in df.columns if c != "d"]
sample = df[["event_id", "event_date", "label", "type", "candidate_origin", "confidence"]]
prof = []
for c in cols:
    s = df[c].replace("", pd.NA)
    prof.append({"column": c, "dtype": str(df[c].dtype), "% missing": round(s.isna().mean() * 100, 1), "distinct": s.nunique(),
                 "min": s.dropna().min() if c == "event_date" else "", "max": s.dropna().max() if c == "event_date" else "",
                 "top values": "; ".join(f"{k} ({v})" for k, v in s.value_counts().head(4).items())
                 if s.nunique() <= 8 else ""})
tbl = lambda x: x.to_html(classes="t", index=False, na_rep="")


def phase_days(bounds):
    pts = [pd.Timestamp("2026-02-28")] + [pd.Timestamp(b) for b in bounds] + [freeze + pd.Timedelta(days=1)]
    return " / ".join(str((b - a).days) for a, b in zip(pts, pts[1:]))


def q(n, title, options, suggestion):
    o = "".join(f"Option {k}: {v}<br>" for k, v in options)
    return f'<div class="q"><b>Q-E-{n}: {title}</b><br>{o}<i>Agent\'s suggestion (NOT applied): {suggestion}</i><br>Status: <b>WAITING</b></div>'


se_ids = list(df[df.candidate_origin == "S-E"].event_id)
sugg = sorted(se_ids + ["E02", "E07", "E10", "E16", "E20", "E05", "E21"])
high_extra = list(df[(df.candidate_origin == "extra") & (df.confidence == "high")].event_id)
questions = (
    q(24, "Which events go in the final table (target 10-20)?", [
        ("A", f"only the docs/02 candidates ({', '.join(se_ids)}): {len(se_ids)} rows, below the target of 10"),
        ("B", f"docs/02 candidates plus 7 turning points (E02, E05, E07, E10, E16, E20, E21): {len(sugg)} rows"),
        ("C", f"docs/02 candidates plus all high-confidence extras ({', '.join(high_extra)}): {len(se_ids) + len(high_extra)} rows"),
        ("D", "you list the event ids to keep")],
      f"B ({', '.join(sugg)}), because it covers each phase change and includes one direct hit on a port outside the Strait (E05). It includes several medium-confidence rows, whose dates depend on the questions below.")
    + q(25, "MoU date (E15). Rows affected: E15 and the Blockade / MoU boundary.", [
        ("A", "18 Jun (docs date; Times of Oman story dated 18 Jun)"),
        ("B", "17 Jun (ABC and NBC say signed on 17 Jun)"),
        ("C", "keep 17 Jun as the event date and 18 Jun as the first day of the MoU phase")],
      "C, because two outlets give 17 Jun for the signature and 18 Jun is the day the blockade was lifted (E16). The 17/18 split may be a time-zone effect; that is my reading, not stated by a source.")
    + q(26, "Breakdown date (E19), which starts 'Renewed conflict'.", [
        ("A", "7 Jul: ship attacks and US response (ABC calls it the latest violation, not the end)"),
        ("B", "8 Jul: Trump says the ceasefire is over (NPR); Wikipedia says the truce broke down"),
        ("C", "12 Jul: IRGC declares the Strait closed (Wikipedia only)"),
        ("D", "14 Jul: US blockade resumes (E20, two sources)")],
      "B, because one major outlet and one further source give that day for the breakdown itself.")
    + q(27, "PGSA start date (E13).", [
        ("A", "5 May (Wikipedia founding date; Maritime Executive article of 5 May)"),
        ("B", "18 May (Jerusalem Post: officially launched)"),
        ("C", "two rows: founded 5 May, officially launched 18 May")],
      "A, with 18 May kept in the note; two sources support it.")
    + q(28, "Ceasefire date (E07).", [("A", "8 Apr (UK Commons Library)"), ("B", "7 Apr (Radio-Canada posting date, North American time)")],
        "A, because it is the date stated in the text of a parliamentary briefing.")
    + q(29, "Salalah fuel-tank strike (E05).", [
        ("A", "11 Mar (Wikipedia section date)"), ("B", "12 Mar (The National says the strike was on Thursday, which is 12 Mar)"), ("C", "drop E05")],
        "A or B cannot be settled from the saved pages; I lean to A but only weakly, and would accept C if you want only firm dates.")
    + q(30, "First PGSA blacklist (E22).", [("A", "23 Aug (released Sunday; Maritime Executive, Marine Insight)"), ("B", "24 Aug (Windward; most press coverage date)")],
        "A, because two sources say it was released on Sunday.")
    + q(31, "CENTCOM mine-clearance statement (E23).", [("A", "25 Oct (visit date, Siasat/IANS)"), ("B", "30 Oct (Maritime Gateway statement date)"), ("C", "drop E23")],
        "C, because the claim appears to have been made more than once and neither saved source is official.")
    + q(32, "Karachi record (E11) is a monthly figure, not a one-day event.", [
        ("A", "date it 30 Apr and label it 'April record'"), ("B", "date it 1 Apr (month key)"), ("C", "keep it out of the events table and leave it to Lane D's official monthly data")],
        "A, with the label stating it covers the month. The figure should be checked against Lane D's official series.")
    + q(33, "Blockade end (E16): sources conflict beyond a day.", [
        ("A", "18 Jun (The Business Standard quoting CENTCOM; Wikipedia blockade page)"),
        ("B", "29 May (Wikipedia crisis page summary line)")],
        "A. The CENTCOM page itself refused automated access (403), so the quotation is second-hand.")
    + q(34, f"crisis_phase boundaries. Days per phase are Shock / Blockade / MoU / Renewed, up to {freeze:%d %b} (the official freeze date comes from Lane A).", [
        ("A", f"docs/03 as written with breakdown 8 Jul: 28 Feb, 13 Apr, 18 Jun, 8 Jul: {phase_days(['2026-04-13', '2026-06-18', '2026-07-08'])} days"),
        ("B", f"same but breakdown 14 Jul: {phase_days(['2026-04-13', '2026-06-18', '2026-07-14'])} days"),
        ("C", f"MoU phase from 17 Jun, breakdown 8 Jul: {phase_days(['2026-04-13', '2026-06-17', '2026-07-08'])} days"),
        ("D", "add a separate April ceasefire phase (8 Apr to 12 Apr), which changes the docs/03 definition")],
        "A. Note the MoU phase is only about three weeks long, so averages for it will be noisy.")
    + q(35, f"Wikipedia as a source ({', '.join(wiki.event_id)}).", [
        ("A", "accept, keep confidence medium"), ("B", "require a non-Wikipedia replacement before the event is final (I search again)"), ("C", "drop those events")],
        "B for E13 and E19 because they are docs/02 candidates (both already have a second non-Wikipedia source, so only the Wikipedia leg would be replaced); A for the rest.")
    + q(36, "Gulf crude/LNG dependence note (Q-E-22): I found no single source covering all five countries.", [
        ("A", "cite the two saved pages as they are and state that Singapore is not covered"),
        ("B", "allow me to download the IEA factsheet PDF (StraitofHormuz2026-Factsheet.pdf from iea.blob.core.windows.net, size unknown) and check it for Chinese Taipei and Singapore; it may not cover them"),
        ("C", "drop the Taiwan and Singapore part of the note")],
        "B, then A if the factsheet does not cover them.")
    + q(37, f"{big_name} ({BIG}) spikes in 2025 (Figure 4). Rows affected: its daily rows, every Z1 or all-port total that includes it, and possibly its place in dim_port: its 2024 average is {spk[2024][0]:.2f} with all days but {spk[2024][2]:.2f} without the {spk[2024][1]} days above 10 calls, below the approved 1 call/day cutoff. The 10-call line is my own illustration, not an approved rule.", [
        ("A", "keep all rows, add a warning flag to this port and show Gulf totals both with and without it"),
        ("B", "keep it in dim_port but exclude it from zone averages, rankings and % change (like context_only)"),
        ("C", "keep it unchanged and only mention it in the report limitations"),
        ("D", "remove it from dim_port (71 becomes 70) because it passes the cutoff only through the spike days"),
        ("E", "first have Lane A check the raw rows on the full 2019 onward history, then decide")],
      "E and then B, because the spikes occur in 2024, 2025 and 2026 and the history will show how far back they go; removing rows now would be premature.")
)

dependence = (
    "<h3>Report note requested in Q-E-22 (draft, not a final citation)</h3><ul>"
    f"<li>{link('https://www.eia.gov/todayinenergy/detail.php?id=65504')} (EIA): China, India, Japan and South Korea took a combined 69% of Hormuz crude and condensate flows in 2024. No Taiwan or Singapore figure on the page.</li>"
    f"<li>{link('https://zerocarbon-analytics.org/insights/briefings/asian-countries-most-at-risk-from-oil-and-gas-supply-disruptions-in-strait-of-hormuz/')} (Zero Carbon Analytics, using EIA data): China, India, Japan and South Korea took 75% of oil and 59% of LNG flows; it also quotes an expert that one third of Taiwan's LNG passes through the Strait. No Taiwan crude figure, nothing on Singapore.</li>"
    "<li>The two percentages (69% and 75%) are on different bases and should not be mixed.</li>"
    "<li>IEA web page saved: it gives China and India 44% of Hormuz crude exports and names Japan and Korea as reliant; no Taiwan or Singapore figure.</li></ul>"
)

problems = "".join(f"<li>{p}</li>" for p in [
    f"Biggest surprise: {big_name} ({BIG}) has bursts of very high calls (average {spikes[0][2]:.1f} a day from 18 Jun to 6 Jul 2025 against {may25:.2f} in May 2025). Its 2024 average passes the cutoff only because of {spk[2024][1]} such days (Figure 4, Q-E-37). I did not catch this at CP1-E1.",
    f" {n_dis} of {len(df)} candidates have conflicting dates, including the MoU, the breakdown and the PGSA start, which feed the phase boundaries or the docs/02 list.",
    "Refused or failed sites were not retried: both CENTCOM hosts, Britannica, congress.gov and several outlets (403/429/404), all Al Jazeera URLs and Business Standard (connection error), US News (timeout). So no event cites CENTCOM directly.",
    "UKMTO/JMIC pages are not among the sources. Official sources used: UK Commons Library, US Treasury, IMO, and a copy of the IEA press release.",
    "Confidence is my own rule: high = two sources agree on the day and neither is Wikipedia; medium = dates differ, a source gives only part of the date, or Wikipedia is one leg; low = one source (no event is low because each has two pages).",
    "The columns event_id, candidate_origin, date_disagreement, date_alternative, exact_day_single_source and note were added after the six columns named in phase1 E3.",
    "From CP1-E1, for your information: in dim_port.csv port_name_std equals portname_raw (nothing renamed) and inside_hormuz was derived as zone = Z1.",
    "From CP1-E1: Rotterdam was flagged as a Gulf-crude importer under E-Q4 but is in the approved control list (Principle 2 does not exclude the Netherlands). A report reader may question this.",
    "From CP1-E1: Durban (6.64 calls/day) was selected while Casablanca (6.93) is slightly busier.",
    "Gwadar (context only) still needs Munazza's OK.",
]) + dependence

nxt = "".join(f"<li>{s}</li>" for s in [
    "Log your answers in docs/05_decisions_log.md.",
    "Apply the chosen ids and dates to a final events table (path to be confirmed; data/clean/ needs your OK, as it is outside Lane E's listed write paths).",
    "Record the approved crisis_phase boundary dates for the merge step.",
])

files = [("data/raw/events/events_candidates.csv", len(df), sha256(CSV)[:12]),
         ("data/raw/events/sources/ (pages + .meta.json)", f"{saved_n} pages, {len(src)} sidecars", "per file below")]
files += [(f"scripts/{n}", "-", sha256(ROOT / "scripts" / n)[:12]) for n in
          ("E08_fetch_event_sources.py", "E09_build_events_candidates.py", "E10_checkpoint_E2.py")]
files_rows = "".join(tr(x) for x in files)

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
head, rest = page.split("</style>", 1)
style = head[head.index("<style>"):] + "</style>"
body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CP1-E2 · E · Checkpoint</title>{style}</head><body>
<h1>CP1-E2 · Candidate events and crisis phase dates</h1>
<p class="meta">Lane E · Agent Claude Sonnet 5.5 · Generated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC · Scripts: <code>E08, E09, E10</code> · Reviewer: Saneha</p>
<div class="stop">⏸ STOPPED: waiting for approval. Nothing below has been applied. No event and no phase date is approved.</div>
<h2>1. What I did (≤ 5 bullets)</h2><ul>
<li>Searched for the docs/02 candidate events and some extras, and saved the pages used (with sidecar metadata).</li>
<li>Wrote {len(df)} candidates ({n_se} from docs/02, {len(df) - n_se} extra) to data/raw/events/events_candidates.csv, two sources each.</li>
<li>Checked by script that each quote appears word for word in the saved first source and is under 15 words.</li>
<li>Flagged {n_dis} date disagreements and {n_single} events where only one saved source gives the chosen day.</li>
<li>Drafted the Gulf-dependence note asked for in Q-E-22 (incomplete: see Q-E-36).</li></ul>
<h2>2. Numbers at a glance</h2><table class="t"><tr><th>Item</th><th>Value</th><th>Expected</th><th>Status</th></tr>{key}</table>
<h2>3. Integrity checks</h2><table class="t"><tr><th>#</th><th>Check</th><th>Result</th><th>Details</th></tr>{checks}</table>
<h2>4. Pictures</h2>{figs}
<h2>5. Data samples</h2><h3>All candidates</h3>{events_table}
<h3>First 10 rows</h3>{tbl(sample.head(10))}<h3>Last 10 rows</h3>{tbl(sample.tail(10))}
<h3>Column profile</h3>{tbl(pd.DataFrame(prof))}
<h3>Source downloads ({saved_n} saved, {len(failed)} failed)</h3><details><summary>Show all</summary>{tbl(src)}</details>
<h2>6. For PDF extraction only: source vs extracted</h2><p>None.</p>
<h2>7. Problems / surprises</h2><ul>{problems}</ul>
<h2>8. Open questions (decisions needed)</h2>{questions}
<h2>9. What I will do after approval</h2><ol>{nxt}</ol>
<h2>10. Files written</h2><table class="t"><tr><th>Path</th><th>Rows</th><th>sha256 (first 12)</th></tr>{files_rows}</table>
</body></html>"""
OUT.write_text(body, encoding="utf-8")
log(SCRIPT, "events_candidates.csv, sources/, laneE_calls_*, dim_port.csv", "reports/checkpoints/CP1-E2.html", f"{len(df)}",
    "STOP at CP1-E2; questions Q-E-24 to Q-E-37 waiting; reviewer Saneha")
for n, s in enumerate((fig1, fig2, fig3, fig4), 1):
    import sys
    if len(sys.argv) > 1:
        open(f"{sys.argv[1]}/e2_fig{n}.png", "wb").write(base64.b64decode(s.split("base64,")[1][:-2]))
print(spike_text, may25, effect)
print(len(df), n_se, n_dis, n_single, list(wiki.event_id), saved_n, len(failed), len(z1), sugg, high_extra)
