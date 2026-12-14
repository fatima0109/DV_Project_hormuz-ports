"""X01 - Task 5 EDA for design v2 (docs/06_design_v2_chokepoint_shocks.md).

Reads project data (read only) and writes:
  reports/eda/figs/*.png
  reports/eda/EDA_overview.html
  reports/eda/EDA_member1_rerouting.html
  reports/eda/EDA_member2_exposure.html
  reports/eda/EDA_member3_mechanics.html
  reports/eda/eda_findings.csv

Rerunnable: python scripts/X01_eda_v2.py
This is analysis, not cleaning: raw files get light parsing in memory only (marked "RAW PARSE").
"""
from __future__ import annotations

import csv
import html
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "eda"
FIGS = OUT / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

SHOCK = pd.Timestamp("2026-02-28")
FREEZE = pd.Timestamp("2026-11-27")
BASE_START = pd.Timestamp("2025-02-28")  # 12 months before the shock

# categorical slots in fixed order (colour follows the entity)
BLUE, ORANGE, AQUA, YELLOW, VIOLET, RED = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2", "#ec4647"
GREY, INK, MUTED, GRID = "#b5b5b5", "#191919", "#666666", "#e6e6e6"
CHOKES = ["Strait of Hormuz", "Bab el-Mandeb Strait", "Suez Canal", "Cape of Good Hope"]
CCOL = dict(zip(CHOKES, [BLUE, ORANGE, AQUA, VIOLET]))
ZONES = {
    "Z1": "Z1 inside Gulf",
    "Z2": "Z2 Gulf of Oman / Arabian coast",
    "Z3": "Z3 Pakistan",
    "Z4": "Z4 India west",
    "Z5": "Z5 Red Sea / Aden",
    "Z6": "Z6 control hubs",
}
PHASES = ["Pre-war", "Shock", "Blockade", "MoU window", "Renewed conflict"]
AIS_NOTE = ("AIS-based counts: Hormuz days after 28 Feb 2026 are flagged low_confidence "
            "(jamming, spoofing, dark ships); a low count is not proof of zero movement.")

plt.rcParams.update({
    "font.size": 10, "font.family": ["Segoe UI", "DejaVu Sans"],
    "axes.edgecolor": GREY, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.titlesize": 11, "axes.titlecolor": INK, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.dpi": 100, "savefig.dpi": 120, "legend.frameon": False,
})


# --------------------------------------------------------------------------- load
def rd(rel, **kw):
    return pd.read_csv(ROOT / rel, low_memory=False, **kw)


PATHS = {
    "chokepoints_clean": "data/clean/chokepoints_clean.csv",
    "dim_port_typed": "data/clean/dim_port_typed.csv",
    "events_typed": "data/clean/events_typed.csv",
    "crisis_phase_typed": "data/clean/crisis_phase_typed.csv",
    "port_day_master_ref": "data/interim/M/p3_reference/port_day_master_ref.csv",
    "chokepoint_day_ref": "data/interim/M/p3_reference/chokepoint_day_ref.csv",
    "brent_filled": "data/interim/B/p2_reference/brent_filled.csv",
    "ports_db": "data/interim/ports_db.csv",
    "disruptions_raw": "data/raw/portwatch/disruptions_raw.csv",
    "disruption_ports_raw": "data/raw/portwatch/disruption_ports_raw.csv",
    "climate_scenarios_raw": "data/raw/portwatch/climate_scenarios_raw.csv",
    "straits_oil_raw": "data/raw/straits_live/oil.csv",
    "straits_events_raw": "data/raw/straits_live/events.csv",
}
T = {k: rd(v) for k, v in PATHS.items()}
with open(ROOT / "data/raw/portwatch/chokepoints_db_page_1.json", encoding="utf-8") as fh:
    T["chokepoints_db_json"] = pd.DataFrame([f["attributes"] for f in json.load(fh)["features"]])
PATHS["chokepoints_db_json"] = "data/raw/portwatch/chokepoints_db_page_1.json"

ch = T["chokepoint_day_ref"].copy()
ch["date"] = pd.to_datetime(ch["date"])
ch = ch.sort_values(["choke_name", "date"])
assert len(ch) == len(T["chokepoints_clean"]), "reference and Prep chokepoint rows differ"
assert ch["n_total"].sum() == T["chokepoints_clean"]["n_total"].sum()

pdm = T["port_day_master_ref"].copy()
pdm["date"] = pd.to_datetime(pdm["date"])
pdm = pdm.sort_values(["port_id", "date"])

dim = T["dim_port_typed"]
ports = T["ports_db"].copy()
events = T["events_typed"].copy()
events["event_date"] = pd.to_datetime(events["event_date"])
phases = T["crisis_phase_typed"].copy()
for c in ("start_date", "end_date"):
    phases[c] = pd.to_datetime(phases[c])


# --------------------------------------------------------------------------- helpers
FINDINGS: list[dict] = []
PAGES: dict[str, list[dict]] = {"m1": [], "m2": [], "m3": []}
VIEW = {"m1": "Chokepoint Rerouting Monitor", "m2": "Port and Pakistan Exposure",
        "m3": "Commodity and Disruption Mechanics"}


