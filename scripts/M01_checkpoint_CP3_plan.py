"""CP3-plan: Lane M checkpoint page for the Phase 3 merge plan.

    .venv\\Scripts\\python.exe scripts\\M01_checkpoint_CP3_plan.py

Reads data/interim/M/p3_reference/ (written by scripts/P3_reference_merge.py; run that first) and the stand-in inputs,
and writes reports/checkpoints/CP3-plan.html (one self-contained file, charts embedded). Writes nothing else."""
import base64
import datetime as dt
import hashlib
import html
import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
import pandas as pd  # noqa: E402

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
REFM = ROOT / "data" / "interim" / "M" / "p3_reference"
OUT = ROOT / "reports" / "checkpoints" / "CP3-plan.html"
esc = html.escape
INK, GREY, BLUE, ORANGE, RED, GREEN = "#1b1f24", "#8c959f", "#0969da", "#e8a33d", "#cf222e", "#1a7f37"

need = ["port_day_master_ref.csv", "chokepoint_day_ref.csv", "validation_v12_ref.csv", "calendar_ref.csv", "step_counts.csv",
        "checks.csv", "wrong_join_demo.csv", "undated_ship_call_rows.csv", "port_year_reconciliation.csv", "P3_expected_counts.json"]
miss = [n for n in need if not (REFM / n).exists()]
if miss:
    raise SystemExit(f"STOP: run scripts/P3_reference_merge.py first; missing {miss}")

master = pd.read_csv(REFM / "port_day_master_ref.csv", parse_dates=["date"], low_memory=False)
chokeday = pd.read_csv(REFM / "chokepoint_day_ref.csv", parse_dates=["date"])
v12 = pd.read_csv(REFM / "validation_v12_ref.csv", parse_dates=["period_start", "period_end"])
cal = pd.read_csv(REFM / "calendar_ref.csv", parse_dates=["date"])
steps = pd.read_csv(REFM / "step_counts.csv", keep_default_na=False)
checks = pd.read_csv(REFM / "checks.csv")
demo = pd.read_csv(REFM / "wrong_join_demo.csv")
undated = pd.read_csv(REFM / "undated_ship_call_rows.csv")
rec = pd.read_csv(REFM / "port_year_reconciliation.csv")
exp = json.loads((REFM / "P3_expected_counts.json").read_text(encoding="utf-8"))
inc = pd.read_csv(ROOT / exp["inputs"]["incidents_clean"], parse_dates=["incident_date"])


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def img(b64, title, l1, l2):
    return f'<h3>{esc(title)}</h3><img alt="{esc(title)}" src="data:image/png;base64,{b64}"><p>{esc(l1)}<br>{esc(l2)}</p>'


def table(df):
    return df.to_html(classes="t", index=False, escape=True, na_rep="")


def clean_ax(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ------------------------------------------------------------------ figure 1: merge diagram
fig, ax = plt.subplots(figsize=(12, 6.6))
ax.set_xlim(0, 12)
ax.set_ylim(0, 7.2)
ax.axis("off")


def box(x, y, w, h, text, fc, ec=INK, fs=8.6, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08", fc=fc, ec=ec, lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK, fontweight="bold" if bold else "normal")
    return (x, y, w, h)


def R(b):  # right-middle
    return (b[0] + b[2], b[1] + b[3] / 2)


def L(b):  # left-middle
    return (b[0], b[1] + b[3] / 2)


def T(b, f=0.5):
    return (b[0] + b[2] * f, b[1] + b[3])


def B(b, f=0.5):
    return (b[0] + b[2] * f, b[1])


def arrow(p1, p2, label="", col=INK, ls="-", lpos=None, rad=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11, color=col, lw=1, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))
    if label:
        x, y = lpos if lpos else ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + 0.12)
        ax.text(x, y, label, fontsize=7, color=GREY, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.5))


