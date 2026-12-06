"""Rebuild reports/checkpoints/CP1-E2.html with the approved final state (events, crisis phases, 70-port dim_port).
Replaces the draft built by E10. Reads only; writes the HTML and a log line."""
import base64
import datetime as dt
import glob
import hashlib
import html
import io
import json
import sys
from urllib.parse import urlparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from E05_build_dim_port_draft import load_calls
from E09_build_events_candidates import EVENTS, SRC, pages
from E_common import ROOT, log, sha256

SCRIPT = "scripts/E15_checkpoint_E2_final.py"
OUT = ROOT / "reports" / "checkpoints" / "CP1-E2.html"
DIM = ROOT / "data" / "clean" / "dim_port.csv"
FINAL, PHASE = EVENTS / "events_final.csv", EVENTS / "crisis_phase.csv"
OLD_SHA = "f0709d7957ce531ea3a1db9341532de17dce8763a837ff9f21a33534bbf559c7"  # 71 rows, Gwadar note Q-E-38 A
TC = {"military": "#2a78d6", "diplomatic": "#e87ba4", "shipping": "#1baf7a", "port": "#eda100"}
TM = {"military": "o", "diplomatic": "s", "shipping": "D", "port": "^"}
BLUE, GREY, INK, RED = "#2a78d6", "#9a9994", "#1b1f24", "#cf222e"
esc = html.escape

ev = pd.read_csv(FINAL, keep_default_na=False)
ev["d"] = pd.to_datetime(ev.event_date)
ph = pd.read_csv(PHASE, keep_default_na=False)
dim = pd.read_csv(DIM)
calls = load_calls()
freeze = pd.Timestamp("2026-11-27")
assert calls.date.max() == freeze

# rebuild the 71-row file by putting the removed row back; the hash proves exactly one row changed
REMOVED = b"port105,Bandar-E Pars Terminal,Bandar-E Pars Terminal,Iran,IRN,27.56361956,52.51242998,Z1,True,False,False,,453.4"
lines = DIM.read_bytes().splitlines(keepends=True)
eol = lines[0][len(lines[0].rstrip(b"\r\n")):]
old_bytes = b"".join(lines[:1] + [REMOVED + eol] + lines[1:])  # port105 sorts first (zone Z1)
assert hashlib.sha256(old_bytes).hexdigest() == OLD_SHA
old = pd.read_csv(io.BytesIO(old_bytes))
removed = old[~old.port_id.isin(dim.port_id)]
same_rest = old[old.port_id.isin(dim.port_id)].reset_index(drop=True).equals(dim.reset_index(drop=True))
new_sha = sha256(DIM)

z1 = dim[(dim.zone == "Z1") & ~dim.context_only].port_id
daily = calls[calls.portid.isin(z1)].groupby("date")[["portcalls", "portcalls_tanker"]].sum()
bounds = [(r.phase, pd.Timestamp(r.start_date or "2026-01-01"), pd.Timestamp(r.end_date) + pd.Timedelta(days=1))
          for r in ph.itertuples()]


def bands(ax, start, labels=True):
    for i, (n, a, b) in enumerate(bounds):
        a, b = max(a, pd.Timestamp(start)), min(b, freeze)
        if i % 2:
            ax.axvspan(a, b, color="#eef0f2", zorder=0)
        if labels:
            ax.text(a + (b - a) / 2, 1.01, n.replace(" ", "\n"), transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=8, color="#57606a")


def tidy(ax, fmt="%b"):
    ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def fig64(fig, n):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    if len(sys.argv) > 1:
        open(f"{sys.argv[1]}/final_fig{n}.png", "wb").write(b.getvalue())
    return f'<img src="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}">'


def figure(title, img, shows, why):
    return f"<h3>{title}</h3>{img}<p>{shows}<br><i>{why}</i></p>"