def save(fig, name):
    fig.savefig(FIGS / f"{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return f"figs/{name}.png"


def section(page, vid, title, intro=""):
    s = {"vid": vid, "title": title, "intro": intro, "blocks": []}
    PAGES[page].append(s)
    return s


def figure(sec, fig, name, caption):
    path = save(fig, name)
    sec["blocks"].append(("fig", path, caption))
    return path


def table(sec, df, caption, fmt="{:,.2f}"):
    sec["blocks"].append(("table", df_html(df, fmt), caption))


def df_html(df, fmt="{:,.2f}"):
    return df.to_html(index=False, border=0, na_rep="-", float_format=lambda v: fmt.format(v))


def finding(page, sec, text, number, fig, caveat, key=False):
    fid = f"F{len(FINDINGS) + 1:02d}"
    row = dict(finding_id=fid, view=VIEW[page], visual=sec["vid"], finding=text, number=number,
               figure_file=fig, caveat=caveat, key=key)
    FINDINGS.append(row)
    sec["blocks"].append(("finding", row, ""))


def shade_phases(ax, label=False):
    cols = {"Shock": "#fde3d5", "Blockade": "#f7eecf", "MoU window": "#d9f2ea", "Renewed conflict": "#fbe0e0"}
    for _, r in phases.iterrows():
        if r.phase in cols:
            ax.axvspan(r.start_date, r.end_date + pd.Timedelta(days=1), color=cols[r.phase], lw=0, zorder=0)
            if label:
                ax.text(r.start_date, 1.01, r.phase.replace(" conflict", "").replace(" window", ""), transform=ax.get_xaxis_transform(),
                        fontsize=8, color=MUTED, rotation=0)
    ax.axvline(SHOCK, color=INK, lw=0.8, ls="--")


def period(d):
    if d >= SHOCK:
        return "after"
    return "base12m" if d >= BASE_START else "older"


def squarify(values, x, y, w, h):
    """Squarified treemap layout; values must be positive and sorted descending."""
    values = [v * (w * h) / sum(values) for v in values]
    rects = []

    def worst(row, side):
        s = sum(row)
        return max(max(side * side * v / (s * s), s * s / (side * side * v)) for v in row)

    row = []
    rest = list(values)
    while rest:
        side = min(w, h)
        if not row or worst(row + [rest[0]], side) <= worst(row, side):
            row.append(rest.pop(0))
            if rest:
                continue
        s = sum(row)
        if w >= h:
            rw, cy = s / h, y
            for v in row:
                rects.append((x, cy, rw, v / rw))
                cy += v / rw
            x, w = x + rw, w - rw
        else:
            rh, cx = s / w, x
            for v in row:
                rects.append((cx, y, v / rh, rh))
                cx += v / rh
            y, h = y + rh, h - rh
        row = []
    return rects


def spearman(a, b):
    """Rank correlation without scipy."""
    return a.rank().corr(b.rank())


def world_background(ax):
    ax.scatter(ports.lon, ports.lat, s=2, color="#d4d4d4", zorder=1)
    ax.set_xlim(-180, 180)
    ax.set_ylim(-55, 72)
    ax.set_aspect(1.15)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(False)


def pct(a, b):
    return (a / b - 1) * 100


# =========================================================================== MEMBER 1
ch["period"] = ch.date.map(period)
pm = ch.groupby(["choke_name", "period"])[["n_total", "n_tanker", "n_cargo", "capacity"]].mean()
delta = pd.DataFrame({
    "chokepoint": CHOKES,
    "mean 2019 to 27 Feb 2025": [pm.loc[(c, "older"), "n_total"] for c in CHOKES],
    "mean 12 months before": [pm.loc[(c, "base12m"), "n_total"] for c in CHOKES],
    "mean after 28 Feb 2026": [pm.loc[(c, "after"), "n_total"] for c in CHOKES],
})
delta["delta ships/day"] = delta["mean after 28 Feb 2026"] - delta["mean 12 months before"]
delta["delta %"] = pct(delta["mean after 28 Feb 2026"], delta["mean 12 months before"])
D = delta.set_index("chokepoint")

octo = ch[ch.date.between("2026-10-01", "2026-10-31")].groupby("choke_name").n_total.mean()
octo25 = ch[ch.date.between("2026-10-01", "2026-10-25")].groupby("choke_name").n_total.mean()
OCT = pd.DataFrame({"chokepoint": CHOKES,
                    "1-25 Oct 2026 (ours)": [octo25[c] for c in CHOKES],
                    "full Oct 2026 (ours)": [octo[c] for c in CHOKES],
                    "design doc quote": [3.5, 28.1, 43.2, 86.7]})
horm = ch[ch.choke_name == "Strait of Hormuz"].set_index("date")
peak_day, peak_val = horm.n_total.idxmax(), int(horm.n_total.max())

# ---- 1.1 map
s11 = section("m1", "1.1", "Map of chokepoint corridors, sized by transit change",
              "Data: chokepoints database (28 locations, RAW PARSE of the JSON) and daily transits (4 chokepoints). "
              "Only the four project chokepoints have daily counts here; the other 24 are drawn as grey crosses.")
cdb = T["chokepoints_db_json"]
fig, ax = plt.subplots(figsize=(11, 5.2))
world_background(ax)
ax.scatter(cdb.lon, cdb.lat, marker="x", s=22, color=MUTED, zorder=2, label="other chokepoints (no daily data here)")
off = {"Strait of Hormuz": (8, 6), "Bab el-Mandeb Strait": (-2, -16), "Suez Canal": (-78, 4),
       "Cape of Good Hope": (10, -6)}
for cname in CHOKES:
    r = cdb[cdb.portid == ch[ch.choke_name == cname].choke_id.iloc[0]].iloc[0]
    d = D.loc[cname, "delta ships/day"]
    ax.scatter(r.lon, r.lat, s=60 + abs(d) * 14, color=RED if d < 0 else BLUE, alpha=0.65,
               edgecolor="white", lw=1.5, zorder=3)
    ax.annotate(f"{cname}\n{d:+.1f}/day ({round(D.loc[cname, 'delta %']) + 0:+d}%)", (r.lon, r.lat), xytext=off[cname],
                textcoords="offset points", fontsize=9, color=INK, zorder=4)
ax.set_title("Change in mean daily transits: after 28 Feb 2026 vs the 12 months before (red = fall, blue = rise)")
ax.legend(loc="lower left", fontsize=8)
f11 = figure(s11, fig, "m1_11_map", "Circle area follows the size of the change. Background dots: PortWatch ports.")
table(s11, delta, "Mean transits per day by period (after = 28 Feb to 27 Nov 2026).", "{:,.1f}")
finding("m1", s11,
        f"Hormuz lost {-D.loc['Strait of Hormuz', 'delta %']:.0f}% of daily transits after 28 Feb 2026 compared "
        f"with the 12 months before.",
        f"{D.loc['Strait of Hormuz', 'mean 12 months before']:.1f} -> "
        f"{D.loc['Strait of Hormuz', 'mean after 28 Feb 2026']:.1f} ships/day", f11, AIS_NOTE, key=True)
finding("m1", s11,
        "The other three corridors barely moved after 28 Feb 2026: Hormuz traffic did not visibly reappear "
        "at the Cape, Suez or Bab el-Mandeb.",
        "; ".join(f"{c}: {D.loc[c, 'delta ships/day']:+.1f}/day" for c in CHOKES[1:]), f11,
        "Total counts only; Gulf cargo has no sea route around Hormuz, and trips could change without "
        "changing daily totals. Do not claim 'absorption' of Hormuz traffic.", key=True)

# ---- 1.2 time series
s12 = section("m1", "1.2", "Daily transits with 7-day mean",
              "Small multiples (one panel per chokepoint, shared dates). Shading = crisis phases; dashed line = 28 Feb 2026.")
fig, axes = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
for ax, cname in zip(axes, CHOKES):
    s = ch[ch.choke_name == cname].set_index("date").n_total
    shade_phases(ax)
    ax.plot(s.index, s, color=CCOL[cname], lw=0.5, alpha=0.3)
    ax.plot(s.index, s.rolling(7).mean(), color=CCOL[cname], lw=1.4)
    ax.set_title(cname)
    ax.set_ylabel("ships/day")
    ax.set_ylim(0)
f12 = figure(s12, fig, "m1_12_series", "Faint line = daily count, strong line = 7-day mean, 2019-01-01 to 2026-11-27.")

fig, axes = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
for ax, cname in zip(axes, CHOKES):
    s = ch[ch.choke_name == cname].set_index("date").n_total.rolling(7).mean()["2025-10-01":]
    shade_phases(ax, label=(cname == CHOKES[0]))
    ax.plot(s.index, s, color=CCOL[cname], lw=1.8)
    ax.set_title(cname, pad=14)
    ax.set_ylabel("7-day mean")
    ax.set_ylim(0)
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
f12z = figure(s12, fig, "m1_12_zoom", "Zoom on October 2025 onward with phase names.")

phase_tab = ch.groupby(["choke_name", "crisis_phase"]).n_total.mean().unstack()[PHASES].loc[CHOKES]
table(s12, phase_tab.reset_index().rename(columns={"choke_name": "chokepoint"}),
      "Mean transits per day by crisis phase.", "{:,.1f}")
table(s12, OCT, "October 2026 averages recomputed from our own PortWatch file (design doc values shown only to compare).")

finding("m1", s12,
        "October 2026 averages recomputed from our own file: the Cape carries many times more ships than Hormuz.",
        "1-25 Oct: " + "; ".join(f"{c} {octo25[c]:.1f}" for c in CHOKES)
        + f"; Cape/Hormuz = {octo25['Cape of Good Hope'] / octo25['Strait of Hormuz']:.0f}x", f12,
        f"Matches the design quote except Hormuz ({octo25['Strait of Hormuz']:.2f} rounds to "
        f"{octo25['Strait of Hormuz']:.1f}, quote says 3.5). Full-October Hormuz mean is "
        f"{octo['Strait of Hormuz']:.1f}. " + AIS_NOTE, key=True)
finding("m1", s12,
        f"The highest Hormuz day in our 2019-2026 series is {peak_val} transits on {peak_day:%d %B %Y}.",
        f"{peak_val} on {peak_day:%Y-%m-%d}", f12, "Single day, not a typical level.")
yr = ch.groupby(["year", "choke_name"]).n_total.mean().unstack()
finding("m1", s12,
        "The big Cape rise and Suez / Bab el-Mandeb fall happened in 2024 (Red Sea crisis), two years before "
        "the Hormuz shock.",
        "; ".join(f"{c}: {yr.loc[2023, c]:.0f} (2023) -> {yr.loc[2024, c]:.0f} (2024)" for c in CHOKES[1:]), f12,
        "Timing matches the PortWatch 'Red Sea tensions' disruption (Dec 2023); timing alone is not proof of cause.",
        key=True)
recov = horm.n_total["2026-06-18":"2026-07-14"].mean()
renew = horm.n_total["2026-07-15":].mean()
finding("m1", s12,
        "Hormuz partly recovered only in the MoU window, then fell back in the renewed-conflict phase.",
        f"MoU window {recov:.1f}/day vs Shock {phase_tab.loc['Strait of Hormuz', 'Shock']:.1f} and renewed "
        f"conflict {renew:.1f}", f12z, AIS_NOTE + " Rerouting has not 'stabilised back' as of 27 Nov 2026.")

# distributions and relationships between chokepoints
fig, axes = plt.subplots(2, 4, figsize=(13, 5.6))
for j, cname in enumerate(CHOKES):
    s = ch[ch.choke_name == cname]
    bins = np.arange(0, s.n_total.max() + 6, 5)
    for i, (lab, m) in enumerate([("before 28 Feb 2026", s.date < SHOCK), ("after", s.date >= SHOCK)]):
        ax = axes[i, j]
        ax.hist(s[m].n_total, bins=bins, color=CCOL[cname], edgecolor="white")
        ax.axvline(s[m].n_total.median(), color=INK, lw=1)
        ax.set_title(f"{cname.replace(' Strait', '')}: {lab}", fontsize=9)
axes[0, 0].set_ylabel("days")
axes[1, 0].set_ylabel("days")
axes[1, 1].set_xlabel("transits per day (black line = median)")
fig.tight_layout()
figure(s12, fig, "m1_12_hist", "Distribution of daily transits, before and after (same x bins per chokepoint).")

wide = ch.pivot(index="date", columns="choke_name", values="n_total")[CHOKES]
corr = wide.corr()
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1, 1.2]})
ax = axes[0]
ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
short = ["Hormuz", "Bab el-M.", "Suez", "Cape"]
ax.set_xticks(range(4), short)
ax.set_yticks(range(4), short)
for i in range(4):
    for j in range(4):
        v = corr.iloc[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", color="white" if abs(v) > 0.6 else INK)
ax.set_title("Pearson r of daily totals, 2019-2026")
ax.grid(False)
ax = axes[1]
for lab, m, col in [("to Nov 2023", wide.index < "2023-12-01", GREY),
                    ("Dec 2023 to 27 Feb 2026", (wide.index >= "2023-12-01") & (wide.index < SHOCK), ORANGE),
                    ("after 28 Feb 2026", wide.index >= SHOCK, BLUE)]:
    ax.scatter(wide[m]["Bab el-Mandeb Strait"], wide[m]["Cape of Good Hope"], s=6, alpha=0.5, color=col, label=lab)
ax.set_xlabel("Bab el-Mandeb transits/day")
ax.set_ylabel("Cape of Good Hope transits/day")
ax.set_title("Cape vs Bab el-Mandeb, by period")
ax.legend(fontsize=8, markerscale=2)
f12c = figure(s12, fig, "m1_12_corr", "Relationship between chokepoints.")
finding("m1", s12,
        "Cape and Bab el-Mandeb move in opposite directions, the signature of Red Sea rerouting; Suez and "
        "Bab el-Mandeb move together.",
        f"r(Cape, Bab) = {corr.loc['Cape of Good Hope', 'Bab el-Mandeb Strait']:.2f}; "
        f"r(Suez, Bab) = {corr.loc['Suez Canal', 'Bab el-Mandeb Strait']:.2f}", f12c,
        "Correlation of levels is driven by the 2024 step change; it is not a causal estimate.")

# ---- 1.3 mix
s13 = section("m1", "1.3", "Tanker vs cargo mix, before and after",
              "Before = 12 months before 28 Feb 2026; after = 28 Feb to 27 Nov 2026.")
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
x = np.arange(4)
for ax, col, title in [(axes[0], "n", "Mean ships per day"), (axes[1], "share", "Share of ships (%)")]:
    for k, (per, lab) in enumerate([("base12m", "before"), ("after", "after")]):
        tk = np.array([pm.loc[(c, per), "n_tanker"] for c in CHOKES])
        cg = np.array([pm.loc[(c, per), "n_cargo"] for c in CHOKES])
        if col == "share":
            tot = tk + cg
            tk, cg = tk / tot * 100, cg / tot * 100
        pos = x - 0.2 + k * 0.4
        ax.bar(pos, tk, 0.36, color=ORANGE, edgecolor="white", lw=1.5, label="tanker" if k == 0 else None)
        ax.bar(pos, cg, 0.36, bottom=tk, color=BLUE, edgecolor="white", lw=1.5, label="cargo" if k == 0 else None)
        for p, a, b in zip(pos, tk, cg):
            ax.text(p, a + b + 1, lab, ha="center", fontsize=8, color=MUTED)
    ax.set_xticks(x, short)
    ax.set_title(title)
axes[0].legend(fontsize=8)
f13 = figure(s13, fig, "m1_13_mix", "Left bar of each pair = before, right = after.")
cls = ["n_tanker", "n_container", "n_dry_bulk", "n_general_cargo", "n_roro"]
h_cls = ch[ch.choke_name == "Strait of Hormuz"].groupby("period")[cls].mean().loc[["base12m", "after"]]
ct = pd.DataFrame({"vessel class": [c[2:].replace("_", " ") for c in cls],
                   "before": h_cls.loc["base12m"].values, "after": h_cls.loc["after"].values})
ct["change %"] = pct(ct.after, ct.before)
table(s13, ct, "Hormuz by vessel class, mean ships per day.", "{:,.1f}")
share = lambda c, p: pm.loc[(c, p), "n_tanker"] / pm.loc[(c, p), "n_total"] * 100
finding("m1", s13,
        "At Hormuz tankers fell harder than cargo ships, so the mix of what still passes flipped to mostly cargo.",
        f"tanker share {share('Strait of Hormuz', 'base12m'):.0f}% -> {share('Strait of Hormuz', 'after'):.0f}%",
        f13, AIS_NOTE + " Tankers going dark could bias the share.", key=True)
finding("m1", s13, "The Cape's tanker share rose slightly after the shock while its total stayed flat.",
        f"{share('Cape of Good Hope', 'base12m'):.1f}% -> {share('Cape of Good Hope', 'after'):.1f}%", f13,
        "Small change; check against seasonal variation before using it as an insight.")
hw = ch[ch.choke_name == "Strait of Hormuz"][cls + ["n_total", "capacity"]]
cm = hw.corr()
fig, ax = plt.subplots(figsize=(6.2, 5))
ax.imshow(cm, cmap="RdBu_r", vmin=-1, vmax=1)
labs = [c.replace("n_", "") for c in cm.columns]
ax.set_xticks(range(len(labs)), labs, rotation=45, ha="right")
ax.set_yticks(range(len(labs)), labs)
for i in range(len(labs)):
    for j in range(len(labs)):
        ax.text(j, i, f"{cm.iloc[i, j]:.2f}", ha="center", va="center", fontsize=8,
                color="white" if abs(cm.iloc[i, j]) > 0.6 else INK)
ax.grid(False)
ax.set_title("Hormuz: correlation of daily numeric variables")
figure(s13, fig, "m1_13_corr", "All 2,888 days. The shock drives most classes down together, which raises every r.")

# ---- 1.4 boxplot
s14 = section("m1", "1.4", "Daily Hormuz transits: 2025 regime vs 2026 regime",
              "2025 regime = calendar 2025. 2026 regime = 28 Feb to 27 Nov 2026. 1 Jan to 27 Feb 2026 shown separately.")
groups = [("Calendar 2025", horm.n_total["2025-01-01":"2025-12-31"]),
          ("1 Jan - 27 Feb 2026", horm.n_total["2026-01-01":"2026-02-27"]),
          ("28 Feb - 27 Nov 2026", horm.n_total["2026-02-28":])]
fig, ax = plt.subplots(figsize=(8, 4.8))
bp = ax.boxplot([g for _, g in groups], tick_labels=[n for n, _ in groups], patch_artist=True, widths=0.5,
                medianprops={"color": INK}, flierprops={"markersize": 3})
for box in bp["boxes"]:
    box.set(facecolor="#bcd6f5", edgecolor=BLUE)
ax.set_ylabel("transits per day")
ax.set_title("Hormuz daily transits by regime")
f14 = figure(s14, fig, "m1_14_box", "Box = middle 50%, line = median, dots = outliers.")
stats = pd.DataFrame([{"regime": n, "days": len(g), "min": g.min(), "p25": g.quantile(.25), "median": g.median(),
                       "p75": g.quantile(.75), "max": g.max(), "mean": g.mean()} for n, g in groups])
table(s14, stats, "Summary statistics.", "{:,.1f}")
a25, a26 = groups[0][1], groups[2][1]
above = int((a26 >= a25.min()).sum())
finding("m1", s14,
        "The 2025 and post-shock distributions of Hormuz transits hardly overlap.",
        f"median {a25.median():.0f} (2025) vs {a26.median():.0f} (after); {above} of {len(a26)} post-shock days "
        f"reach the 2025 minimum of {a25.min():.0f}", f14, AIS_NOTE, key=True)
finding("m1", s14, "Post-shock days are right-skewed: most days are very low, with a burst in the MoU window.",
        f"mean {a26.mean():.1f} vs median {a26.median():.0f}, max {a26.max():.0f}", f14,
        "Use the median (and a box plot), not the mean alone, in the dashboard.")

# =========================================================================== MEMBER 2
# ---- 2.1
s21 = section("m2", "2.1", "Maritime import and export shares",
              "Data: ports database (2,071 ports). Important: the two share fields add up to 100 inside each country, "
              "so they are each PORT's share of its country's maritime trade, not a country's dependence on the sea.")
sums = ports.groupby("ISO3")[["share_country_maritime_import", "share_country_maritime_export"]].sum()
imp, exp = "share_country_maritime_import", "share_country_maritime_export"
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
for ax, col, lab in [(axes[0], imp, "import share (%)"), (axes[1], exp, "export share (%)")]:
    ax.hist(ports[col], bins=np.arange(0, 102, 2), color=BLUE, edgecolor="white")
    ax.set_yscale("log")
    ax.set_title(f"Port {lab}")
    ax.set_ylabel("ports (log scale)")
figure(s21, fig, "m2_21_hist", "Very skewed: most ports carry a tiny share; a few single-port countries sit at 100%.")
pk = ports[ports.ISO3 == "PAK"]
fig, ax = plt.subplots(figsize=(8, 6))
ax.scatter(ports[imp], ports[exp], s=10, color=GREY, alpha=0.5, label="all ports")
for _, r in pk.iterrows():
    ax.scatter(r[imp], r[exp], s=80, color=ORANGE, edgecolor="white", lw=1.5, zorder=3)
    ax.annotate(f"{r.portname} ({r[imp]:.0f} / {r[exp]:.0f})", (r[imp], r[exp]), xytext=(7, 4),
                textcoords="offset points", fontsize=9)
ax.plot([0, 100], [0, 100], color=MUTED, lw=0.8, ls=":")
ax.set_xlabel("share of country's maritime imports (%)")
ax.set_ylabel("share of country's maritime exports (%)")
r_ie = ports[[imp, exp]].corr().iloc[0, 1]
ax.set_title(f"Import vs export share per port (Pearson r = {r_ie:.2f}); Pakistan in orange")
f21 = figure(s21, fig, "m2_21_scatter", "Dotted line: equal import and export share.")
conc = ports.groupby(["ISO3", "country"]).agg(ports=("portid", "size"), top_import=(imp, "max"),
                                              top_export=(exp, "max")).reset_index()
top2 = ports.groupby("ISO3")[imp].apply(lambda s: s.nlargest(2).sum())
conc["top2_import"] = conc.ISO3.map(top2)
region = ["PAK", "IND", "ARE", "SAU", "OMN", "IRN", "QAT", "KWT", "IRQ", "BGD", "LKA"]
rc = conc[conc.ISO3.isin(region)].sort_values("top2_import", ascending=False)
table(s21, rc[["country", "ports", "top_import", "top_export", "top2_import"]].rename(columns={
    "top_import": "largest port, import %", "top_export": "largest port, export %",
    "top2_import": "two largest ports, import %"}), "Concentration of maritime trade in few ports, region.", "{:,.1f}")
khi = pk[pk.portid == "port543"].iloc[0]
pqa = pk[pk.portid == "port775"].iloc[0]
gwd = pk[pk.portid == "port431"].iloc[0]
finding("m2", s21,
        "Pakistan's seaborne trade sits almost entirely in two neighbouring ports, Karachi and Port Qasim.",
        f"imports {khi[imp] + pqa[imp]:.1f}%, exports {khi[exp] + pqa[exp]:.1f}% (Karachi {khi[imp]:.0f}/"
        f"{khi[exp]:.0f}, Qasim {pqa[imp]:.0f}/{pqa[exp]:.0f}; Gwadar {gwd[imp]:.2f}/{gwd[exp]:.2f})", f21,
        "PortWatch AIS-based estimate of shares; Gwadar is context only.", key=True)
finding("m2", s21,
        "The two 'share_country_maritime' fields are port shares within a country (they sum to 100 per country), "
        "so visual 2.1 must be titled that way, not 'country dependence on maritime trade'.",
        f"{len(sums)} countries: sums between {sums.min().min():.2f} and {sums.max().max():.2f}", f21,
        "Design wording correction for the group; country-level dependence is not in our data.", key=True)

# ---- 2.2
s22 = section("m2", "2.2", "Treemap of dominant industries",
              "Data: ports database industry_top1/2/3 (HS sections) and the 70 project ports joined by zone. "
              "Fields are rankings (top 1, 2, 3), not values, so box size = number of ports.")
ind = ports.industry_top1.fillna("not reported").value_counts()
fig, ax = plt.subplots(figsize=(11, 5.6))
rects = squarify(list(ind.values), 0, 0, 100, 56)
blues = plt.cm.Blues(np.linspace(0.85, 0.2, len(ind)))
for (x0, y0, w, h), name, n, col in zip(rects, ind.index, ind.values, blues):
    col = GREY if name == "not reported" else col
    ax.add_patch(plt.Rectangle((x0, y0), w, h, facecolor=col, edgecolor="white", lw=2))
    if w > 9 and h > 4:
        dark = name != "not reported" and sum(col[:3]) < 1.8
        ax.text(x0 + 0.8, y0 + h - 0.8, f"{name}\n{n} ports", va="top", fontsize=8.5,
                color="white" if dark else INK)
ax.set_xlim(0, 100)
ax.set_ylim(0, 56)
ax.axis("off")
ax.set_title("Top industry (industry_top1) of all 2,071 ports")
f22 = figure(s22, fig, "m2_22_treemap", "Smallest categories are unlabelled; see the table.")
table(s22, ind.rename_axis("industry_top1").reset_index(name="ports"), "Counts.", "{:,.0f}")
pj = dim[["port_id", "zone"]].merge(ports[["portid", "industry_top1", "industry_top2", "industry_top3"]],
                                    left_on="port_id", right_on="portid", how="left")
long = pj.melt(id_vars=["zone"], value_vars=["industry_top1", "industry_top2", "industry_top3"],
               value_name="industry").dropna(subset=["industry"])
hm = long.pivot_table(index="industry", columns="zone", values="variable", aggfunc="count", fill_value=0)
hm = hm.loc[hm.sum(axis=1).sort_values(ascending=False).index]
fig, ax = plt.subplots(figsize=(9, 5.6))
share_hm = hm / pj.groupby("zone").size() * 100
ax.imshow(share_hm.values, cmap="Blues", vmin=0, vmax=100, aspect="auto")
ax.set_xticks(range(len(share_hm.columns)), [ZONES[z].replace(" / ", "/\n").replace("Z2 Gulf of Oman", "Z2 Gulf of Oman\n")
                                            for z in share_hm.columns], rotation=35, ha="right", fontsize=8)
ax.set_yticks(range(len(share_hm.index)), share_hm.index, fontsize=8)
for i in range(share_hm.shape[0]):
    for j in range(share_hm.shape[1]):
        v = share_hm.iat[i, j]
        if v:
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8, color="white" if v > 55 else INK)
ax.grid(False)
ax.set_title("% of ports in a zone that list the industry in their top 3")
f22h = figure(s22, fig, "m2_22_zone", "Corridor link: zones group the 70 project ports around Hormuz and the Red Sea.")
mp = (ports.industry_top1 == "Mineral Products").sum()
finding("m2", s22, "'Mineral Products' (which includes fuels) is the top industry for most ports that report one.",
        f"{mp} of {int(ports.industry_top1.notna().sum())} reporting ports ({mp / ports.industry_top1.notna().sum():.0%});"
        f" {int(ports.industry_top1.isna().sum())} of 2,071 not reported", f22,
        "Industry ranks are PortWatch estimates; one third of ports have none (show 'not reported').")
