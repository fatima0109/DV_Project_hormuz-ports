"""Phase 2 Part 1 (profiling), Lane E: profile dim_port.csv, events_final.csv and crisis_phase.csv, test the
proposed rules R-E1..R-E3 on scratch copies and write reports/checkpoints/CP2-E-profile.html.

    .venv\\Scripts\\python.exe scripts\\E16_checkpoint_E2p_profile.py [folder_for_chart_pngs]

Applies no rule. In the project it writes only the HTML report and one log line; scratch copies go to a new
temporary folder. R-E1 is dry-run there, including a full E00_run_all.py run on a patched copy of the pipeline."""
import base64
import datetime as dt
import difflib
import hashlib
import html
import io
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import E_candidates as C  # noqa: E402
from E_common import INTERIM, ROOT, haversine_km, log, sha256  # noqa: E402

SCRIPT = "scripts/E16_checkpoint_E2p_profile.py"
OUT = ROOT / "reports" / "checkpoints" / "CP2-E-profile.html"
DIM = ROOT / "data" / "clean" / "dim_port.csv"
EVENTS = ROOT / "data" / "raw" / "events"
FINAL, PHASE = EVENTS / "events_final.csv", EVENTS / "crisis_phase.csv"
DAILY = ROOT / "data" / "raw" / "portwatch" / "ports_daily_raw.csv"
SHA70 = "2d69a3029b3074509523277d67da74e7797545aff54262ea9b0288db45376be0"
SHA71 = "3f153865222b88a710c80a9bda5523c951dac979dbcd4c392ebd8625751624b8"
PORT105 = b"port105,Bandar-E Pars Terminal,Bandar-E Pars Terminal,Iran,IRN,27.56361956,52.51242998,Z1,True,False,False,,453.4"
START, END = pd.Timestamp("2019-01-01"), pd.Timestamp("2026-11-27")
BLUE, GREY, INK, RED = "#2a78d6", "#9a9994", "#1b1f24", "#cf222e"
TC = {"military": "#2a78d6", "diplomatic": "#e87ba4", "shipping": "#1baf7a", "port": "#eda100"}
esc = html.escape

BASE_TEXT = "Context only: below 1 call/day in 2024; raw counts only"
OLD_NOTE = BASE_TEXT + "; needs Munazza's OK"
NOTES = {"A": BASE_TEXT + " (Q-E-23)",
         "B": BASE_TEXT,
         "C": BASE_TEXT + "; approved by Munazza (Q-E-23, 5 Dec 2026)"}
PROPOSED = "A"

before_hashes = {p: sha256(p) for p in (DIM, FINAL, PHASE, DAILY)}
assert before_hashes[DIM] == SHA70, "dim_port.csv is not the approved file"
scratch = Path(tempfile.mkdtemp(prefix="laneE_cp2_"))
dim = pd.read_csv(DIM)
ev = pd.read_csv(FINAL)
ph = pd.read_csv(PHASE, dtype={"days": "Int64"})
daily = pd.read_csv(DAILY, usecols=["date", "portid", "portname", "country", "ISO3"])
daily["date"] = pd.to_datetime(daily.date.str[:10], format="%Y-%m-%d")


def tbl(d):
    return d.to_html(classes="t", index=False, na_rep="", escape=True)


def tr(cells):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def table(head, rows):
    return '<table class="t"><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join(map(tr, rows)) + "</table>"


def res(ok):
    return '<span class="ok">PASS</span>' if ok else '<span class="bad">FAIL</span>'


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- R-E1: Gwadar note, on scratch copies only
raw = DIM.read_bytes()
old_cell = ("," + OLD_NOTE + ",").encode()
assert raw.count(old_cell) == 1


def patched(note):
    cell = f'"{note}"' if "," in note else note  # quoted as pandas to_csv (E07) would write it
    return raw.replace(old_cell, ("," + cell + ",").encode())


def with_port105(b):
    lines = b.splitlines(keepends=True)
    eol = lines[0][len(lines[0].rstrip(b"\r\n")):]
    return b"".join(lines[:1] + [PORT105 + eol] + lines[1:])


assert sha_bytes(with_port105(raw)) == SHA71
opts = {}
for k, note in NOTES.items():
    f = scratch / f"dim_port_option_{k}.csv"
    f.write_bytes(patched(note))
    new = pd.read_csv(f)
    diff = (new.fillna("") != dim.fillna(""))
    assert int(diff.values.sum()) == 1 and new.label_note[diff.label_note].tolist() == [note]
    opts[k] = {"note": note, "sha70": sha256(f), "sha71": sha_bytes(with_port105(f.read_bytes())),
               "bytes": f.stat().st_size - len(raw)}
old_line = next(x for x in raw.decode().splitlines() if x.startswith("port431,"))
new_line = next(x for x in patched(NOTES[PROPOSED]).decode().splitlines() if x.startswith("port431,"))
changed_lines = sum(1 for a, b in zip(raw.splitlines(), patched(NOTES[PROPOSED]).splitlines()) if a != b)