IN, CAL, OUTC = "#eef4fb", "#fff4e5", "#e9f5ec"
b_dd = box(0.1, 6.15, 2.2, 0.6, "dim_date\n2,888", IN)
b_ph = box(0.1, 5.35, 2.2, 0.6, "crisis_phase_typed\n5 (Pre-war from 2019-01-01)", IN, fs=7.8)
b_br = box(0.1, 4.55, 2.2, 0.6, "brent_filled\n2,888", IN)
b_inc = box(0.1, 3.65, 2.2, 0.6, "incidents_clean\n213", IN)
b_ports = box(0.1, 2.75, 2.2, 0.6, "ports_clean\n202,160 (flags inside)", IN, fs=7.8)
b_dp = box(0.1, 1.95, 2.2, 0.6, "dim_port_typed\n70", IN)
b_ch = box(0.1, 1.15, 2.2, 0.6, "chokepoints_clean\n11,552", IN)
b_vp = box(0.1, 0.25, 2.2, 0.6, "validation_periods\n19", IN)

b_c4 = box(2.9, 5.65, 2.6, 0.75, "C1–C5 phase by date range\none = 1 · 14,440 → filter → 2,888", CAL, fs=7.6)
b_c7 = box(2.9, 4.55, 2.6, 0.65, "C7 + Brent (Left on date)\ncalendar 2,888 × 11", CAL, fs=7.6)
b_n1 = box(2.9, 3.6, 2.6, 0.65, "N1 AGGREGATE FIRST\ncount per date → 122", CAL, fs=7.6, bold=True)
b_n3 = box(6.0, 3.95, 2.5, 0.8, "N2–N3 calendar + incidents_day\nNULL < 1 Mar · 0 after\n2,888 × 12", CAL, fs=7.4)
b_p3 = box(2.9, 2.35, 2.6, 0.75, "P2–P3 Left join on port_id\n202,160 (0 unmatched)", "#f6f8fa", fs=7.6)
b_m = box(9.2, 2.55, 2.7, 0.9, "port_day_master\n202,160 × 50", OUTC, fs=9.5, bold=True)
b_k = box(9.2, 1.25, 2.7, 0.8, "chokepoint_day\n11,552 × 29", OUTC, fs=9.5, bold=True)
b_v2 = box(5.6, 0.1, 2.9, 0.85, "V1–V4 Left on port_id → 54,872\nIIF in period · SUM per val_row → 19", "#f6f8fa", fs=7.2)
b_v = box(9.2, 0.1, 2.7, 0.8, "validation_v12\n19 × 21", OUTC, fs=9.5, bold=True)
b_sep = box(9.2, 5.75, 2.7, 1.0, "incidents_clean 213 · events_typed 17\nstay separate: related by date\nin Tableau Desktop", "#f3f0ff", fs=7.6)
b_w = box(6.0, 5.75, 2.5, 0.9, "W1 WRONG demo:\nraw incidents joined\n→ 208,530 rows", "#ffebe9", ec=RED, fs=7.6)

arrow(R(b_dd), L(b_c4)); arrow(R(b_ph), L(b_c4)); arrow(R(b_br), L(b_c7)); arrow(B(b_c4), T(b_c7))
arrow(R(b_inc), L(b_n1)); arrow(R(b_c7), L(b_n3)); arrow(R(b_n1), L(b_n3))
arrow(R(b_ports), L(b_p3)); arrow(R(b_dp), L(b_p3))
arrow(R(b_p3), L(b_m), "P4 Left on date", lpos=(7.4, 2.95))
arrow(R(b_n3), T(b_m, 0.3), "calendar", lpos=(8.95, 4.15))
arrow(B(b_c7, 0.85), T(b_k, 0.15), "K1 Left on date (calendar without incidents_day)", lpos=(7.1, 1.95), rad=0.25)
arrow(R(b_ch), L(b_k))
arrow(R(b_vp), L(b_v2)); arrow(R(b_v2), L(b_v), "V5–V6", lpos=(8.85, 0.72))
arrow(B(b_m, 0.8), T(b_v2, 0.8), "master slim\n(port_id, date, portcalls)", col=GREY, ls="--", lpos=(10.0, 1.05 + 0.05), rad=-0.2)
arrow((2.3, 3.95), L(b_w), col=RED, ls="--")
ax.text(0.1, 7.0, "Inputs (Prep outputs of Phase 2)", fontsize=9, color=GREY)
ax.text(3.0, 7.0, "Merge steps (step IDs as in prep/build_sheet_merge.md)", fontsize=9, color=GREY)
ax.text(9.0, 7.0, "Outputs (data/clean after approval)", fontsize=9, color=GREY)
f_diag = png(fig)