finding("m2", s22, "Karachi and Port Qasim both list Mineral Products first and Vegetable Products second.",
        f"Karachi: {khi.industry_top1}, {khi.industry_top2}, {khi.industry_top3}; Qasim: {pqa.industry_top1}, "
        f"{pqa.industry_top2}, {pqa.industry_top3}", f22h,
        "Rank only; no tonnage or value behind it.")

# ---- 2.3
s23 = section("m2", "2.3", "Vessel-class profiles and daily port calls",
              "Data: ports database vessel counts, and daily port calls for 70 project ports.")
VC = ["vessel_count_tanker", "vessel_count_container", "vessel_count_dry_bulk", "vessel_count_general_cargo",
      "vessel_count_RoRo"]
VCN = ["tanker", "container", "dry bulk", "general cargo", "RoRo"]
sel = ["port543", "port775", "port431", "port744", "port988", "port746", "port362", "port777", "port776"]
pr = ports.set_index("portid").loc[sel]
sh = pr[VC].div(pr[VC].sum(axis=1), axis=0) * 100
fig, ax = plt.subplots(figsize=(11, 4.8))
left = np.zeros(len(pr))
for col, name, colr in zip(VC, VCN, [ORANGE, BLUE, AQUA, YELLOW, VIOLET]):
    ax.barh(range(len(pr)), sh[col], left=left, color=colr, edgecolor="white", lw=1.5, label=name)
    left += sh[col].values