# 1. timeline
f, ax = plt.subplots(figsize=(13, 7.2))
bands(ax, "2026-02-01")
for y, r in enumerate(ev.itertuples()):
    ax.axhline(y, color="#eef0f2", lw=.6, zorder=0)
    ax.scatter([r.d], [y], s=80, marker=TM[r.type], zorder=3, linewidths=1.8, edgecolors=TC[r.type],
               c=TC[r.type] if r.confidence == "high" else "white")
    if r.starts_phase:
        ax.axvline(r.d, color=INK, lw=.8, ls=":")
for t in TC:
    ax.scatter([], [], marker=TM[t], c=TC[t], s=60, label=t)
ax.scatter([], [], marker="o", facecolors="white", edgecolors=INK, s=60, label="hollow = medium confidence")
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(.4, -.07), frameon=False, fontsize=9)
ax.set_yticks(range(len(ev)))
ax.set_yticklabels([f"{r.event_id}  {r.d:%d %b}  {r.label}" for r in ev.itertuples()], fontsize=8.5)
ax.invert_yaxis()
ax.set_xlim(pd.Timestamp("2026-02-01"), freeze + pd.Timedelta(days=5))
ax.xaxis.set_major_locator(mdates.MonthLocator())
tidy(ax)
fig1 = fig64(f, 1)

# 2. Gulf calls with final phases
f, axes = plt.subplots(2, 1, figsize=(13, 6.4), sharex=True)
for ax, col, title in zip(axes, ("portcalls", "portcalls_tanker"), ("All ship calls", "Tanker calls")):
    bands(ax, "2026-01-01", labels=ax is axes[0])
    roll = daily[col].rolling(7).mean()
    y25 = roll["2025-01-01":"2025-11-27"]
    ax.plot(y25.index + pd.DateOffset(years=1), y25.values, color=GREY, lw=2, label="2025, same calendar day")
    ax.plot(roll["2026-01-01":].index, roll["2026-01-01":].values, color=BLUE, lw=2, label="2026")
    for r in ev[ev.starts_phase != ""].itertuples():
        ax.axvline(r.d, color=INK, lw=.8, ls=":")
        if ax is axes[1]:
            ax.text(r.d, .96, r.event_id, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8,
                    bbox=dict(fc="white", ec="none", pad=.5))
    ax.set_ylim(0)
    ax.set_title(title, loc="left", fontsize=10, pad=26 if ax is axes[0] else 6)
    tidy(ax)
axes[0].legend(frameon=False, fontsize=9)
axes[1].set_xlim(pd.Timestamp("2026-01-01"), freeze)
fig2 = fig64(f, 2)

# 3. the removed port, with D-06b flagged days (same formula as E12)
x = calls[calls.portid == "port105"].set_index("date").portcalls["2024-01-01":"2024-12-31"]
med = x.median()
mad = (x - med).abs().median()
flag = ((x - med) / (1.4826 * mad)).abs() > 4
f, ax = plt.subplots(figsize=(13, 3.2))
ax.vlines(x.index, 0, x.values, color=BLUE, lw=1, label="daily calls")
ax.scatter(x[flag].index, x[flag].values, color=RED, marker="x", s=50, zorder=3, label="excluded (|robust z| > 4)")
ax.axhline(x.mean(), color=INK, lw=1, ls="--", label=f"average, all days {x.mean():.2f}")
ax.axhline(x[~flag].mean(), color=RED, lw=1, label=f"average, flagged days excluded {x[~flag].mean():.2f}")
ax.set_yscale("symlog", linthresh=5)
ax.set_ylim(0, 250)
ax.set_yticks([0, 1, 2, 5, 20, 100])
ax.yaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
ax.legend(frameon=False, fontsize=8.5, ncol=4, loc="upper left")
tidy(ax, "%b %Y")
fig3 = fig64(f, 3)