# ------------------------------------------------------------------ figure 2: calls per year raw vs master
r = rec.groupby("year")[["portcalls_raw", "portcalls_master"]].sum()
fig, ax = plt.subplots(figsize=(10, 3.4))
ax.plot(r.index, r.portcalls_raw / 1e3, color=GREY, lw=6, alpha=0.5, label="raw ports_daily_raw.csv")
ax.plot(r.index, r.portcalls_master / 1e3, color=BLUE, lw=1.6, marker="o", label="port_day_master (after all joins)")
wy = demo.iloc[1]
ax.set_ylabel("port calls, thousands")
ax.set_title("Total calls per year: raw vs master (70 ports). A duplicating join would lift the blue line off the grey one",
             loc="left", fontsize=10, color=INK)
ax.legend(frameon=False, fontsize=8.5)
clean_ax(ax)
f_year = png(fig)

# ------------------------------------------------------------------ figure 3: wrong-join demo
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.2))
labs = ["aggregate first\n(right)", "incident rows joined\ndirectly (WRONG)"]
a1.bar(labs, demo.rows, color=[GREEN, RED], width=0.55)
a1.set_ylim(195000, 212000)
for i, v in enumerate(demo.rows):
    a1.text(i, v + 400, f"{v:,}", ha="center", fontsize=9)
a1.set_title("rows in port_day_master (axis starts at 195k)", loc="left", fontsize=9.5)
a2.bar(labs, demo.sum_portcalls / 1e6, color=[GREEN, RED], width=0.55)
a2.set_ylim(1.45, 1.6)
for i, v in enumerate(demo.sum_portcalls):
    a2.text(i, v / 1e6 + 0.003, f"{v:,}", ha="center", fontsize=9)
a2.set_title("SUM(portcalls), millions (axis starts at 1.45M)", loc="left", fontsize=9.5)
for a in (a1, a2):
    clean_ax(a)
f_wrong = png(fig)

# ------------------------------------------------------------------ figure 4: Brent in the calendar
fig, ax = plt.subplots(figsize=(10, 3.2))
t = cal[~cal.brent_imputed]
i = cal[cal.brent_imputed]
ax.plot(cal.date, cal.brent_usd, color=GREY, lw=0.6)
ax.scatter(t.date, t.brent_usd, s=2, color=BLUE, label=f"trading day ({len(t):,})")
ax.scatter(i.date, i.brent_usd, s=4, color=ORANGE, label=f"carried forward, brent_imputed ({len(i):,})")
ax.set_ylabel("USD / barrel")
ax.set_title("brent_usd joined to the 2,888-day calendar: no NULL day", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=8.5, markerscale=4)
clean_ax(ax)
f_brent = png(fig)

# ------------------------------------------------------------------ figure 5: incidents_day + Hormuz transits (weekly)
w = cal[cal.date >= "2026-01-01"].set_index("date")
wk_inc = w.incidents_day.resample("W-SUN").sum(min_count=1)
hz = chokeday[(chokeday.choke_id == "chokepoint6") & (chokeday.date >= "2026-01-01")].set_index("date").n_total.resample("W-SUN").sum()
fig, ax = plt.subplots(figsize=(10, 3.4))
ax.bar(wk_inc.index, wk_inc.fillna(0), width=5, color=RED, alpha=0.75, label="incidents per week (sum of incidents_day)")
ax.set_ylabel("incidents / week", color=RED)
ax2 = ax.twinx()
ax2.plot(hz.index, hz, color=INK, lw=1.4, label="Hormuz transits / week (chokepoint_day)")
ax2.set_ylabel("transits / week")
ax.axvline(pd.Timestamp("2026-03-01"), color=GREY, ls=":", lw=1)
ax.text(pd.Timestamp("2026-03-03"), ax.get_ylim()[1] * 0.9, "JMIC coverage starts 1 Mar\n(NULL before)", fontsize=7.5, color=GREY)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.set_title("2026: weekly incidents (from the aggregated join) and Hormuz transits", loc="left", fontsize=10)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=8, loc="upper right")
ax.spines["top"].set_visible(False)
ax2.spines["top"].set_visible(False)
f_inc = png(fig)