ax.set_yticks(range(len(pr)), [f"{n.split(' (')[0]}  (n={int(t):,})" for n, t in zip(pr.portname, pr.vessel_count_total)])
ax.invert_yaxis()
ax.set_xlabel("share of vessels (%)")
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.45, -0.13), fontsize=9)
ax.set_title("Vessel-class mix: Pakistan ports and regional hubs")
f23 = figure(s23, fig, "m2_23_profiles", "n = vessel_count_total in the ports database. Gwadar's bar rests on 9 vessels.")
table(s23, pr[["portname", "vessel_count_total"] + VC].rename(columns=dict(zip(VC, VCN))), "Raw counts.", "{:,.0f}")
finding("m2", s23, "Karachi is mainly a container port; Port Qasim carries relatively more dry bulk.",
        f"container share Karachi {sh.loc['port543', VC[1]]:.0f}% vs Qasim {sh.loc['port775', VC[1]]:.0f}%; dry bulk "
        f"{sh.loc['port543', VC[2]]:.0f}% vs {sh.loc['port775', VC[2]]:.0f}%", f23,
        "Ports-database counts, a static profile, not the crisis period.")
finding("m2", s23, "Gwadar has almost no recorded traffic, so it can only be context.",
        f"{int(gwd.vessel_count_total)} vessels in the ports database vs {int(khi.vessel_count_total):,} at Karachi",
        f23, "Raw counts only (decision Q-E-23); no percentages or growth rates for Gwadar.")
fig, axes = plt.subplots(3, 1, figsize=(11, 7), sharex=True)
for ax, pid, colr in zip(axes, ["port543", "port775", "port431"], [BLUE, ORANGE, AQUA]):
    s = pdm[pdm.port_id == pid].set_index("date").portcalls
    name = dim.set_index("port_id").port_name_std[pid]
    shade_phases(ax)
    if pid == "port431":
        ax.vlines(s.index, 0, s, color=colr, lw=1)
        ax.set_title(f"{name}: raw daily calls (context only)")
    else:
        ax.plot(s.index, s.rolling(7).mean(), color=colr, lw=1.4)
        ax.set_title(f"{name}: 7-day mean of port calls")
    ax.set_xlim(pd.Timestamp("2024-01-01"), FREEZE)
    ax.set_ylim(0)
f23t = figure(s23, fig, "m2_23_pk_series", "2024 onward. Shading = crisis phases.")
monthly = pdm[pdm.port_id.isin(["port543", "port775"])].groupby(["port_name_std", "year_month"]).portcalls.mean()
mm = lambda n, a, b: monthly.loc[n].loc[a:b].mean()
both = pdm[pdm.port_id.isin(["port543", "port775"])].copy()
both["period"] = both.date.map(period)
bm = both.groupby(["port_name_std", "period"]).portcalls.mean()
chg_txt = "; ".join(
    f"{n}: {bm.loc[n, 'base12m']:.1f} -> {bm.loc[n, 'after']:.1f}/day ({pct(bm.loc[n, 'after'], bm.loc[n, 'base12m']):+.0f}%)"
    for n in ["Karachi", "Muhammad Bin Qasim"])
older_txt = "; ".join(f"{n} {pct(bm.loc[n, 'after'], bm.loc[n, 'older']):+.0f}%" for n in ["Karachi", "Muhammad Bin Qasim"])
finding("m2", s23, "Karachi and Port Qasim received more ship calls after the Hormuz shock, not fewer.",
        chg_txt, f23t,
        f"Against the longer 2019 - Feb 2025 mean the rise is smaller ({older_txt}). AIS counts; no causal claim.",
        key=True)
finding("m2", s23, "The Pakistani rise starts about two months after the shock (May 2026), not on 28 February.",
        f"Karachi calls/day: Mar-Apr 2026 {mm('Karachi', '2026-03', '2026-04'):.1f}, May-Nov 2026 "
        f"{mm('Karachi', '2026-05', '2026-11'):.1f}", f23t,
        "Timing coincides with the blockade phase; transhipment is a hypothesis to test, not shown by these counts.",
        key=True)

# all ports: change and geography
pdm["period"] = pdm.date.map(period)
pc = pdm.groupby(["port_id", "period"]).portcalls.mean().unstack()
pc = dim.set_index("port_id").join(pc)
pc["change_pct"] = pct(pc.after, pc.base12m)
pcu = pc[~pc.context_only].copy()
lc_share = pdm[pdm.date >= SHOCK].groupby("zone").low_confidence.mean() * 100

fig, ax = plt.subplots(figsize=(11, 6.2))
bg = ports[ports.lon.between(25, 90) & ports.lat.between(0, 35)]
ax.scatter(bg.lon, bg.lat, s=4, color="#d4d4d4")
reg = pcu[pcu.lon.between(25, 90) & pcu.lat.between(0, 35)]
sc = ax.scatter(reg.lon, reg.lat, c=reg.change_pct.clip(-100, 100), cmap="RdBu", vmin=-100, vmax=100,
                s=25 + reg.base12m * 14, edgecolor=MUTED, lw=0.6)
for pid, lab, off_ in [("port543", "Karachi", (-30, 12)), ("port775", "Qasim", (-10, -18)), ("port744", "Jebel Ali", (-58, -4)),
                       ("port746", "Salalah", (6, -8)), ("port518", "Jeddah", (6, -8)), ("port777", "Mundra", (4, 12))]:
    r = pc.loc[pid]
    ax.annotate(lab, (r.lon, r.lat), xytext=off_, textcoords="offset points", fontsize=9)
fig.colorbar(sc, ax=ax, shrink=0.8, label="change in calls/day, % (clipped at +-100)")
ax.set_aspect(1.1)
ax.grid(False)
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")
ax.set_title("Port calls after 28 Feb 2026 vs 12 months before (size = earlier calls/day)")
f23m = figure(s23, fig, "m2_23_map", "Red = fall, blue = rise. Region only; context-only ports left out.")

order = list(ZONES)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
ax = axes[0]
ax.boxplot([pcu[pcu.zone == z].change_pct.clip(upper=150) for z in order], tick_labels=order,
           medianprops={"color": ORANGE, "lw": 2})
ax.axhline(0, color=INK, lw=0.8)
ax.set_title("Change in port calls by zone")
ax.set_ylabel("% change (values above 150 clipped)")
ax = axes[1]
for lab, m, col in [("inside Hormuz", pcu.inside_hormuz, ORANGE), ("outside", ~pcu.inside_hormuz, BLUE)]:
    ax.scatter(pcu[m].dist_hormuz_km, pcu[m].change_pct.clip(upper=150), color=col, s=30, label=lab)