def pipeline_dry_run():
    """Copy the Lane E pipeline to scratch, change the note at its source (E07) and the pinned hashes, run E00."""
    proj = scratch / "project"
    skip = shutil.ignore_patterns("__pycache__")
    for d in ("scripts", "docs", "data/raw/events"):
        shutil.copytree(ROOT / d, proj / d, ignore=skip)
    for d in ("data/raw/portwatch", "data/interim", "data/clean", "reports/checkpoints"):
        (proj / d).mkdir(parents=True)
    for pat in ("data/raw/portwatch/ports_db*", "data/raw/portwatch/chokepoints_db*", "data/raw/portwatch/laneE_calls*",
                "data/interim/ports_db.csv", "data/interim/dim_port_draft.csv", "reports/checkpoints/CP1-E*"):
        for f in ROOT.glob(pat):
            shutil.copy2(f, proj / f.relative_to(ROOT))
    (proj / "data/clean/dim_port.csv").write_bytes(patched(NOTES[PROPOSED]))
    (proj / "reports/agent_log_E.md").write_text("| time | script | input | output | rows | notes |\n", encoding="utf-8")
    o = opts[PROPOSED]
    edits = [("E07_write_dim_port.py", OLD_NOTE, NOTES[PROPOSED]),
             ("E00_run_all.py", SHA70, o["sha70"]), ("E00_run_all.py", SHA71, o["sha71"]),
             ("E13_apply_cutoff.py", SHA71, o["sha71"]), ("E15_checkpoint_E2_final.py", SHA71, o["sha71"])]
    changed = []
    for name, a, b in edits:
        p = proj / "scripts" / name
        s = p.read_bytes()
        assert s.count(a.encode()) == 1, (name, a[:12])
        p.write_bytes(s.replace(a.encode(), b.encode()))
    for name in dict.fromkeys(e[0] for e in edits):
        a = (ROOT / "scripts" / name).read_text(encoding="utf-8").splitlines()
        b = (proj / "scripts" / name).read_text(encoding="utf-8").splitlines()
        changed += list(difflib.unified_diff(a, b, name, name + " (scratch)", n=0, lineterm=""))
    r = subprocess.run([sys.executable, "-X", "utf8", str(proj / "scripts" / "E00_run_all.py"), str(scratch / "rebuild")],
                       cwd=proj, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout, r.stderr, "\n".join(changed)


code, out, err, script_diff = pipeline_dry_run()
e00_lines = [x for x in out.splitlines() if x.startswith(("PASS", "FAIL"))]
n_pass = sum(x.startswith("PASS") for x in e00_lines)
if code or n_pass != len(e00_lines) or not e00_lines:
    raise SystemExit(f"STOP: scratch E00 run failed (exit {code})\n{out[-3000:]}\n{err[-3000:]}")

# who pins the current dim_port hash outside Lane E
pins = []
for p in sorted((ROOT / "scripts").glob("*.py")):
    if p.name.startswith("E"):
        continue
    for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if SHA70[:8] in line:
            pins.append((p.name, n, line.strip()[:110]))
eol_info = subprocess.run(["git", "ls-files", "--eol", "data/clean/dim_port.csv"], cwd=ROOT,
                          capture_output=True, text=True).stdout.split("\t")[0].split()

# ---------------------------------------------------------------- R-E2: dim_port completeness
EXPECTED_COLS = ["port_id", "portname_raw", "port_name_std", "country", "ISO3", "lat", "lon", "zone",
                 "inside_hormuz", "control_group", "context_only", "label_note", "dist_hormuz_km"]
db = pd.read_csv(INTERIM / "ports_db.csv").set_index("portid").loc[dim.port_id]
h = C.hormuz()
dist = np.array([round(haversine_km(h["lat"], h["lon"], a, b), 1) for a, b in zip(dim.lat, dim.lon)])
geo = [C.zone_of(a, b) for a, b in zip(dim.lat, dim.lon)]
zone_bad = [i for i, z, g in zip(dim.port_id, dim.zone, geo) if z != "Z6" and z != g]
z6_inbox = [i for i, z, g in zip(dim.port_id, dim.zone, geo) if z == "Z6" and g]
names = daily[["portid", "portname", "country", "ISO3"]].drop_duplicates()
m = dim.merge(names, left_on="port_id", right_on="portid", how="left", suffixes=("", "_daily"))
name_diff = m[(m.portname_raw != m.portname) | (m.country != m.country_daily) | (m.ISO3 != m.ISO3_daily)]
required = ["zone", "control_group", "context_only", "label_note", "dist_hormuz_km", "lat", "lon"]
labelled = dim[dim.label_note.notna()]

re2 = [
    ("13 columns present, in the approved order", list(dim.columns) == EXPECTED_COLS, ", ".join(dim.columns)),
    ("The seven R-E2 columns exist", set(required) <= set(dim.columns), ", ".join(required)),
    ("No missing values outside label_note", int(dim.drop(columns="label_note").isna().sum().sum()) == 0,
     f"label_note filled on {len(labelled)} of {len(dim)} rows, empty on {len(dim) - len(labelled)} (no note needed)"),
    ("70 rows; port_id unique", len(dim) == 70 and dim.port_id.is_unique, f"{len(dim)} rows"),
    ("zone is one of Z1..Z6", bool(dim.zone.isin([f"Z{i}" for i in range(1, 7)]).all()), str(dim.zone.value_counts().sort_index().to_dict())),
    ("inside_hormuz equals zone = Z1", bool((dim.inside_hormuz == (dim.zone == "Z1")).all()), f"{int(dim.inside_hormuz.sum())} rows True"),
    ("control_group equals zone = Z6", bool((dim.control_group == (dim.zone == "Z6")).all()), f"{int(dim.control_group.sum())} rows True"),
    ("context_only = Bandar Abbas and Gwadar, both with a note", sorted(dim[dim.context_only].port_id) == ["port107", "port431"]
     and bool(dim[dim.context_only].label_note.notna().all()), "port107, port431"),
    ("Z1..Z5 zones agree with the lat/lon boxes", not zone_bad, f"{len(zone_bad)} mismatches; Z6 controls inside a box: {len(z6_inbox)}"),
    ("lat, lon equal the PortWatch ports database", bool(np.allclose(dim.lat, db.lat, rtol=0, atol=1e-9) and np.allclose(dim.lon, db.lon, rtol=0, atol=1e-9)), "70 of 70"),
    ("dist_hormuz_km equals a fresh haversine to the Hormuz chokepoint", bool(np.allclose(dim.dist_hormuz_km, dist, rtol=0, atol=0.051)),
     f"largest difference {np.abs(dim.dist_hormuz_km - dist).max():.2f} km"),
    ("port_name_std equals portname_raw (nothing renamed)", bool((dim.port_name_std == dim.portname_raw).all()), "70 of 70"),
    ("Same port_id set as ports_daily_raw.csv", set(daily.portid) == set(dim.port_id), f"{daily.portid.nunique()} ids in {len(daily):,} rows"),
    ("portname, country, ISO3 match ports_daily_raw.csv", name_diff.empty and len(names) == 70, f"{len(name_diff)} differences"),
]

# ---------------------------------------------------------------- R-E3: dates and phase coverage
ISO = r"\d{4}-\d{2}-\d{2}"
ed = pd.to_datetime(ev.event_date, format="%Y-%m-%d", errors="coerce")
ps = pd.to_datetime(ph.start_date, format="%Y-%m-%d", errors="coerce")
pe = pd.to_datetime(ph.end_date, format="%Y-%m-%d", errors="coerce")
bad_dates = [("events_final.event_date", int((ed.isna() | ~ev.event_date.str.fullmatch(ISO)).sum()), len(ev)),
             ("crisis_phase.start_date (non-blank)", int((ps.isna() & ph.start_date.notna()).sum()), int(ph.start_date.notna().sum())),
             ("crisis_phase.end_date", int(pe.isna().sum()), len(ph))]
cal = pd.DataFrame({"date": pd.date_range(START, END)})


def cover(starts):
    """For every calendar day, the number of phases with start <= date <= end (a missing start matches nothing)."""
    return np.sum([((cal.date >= a) & (cal.date <= b)).to_numpy() for a, b in zip(starts, pe)], axis=0)


filled = ps.where(ph.phase != "Pre-war", START)
n_plain, n_fill = cover(ps), cover(filled)
open_n = np.sum([((True if pd.isna(a) else (cal.date >= a)) & (cal.date <= b)).to_numpy() for a, b in zip(ps, pe)], axis=0)


def phase_of(d):
    hit = [p for p, a, b in zip(ph.phase, filled, pe) if a <= d <= b]
    return hit[0] if len(hit) == 1 else None


days_calc = [(b - a).days + 1 for a, b in zip(filled, pe)]
gaps = [(ph.phase[i], ph.phase[i + 1], (filled[i + 1] - pe[i]).days - 1) for i in range(len(ph) - 1)]
starts = ev[ev.starts_phase.notna()]
bound_ok = len(starts) == 4 and all(
    r.confidence == "high" and r.starts_phase == r.crisis_phase
    and r.event_date == ph.set_index("phase").start_date[r.starts_phase]
    and r.event_id == ph.set_index("phase").start_event_id[r.starts_phase] for r in starts.itertuples())
phase_match = int(sum(phase_of(d) == p for d, p in zip(ed, ev.crisis_phase)))
re3 = [
    ("All dates parse as YYYY-MM-DD", all(b[1] == 0 for b in bad_dates), "; ".join(f"{c}: {n - b} of {n}" for c, b, n in bad_dates)),
    ("Calendar 2019-01-01 → 2026-11-27 has 2,888 days", len(cal) == 2888, f"{len(cal):,} days"),
    ("Every day in exactly one phase, reading the blank Pre-war start as open", bool((open_n == 1).all()),
     f"gaps {int((open_n == 0).sum())}, overlaps {int((open_n > 1).sum())}"),
    ("Every day in exactly one phase with a plain start <= date <= end join on the file as stored", bool((n_plain == 1).all()),
     f"only {int((n_plain == 1).sum()):,} days match; {int((n_plain == 0).sum()):,} days match nothing"),
    ("Same join with Pre-war start = 2019-01-01 (scratch)", bool((n_fill == 1).all()), f"{int((n_fill == 1).sum()):,} of {len(cal):,}"),
    ("Neighbouring phases touch (next start = previous end + 1)", all(g[2] == 0 for g in gaps), f"{len(gaps)} boundaries"),
    ("Last phase ends on the freeze date", pe.iloc[-1] == END, str(pe.iloc[-1].date())),
    ("Stored days equal end − start + 1", all(int(a) == b for a, b in zip(ph.days, days_calc) if pd.notna(a)),
     f"computed {days_calc}; Pre-war blank in the file"),
    ("All event dates inside the window, in order; event_id unique", bool(ed.between(START, END).all() and ed.is_monotonic_increasing and ev.event_id.is_unique),
     f"{ed.min().date()} → {ed.max().date()}"),
    ("events_final.crisis_phase equals the phase containing event_date", phase_match == len(ev), f"{phase_match} of {len(ev)}"),
    ("Phase starts match their start events, all high confidence", bool(bound_ok), ", ".join(starts.event_id)),
]

# would-be crisis_phase with the Pre-war row filled (scratch copy)
praw = PHASE.read_bytes()
OLD_PRE, NEW_PRE = b"Pre-war,,2026-02-27,,,", f"Pre-war,2019-01-01,2026-02-27,{days_calc[0]},,".encode()
assert praw.count(OLD_PRE) == 1
pf = scratch / "crisis_phase_option_A.csv"
pf.write_bytes(praw.replace(OLD_PRE, NEW_PRE))
ph_new = pd.read_csv(pf, dtype={"days": "Int64"})
sha_ph_new = sha256(pf)
assert int(ph_new.days.sum()) == len(cal)

# ---------------------------------------------------------------- charts
pngdir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
fig_n = 0


def figure(title, fig, shows, why):
    global fig_n
    fig_n += 1
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    if pngdir:
        (pngdir / f"cp2e_fig{fig_n}.png").write_bytes(b.getvalue())
    img = f'<img src="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}">'
    return f"<h3>Figure {fig_n}. {title}</h3>{img}<p>{shows}<br><i>{why}</i></p>"


def tidy(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


figs = []
# coverage heatmap: share of each month's days that get a phase
mon = cal.date.dt.to_period("M")
f, axes = plt.subplots(2, 1, figsize=(13, 6.2))
for ax, n, title in zip(axes, (n_plain, n_fill), ("As stored (blank Pre-war start), plain join",
                                                  "Option A: Pre-war start = 2019-01-01 (scratch copy)")):
    share = pd.Series(n == 1).groupby([mon.dt.year, mon.dt.month]).mean().unstack()
    ax.imshow(share.values, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    for y in range(share.shape[0]):
        for x in range(share.shape[1]):
            v = share.values[y, x]
            if not np.isnan(v):
                ax.text(x, y, f"{v:.0%}", ha="center", va="center", fontsize=7.5, color="white" if v > .5 else INK)
    ax.set_yticks(range(len(share)), share.index)
    ax.set_xticks(range(12), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_title(title, loc="left", fontsize=10)
f.tight_layout()
figs.append(figure("R-E3 effect: share of each month's days that receive a crisis phase", f,
                   f"As stored, {int((n_plain == 1).sum())} of {len(cal):,} days get a phase; filled, all {int((n_fill == 1).sum()):,} do. "
                   "Blank cells are months after the freeze date. November 2026 counts the days to 27 Nov.",
                   "Tableau Prep joins dim_date to phases by date range, so a blank start would leave the whole baseline period without a phase."))

# phase timeline
f, ax = plt.subplots(figsize=(13, 2.3))
for i, (n, a, b) in enumerate(zip(ph.phase, filled, pe)):
    w = (b - a).days + 1
    ax.barh(0, w, left=mdates.date2num(a), color=BLUE if i % 2 else "#a9c8ee", edgecolor="white", linewidth=2)
zoom = ax.inset_axes([0.0, -1.35, 1.0, .75])
for i, (n, a, b) in enumerate(zip(ph.phase, filled, pe)):
    a2 = max(a, pd.Timestamp("2026-01-01"))
    w = (b - a2).days + 1
    zoom.barh(0, w, left=mdates.date2num(a2), color=BLUE if i % 2 else "#a9c8ee", edgecolor="white", linewidth=2)
    zoom.text(mdates.date2num(a2) + w / 2, 0, f"{n}\n{days_calc[i]:,} days" if i else "Pre-war\n(cut at 1 Jan 2026)",
              ha="center", va="center", fontsize=8, color="white" if i % 2 else INK)
ax.text(mdates.date2num(START) + days_calc[0] / 2, 0, f"Pre-war, {days_calc[0]:,} days", ha="center", va="center", fontsize=9)
for a, lim in ((ax, START), (zoom, pd.Timestamp("2026-01-01"))):
    a.set_xlim(mdates.date2num(lim), mdates.date2num(END) + 1)
    a.set_yticks([])
    a.xaxis_date()
    for s in ("top", "right", "left"):
        a.spines[s].set_visible(False)
zoom.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.set_title("2019-01-01 → 2026-11-27", loc="left", fontsize=10)
zoom.set_title("2026 enlarged", loc="left", fontsize=10)
figs.append(figure("The five phases", f, "Pre-war is 2,615 days; the four crisis phases together are 273 days.",
                   "2,615 + 44 + 66 + 27 + 136 = 2,888, the full calendar."))

# events per month, one panel per type
f, axes = plt.subplots(4, 1, figsize=(13, 5.4), sharex=True, sharey=True)
months = pd.period_range("2026-01", "2026-11", freq="M")
for ax, t in zip(axes, TC):
    s = ed[ev.type == t].dt.to_period("M").value_counts().reindex(months, fill_value=0)
    ax.plot(range(len(months)), s.values, color=TC[t], lw=2, marker="o", ms=8)
    ax.set_title(f"{t} ({int((ev.type == t).sum())} events)", loc="left", fontsize=10)
    tidy(ax)
    ax.set_ylim(-.2, max(4, ev.groupby([ed.dt.to_period('M'), ev.type]).size().max()) + .3)
axes[-1].set_xticks(range(len(months)), [p.strftime("%b %Y") for p in months])
f.tight_layout()
figs.append(figure("Events per month, by type", f, "17 events, all between 28 Feb and 23 Aug 2026. None in September to November.",
                   "A month with no annotated event means none was selected, not that nothing happened."))

# numeric histograms
f, axes = plt.subplots(1, 4, figsize=(13, 2.9))
for ax, (s, t) in zip(axes, ((dim.lat, "dim_port.lat"), (dim.lon, "dim_port.lon"), (dim.dist_hormuz_km, "dim_port.dist_hormuz_km"))):
    ax.hist(s, bins=15, color=BLUE, edgecolor="white")
    ax.set_title(t, loc="left", fontsize=10)
    ax.set_ylabel("ports" if t.endswith("lat") else "")
    tidy(ax)
axes[2].set_xticks([0, 5000, 10000])
axes[3].bar(range(len(ph)), days_calc, color=[GREY] + [BLUE] * 4)
for i, v in enumerate(days_calc):
    axes[3].text(i, v, f"{v:,}", ha="center", va="bottom", fontsize=8)
axes[3].set_xticks(range(len(ph)), ph.phase, rotation=35, ha="right", fontsize=8)
axes[3].set_title("crisis_phase days (Pre-war computed)", loc="left", fontsize=10)
tidy(axes[3])
f.tight_layout()
figs.append(figure("Numeric columns", f, "Latitude, longitude and distance for the 70 ports; days per phase (grey = blank in the file).",
                   "The far tails are the 13 control ports."))

# positions and distance by zone
f, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.2), gridspec_kw={"width_ratios": [1.5, 1]})
near = dim[dim.zone != "Z6"]
a1.scatter(near.lon, near.lat, s=30, color=BLUE, edgecolors="white", linewidths=.8)
a1.scatter(h["lon"], h["lat"], marker="*", s=170, color=INK, label="Hormuz chokepoint")
g = dim[dim.port_id == "port431"].iloc[0]
a1.scatter(g.lon, g.lat, marker="D", s=70, color=RED, label="Gwadar (R-E1)")
LABEL_AT = {"Z1": (49.5, 32.3), "Z2": (58.5, 17.5), "Z3": (67.0, 27.0), "Z4": (78.5, 16.0), "Z5": (35.0, 14.0)}
for z, (x, y) in LABEL_AT.items():
    a1.text(x, y, z, ha="center", fontsize=10, color=INK)
a1.set_xlim(28, 82)
a1.set_ylim(6, 35)
a1.set_xlabel("lon")
a1.set_ylabel("lat")
a1.legend(frameon=False, fontsize=9, loc="lower left")
a1.set_title(f"The {len(near)} Z1–Z5 ports by position (the 13 Z6 controls are off this map)", loc="left", fontsize=10)
for i, z in enumerate([f"Z{k}" for k in range(1, 7)]):
    d = dim[dim.zone == z]
    a2.scatter(d.dist_hormuz_km, np.full(len(d), i), s=30, color=BLUE, edgecolors="white", linewidths=.8)
    if (d.port_id == "port431").any():
        a2.scatter(g.dist_hormuz_km, i, marker="D", s=70, color=RED)
a2.set_yticks(range(6), [f"Z{k} ({int((dim.zone == f'Z{k}').sum())})" for k in range(1, 7)])
a2.invert_yaxis()
a2.set_xscale("log")
a2.set_xlabel("dist_hormuz_km (log scale)")
a2.set_title("Distance to Hormuz by zone", loc="left", fontsize=10)
tidy(a1)
tidy(a2)
f.tight_layout()
figs.append(figure("Port positions and distances", f, "Distances recomputed from lat/lon agree with the stored column.",
                   "Confirms the columns that the distance rule in Lane A (D-06a) relies on."))

# missing data
frames = {"dim_port": dim, "events_final": ev, "crisis_phase": ph}
miss = [(t, c, d[c].isna().mean() * 100, int(d[c].isna().sum())) for t, d in frames.items() for c in d.columns if d[c].isna().any()]
f, ax = plt.subplots(figsize=(13, .32 * len(miss) + .8))
ax.barh(range(len(miss)), [x[2] for x in miss], color=BLUE)
for i, x in enumerate(miss):
    ax.text(x[2] + .8, i, f"{x[2]:.0f}% ({x[3]} row{'s' if x[3] > 1 else ''})", va="center", fontsize=8.5)
ax.set_yticks(range(len(miss)), [f"{x[0]}.{x[1]}" for x in miss], fontsize=9)
ax.invert_yaxis()
ax.set_xlim(0, 115)
ax.set_xlabel("% missing")
tidy(ax)
figs.append(figure("Missing values (only columns that have any)", f, "All other columns in the three tables are complete.",
                   "Most blanks mean 'not applicable'. The Pre-war start_date and days are the two that affect a join."))
cov = daily.groupby(["portid", daily.date.dt.to_period("M")]).date.nunique().unstack(fill_value=0)
cov = cov.reindex(dim.port_id)
mcols = pd.period_range(START, END, freq="M")
need = pd.Series(1, index=pd.date_range(START, END)).groupby(pd.date_range(START, END).to_period("M")).sum()
share = cov.reindex(columns=mcols, fill_value=0).div(need, axis=1)
f, ax = plt.subplots(figsize=(13, 8.5))
im = ax.imshow(share.values, cmap="Blues", vmin=0, vmax=1, aspect="auto", interpolation="nearest")
ax.set_yticks(range(len(dim)), [f"{r.zone} {r.portname_raw}" for r in dim.itertuples()], fontsize=6)
ax.set_xticks(range(0, len(mcols), 12), [str(p.year) for p in mcols[::12]])
f.colorbar(im, ax=ax, fraction=.02, label="share of days present")
figs.append(figure("Entity × month: dim_port ports present in ports_daily_raw.csv", f,
                   f"{share.shape[0]} ports × {share.shape[1]} months; lowest cell {share.values.min():.0%}.",
                   "Every dim_port row has daily data for the whole window, so the port join has no holes."))


# ---------------------------------------------------------------- column profile
def profile(name, d):
    rows = []
    for c in d.columns:
        s = d[c]
        v = s.dropna()
        ordered = (pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)) or c.endswith("date")
        top = v.astype(str).value_counts()
        top = "; ".join(f"{k[:60]} ({n})" for k, n in top.head(10).items()) if len(top) and top.iloc[0] > 1 else "all values distinct" if len(v) else ""
        rows.append({"table": name, "column": c, "type": str(s.dtype), "% missing": round(s.isna().mean() * 100, 1),
                     "distinct": v.nunique(), "min": v.min() if ordered and len(v) else "", "max": v.max() if ordered and len(v) else "",
                     "top-10 values (count)": top})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- page
o = opts[PROPOSED]
ex_days = cal.date.iloc[[0, 1, 365, 1826, days_calc[0] - 1]]
ex3 = table(["date", "phase now (plain join)", "phase after option A"],
            [(d.date(), "<i>none</i>", phase_of(d)) for d in ex_days])
diff_tbl = table(["", "label_note of port431 (Gwadar)"], [("old", esc(OLD_NOTE)), ("new (proposed)", esc(NOTES[PROPOSED]))])
opt_tbl = table(["option", "new text", "70-row dim_port sha256", "71-row file inside E07/E13 sha256", "size change (bytes)"],
                [(k + (" (suggested)" if k == PROPOSED else ""), esc(v["note"]), f"<code>{v['sha70']}</code>",
                  f"<code>{v['sha71']}</code>", f"{v['bytes']:+d}") for k, v in opts.items()]
                + [("D (leave as is)", esc(OLD_NOTE), f"<code>{SHA70}</code>", f"<code>{SHA71}</code>", "0")])
pin_tbl = table(["script (other lane, not edited)", "line", "text"], [(p, n, f"<code>{esc(t)}</code>") for p, n, t in pins])

rules = table(["Rule ID", "Column(s)", "Problem found (with count)", "Proposed fix", "Options", "Rows affected", "Before/after examples", "Status"], [
    ("R-E1", "dim_port.label_note",
     "1 row: Gwadar's note still says &ldquo;needs Munazza's OK&rdquo;, but Q-E-23 is approved (log rows of 3 and 5 Dec).",
     f"Replace the note; change it at its source (E07), update the pinned hashes, re-run E00_run_all.py. New sha256 <code>{o['sha70'][:16]}…</code>",
     "Text: Q-E-38. How to apply: Q-E-39.", "1 of 70",
     f"<b>old:</b> {esc(OLD_NOTE)}<br><b>new:</b> {esc(NOTES[PROPOSED])}", "PROPOSED"),
    ("R-E2", "dim_port (all 13; incl. zone, control_group, context_only, label_note, dist_hormuz_km, lat, lon)",
     f"None found. {sum(ok for _, ok, _ in re2)} of {len(re2)} checks pass; the only blanks are {len(dim) - len(labelled)} empty label_note cells (no note needed).",
     "Confirm; no change.", "No question.", "0 of 70", "No change.", "PROPOSED: confirm"),
    ("R-E3", "events_final.event_date; crisis_phase.start_date, end_date, days",
     f"All dates parse and the phases have no gap or overlap. But the Pre-war row has blank start_date and days: a plain date-range join gives no phase to {int((n_plain == 0).sum()):,} of {len(cal):,} days.",
     f"In the clean copy made in Phase 3 (C8), set Pre-war start_date = 2019-01-01 and days = {days_calc[0]}; raw file untouched.",
     "Q-E-40.", f"1 of 5 phase rows (affects {days_calc[0]:,} dates); 0 events",
     f"<b>old:</b> <code>{OLD_PRE.decode()}</code><br><b>new:</b> <code>{NEW_PRE.decode()}</code>", "PROPOSED"),
])

questions = f"""
<div class="q"><b>Q-E-38: Which new text should Gwadar's label_note have?</b> (reviewer: Fatima)<br>
Option A: &ldquo;{esc(NOTES['A'])}&rdquo; → 1 row; points to the decision, like Bandar Abbas's note points to (D-02).<br>
Option B: &ldquo;{esc(NOTES['B'])}&rdquo; → 1 row; no reference, cleanest if the note appears in a tooltip.<br>
Option C: &ldquo;{esc(NOTES['C'])}&rdquo; → 1 row; puts a group member's name and a date inside the data.<br>
Option D: leave the old text → 0 rows; the data keeps saying an approval is missing.<br>
Hashes for each are in section 4a.<br>
<i>Agent's suggestion (NOT applied): A, because it keeps the file traceable without names.</i><br>Status: <b>WAITING</b></div>
<div class="q"><b>Q-E-39: How should the Gwadar change be applied?</b> (reviewer: Fatima)<br>
Option A: change the text in E07 and update the pinned hashes in E00, E13 and E15 → 1 data row, 4 scripts; tried on a scratch copy of the pipeline ({n_pass} of {len(e00_lines)} E00 checks pass). The 71-row hash changes too.<br>
Option B: add a new patch script after E15 and change only E00's final hash and run order → 1 data row, 1 new and 1 edited script; E07 keeps writing the stale text, and re-running E15 inside the project would then stop on its hash check (read from the code, not tried).<br>
With either option the final file is the same, and the other lanes' pinned hash in section 4a must be updated by its owner.<br>
<i>Agent's suggestion (NOT applied): A, because the text is then right where it is written.</i><br>Status: <b>WAITING</b></div>
<div class="q"><b>Q-E-40: How should the blank Pre-war start be handled?</b> (reviewer: Saneha)<br>
Option A: fill it in the Phase 3 clean copy (start 2019-01-01, days {days_calc[0]}) → 1 row; raw stays read-only (CP1-G6); would-be sha256 of that copy, if nothing else changes: <code>{sha_ph_new}</code>.<br>
Option B: keep the blank and handle it in the Prep join (treat a missing start as 2019-01-01) → 0 rows changed; every later join, in Prep and in the Python reference, must remember it.<br>
Option C: change E14 and rewrite data/raw/events/crisis_phase.csv → 1 row; same bytes as A, but edits a raw file after CP1-G6 made data/raw read-only.<br>
<i>Agent's suggestion (NOT applied): A.</i><br>Status: <b>WAITING</b></div>"""

problems = [
    f"<b>Changing the note changes the file hash that others pin.</b> {len(pins)} lines in other lanes' scripts contain the current hash (table in 4a). A script that stops on a mismatch would stop after R-E1 until its owner updates it. CP1-G2 also quotes the old hash.",
    "<b>Pre-war has no start date in crisis_phase.csv</b> (R-E3). The CP1-E2 check only tested that neighbouring phases touch, so it did not show this.",
    "The dim_port hash depends on line endings: the working file is CRLF and git reports " + " ".join(eol_info[:2]) + f" (index / working copy). The approved sha256 is of the CRLF copy; the same file with LF endings hashes to <code>{sha_bytes(raw.replace(chr(13).encode() + chr(10).encode(), chr(10).encode()))}</code>. A machine that checks it out with LF would fail the hash check although the data are the same. Not tested on another machine.",
    "events_final.date_alternative is free text (several dates, or a date with a comment), not a date column. E16 and E20 have date_disagreement = no but a value there. Kept as recorded under Q-E-33 and Q-E-34.",
    "events_final.single_source has one value (no) in all 17 rows. Seven events are medium confidence; E02's two sources carry the same wire copy.",
    "C8: events_final.csv and crisis_phase.csv sit under data/raw/, which .gitignore excludes, so they are not in git until Phase 3 moves them to data/clean/.",
    "docs/03 lists fewer dim_port columns than the file has (no context_only or label_note) and still shows a placeholder for the breakdown date in the crisis_phase line. I did not edit it.",
    "The protocol's per-port time series of calls belongs to Lane A's profile of ports_daily_raw.csv. Here the time series are events per month and the port × month chart shows presence only.",
    "If R-E1 is applied, the old CP1-E2 report text and the log keep the old note and hash as history.",
]

checks = [(i + 1, a, res(b), c) for i, (a, b, c) in enumerate([("R-E2 · " + x, y, z) for x, y, z in re2]
                                                            + [("R-E3 · " + x, y, z) for x, y, z in re3])]
n_expected_fail = sum(1 for _, ok, _ in re3 if not ok)
unchanged = all(sha256(p) == s for p, s in before_hashes.items())
checks.append((len(checks) + 1, "Input files unchanged by this script", res(unchanged), "dim_port, events_final, crisis_phase, ports_daily_raw"))
fails = [c for c in checks if "bad" in c[2]]
assert unchanged and all(ok for _, ok, _ in re2) and [c[1] for c in fails] == [
    "R-E3 · Every day in exactly one phase with a plain start <= date <= end join on the file as stored"], fails

key = [("dim_port rows × columns", f"{len(dim)} × {dim.shape[1]}", "70 × 13", res(dim.shape == (70, 13))),
       ("events_final rows × columns", f"{len(ev)} × {ev.shape[1]}", "17 events", res(len(ev) == 17)),
       ("crisis_phase rows × columns", f"{len(ph)} × {ph.shape[1]}", "5 phases", res(len(ph) == 5)),
       ("Duplicate keys (port_id / event_id / phase)", f"{int(dim.port_id.duplicated().sum())} / {int(ev.event_id.duplicated().sum())} / {int(ph.phase.duplicated().sum())}", "0 / 0 / 0", "-"),
       ("Days with a phase, blank start read as open", f"{int((open_n == 1).sum()):,}", "2,888", res(bool((open_n == 1).all()))),
       ("Days with a phase, plain join on file as stored", f"{int((n_plain == 1).sum()):,}", "2,888", res(False)),
       ("Rows dropped / values changed in the project", "0 / 0", "0 / 0", res(unchanged)),
       ("dim_port sha256 now", f"<code>{SHA70}</code>", "approved", res(True)),
       ("dim_port sha256 if R-E1 option A", f"<code>{o['sha70']}</code>", "new", "scratch only")]

head_tail = "".join(f"<h3>{n}: {'all rows' if len(d) <= 20 else 'first 10 rows'}</h3>{tbl(d if len(d) <= 20 else d.head(10))}"
                    + (f"<h3>{n}: last 10 rows</h3>{tbl(d.tail(10))}" if len(d) > 20 else "") for n, d in frames.items())
prof = pd.concat([profile(n, d) for n, d in frames.items()])
files = [("reports/checkpoints/CP2-E-profile.html", "-", "(this file)"),
         (SCRIPT, "-", sha256(ROOT / SCRIPT)[:12]),
         ("reports/agent_log_E.md", "+1 line", "-")]

template = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
head = template.split("</style>", 1)[0]
style = head[head.index("<style>"):] + " table.t code{word-break:break-all}</style>"
body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CP2-E-profile · E · Checkpoint</title>{style}</head><body>
<h1>CP2-E-profile · Port list, events and crisis phases: profile and proposed rules</h1>
<p class="meta">Lane E · Agent Claude Sonnet 5.5 · Generated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC · Script: <code>E16</code> · Reviewers: Fatima (ports), Saneha (events)</p>
<div class="stop">⏸ STOPPED: waiting for approval. Part 1 is profiling only: no rule has been applied and nothing in data/ has changed.</div>
<h2>1. What I did (≤ 5 bullets)</h2><ul>
<li>Profiled dim_port.csv, events_final.csv and crisis_phase.csv.</li>
<li>R-E1: built each Gwadar wording on a scratch copy and computed its sha256; re-ran the whole Lane E pipeline on a patched scratch copy ({n_pass} of {len(e00_lines)} checks pass).</li>
<li>R-E2: checked all 13 dim_port columns against the ports database, the zone boxes and ports_daily_raw.csv (read only).</li>
<li>R-E3: parsed all dates and tested phase coverage for each of the 2,888 days.</li></ul>
<h2>2. Numbers at a glance</h2>{table(["Item", "Value", "Expected", "Status"], key)}
<h2>3. Integrity checks</h2><p>The one FAIL is a finding (R-E3, Q-E-40), not a script error.</p>{table(["#", "Check", "Result", "Details"], checks)}
<h2>4. Proposed rules (nothing applied)</h2>{rules}
<h3>4a. R-E1: Gwadar note</h3>{diff_tbl}
<p>Full row, old:<br><code>{esc(old_line)}</code><br>Full row, new:<br><code>{esc(new_line)}</code><br>Lines that differ in the scratch copy: {changed_lines}. All other cells are identical.</p>
<p>Current sha256: <code>{SHA70}</code><br><b>New sha256 with the proposed text (option A): <code>{o['sha70']}</code></b></p>{opt_tbl}
<p>Scratch run of the patched pipeline (Q-E-39 option A). E00's fixed label still reads 2d69a302…; in the scratch copy the value it tests is the new hash:</p><pre>{esc(chr(10).join(e00_lines))}</pre>
<details><summary>Script lines changed in the scratch copy</summary><pre>{esc(script_diff)}</pre></details>
<p>Pins of the current hash outside Lane E:</p>{pin_tbl}
<h3>4b. R-E2: dim_port columns</h3>{tbl(profile("dim_port", dim)[["column", "type", "% missing", "distinct", "min", "max"]])}
<p>Rows with a label_note:</p>{tbl(labelled[["port_id", "portname_raw", "zone", "label_note"]])}
<h3>4c. R-E3: phases, now and with option A</h3><p>Now:</p>{tbl(ph)}<p>Scratch copy with option A:</p>{tbl(ph_new)}
<p>5 example dates:</p>{ex3}
<p>Events against phases:</p>{tbl(ev[["event_id", "event_date", "type", "confidence", "crisis_phase", "starts_phase"]])}
<h2>5. Pictures</h2>{"".join(figs)}
<h2>6. Data samples</h2>{head_tail}
<h3>Column profile</h3>{tbl(prof)}
<h2>7. For PDF extraction only: source vs extracted</h2><p>None.</p>
<h2>8. Problems / surprises</h2><ul>{"".join(f"<li>{p}</li>" for p in problems)}</ul>
<h2>9. Open questions (decisions needed)</h2>{questions}
<h2>10. What I will do after approval</h2><ol>
<li>Log the answers in docs/05_decisions_log.md.</li>
<li>Apply only the approved options (R-E1 in Phase 2; the Q-E-40 option when its step comes), re-run E00_run_all.py and report old and new sha256.</li>
<li>Tell the owners of the pinned hash that it has changed.</li></ol>
<h2>11. Files written</h2>{table(["Path", "Rows", "sha256 (first 12)"], files)}
</body></html>"""
OUT.write_text(body, encoding="utf-8")
log(SCRIPT, "dim_port.csv, events_final.csv, crisis_phase.csv, ports_daily_raw.csv (read only)",
    "reports/checkpoints/CP2-E-profile.html", f"{len(dim)} ports; {len(ev)} events; {len(ph)} phases",
    f"CP2 profile; no rule applied; R-E1 option A would give sha256 {o['sha70'][:12]} (scratch E00 {n_pass}/{len(e00_lines)}); "
    f"plain phase join covers {int((n_plain == 1).sum())} of {len(cal)} days; Q-E-38..40 WAITING")
print("ok scratch:", scratch)
for k, v in opts.items():
    print(k, v["sha70"], v["sha71"])
print("E00", n_pass, len(e00_lines), "plain", int((n_plain == 1).sum()), "open", int((open_n == 1).sum()))
print("pins", pins)
print("eol", eol_info, "| ph_new", sha_ph_new)
print("checks", len(checks), "fails", [c[1] for c in fails])