# ------------------------------------------------------------------ figure 6: validation scatter
fig, ax = plt.subplots(figsize=(6.4, 5.2))
names = {"port543": "Karachi", "port775": "Port Qasim"}
mk = {"official": "o", "press": "^"}
col = {"port543": BLUE, "port775": ORANGE}
for (p, c), g in v12.groupby(["port_id", "v12_class"]):
    ax.scatter(g.calls_reported, g.ais_calls, marker=mk[c], s=46, color=col[p], edgecolor="white",
               label=f"{names[p]} · {c}")
lim = [0, max(v12.calls_reported.max(), v12.ais_calls.max()) * 1.08]
ax.plot(lim, lim, color=GREY, ls="--", lw=1)
ax.text(lim[1] * 0.62, lim[1] * 0.66, "AIS = official", color=GREY, fontsize=8, rotation=38)
ax.set_xlim(lim)
ax.set_ylim(lim)
ax.set_xlabel("official / press calls for the period (calls_reported)")
ax.set_ylabel("AIS calls summed over the same dates (ais_calls)")
ax.set_title("validation_v12: 19 periods (all rows, all ranks)", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=8)
clean_ax(ax)
f_val = png(fig)

# ------------------------------------------------------------------ tables
chk_rows = "".join(
    f'<tr><td>{esc(c.id)}</td><td>{esc(str(c.after_step))}</td><td>{esc(c.check)}</td>'
    f'<td><span class="{"ok" if c.result == "PASS" else "bad"}">{c.result}</span></td><td>{esc(str(c.detail))}</td></tr>'
    for c in checks.itertuples())
TAG = {"I": "Prep (input)", "C": "Prep", "N": "Prep", "P": "Prep", "K": "Prep", "V": "Prep", "W": "Prep (demo)"}
steps["tag"] = steps.step.str[0].map(TAG)
steps.loc[steps.step == "V1", "tag"] = "Prep, confirm on screen (fallback text key)"
steps.loc[steps.step == "C3", "tag"] = "Prep (Method 1 operator join: not in help, optional)"
step_tbl = steps.rename(columns={"rows": "rows after", "cols": "fields"})[["step", "name", "rows after", "fields", "expected", "tag", "note"]]
step_tbl["rows after"] = step_tbl["rows after"].map("{:,}".format)


def profile(df):
    rows = []
    for c in df.columns:
        s = df[c]
        rows.append({"column": c, "dtype": str(s.dtype), "% missing": f"{s.isna().mean() * 100:.2f}", "distinct": s.nunique(),
                     "min": "" if s.dropna().empty or s.dtype == object and c in ("label_note",) else str(s.dropna().min())[:24],
                     "max": "" if s.dropna().empty or s.dtype == object and c in ("label_note",) else str(s.dropna().max())[:24]})
    return pd.DataFrame(rows)


def ht(df, cols=None):
    d = df if cols is None else df[cols]
    d = d.copy()
    for c in d.columns:
        if pd.api.types.is_datetime64_any_dtype(d[c]):
            d[c] = d[c].dt.strftime("%Y-%m-%d")
    return f"<h4>First 10 rows</h4>{table(d.head(10))}<h4>Last 10 rows</h4>{table(d.tail(10))}"


mcols = ["port_id", "date", "port_name_std", "zone", "inside_hormuz", "control_group", "context_only", "portcalls", "portcalls_tanker",
         "import", "export", "low_confidence", "outlier_flag", "year_month", "crisis_phase", "brent_usd", "brent_imputed", "incidents_day"]
sample10 = master[master.date.between("2026-02-26", "2026-03-03") & master.port_id.isin(["port543", "port106"])][mcols]

vcols = ["val_row", "port_id", "period_start", "period_end", "days", "v12_class", "calls_reported", "source_rank_v12",
         "ais_calls", "ais_days", "ratio_ais_to_official", "abs_diff", "match_status"]