rho = spearman(pcu.dist_hormuz_km, pcu.change_pct)
ax.axhline(0, color=INK, lw=0.8)
ax.set_xlabel("distance to Hormuz (km)")
ax.set_title(f"Change vs distance (Spearman rho = {rho:.2f})")
ax.legend(fontsize=8)
f23z = figure(s23, fig, "m2_23_zone", "One point / observation per port. " + "; ".join(f"{k} = {v[3:]}" for k, v in ZONES.items()))
zt = pcu.groupby("zone").agg(ports=("change_pct", "size"), median_change=("change_pct", "median"),
                             before=("base12m", "sum"), after=("after", "sum")).reset_index()
zt["total_change"] = pct(zt.after, zt.before)
zt["low_conf_days_pct"] = zt.zone.map(lc_share)
zt["zone"] = zt.zone.map(ZONES)
table(s23, zt.rename(columns={"median_change": "median port change %", "before": "calls/day before",
                              "after": "calls/day after", "total_change": "zone total change %",
                              "low_conf_days_pct": "% of post-shock port-days low_confidence"}),
      "Zone comparison.", "{:,.1f}")
Z = pcu.groupby("zone").change_pct.median()
zsum = pcu.groupby("zone")[["base12m", "after"]].sum()
ztot = pct(zsum.after, zsum.base12m)
finding("m2", s23, "Ports inside the Gulf lost the most calls after 28 Feb 2026.",
        f"Z1 total {ztot['Z1']:+.0f}%, median port {Z['Z1']:+.0f}%; Jebel Ali {pc.loc['port744', 'change_pct']:+.0f}%",
        f23z, f"{lc_share['Z1']:.0f}% of post-shock Z1 port-days are low_confidence: size of fall is uncertain.",
        key=True)
finding("m2", s23, "Pakistan and west-India ports gained calls while Red Sea and control hubs changed little.",
        f"zone totals: Z3 {ztot['Z3']:+.0f}%, Z4 {ztot['Z4']:+.0f}%, Z5 {ztot['Z5']:+.0f}%, Z6 {ztot['Z6']:+.0f}%",
        f23m, "Zone totals; Z3 = Karachi and Port Qasim (Gwadar excluded). Port calls are not cargo volume.", key=True)

# ---- 2.4 climate
s24 = section("m2", "2.4", "Climate risk: annual asset damage vs downtime days",
              "Data: climate scenarios (RAW PARSE: filtered to 'All hazards total', measure pivoted to two columns, "
              "damage in USD million). Units are never summed across measures.")
cl = T["climate_scenarios_raw"]
tot = cl[cl.hazard == "All hazards total"].pivot_table(index=["portid", "portname", "ISO3", "lat", "lon", "scenario"],
                                                        columns="measure", values="value").reset_index()
tot["damage_musd"] = tot["Physical asset damages"] / 1e6
tot["downtime_days"] = tot["Port downtime"]
pres = tot[tot.scenario == "Present"].dropna(subset=["damage_musd", "downtime_days"])
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
for ax, col, lab, colr in [(axes[0], "damage_musd", "damage, USD million per year", BLUE),
                           (axes[1], "downtime_days", "downtime, days per year", ORANGE)]:
    v = pres[col][pres[col] > 0]
    ax.hist(v, bins=np.logspace(np.log10(max(v.min(), 1e-4)), np.log10(v.max()), 40), color=colr, edgecolor="white")
    ax.set_xscale("log")
    ax.set_title(f"Present scenario: {lab} (log x)")
    ax.set_ylabel("ports")
figure(s24, fig, "m2_24_hist", "Both measures are strongly right-skewed, so log axes are needed.")
rho_c = spearman(pres.damage_musd, pres.downtime_days)
fig, ax = plt.subplots(figsize=(9, 6))
pp = pres[(pres.damage_musd > 0) & (pres.downtime_days > 0)]
ax.scatter(pp.damage_musd, pp.downtime_days, s=10, color=GREY, alpha=0.6, label="all modelled ports")
for pid, colr, lab, off_ in [("port543", ORANGE, "Karachi", (8, 6)), ("port775", BLUE, "Port Qasim", (8, -10))]:
    r = pp[pp.portid == pid].iloc[0]
    ax.scatter(r.damage_musd, r.downtime_days, s=90, color=colr, edgecolor="white", lw=1.5, zorder=3, label=lab)
    ax.annotate(lab, (r.damage_musd, r.downtime_days), xytext=off_, textcoords="offset points")
ax.axvline(pp.damage_musd.median(), color=MUTED, ls=":")
ax.axhline(pp.downtime_days.median(), color=MUTED, ls=":")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("asset damage, USD million per year (log)")
ax.set_ylabel("downtime, days per year (log)")
ax.set_title(f"Present climate risk (Spearman rho = {rho_c:.2f}; dotted = medians)")
ax.legend(fontsize=8)
f24 = figure(s24, fig, "m2_24_scatter", f"{len(pp):,} ports with both values above zero. Gwadar is not in the climate data.")
scen = ["Present", "RCP2.6", "RCP4.5", "RCP8.5"]
pkc = tot[tot.portid.isin(["port543", "port775"])]
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
for ax, col, lab in [(axes[0], "damage_musd", "USD million per year"), (axes[1], "downtime_days", "days per year")]:
    for k, (pid, colr, name) in enumerate([("port543", ORANGE, "Karachi"), ("port775", BLUE, "Port Qasim")]):
        v = pkc[pkc.portid == pid].set_index("scenario").loc[scen, col]
        bars = ax.bar(np.arange(4) - 0.2 + 0.4 * k, v, 0.36, color=colr, label=name)
        ax.bar_label(bars, fmt="%.1f", fontsize=8)
    ax.set_xticks(range(4), scen)
    ax.set_title(f"All hazards: {lab}")
axes[0].legend(fontsize=8)
f24s = figure(s24, fig, "m2_24_scenarios", "Four scenarios for the two Pakistani ports.")
hz = cl[cl.portid.isin(["port543", "port775"]) & (cl.scenario == "Present") & (cl.hazard != "All hazards total")]
hzt = hz.pivot_table(index=["hazard", "measure"], columns="portid", values="value").reset_index()
hzt.loc[hzt.measure == "Physical asset damages", ["port543", "port775"]] /= 1e6
hzt["measure"] = hzt.measure.map({"Physical asset damages": "damage (USD m/yr)", "Port downtime": "downtime (days/yr)"})
table(s24, hzt.rename(columns={"port543": "Karachi", "port775": "Port Qasim"}),
      "Present scenario by hazard. A missing row means the hazard is not modelled (not zero).", "{:,.3f}")
fig, ax = plt.subplots(figsize=(11, 5.2))
world_background(ax)
m = ax.scatter(pp.lon, pp.lat, c=np.log10(pp.downtime_days), cmap="Blues", s=10, zorder=2)
cb = fig.colorbar(m, ax=ax, shrink=0.8, label="log10 downtime days/year")
for pid in ["port543"]:
    r = pp[pp.portid == pid].iloc[0]
    ax.scatter(r.lon, r.lat, s=90, facecolor="none", edgecolor=ORANGE, lw=2, zorder=3)
    ax.annotate("Karachi / Qasim", (r.lon, r.lat), xytext=(-30, -18), textcoords="offset points")
ax.set_title("Geography of modelled port downtime (Present)")
figure(s24, fig, "m2_24_map", "Darker = more downtime days per year.")
rank_d = {p: (pres.damage_musd < pres.set_index("portid").damage_musd[p]).mean() * 100 for p in ["port543", "port775"]}
rank_t = {p: (pres.downtime_days < pres.set_index("portid").downtime_days[p]).mean() * 100 for p in ["port543", "port775"]}
pv = pkc.set_index(["portid", "scenario"])
finding("m2", s24, "Port Qasim carries the larger present-day expected asset damage; Karachi the longer downtime.",
        f"damage USD {pv.loc[('port775', 'Present'), 'damage_musd']:.1f}m vs {pv.loc[('port543', 'Present'), 'damage_musd']:.1f}m "
        f"per year; downtime {pv.loc[('port543', 'Present'), 'downtime_days']:.2f} vs "
        f"{pv.loc[('port775', 'Present'), 'downtime_days']:.2f} days; damage percentile Qasim {rank_d['port775']:.0f}, "
        f"Karachi {rank_d['port543']:.0f}; downtime percentile Karachi {rank_t['port543']:.0f}", f24,
        "Modelled expected annual values, not observed losses. Climate file spells it 'Muhamamad Bin Qasim' "
        "(join on port id).")
finding("m2", s24, "Under the highest-emissions scenario (RCP8.5) Karachi's expected downtime and damage rise sharply.",
        f"downtime {pv.loc[('port543', 'Present'), 'downtime_days']:.2f} -> {pv.loc[('port543', 'RCP8.5'), 'downtime_days']:.2f} "
        f"days/yr; damage {pv.loc[('port543', 'Present'), 'damage_musd']:.1f} -> {pv.loc[('port543', 'RCP8.5'), 'damage_musd']:.1f} USD m/yr",
        f24s, "Damage also rises under RCP2.6 and RCP4.5, but downtime jumps only under RCP8.5. Model output with no "
        "time stamp or uncertainty range in this file.", key=True)

# =========================================================================== MEMBER 3
# ---- 3.1
s31 = section("m3", "3.1", "Hormuz transits against Brent and WTI",
              "FRED Brent (spot, filled on non-trading days) is the main series. straits.live oil is a RAW PARSE: "
              "daily close = last snapshot per UTC day; brent_basis derived from brent_symbol. "
              "Drawn as stacked panels with one scale each: a dual axis can make any two lines look related.")
oil = T["straits_oil_raw"].copy()
oil["ts"] = pd.to_datetime(oil.timestamp_iso, utc=True)
oil = oil.sort_values("ts")
oil["day"] = oil.ts.dt.tz_localize(None).dt.normalize()
close = oil.groupby("day").tail(1).set_index("day")
close["brent_basis"] = np.where(close.brent_symbol.notna(), "futures (contract)", "unlabelled")
br = T["brent_filled"].copy()
br["date"] = pd.to_datetime(br.date)
br = br.set_index("date")
fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
shade_phases(axes[0], label=True)
axes[0].plot(horm.index, horm.n_total.rolling(7).mean(), color=BLUE, lw=1.6)
axes[0].set_title("Hormuz transits per day (7-day mean)", pad=14)
axes[0].set_ylim(0)
shade_phases(axes[1])
axes[1].plot(br.index, br.brent_usd, color=ORANGE, lw=1.6, label="Brent spot (FRED)")
w = close.wti_usd[:FREEZE]
axes[1].plot(w.index, w, color=AQUA, lw=1.4, label="WTI (straits.live daily close)")
for basis, ls, col in [("futures (contract)", "-", VIOLET), ("unlabelled", ":", GREY)]:
    s = close.brent_usd.where(close.brent_basis == basis)[:FREEZE]
    axes[1].plot(s.index, s, color=col, lw=1.2, ls=ls, label=f"Brent straits.live, {basis}")