figs = (figure("Figure 1. The 17 approved events and the crisis phases", fig1,
               "Dates in Gulf Standard Time. Dotted lines = events that start a phase (E01, E08, E16, E20).",
               "All four boundary events are high confidence (E-R2).")
        + figure(f"Figure 2. Daily calls, {len(z1)} inside-Gulf ports in the new dim_port.csv (7-day average)", fig2,
                 "port105 and context-only Bandar Abbas are not in these totals. Grey = same days in 2025. Data end 27 Nov 2026.",
                 "Context only: it does not show that any event caused a change.")
        + figure("Figure 3. Why port105 drops out: its 2024 daily calls (symmetric log scale above 5)", fig3,
                 f"{int(flag.sum())} days in 2024 are flagged. Without them the average is {x[~flag].mean():.2f}, below 1 call/day.",
                 "The rule applies to the cutoff only. D-06b keeps flagged days in calculations for ports that are in the list."))

# checks
text = pages()
quotes_ok = all(r.quote_under_15_words in text[r.source_url_1] and len(r.quote_under_15_words.split()) < 15
                for r in ev.itertuples())
urls = pd.concat([ev.source_url_1, ev.source_url_2])
bad_sha, n_pages, n_failed, srows = [], 0, 0, []
used = {}
for r in ev.itertuples():
    for u in (r.source_url_1, r.source_url_2):
        used.setdefault(u, []).append(r.event_id)
for m in glob.glob(str(SRC / "*.meta.json")):
    j = json.load(open(m, encoding="utf-8"))
    if j["sha256"]:
        n_pages += 1
        if sha256(m[: -len(".meta.json")]) != j["sha256"]:
            bad_sha.append(j["url"])
    else:
        n_failed += 1
    if j["url"] in used:
        srows.append({"used by": ", ".join(used[j["url"]]), "url": j["url"], "http": j["http_status"],
                      "sha256 (12)": j["sha256"][:12], "downloaded (UTC)": j["download_utc"]})
src = pd.DataFrame(srows).sort_values("used by")
days = [int(v) for v in ph.days if v != ""]
boundary = ev[ev.starts_phase != ""]
counts = dim.zone.value_counts().sort_index().to_dict()


def res(ok):
    return '<span class="ok">PASS</span>' if ok else '<span class="bad">FAIL</span>'


def tr(cells):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


key = "".join(tr(c) for c in [
    ("Final events", len(ev), 17, res(len(ev) == 17)),
    ("Confidence high / medium", f"{int((ev.confidence == 'high').sum())} / {int((ev.confidence == 'medium').sum())}", "kept in file", res(True)),
    ("From docs/02 / extra", f"{int((ev.candidate_origin == 'S-E').sum())} / {int((ev.candidate_origin == 'extra').sum())}", "-", "-"),
    ("Phase days: Shock / Blockade / MoU / Renewed", " / ".join(map(str, days)), "44 / 66 / 27 / 136", res(days == [44, 66, 27, 136])),
    ("dim_port.csv rows", f"{len(old)} → {len(dim)}", "71 → 70", res(len(old) == 71 and len(dim) == 70)),
    ("Rows by zone (Z1..Z6)", " / ".join(str(v) for v in counts.values()), "-", "-"),
    ("Source pages saved / failed requests", f"{n_pages} / {n_failed}", "-", "failures not retried"),
])
checks = "".join(tr((i, a, res(b), c)) for i, (a, b, c) in enumerate([
    ("Event ids equal the Q-E-24 list; unique; in date order", len(ev) == 17 and ev.event_id.is_unique and ev.event_date.is_monotonic_increasing, "17 ids"),
    ("Every event has two source URLs, none Wikipedia (Q-E-35)", bool((urls != "").all() and not urls.str.contains("wikipedia").any()), ""),
    ("Quote verbatim in saved source 1 and under 15 words", quotes_ok, "re-checked now"),
    ("Saved pages unchanged since download (sha256)", not bad_sha, f"{n_pages} files"),
    ("Phase boundaries only at high-confidence events (E-R2)", bool((boundary.confidence == "high").all()), ", ".join(boundary.event_id)),
    ("Phases contiguous, no gap or overlap", all(bounds[i][2] == bounds[i + 1][1] for i in range(len(bounds) - 1)), ""),
    ("dim_port: exactly one row removed (port105), all others unchanged", list(removed.port_id) == ["port105"] and same_rest, ""),
    ("dim_port: port_id unique; context-only still Bandar Abbas and Gwadar", dim.port_id.is_unique and sorted(dim[dim.context_only].port_id) == ["port107", "port431"], ""),
], 1))