vt = v12[vcols].copy()
vt["period_start"] = vt.period_start.dt.strftime("%Y-%m-%d")
vt["period_end"] = vt.period_end.dt.strftime("%Y-%m-%d")
vt["ratio_ais_to_official"] = vt.ratio_ais_to_official.round(4)

n_fail = int((checks.result == "FAIL").sum())
st = lambda ok: '<span class="ok">PASS</span>' if ok else '<span class="bad">FAIL</span>'  # noqa: E731
key_rows = [
    ("port_day_master rows", f"{len(master):,} × {master.shape[1]}", "202,160 (unchanged)", len(master) == 202160),
    ("chokepoint_day rows", f"{len(chokeday):,} × {chokeday.shape[1]}", "11,552 (unchanged)", len(chokeday) == 11552),
    ("validation_v12 rows", f"{len(v12)} × {v12.shape[1]}", "19 (none dropped)", len(v12) == 19),
    ("Incident days / zero days / NULL days in calendar", f"{exp['incidents']['days_with_incidents']} / {exp['incidents']['zero_days_after_1mar']} / {exp['incidents']['null_days']:,}",
     "122 + 150 = 272 days from 1 Mar; 2,616 before", exp['incidents']['null_days'] == 2616),
    ("SUM(incidents_day) over distinct dates", f"{int(cal.incidents_day.sum())}", "213 incidents", int(cal.incidents_day.sum()) == 213),
    ("NULL brent_usd (master / chokepoints)", f"{master.brent_usd.isna().sum()} / {chokeday.brent_usd.isna().sum()}", "0 / 0",
     master.brent_usd.isna().sum() == 0),
    ("Calls 2019–2026 raw vs master", f"{int(rec.portcalls_raw.sum()):,} vs {int(rec.portcalls_master.sum()):,}", "equal", (rec.calls_diff == 0).all()),
    ("Wrong join rows (demo)", f"{exp['wrong_join_rows']:,}", "> 202,160 (shows why we aggregate)", exp['wrong_join_rows'] > 202160),
    ("Integrity checks", f"{len(checks) - n_fail} of {len(checks)} PASS", "all PASS", n_fail == 0),
]
key_html = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{st(d)}</td></tr>" for a, b, c, d in key_rows)

ratio_min, ratio_max = v12.ratio_ais_to_official.min(), v12.ratio_ais_to_official.max()


def q(qid, text, opts, sugg):
    o = "".join(f"Option {k}: {esc(v)}<br>" for k, v in opts)
    return f'<div class="q"><b>{qid}: {esc(text)}</b><br>{o}<i>Agent\'s suggestion (NOT applied): {esc(sugg)}</i><br>Status: <b>WAITING</b></div>'