axes[1].set_title("Oil price, USD per barrel")
axes[1].legend(fontsize=8, ncol=2)
axes[1].set_xlim(pd.Timestamp("2025-09-01"), FREEZE)
axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
f31 = figure(s31, fig, "m3_31_timeline", "September 2025 to the 27 Nov 2026 freeze date.")
fig, ax = plt.subplots(figsize=(11, 3.2))
ax.plot(br.index, br.brent_usd, color=ORANGE, lw=1.2)
ax.axvline(SHOCK, color=INK, ls="--", lw=0.8)
ax.set_title("Brent spot, 2019-2026 (long-run context)")
figure(s31, fig, "m3_31_brent_long", "The 2026 level is not unique in the long series; 2022 was also high.")

h = ch[ch.choke_name == "Strait of Hormuz"].copy()
after = h[(h.date >= SHOCK) & (~h.brent_imputed)]
allt = h[~h.brent_imputed]
r_all = allt.n_total.corr(allt.brent_usd)
r_after = after.n_total.corr(after.brent_usd)
r_diff = after.n_total.diff().corr(after.brent_usd.diff())
wk = h.set_index("date")[["n_total", "brent_usd"]].resample("W").mean()["2026-03-01":"2026-11-27"]
lags = pd.Series({k: wk.n_total.diff().corr(wk.brent_usd.diff().shift(-k)) for k in range(0, 5)})
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
for ph, col in zip(PHASES, [GREY, ORANGE, YELLOW, AQUA, RED]):
    s = allt[allt.crisis_phase == ph]
    axes[0].scatter(s.n_total, s.brent_usd, s=8, color=col, label=ph, alpha=0.6)
axes[0].set_xlabel("Hormuz transits/day")
axes[0].set_ylabel("Brent USD")
axes[0].set_title(f"Levels (r all = {r_all:.2f}, after = {r_after:.2f})")
axes[0].legend(fontsize=7, markerscale=2)
axes[1].scatter(after.n_total.diff(), after.brent_usd.diff(), s=10, color=BLUE)
axes[1].set_xlabel("change in transits")
axes[1].set_ylabel("change in Brent")
axes[1].set_title(f"Day-to-day changes after shock (r = {r_diff:.2f})")
axes[2].bar(lags.index, lags.values, color=BLUE)
axes[2].axhline(0, color=INK, lw=0.8)
axes[2].set_ylim(-1, 1)
axes[2].set_xlabel("Brent change lags transits by (weeks)")
axes[2].set_title("Weekly changes: lag correlation")
fig.tight_layout()
f31s = figure(s31, fig, "m3_31_scatter", "Trading days only (imputed weekend prices left out of the first two panels).")
bp_ = h.groupby("crisis_phase").agg(transits=("n_total", "mean"), brent=("brent_usd", "mean")).loc[PHASES]
pre30 = br.brent_usd["2026-01-28":"2026-02-27"].mean()
table(s31, bp_.reset_index().rename(columns={"crisis_phase": "phase", "transits": "Hormuz transits/day",
                                             "brent": "Brent USD (mean)"}), "Phase means.", "{:,.1f}")
pk_day = br.brent_usd[SHOCK:].idxmax()
finding("m3", s31, "Brent stepped up sharply when Hormuz traffic collapsed.",
        f"30 days before: USD {pre30:.0f}; Shock phase mean USD {bp_.loc['Shock', 'brent']:.0f}; peak USD "
        f"{br.brent_usd[pk_day]:.2f} on {pk_day:%d %b %Y}", f31,
        "Same-time movement during a war; strikes, blockade and the IEA stock release also moved prices.", key=True)
finding("m3", s31, "In the MoU window, when Hormuz partly reopened, Brent fell back to about its pre-war level.",
        f"MoU window: {bp_.loc['MoU window', 'transits']:.0f} transits/day, Brent USD {bp_.loc['MoU window', 'brent']:.0f} "
        f"(vs {bp_.loc['Blockade', 'brent']:.0f} in the Blockade, {bp_.loc['Renewed conflict', 'brent']:.0f} after)",
        f31, "Four crisis phases only; news about talks can move price before ships move.", key=True)
finding("m3", s31, "There is no day-to-day pass-through: daily changes in transits do not predict daily price changes.",
        f"r(daily changes) = {r_diff:.2f}; r(levels after shock) = {r_after:.2f}; weekly lag r between "
        f"{lags.min():.2f} and {lags.max():.2f}", f31s,
        "Show the link by phase, not as a daily elasticity. Correlation is not causation.", key=True)
both_p = close[["brent_usd", "brent_basis"]].join(br.brent_usd.rename("fred"), how="inner")
both_p = both_p[br.brent_imputed.reindex(both_p.index) == False]  # noqa: E712
gap = (both_p.brent_usd - both_p.fred).groupby(both_p.brent_basis).agg(["mean", "std", "count"])
table(s31, gap.reset_index(), "straits.live minus FRED Brent on shared trading days, USD, by derived basis.")
finding("m3", s31, "straits.live Brent differs from FRED spot, so the two price bases must not be joined in one line.",
        "; ".join(f"{i}: mean gap {r['mean']:+.1f} (sd {r['std']:.1f}, n={int(r['count'])})" for i, r in gap.iterrows()),
        f31, f"straits.live starts 5 May 2026; {int(T['straits_oil_raw'].brent_symbol.isna().sum()):,} rows have no symbol.")

# ---- 3.2
dis = T["disruptions_raw"].copy()  # RAW PARSE
dis["start"] = pd.to_datetime(dis.fromdate, unit="ms")
dis["end"] = pd.to_datetime(dis.todate, unit="ms")
dis["ongoing"] = dis.end.isna()
dis["duration"] = (dis.end.fillna(FREEZE) - dis.start).dt.total_seconds() / 86400
GRP = {"EQ": "Earthquake (EQ)", "TC": "Tropical cyclone (TC)", "FL": "Flood (FL)", "OT": "Geopolitical / other (OT)"}
dis["group"] = dis.eventtype.map(GRP).fillna("Other natural (DR/WF/VO)")
gorder = ["Tropical cyclone (TC)", "Earthquake (EQ)", "Flood (FL)", "Other natural (DR/WF/VO)", "Geopolitical / other (OT)"]
s32 = section("m3", "3.2", "Disruption duration by type",
              "RAW PARSE: epoch-ms dates converted; open events measured to the 27 Nov 2026 freeze and flagged ongoing; "
              "DR/WF/VO grouped as Other natural.")
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1, 1.3]})
axes[0].hist(dis.duration, bins=[0, 1, 3, 7, 14, 30, 60, 120, 365, 1100], color=BLUE, edgecolor="white")
axes[0].set_xscale("symlog", linthresh=1)
axes[0].set_xticks([0, 1, 7, 30, 120, 365, 1000], ["0", "1", "7", "30", "120", "365", "1000"])
axes[0].set_title("All 132 events (days, uneven bins)")
axes[0].set_ylabel("events")
ax = axes[1]
ax.boxplot([dis[dis.group == g].duration for g in gorder], orientation="horizontal",
           tick_labels=[f"{g}  n={int((dis.group == g).sum())}" for g in gorder], medianprops={"color": ORANGE, "lw": 2})
rng = np.random.default_rng(366)
for i, g in enumerate(gorder, 1):
    v = dis[dis.group == g]
    yy = i + rng.uniform(-0.15, 0.15, len(v))
    ax.scatter(v.duration, yy, s=12, color=np.where(v.ongoing, RED, BLUE), alpha=0.7, zorder=3)
ax.set_xscale("symlog", linthresh=1)
ax.set_xticks([0, 1, 7, 30, 120, 365, 1000], ["0", "1", "7", "30", "120", "365", "1000"])
ax.invert_yaxis()
ax.set_xlabel("duration, days (symlog); red = ongoing")
ax.set_title("Duration by type")
fig.tight_layout()
f32 = figure(s32, fig, "m3_32_duration", "Each dot is one event.")
dt = dis.groupby("group").duration.agg(["count", "median", "mean", "min", "max"]).loc[gorder].reset_index()
table(s32, dt, "Duration in days.", "{:,.1f}")
med = dis.groupby("group").duration.median()
finding("m3", s32, "Natural disruptions are usually short; geopolitical ones last far longer.",
        f"median days: TC {med['Tropical cyclone (TC)']:.1f}, FL {med['Flood (FL)']:.1f}, other natural "
        f"{med['Other natural (DR/WF/VO)']:.0f}, geopolitical/other {med['Geopolitical / other (OT)']:.0f}; "
        f"overall median {dis.duration.median():.1f}, max {dis.duration.max():,.0f}", f32,
        "Only 5 OT events, 2 still ongoing (their duration is a lower bound).", key=True)
finding("m3", s32, "All earthquake rows have a duration of zero days, so earthquake duration is not measured here.",
        f"{int((dis[dis.eventtype == 'EQ'].duration == 0).sum())} of {int((dis.eventtype == 'EQ').sum())} EQ events have "
        f"fromdate = todate", f32, "A recording convention, not instant recovery. Label this on visual 3.2.", key=True)
hz26 = dis[dis.eventid == 10000004].iloc[0]
finding("m3", s32, "The Hormuz disruption is still open and already far longer than a typical disruption.",
        f"HORMUZ-26 from {hz26.start:%d %b %Y}: {hz26.duration:.0f} days to the freeze date vs median "
        f"{dis.duration.median():.1f}", f32, "PortWatch dates it 1 Mar 2026; our events table starts the war 28 Feb.")


# ---- 3.3
def parse_pop(s):
    m = re.match(r"\s*([\d.]+)\s*(million|thousand)?", str(s))
    if not m:
        return np.nan
    return float(m.group(1)) * {"million": 1e6, "thousand": 1e3, None: 1}[m.group(2)]