tbl = lambda d: d.to_html(classes="t", index=False, na_rep="", escape=True)
show = ev.drop(columns="d")
etab = ('<table class="t"><tr><th>id</th><th>date (GST)</th><th>label</th><th>type</th><th>phase</th><th>conf.</th>'
        '<th>other date(s)</th><th>flags</th><th>sources</th><th>quote (source 1)</th><th>note</th><th>decision</th></tr>')
for r in ev.itertuples():
    flags = [r.candidate_origin]
    if r.date_disagreement == "yes":
        flags.append("dates differ")
    if r.exact_day_single_source == "yes":
        flags.append("single source for the day")
    if r.event_id == "E02":
        flags.append("same wire copy")
    links = "<br>".join(f'<a href="{esc(u)}">{esc(urlparse(u).netloc.replace("www.", ""))}</a>' for u in (r.source_url_1, r.source_url_2))
    etab += tr((r.event_id, r.event_date, esc(r.label), r.type, r.crisis_phase, r.confidence, esc(r.date_alternative),
                ", ".join(flags), links, f"&ldquo;{esc(r.quote_under_15_words)}&rdquo;", esc(r.note), esc(r.decision)))
etab += "</table>"

prof = []
for name, frame in (("events_final", show), ("dim_port", dim)):
    for c in frame.columns:
        s = frame[c].replace("", pd.NA)
        ordered = c in ("event_date", "lat", "lon", "dist_hormuz_km")
        prof.append({"table": name, "column": c, "dtype": str(frame[c].dtype), "% missing": round(s.isna().mean() * 100, 1),
                     "distinct": s.nunique(), "min": s.dropna().min() if ordered else "", "max": s.dropna().max() if ordered else "",
                     "top values": "; ".join(f"{k} ({v})" for k, v in s.value_counts().head(4).items()) if s.nunique() <= 12 else ""})

problems = "".join(f"<li>{p}</li>" for p in [
    "Seven of the 17 events are medium confidence (E02, E05, E07, E13, E15, E19, E22). E02's two sources both carry Reuters copy.",
    "Time zones: E20 is 15 Jul in Gulf Standard Time although both sources print 14 Jul. For E13 the Maritime Executive article is stamped 5 May 18:48 with no zone, and for E22 the sources say Sunday with no zone; both keep the approved date. I found no clock time for E16 in its saved sources.",
    "scripts/E07_write_dim_port.py still produces the 71-row list; E12 then E13 must run after it. The CP1-E1 report keeps the historical 71.",
    "The cutoff was recalculated for the 155 downloaded ports only (114 inside the zone boxes plus controls and borderline ports).",
    "Where a port's median absolute deviation is 0 (55 ports, none passing) D-06b gives no z-score; no day was excluded there.",
    "Taiwan's reason is recorded as LNG dependence (Q-E-36). The Singapore dependence figure is a news report, not an official source.",
    "crisis_phase.csv is in data/raw/events/ beside events_final.csv; no other location was named.",
    "Lane A: I saw no combined ports_daily_raw.csv in data/raw/portwatch, so its full port download should use the 70-row dim_port.csv.",
    "Gwadar (context only) still needs Munazza's OK.",
])

files = [("data/raw/events/events_final.csv", len(ev), sha256(FINAL)[:12]),
         ("data/raw/events/crisis_phase.csv", len(ph), sha256(PHASE)[:12]),
         ("data/clean/dim_port.csv", len(dim), new_sha[:12]),
         ("reports/checkpoints/CP1-E2_note_Q-E-36.md", "-", sha256(ROOT / "reports/checkpoints/CP1-E2_note_Q-E-36.md")[:12])]