questions = "".join([
    q("Q-M-1", "Which dim_port fields go into port_day_master? (ports_clean already has port_name_std, country, ISO3, zone, dist_hormuz_km, context_only.)",
      [("A", "as built: also lat, lon, inside_hormuz, control_group, label_note → 50 fields; 202,160 rows × 5 more cells, no row change. V5–V8 can filter controls (control_group) and map ports (lat/lon) from one table."),
       ("B", "none: keep 45 fields; Tableau relates dim_port_typed by port_id for those fields."),
       ("C", "B plus portname_raw.")],
      "A, because the dashboard then needs no second relationship for the control filter; the values are a copy of dim_port_typed (check X3)."),
    q("Q-M-2", "Should chokepoint_day also carry incidents_day?",
      [("A", "no, as instructed (dim_date + phase + Brent): 29 fields."),
       ("B", "yes: 30 fields, same rule (NULL before 1 Mar); 11,552 rows unchanged. V1/V3 could then use one table.")],
      "A for now; V1/V3 can relate incidents_clean by date in Desktop. Ask Saneha (S1 owns V1–V4)."),
    q("Q-M-3", "Keep brent_filled.last_trading_date in the outputs? (Q-B-5 B kept it in brent_filled.)",
      [("A", "no, as built: only brent_usd and brent_imputed (as instructed)."),
       ("B", "yes: +1 field in both outputs (tooltip 'price of <date>').")],
      "A: brent_filled itself keeps the column for anyone who needs it."),
    q("Q-M-4", "What should match_status mean in validation_v12?",
      [("A", "as built: coverage only (no period dates / no AIS rows / partial AIS coverage / full AIS coverage). Today: full AIS coverage × 19."),
       ("B", "add an agreement band, e.g. 'within ±X %' of official. X is a threshold that people choose; with today's ratios ("
             f"{ratio_min:.2f}–{ratio_max:.2f}) any band of ±25 % or narrower marks all 19 rows 'outside'."),
       ("C", "the old wording both / AIS only / official only (from the monthly full-outer-join plan; with period totals every row is 'both').")],
      "A (no threshold invented). If S3 wants a band, Munazza picks X."),
    q("Q-M-5", f"{len(undated)} ship-call rows in official_clean have no period dates (PQA press: 107 and 122, 'month not named', two articles). They are not in validation_periods (Q-D-28 A: 12 official + 7 press), so validation_v12 never sees them.",
      [("A", "as built: listed on this page (table in section 6) and in data/interim/M/p3_reference/undated_ship_call_rows.csv; validation_v12 stays 19 rows. The flow keeps any undated row that does reach validation_periods (status 'no period dates')."),
       ("B", "add them to validation_v12 as 4 more rows (23) with match_status 'no period dates' and no AIS sum; needs a Union of official_clean rows in Prep.")],
      "A: they have no dates, so no AIS sum can be made; B would change Lane D's approved V12 set (Munazza decides)."),
    q("Q-M-6", "Merge inputs: Prep-written CSVs or .hyper files?",
      [("A", "CSV, retyped in each Input step (as in all Phase 2 sheets; Boolean fallback LOWER([x]) = \"true\")."),
       ("B", ".hyper (types kept; the connect page lists Tableau extracts, but its detail could not be read in full: confirm on screen).")],
      "B if Prep opens the .hyper files on screen, else A. No row count depends on it."),
    q("Q-M-7", "Where are the Desktop items of this sheet recorded? (relationships to incidents_clean / events_typed by date; incidents_day must be MAX/AVG per date, never SUM across ports (SUM over the master gives 14,910 = 70 × 213); V12 plots rank-1 official rows only.)",
      [("A", "the humans add them to tableau/desktop_items.md (not Lane M's file; it is currently untracked)."),
       ("B", "Lane M may append them to tableau/desktop_items.md (needs write permission for that file).")],
      "A, unless you grant B."),
])

problems = [
    "<b>AIS undercounts official calls:</b> for Karachi and Port Qasim the AIS sum is "
    f"{ratio_min:.0%}–{ratio_max:.0%} of the official/press total, and the share falls over time (Karachi FY2023-24 0.74 → Jan–Mar 2026 0.47). "
    "No decision for the merge; it is the V12 finding S3 will explain (definitions of a 'call', small craft, AIS coverage). The reference values are on stand-in data.",
    "<b>Inequality join clauses are not in Prep's help</b> (combine page names no operator). Every date-range step therefore uses a constant-key join + calculation filter (phases, 14,440 rows) "
    "or an equality join + IIF (validation, 54,872 rows). Lane B's Method 1 question (Q-B-6) is not needed here.",
    "<b>incidents_day is a per-date value repeated on 70 rows.</b> Any SUM over the master multiplies it by 70 (14,910). Check X5 shows the right way (per date first). This is a Desktop rule (Q-M-7).",
    "<b>Older docs differ from this plan</b> (spine cross join, row_was_missing, monthly full outer join): superseded as listed at the top of the build sheet; docs/phases files are edited by the humans.",
    "<b>Stand-ins:</b> every count here comes from the Phase 2 Python references. When the Prep outputs exist, run <code>scripts/P3_reference_merge.py --clean</code>; any difference stops the merge.",
]

files = [REFM / n for n in need] + [ROOT / "prep" / "build_sheet_merge.md", ROOT / "scripts" / "P3_reference_merge.py"]


def nrows(p):
    if p.suffix == ".csv":
        return f"{sum(1 for _ in open(p, encoding='utf-8')) - 1:,}"
    return ""


file_rows = "".join(f"<tr><td>{esc(str(p.relative_to(ROOT)))}</td><td>{nrows(p)}</td><td>{hashlib.sha256(p.read_bytes()).hexdigest()[:12]}</td></tr>"
                    for p in files)