dis["population"] = dis.affectedpopulation.map(parse_pop)
s33 = section("m3", "3.3", "Affected ports vs affected population",
              "RAW PARSE: population text such as '1.9 million in Category 1 or higher' converted to a number; "
              "missing stays missing. Dots are coloured by event type and the one ORANGE alert is ringed.")
q = dis.dropna(subset=["population"])
rho_p = spearman(q.population, q.n_affectedports)
fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), gridspec_kw={"width_ratios": [1, 1, 1.5]})
axes[0].hist(dis.n_affectedports, bins=range(0, 39), color=BLUE, edgecolor="white")
axes[0].set_title("Affected ports per event")
axes[0].set_ylabel("events")
axes[1].hist(q.population, bins=np.logspace(np.log10(q.population.min()), np.log10(q.population.max()), 20),
             color=ORANGE, edgecolor="white")
axes[1].set_xscale("log")
axes[1].set_title(f"Population (n={len(q)}, log x)")
ax = axes[2]
for g, col in zip(gorder, [BLUE, ORANGE, AQUA, YELLOW, VIOLET]):
    v = q[q.group == g]
    if len(v):
        ax.scatter(v.population, v.n_affectedports, s=26, color=col, label=g, alpha=0.8,
                   marker="o")
o = q[q.alertlevel == "ORANGE"]
ax.scatter(o.population, o.n_affectedports, s=110, facecolor="none", edgecolor=INK, label="ORANGE alert (all others RED)")
ax.set_xscale("log")
ax.set_xlabel("affected population (log)")
ax.set_ylabel("affected ports")
ax.set_title(f"Ports vs population (Spearman rho = {rho_p:.2f})")
ax.legend(fontsize=7)
fig.tight_layout()
f33 = figure(s33, fig, "m3_33_scatter", f"Only {len(q)} of 132 events report a population.")
dports = T["disruption_ports_raw"]
fig, ax = plt.subplots(figsize=(11, 5.2))
world_background(ax)
for g, col in zip(gorder, [BLUE, ORANGE, AQUA, YELLOW, VIOLET]):
    v = dis[dis.group == g]
    ax.scatter(v.long, v.lat, s=18 + v.n_affectedports * 8, color=col, alpha=0.65, edgecolor="white", label=g, zorder=2)
ax.scatter(ports[ports.ISO3 == "PAK"].lon, ports[ports.ISO3 == "PAK"].lat, marker="*", s=120, color=INK,
           label="Pakistani ports", zorder=3)
ax.legend(fontsize=7, loc="lower left")
ax.set_title("Where disruptions happened (size = affected ports)")
f33m = figure(s33, fig, "m3_33_map", "Event coordinates from the disruptions table.")
topc = dports.country.fillna("not reported").value_counts().head(10)
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(topc.index[::-1], topc.values[::-1], color=BLUE)
ax.set_title("Event-port links by port country (top 10 of 490 rows)")
figure(s33, fig, "m3_33_countries", "From the one-row-per-event-and-port file.")
exploded = int(dis.affectedports.dropna().str.split(";").map(len).sum())
n_pk = int((dports.country == "Pakistan").sum())
finding("m3", s33, "Events that hit more people tend to hit more ports (a moderate to strong rank relationship).",
        f"Spearman rho = {rho_p:.2f} on {len(q)} events; median {dis.n_affectedports.median():.0f} ports, max "
        f"{dis.n_affectedports.max()}, {int((dis.n_affectedports == 0).sum())} events with none", f33,
        f"{int(dis.affectedpopulation.isna().sum())} events have no population (not imputed). The events that report one "
        f"are {', '.join(f'{k}: {v}' for k, v in q.eventtype.value_counts().items())}, so this describes those types only.")
finding("m3", s33, "Alert level cannot work as a colour channel: all events but one are RED.",
        f"{int((dis.alertlevel == 'RED').sum())} RED, {int((dis.alertlevel == 'ORANGE').sum())} ORANGE", f33,
        "Event type is no better on this scatter, because only cyclones report a population. Group decision needed: "
        "use one colour and say 'tropical cyclones', or plot another measure (design change).")
finding("m3", s33, "No PortWatch disruption lists a Pakistani port.",
        f"{n_pk} of {len(dports)} event x port rows are Pakistani", f33m,
        "Absence in this feed is not proof of no disruption in Pakistan; take the Pakistan link from calls and climate.",
        key=True)

pairs_file = set(zip(dports.eventid, dports.portid))
sp = dis.assign(pid=dis.affectedports.str.split(";")).explode("pid").dropna(subset=["pid"])
pairs_split = set(zip(sp.eventid, sp.pid.str.strip()))
finding("m3", s33, "The two disruption files do not agree row for row, so the split-ports check in rule R-F3 needs "
        "de-duplication first.",
        f"event-port file {len(dports)} rows = {len(pairs_file)} unique pairs; split affectedports {exploded} rows; "
        f"{len(pairs_split - pairs_file)} pairs only in the split, {len(pairs_file - pairs_split)} only in the file",
        f33m, "Repeats are the same port under two spellings. Counts of 'affected ports' should use unique pairs.")

# ---- 3.4
ev = T["straits_events_raw"].copy()  # RAW PARSE
ev["ts"] = pd.to_datetime(ev.occurred_at_iso, utc=True)
RULES = [  # first match wins; a simple keyword heuristic, not a validated de-duplication
    ("Tanker off Khor Fakkan", r"khor ?fakkan|23 indian"),
    ("Mine / tanker fire east of Hormuz", r"mine\b|mines\b|caught fire|catches fire|fires on|tanker fire"),
    ("Projectile strike on tanker", r"projectile"),
    ("US strike / blockade enforcement", r"blockade|u\.s\. strikes|us strikes|disables"),
    ("Drones / air incidents", r"drone|f-16|helicopter"),
    ("Diplomacy / talks", r"talks|negotiat|ceasefire|diplom|deal|minister"),
    ("Oil market commentary", r"oil price|prices|opec|market"),
]


def incident(title):
    t = title.lower()
    for name, pat in RULES:
        if re.search(pat, t):
            return name
    return "Other headline"


ev["incident_group"] = ev.title.map(incident)
ev["day"] = ev.ts.dt.date.astype(str)
s34 = section("m3", "3.4", "Timeline of events, de-duplicated",
              "Two sources: our 17 sourced events (events table) for the timeline; the straits.live feed (52 headlines, "
              "7-8 Dec 2026 only) to demonstrate grouping headlines into incidents by date and keywords.")
inc = h.set_index("date").incidents_day[SHOCK:].resample("W").sum()
types = ["military", "shipping", "diplomatic", "port"]
fig, axes = plt.subplots(3, 1, figsize=(11, 7.4), sharex=True, gridspec_kw={"height_ratios": [1.2, 2, 2]})
shade_phases(axes[0], label=True)
for i, (tname, col) in enumerate(zip(types, [RED, BLUE, AQUA, ORANGE])):
    v = events[events.type == tname]
    axes[0].scatter(v.event_date, [i] * len(v), s=50, color=col, edgecolor="white", zorder=3)
axes[0].set_yticks(range(4), types)
axes[0].set_ylim(-0.6, 3.6)
axes[0].set_title("17 sourced events by type", pad=14)
shade_phases(axes[1])
axes[1].plot(h.date, h.n_total.rolling(7).mean(), color=BLUE, lw=1.6)
axes[1].set_title("Hormuz transits (7-day mean)")
shade_phases(axes[2])
axes[2].bar(inc.index, inc.values, width=5, color=GREY)
axes[2].set_title("JMIC/UKMTO incidents per week (from the merged reference)")
axes[2].set_xlim(pd.Timestamp("2026-02-15"), FREEZE)
axes[2].xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
f34 = figure(s34, fig, "m3_34_timeline", "Events, traffic and incident reports on one date axis.")
table(s34, events[["event_id", "event_date", "type", "confidence", "label"]].assign(
    event_date=lambda d: d.event_date.dt.strftime("%Y-%m-%d")), "The 17 events (each has two sources in the events table).")
ig = ev.groupby("incident_group").agg(headlines=("title", "size"), sources=("source_name", "nunique")).sort_values(
    "headlines", ascending=False)
fig, ax = plt.subplots(figsize=(9, 4))
ax.barh(ig.index[::-1], ig.headlines[::-1], color=BLUE)
ax.set_title(f"52 headlines grouped into {len(ig)} topics by keyword rules")
figure(s34, fig, "m3_34_groups", "Heuristic grouping; 'Other headline' is the unmatched remainder, not one incident.")
table(s34, ig.reset_index(), "Headlines and distinct sources per group.", "{:,.0f}")
by_type = events.type.value_counts()
by_phase = events.crisis_phase.value_counts()
finding("m3", s34, "The 17 sourced events cluster at the start of the war and around the MoU window.",
        "; ".join(f"{p} {int(by_phase.get(p, 0))}" for p in PHASES[1:]) + "; types: "
        + ", ".join(f"{k} {v}" for k, v in by_type.items()), f34,
        "A hand-picked key-event list, not a complete news record.")
finding("m3", s34, "Weekly incident reports continue while Hormuz traffic stays low.",
        f"{int(h.incidents_day.sum())} incidents from 1 Mar to 27 Nov 2026; peak week {int(inc.max())}", f34,
        "Reported incidents only (JMIC/UKMTO PDFs); reporting practice can change over time.")
g1 = ig.drop(index="Other headline", errors="ignore")
finding("m3", s34, "The straits.live headline feed repeats incidents and covers only two days, too thin for a timeline.",
        f"{len(ev)} headlines on {', '.join(sorted(ev.day.unique()))}; largest group '{g1.index[0]}' = "
        f"{int(g1.headlines.iloc[0])} headlines from {int(g1.sources.iloc[0])} sources", "figs/m3_34_groups.png",
        "Keyword rules are ours and unvalidated; use the 17-event table on the dashboard.")

# =========================================================================== OVERVIEW
TYPE_HINTS = [
    (r"^(portid|port_id|choke_id|eventid|event_id|ObjectId|objectIdFieldName|pageid|start_event_id|LOCODE)$", "identifier"),
    (r"^(lat|lon|long|lng)$", "geographic (coordinate)"),
    (r"^(country|ISO3|continent|countrynoaccents)$", "nominal (geographic)"),
    (r"(date|timestamp|occurred_at|month_start|year_month)", "temporal"),
    (r"^(year|month|day)$", "temporal (discrete)"),
    (r"^(alertlevel|severity|confidence|crisis_phase|phase|zone|starts_phase|scenario|start_event_confidence)$", "ordinal"),
    (r"^industry_top", "nominal"),
]