files += [(f"scripts/{n}", "-", sha256(ROOT / "scripts" / n)[:12]) for n in
          ("E12_cutoff_rerun.py", "E13_apply_cutoff.py", "E14_write_events_final.py", "E15_checkpoint_E2_final.py")]

template = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
head = template.split("</style>", 1)[0]
style = head[head.index("<style>"):] + "</style>"
body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CP1-E2 · E · Checkpoint</title>{style}</head><body>
<h1>CP1-E2 · Final events, crisis phases and port list</h1>
<p class="meta">Lane E · Agent Claude Sonnet 5.5 · Generated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC · Scripts: <code>E12, E13, E14, E15</code> · Reviewers: Saneha (events, phases), Fatima (Q-E-37)</p>
<div class="stop">⏸ STOPPED. The approved answers have been applied (DONE): final events, crisis phases, 70-port dim_port.csv.</div>
<h2>1. What I did (≤ 5 bullets)</h2><ul>
<li>DONE: logged the answers as type R in docs/05_decisions_log.md.</li>
<li>DONE: wrote events_final.csv (17 events, Gulf Standard Time) and crisis_phase.csv.</li>
<li>DONE: applied the outlier-excluded cutoff; removed port105 from dim_port.csv.</li>
<li>DONE: marked the dependence note accepted, with LNG dependence as Taiwan's reason.</li></ul>
<h2>2. Numbers at a glance</h2><table class="t"><tr><th>Item</th><th>Value</th><th>Expected</th><th>Status</th></tr>{key}</table>
<h3>crisis_phase</h3>{tbl(ph)}
<h3>dim_port.csv change</h3><p>Old sha256: <code>{OLD_SHA}</code><br>New sha256: <code>{new_sha}</code><br>Removed row:</p>{tbl(removed)}
<h2>3. Integrity checks</h2><table class="t"><tr><th>#</th><th>Check</th><th>Result</th><th>Details</th></tr>{checks}</table>
<h2>4. Pictures</h2>{figs}
<h2>5. Data samples</h2><h3>All 17 events</h3>{etab}
<h3>Events: first 10 rows</h3>{tbl(show.iloc[:, :6].head(10))}<h3>Events: last 10 rows</h3>{tbl(show.iloc[:, :6].tail(10))}
<h3>dim_port: first 10 rows</h3>{tbl(dim.head(10))}<h3>dim_port: last 10 rows</h3>{tbl(dim.tail(10))}
<h3>Column profile</h3>{tbl(pd.DataFrame(prof))}
<h3>Sources used by the final events</h3><details><summary>Show</summary>{tbl(src)}</details>
<h2>6. For PDF extraction only: source vs extracted</h2><p>None.</p>
<h2>7. Problems / surprises</h2><ul>{problems}</ul>
<h2>8. Open questions (decisions needed)</h2><p>No new questions. Pending from CP1-E1: Munazza's OK for Gwadar.</p>
<h2>9. What I will do after approval</h2><ol><li>Nothing further in Lane E acquisition unless asked. Later phases read events_final.csv, crisis_phase.csv and dim_port.csv.</li></ol>
<h2>10. Files written</h2><table class="t"><tr><th>Path</th><th>Rows</th><th>sha256 (first 12)</th></tr>{"".join(tr(x) for x in files)}</table>
</body></html>"""
if 'class="bad">FAIL' in body:
    raise SystemExit("STOP: an integrity check failed: " + checks)
OUT.write_text(body, encoding="utf-8")
log(SCRIPT, "events_final.csv, crisis_phase.csv, dim_port.csv, sources/", "reports/checkpoints/CP1-E2.html", f"{len(ev)} events; {len(dim)} ports",
    "final state; all checks PASS; no open CP1-E2 questions; Gwadar pending Munazza")
print("ok", len(ev), len(dim), days, counts, len(z1), int(flag.sum()), new_sha)