inputs_rows = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td><td>{exp['input_sha12'][k]}</td></tr>" for k, v in exp["inputs"].items())

now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>CP3-plan · M · Checkpoint</title>
<style>
body{{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1150px;margin:24px auto;padding:0 16px;color:#1b1f24}}
h1{{font-size:22px;margin:0}} h2{{font-size:18px;border-bottom:2px solid #e4e7eb;padding-bottom:4px;margin-top:32px}}
.meta{{color:#57606a;font-size:13px}}
.stop{{background:#fff4e5;border:2px solid #e8a33d;padding:12px 16px;border-radius:8px;font-weight:600}}
.ok{{color:#1a7f37;font-weight:600}}.bad{{color:#cf222e;font-weight:600}}
table.t{{border-collapse:collapse;font-size:12.5px;margin:8px 0;width:100%}}
table.t th,table.t td{{border:1px solid #d0d7de;padding:4px 6px;text-align:left;vertical-align:top}}
table.t th{{background:#f6f8fa}}
img{{max-width:100%;border:1px solid #e4e7eb}}
.q{{border-left:4px solid #0969da;background:#f6f8fa;padding:8px 12px;margin:12px 0}}
code{{background:#f6f8fa;padding:1px 4px}}
.wide{{overflow-x:auto}}
</style></head><body>
<h1>CP3-plan · Phase 3 merge, prepared on the Phase 2 reference outputs</h1>
<p class="meta">Lane M · Agent Claude Opus 5.5 · Generated {now} · Scripts: <code>scripts/P3_reference_merge.py</code>, <code>scripts/M01_checkpoint_CP3_plan.py</code> · Build sheet: <code>prep/build_sheet_merge.md</code> · Reviewer: Fatima (merge owner)</p>
<div class="stop">⏸ STOPPED: waiting for approval. Nothing has been written to data/clean; nothing has been built in Prep. All counts below are from the Python reference run on the Phase 2 stand-ins.</div>

<h2>1. What I did</h2>
<ul>
<li>Wrote <code>prep/build_sheet_merge.md</code>: {len(steps)} reference steps (inputs, calendar, incidents, ports, chokepoints, validation, wrong-join demo) plus 8 check branches (X1–X8, S1–S2), each with clicks, calculation, expected rows and screenshot name; feasibility tag per step.</li>
<li>Wrote <code>scripts/P3_reference_merge.py</code>, which runs the same steps on the Phase 2 reference outputs and writes to <code>data/interim/M/p3_reference/</code> only.</li>
<li>Outputs: port_day_master 202,160 × 50, chokepoint_day 11,552 × 29, validation_v12 19 × 21. Rows unchanged through every join.</li>
<li>Ran {len(checks)} integrity checks: <b>{len(checks) - n_fail} PASS, {n_fail} FAIL</b>. Wrong-join demo: 208,530 rows (+6,370) and +42,027 phantom calls.</li>
<li>No step needs anything outside Prep; 7 open questions (Q-M-1 to Q-M-7).</li>
</ul>

<h2>2. Numbers at a glance</h2>
<table class="t"><tr><th>Item</th><th>Value</th><th>Expected</th><th>Status</th></tr>{key_html}</table>

<h2>3. The merge diagram</h2>
<img alt="merge diagram" src="data:image/png;base64,{f_diag}">
<p>Each source stays at its own grain until it is reduced to one row per date (calendar branch) or per port (dim_port); only then is it joined to the port-day rows, so no join can duplicate a port-day.
Incidents are aggregated to one row per date <b>before</b> the join (N1); the red dashed path is the deliberate wrong join, used only for the report screenshot.</p>

<h2>4. Every step with expected counts</h2>
<p>Step IDs match the build sheet. The check branches (X1–X8, S1–S2) are listed in the build sheet; their results are the checks in section 5.</p>
<div class="wide">{table(step_tbl)}</div>
<h3>Inputs used as stand-ins</h3>
<table class="t"><tr><th>Prep output (future)</th><th>Stand-in read now</th><th>sha256 (first 12)</th></tr>{inputs_rows}</table>

<h2>5. Integrity checks (run on the reference outputs)</h2>
<table class="t"><tr><th>ID</th><th>After step</th><th>Check</th><th>Result</th><th>Details</th></tr>{chk_rows}</table>

<h2>6. Wrong-join demo and the "would look wrong" charts</h2>
{img(f_wrong, "Wrong join: incident rows joined without aggregating", "Joining the 213 incident rows straight to the master copies every port-day once per incident on that day: 202,160 → 208,530 rows and 1,528,563 → 1,570,590 calls.", "Aggregating to 122 incident days first (N1) keeps both numbers right. Screenshot W1/W2 in Prep for the report.")}
{table(demo.assign(rows=demo.rows.map('{:,}'.format), sum_portcalls=demo.sum_portcalls.map('{:,}'.format), dup_port_days=demo.dup_port_days.map('{:,}'.format)))}
{img(f_year, "Calls per year: raw vs master", "The two lines lie on top of each other in every year (560 port-years, 0 differences, 1,528,563 calls on both sides).", "If a join duplicated or lost rows, the blue line would leave the grey one.")}
{img(f_brent, "Brent in the calendar", "Every one of the 2,888 days has a price: 2,006 trading days and 882 carried-forward days (brent_imputed).", "Weekly Brent for V3 must use brent_imputed = false (D-08); that is a Desktop filter.")}
{img(f_inc, "Weekly incidents and Hormuz transits (2026)", "incidents_day is NULL before 1 Mar (not covered) and 0 on the 150 covered days without an incident; the weekly sums add to 213.", "Hormuz transits come from chokepoint_day, so both series sit on the same calendar after the merge.")}
{img(f_val, "validation_v12: AIS vs official calls", f"All 19 periods are below the 45° line: AIS calls are {ratio_min:.0%}–{ratio_max:.0%} of the reported totals.", "V12 will plot the rank-1 official rows only (Q-D-28 A); press and rank-2 rows are kept in the table.")}
<h3>validation_v12 (all 19 rows)</h3><div class="wide">{table(vt)}</div>
<h3>Ship-call rows with no period dates (listed, not in validation_periods): Q-M-5</h3><div class="wide">{table(undated)}</div>

<h2>7. Data samples</h2>
<h3>port_day_master: 10 joined rows around the war start (Karachi, Bandar Shahid Rajaee, 26 Feb – 3 Mar 2026)</h3>
<div class="wide">{table(sample10.assign(date=sample10.date.dt.strftime('%Y-%m-%d')))}</div>
<h3>port_day_master (selected fields)</h3><div class="wide">{ht(master, mcols)}</div>
<h3>port_day_master column profile (50 fields)</h3><div class="wide">{table(profile(master))}</div>
<h3>chokepoint_day</h3><div class="wide">{ht(chokeday, ["choke_id", "date", "choke_name", "n_total", "n_tanker", "capacity", "low_confidence", "outlier_flag", "crisis_phase", "brent_usd", "brent_imputed"])}</div>
<h3>chokepoint_day column profile (29 fields)</h3><div class="wide">{table(profile(chokeday))}</div>

<h2>8. Problems / surprises</h2>
<ul>{''.join(f'<li>{p}</li>' for p in problems)}</ul>

<h2>9. Open questions (decisions needed)</h2>
{questions}

<h2>10. What I will do after approval</h2>
<ol>
<li>Copy the answers into docs/05_decisions_log.md and update the build sheet (and the reference script, if a column choice changes).</li>
<li>When the Phase 2 Prep outputs exist in data/clean, rerun <code>scripts/P3_reference_merge.py --clean</code> on them and compare with the stand-in counts.</li>
<li>After the humans build the merge flow in Prep, compare its three outputs with the reference values (no tolerance on counts; 1e-9 on ratios and Brent), and report in the next checkpoint.</li>
</ol>

<h2>11. Files written</h2>
<table class="t"><tr><th>Path</th><th>Rows</th><th>sha256 (first 12)</th></tr>{file_rows}</table>
<p class="meta">Not written: anything in data/clean, data/raw, docs/phases. Not committed.</p>
</body></html>"""
OUT.write_text(page, encoding="utf-8")
print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB); checks {len(checks) - n_fail}/{len(checks)} PASS")