def attr_type(name, s):
    if name in ("candidate_origin", "date_disagreement", "exact_day_single_source"):
        return "nominal"
    for pat, t in TYPE_HINTS:
        if re.search(pat, name):
            return t
    if s.dtype == bool:
        return "boolean"
    if pd.api.types.is_numeric_dtype(s):
        return "quantitative"
    if s.dropna().astype(str).str.len().mean() > 40:
        return "text"
    return "nominal"


size_rows, attr_blocks = [], []
for name, df in T.items():
    cells = df.shape[0] * df.shape[1]
    miss = int(df.isna().sum().sum())
    size_rows.append({"table": name, "file": PATHS[name], "rows": df.shape[0], "columns": df.shape[1],
                      "missing cells": miss, "missing %": miss / cells * 100,
                      "duplicate rows": int(df.astype(str).duplicated().sum())})
    at = pd.DataFrame([{"column": c, "attribute type": attr_type(c, df[c]), "pandas dtype": str(df[c].dtype),
                        "missing": int(df[c].isna().sum()), "missing %": df[c].isna().mean() * 100,
                        "unique": int(df[c].nunique())} for c in df.columns])
    attr_blocks.append((name, at))
sizes = pd.DataFrame(size_rows)

# numeric distributions across tables
fig, axes = plt.subplots(3, 4, figsize=(14, 9))
dist = [
    ("chokepoint transits/day", ch.n_total, False, False),
    ("chokepoint capacity/day", ch.capacity, False, False),
    ("port calls per port-day", pdm.portcalls, False, True),
    ("port import estimate (log)", pdm["import"][pdm["import"] > 0], True, False),
    ("port export estimate (log)", pdm.export[pdm.export > 0], True, False),
    ("Brent USD", br.brent_usd, False, False),
    ("ports db vessel_count_total (log)", ports.vessel_count_total[ports.vessel_count_total > 0], True, False),
    ("distance to Hormuz km", dim.dist_hormuz_km, False, False),
    ("disruption duration days", dis.duration, False, True),
    ("affected ports per disruption", dis.n_affectedports, False, False),
    ("climate damage USD m (log)", pres.damage_musd[pres.damage_musd > 0], True, False),
    ("climate downtime days (log)", pres.downtime_days[pres.downtime_days > 0], True, False),
]
for ax, (title, v, logx, logy) in zip(axes.flat, dist):
    if logx:
        ax.hist(v, bins=np.logspace(np.log10(v.min()), np.log10(v.max()), 40), color=BLUE)
        ax.set_xscale("log")
    else:
        ax.hist(v, bins=40, color=BLUE)
    if logy:
        ax.set_yscale("log")
    ax.set_title(title + (" [log y]" if logy else ""), fontsize=9)
fig.tight_layout()
dist_fig = save(fig, "ov_distributions")
numtab = pd.DataFrame([{"variable": t, "n": int(v.count()), "mean": v.mean(), "median": v.median(), "std": v.std(),
                        "min": v.min(), "max": v.max(), "skew": v.skew()} for t, v, _, _ in dist])

# =========================================================================== WRITE
CSS = """
body{font-family:Segoe UI,system-ui,sans-serif;background:#fff;color:#191919;max-width:1100px;margin:0 auto;padding:24px 16px;line-height:1.5}
h1{font-size:1.6rem;margin:0 0 4px} h2{font-size:1.25rem;border-bottom:2px solid #e6e6e6;padding-bottom:4px;margin-top:36px}
h3{font-size:1.05rem} a{color:#257de0} .muted{color:#666} nav a{margin-right:14px}
img{max-width:100%;height:auto;border:1px solid #e6e6e6;border-radius:4px}
figure{margin:18px 0} figcaption{color:#666;font-size:.88rem}
.wrap{overflow-x:auto} table{border-collapse:collapse;font-size:.85rem;margin:6px 0}
th,td{border-bottom:1px solid #e6e6e6;padding:4px 10px;text-align:left;vertical-align:top}
.finding{border-left:4px solid #257de0;background:#f5f9fe;padding:8px 12px;margin:10px 0;border-radius:0 4px 4px 0}
.finding .num{font-weight:600} .finding .cav{color:#666;font-size:.88rem}
details{margin:8px 0} summary{cursor:pointer;font-weight:600}
"""
NAV = ('<nav><a href="EDA_overview.html">Overview</a><a href="EDA_member1_rerouting.html">Member 1: Rerouting</a>'
       '<a href="EDA_member2_exposure.html">Member 2: Exposure</a>'
       '<a href="EDA_member3_mechanics.html">Member 3: Mechanics</a></nav>')
E = html.escape


def page(title, body):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>'
            f"<style>{CSS}</style></head><body>{NAV}<h1>{E(title)}</h1>"
            f'<p class="muted">CS 366 project, Task 5 EDA, design v2. Data frozen at 27 Nov 2026. '
            f"Built by scripts/X01_eda_v2.py; all numbers computed from project files.</p>{body}</body></html>\n")


def finding_html(r, with_fig=False):
    img = f'<figure><img src="{r["figure_file"]}" alt="{E(r["finding"])}"></figure>' if with_fig else ""
    return (f'<div class="finding"><b>{r["finding_id"]}</b> (visual {r["visual"]}). {E(r["finding"])}<br>'
            f'<span class="num">{E(r["number"])}</span><br><span class="cav">Caveat: {E(r["caveat"])}</span></div>{img}')


def fig_html(path, caption):
    return f'<figure><img src="{path}" alt="{E(caption)}"><figcaption>{E(caption)}</figcaption></figure>'


for key, fname in [("m1", "EDA_member1_rerouting.html"), ("m2", "EDA_member2_exposure.html"),
                   ("m3", "EDA_member3_mechanics.html")]:
    body = [f'<p class="muted">{E(AIS_NOTE)}</p>']
    for s in PAGES[key]:
        body.append(f'<h2>Visual {s["vid"]}: {E(s["title"])}</h2><p>{E(s["intro"])}</p>')
        for kind, a, b in s["blocks"]:
            if kind == "fig":
                body.append(fig_html(a, b))
            elif kind == "table":
                body.append(f'<p class="muted">{E(b)}</p><div class="wrap">{a}</div>')
            else:
                body.append(finding_html(a))
    (OUT / fname).write_text(page(VIEW[key], "".join(body)), encoding="utf-8")

key_f = [f for f in FINDINGS if f["key"]]
# strongest 15 on the overview, at least some from every view
KEY_LIMIT = 15
if len(key_f) > KEY_LIMIT:
    order_pref = ["lost", "barely moved", "tanker", "Red Sea", "hardly overlap", "October", "inside the Gulf",
                  "received more", "two months", "two neighbouring", "stepped up", "no day-to-day",
                  "geopolitical", "Pakistani port", "port shares"]
    picked = []
    for word in order_pref:
        for f in key_f:
            if word.lower() in f["finding"].lower() and f not in picked:
                picked.append(f)
                break
    key_f = sorted(picked[:KEY_LIMIT], key=lambda f: f["finding_id"])

body = ["<h2>1. Dataset sizes</h2><div class='wrap'>" + df_html(sizes, "{:,.1f}") + "</div>",
        "<h2>2. Attribute types and missing values</h2><p>One block per table.</p>"]
for name, at in attr_blocks:
    body.append(f"<details><summary>{E(name)} ({len(at)} columns)</summary><div class='wrap'>"
                f"{df_html(at, '{:,.1f}')}</div></details>")
body.append(
    "<p>Main gaps to handle: incidents_day exists only from March 2026; ports-database industries are missing for "
    "about a third of ports; disruptions miss population, severity text and some countries; 2 disruptions have no "
    "end date; straits.live oil lacks a contract symbol on many rows and its headlines have no coordinates. "
    "Cleaning rules are in docs/06 section 4; nothing is cleaned here.</p>")
body.append("<h2>3. Distributions of numeric variables</h2>" + fig_html(dist_fig, "Histograms of the main numeric "
            "variables.") + "<div class='wrap'>" + df_html(numtab, "{:,.2f}") + "</div>")
body.append("<h2>4. Where to find each EDA requirement</h2><ul>"
            "<li>Distributions: section 3 here; visuals 1.2, 1.4, 2.1, 2.4, 3.2, 3.3</li>"
            "<li>Relationships (scatter and correlation): 1.2, 1.3, 2.1, 2.3, 2.4, 3.1, 3.3</li>"
            "<li>Category comparisons: 1.3, 1.4, 2.2, 2.3, 3.2</li>"
            "<li>Time-series patterns: 1.2, 2.3, 3.1, 3.4</li>"
            "<li>Geographical patterns: 1.1, 2.3, 2.4, 3.3</li></ul>")
body.append(f"<h2>5. Key findings ({len(key_f)})</h2><p>All {len(FINDINGS)} findings are in "
            f"<a href='eda_findings.csv'>eda_findings.csv</a>.</p>")
body += [finding_html(r, with_fig=True) for r in key_f]
(OUT / "EDA_overview.html").write_text(page("EDA overview", "".join(body)), encoding="utf-8")

with open(OUT / "eda_findings.csv", "w", newline="", encoding="utf-8-sig") as fh:
    wr = csv.DictWriter(fh, fieldnames=["finding_id", "view", "visual", "finding", "number", "figure_file", "caveat"],
                        extrasaction="ignore")
    wr.writeheader()
    wr.writerows(FINDINGS)

# self check
missing = []
for p_ in OUT.glob("EDA_*.html"):
    for src in re.findall(r'<img src="([^"]+)"', p_.read_text(encoding="utf-8")):
        if not (OUT / src).exists():
            missing.append((p_.name, src))
print(f"findings: {len(FINDINGS)} (overview shows {len(key_f)}); figures: {len(list(FIGS.glob('*.png')))}; "
      f"broken image links: {missing}")
for f in FINDINGS:
    print(f"{f['finding_id']} {f['visual']} {'*' if f in key_f else ' '} {f['finding']} | {f['number']}")
