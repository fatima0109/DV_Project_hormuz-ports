"""Build reports/checkpoints/CP1-E1.html (candidate port list). Proposal only."""
import base64
import datetime as dt
import html
import io
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle
import pandas as pd

import E_candidates as C
from E05_build_dim_port_draft import BORDERLINE, build
from E_common import INTERIM, RAW, ROOT, log, sha256

SCRIPT = "scripts/E06_checkpoint_E1.py"
OUT = ROOT / "reports" / "checkpoints" / "CP1-E1.html"
ZC = {"Z1": "#2a78d6", "Z2": "#e87ba4", "Z3": "#1baf7a", "Z4": "#eda100", "Z5": "#4a3aa7", "Z6": "#6f6e69"}
ZM = {"Z1": "o", "Z2": "s", "Z3": "D", "Z4": "^", "Z5": "v", "Z6": "P"}
BLUE, ORANGE = "#2a78d6", "#eb6834"
CUTS = (1.0, 1.5, 2.0)

p, d, m, freeze, matches, extras, controls, pool, draft = build()
saved = pd.read_csv(INTERIM / "dim_port_draft.csv")
assert list(saved.port_id) == list(draft.port_id)
hz = C.hormuz()
full = draft.join(m.avg_calls_2024, on="port_id")
name = p.set_index("portid").portname
zp = full[full.port_id.isin(pool)].copy()
fz = freeze.date().isoformat()


def fig64(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}">'


def table(df):
    return df.to_html(classes="t", index=False, na_rep="")


def figure(title, img, shows, why):
    return f"<h3>{title}</h3>{img}<p>{shows}<br><i>{why}</i></p>"


def calls(i):
    return f"{m.avg_calls_2024[i]:.2f}"


def desc(i):
    return f"{name[i]} ({i}, {calls(i)} calls/day in 2024)"


# ---------------- maps ----------------
def zone_scatter(ax, frame, size=42):
    for z in ["Z1", "Z2", "Z3", "Z4", "Z5"]:
        g = frame[frame.proposed_zone == z]
        yes = g[g.avg_calls_2024 >= 1]
        no = g[g.avg_calls_2024 < 1]
        ax.scatter(yes.lon, yes.lat, s=size, marker=ZM[z], c=ZC[z], edgecolors="white", linewidths=.6,
                   label=f"{z} {C.ZONE_NAMES[z]}", zorder=3)
        ax.scatter(no.lon, no.lat, s=size * .8, marker=ZM[z], facecolors="none", edgecolors=ZC[z], zorder=3)


def hormuz_star(ax):
    ax.scatter([hz["lon"]], [hz["lat"]], s=260, marker="*", c=ORANGE, edgecolors="black", zorder=4, label="Hormuz point")


figs = []
f, ax = plt.subplots(figsize=(12, 7.5))
for code, _, boxes in C.ZONE_RULES:
    for a, b, c, e in boxes:
        ax.add_patch(Rectangle((c, a), e - c, b - a, fill=True, color=ZC[code], alpha=.07))
        ax.add_patch(Rectangle((c, a), e - c, b - a, fill=False, ec=ZC[code], lw=1, ls="--"))
for code, x, y in [("Z1", 47.3, 31.4), ("Z2", 58.6, 17.0), ("Z3", 63.5, 26.4), ("Z4", 73.8, 22.8), ("Z5", 32.3, 31.2)]:
    ax.text(x, y, code, fontsize=15, weight="bold", color="#1b1f24")
zone_scatter(ax, zp)
bl = full[full.port_id.isin(BORDERLINE)]
ax.scatter(bl.lon, bl.lat, s=150, facecolors="none", edgecolors="black", linewidths=.9, zorder=2, label="borderline (question)")
out = full[full.port_id.isin(C.OUTSIDE_BORDERLINE)]
ax.scatter(out.lon, out.lat, s=40, marker="x", c="#6f6e69", label="outside boxes (question)", zorder=3)
hormuz_star(ax)
ax.set(xlim=(30, 80), ylim=(-3, 33), xlabel="longitude (E)", ylabel="latitude (N)")
ax.set_aspect("equal")
ax.legend(loc="lower right", fontsize=8)
ax.grid(alpha=.15)
figs.append(figure("Map 1 · Z1–Z5 candidates with the PROPOSED zone boxes", fig64(f),
                   "Filled marker = at least 1 call/day in 2024; hollow = below 1. Black ring = borderline. Dashed boxes are the proposed rules.",
                   "Every port inside a box is a candidate; moving a box edge moves ports between zones."))

f, ax = plt.subplots(figsize=(12, 7.2))
g = zp[(zp.lon.between(47, 61.8)) & (zp.lat.between(22.8, 31))]
zone_scatter(ax, g, 55)
ax.plot([56.2, 56.2], [23.8, 26.7], "k--", lw=.8)
ax.plot([56.2, 57.0, 57.0], [26.7, 26.7, 31], "k--", lw=.8)
hormuz_star(ax)
placed = []
for r in g[g.avg_calls_2024 >= 1].sort_values(["lat", "lon"]).itertuples():
    y = r.lat
    while any(abs(y - py) < .17 and abs(r.lon - px) < 1.5 for px, py in placed):
        y += .17
    placed.append((r.lon, y))
    ax.annotate(r.portname_raw, (r.lon, r.lat), xytext=(r.lon + .12, y), fontsize=7,
                arrowprops=dict(arrowstyle="-", lw=.4) if y != r.lat else None)
ax.set(xlim=(47, 62), ylim=(22.8, 31), xlabel="longitude (E)", ylabel="latitude (N)")
ax.set_aspect("equal")
ax.legend(loc="lower left", fontsize=8)
figs.append(figure("Map 2 · Zoom on the Gulf and Hormuz", fig64(f),
                   "Names shown for ports with at least 1 call/day. The dashed line is the proposed Z1/Z2 split.",
                   "Check that each side of the split looks right, especially Bandar Abbas, Shahid Rajaee, Mina Saqr and Jask."))

f, ax = plt.subplots(figsize=(12, 5.6))
ax.scatter(p.lon, p.lat, s=2, c="#d4d3ce")
zone_scatter(ax, zp, 18)
cc = full[full.port_id.isin(controls)]
ax.scatter(cc.lon, cc.lat, s=55, marker=ZM["Z6"], c=ZC["Z6"], edgecolors="black", linewidths=.4, label="Z6 control candidate", zorder=3)
for r in cc[cc.port_id.isin(list(C.PRIORITY) + list(C.TO_CHECK))].itertuples():
    ax.annotate(r.portname_raw, (r.lon, r.lat), fontsize=7, xytext=(3, 3), textcoords="offset points")
hormuz_star(ax)
ax.set(xlim=(-180, 180), ylim=(-50, 66))
ax.set_aspect("equal")
ax.legend(loc="lower left", fontsize=7, ncol=2)
figs.append(figure("Map 3 · Control candidates (all names are in the control table)", fig64(f),
                   "Grey crosses are the control candidates; priority and D-02 'to check' ports are named.",
                   "Shows how far apart and how spread across regions the candidates are."))

# ---------------- counts ----------------
cut_rows = []
for z in ["Z1", "Z2", "Z3", "Z4", "Z5"]:
    g = zp[zp.proposed_zone == z]
    row = {"zone": f"{z} {C.ZONE_NAMES[z]}", "all ports in box": len(g)}
    for c in CUTS:
        row[f"≥ {c} calls/day"] = int((g.avg_calls_2024 >= c).sum())
    cut_rows.append(row)
tot = {"zone": "TOTAL Z1–Z5", "all ports in box": len(zp)}
for c in CUTS:
    tot[f"≥ {c} calls/day"] = int((zp.avg_calls_2024 >= c).sum())
cut_df = pd.DataFrame(cut_rows + [tot])
n1, n15, n2 = (tot[f"≥ {c} calls/day"] for c in CUTS)
for extra in (8, 15):
    cut_df = pd.concat([cut_df, pd.DataFrame([{"zone": f"TOTAL with {extra} controls", "all ports in box": len(zp) + extra,
                       **{f"≥ {c} calls/day": tot[f"≥ {c} calls/day"] + extra for c in CUTS}}])])
between = zp[(zp.avg_calls_2024 >= .75) & (zp.avg_calls_2024 < 2.25)].sort_values("avg_calls_2024")[
    ["port_id", "portname_raw", "ISO3", "proposed_zone", "avg_calls_2024"]].round(3)
named_ids = set(matches[(matches["docs zone"] != "Z6")].port_id) & set(pool)
named_low = zp[zp.port_id.isin(named_ids) & (zp.avg_calls_2024 < 2)].sort_values("avg_calls_2024")[
    ["port_id", "portname_raw", "proposed_zone", "avg_calls_2024"]].round(3)

f, ax = plt.subplots(figsize=(11, 3.4))
ax.hist(zp.avg_calls_2024.clip(upper=15), bins=[x * .25 for x in range(61)], color=BLUE, edgecolor="white")
for c, ls in zip(CUTS, ["-", "--", ":"]):
    ax.axvline(c, color="black", ls=ls, lw=1.2, label=f"cutoff {c}")
ax.set(xlabel="average calls/day, 2024 (values above 15 piled at 15)", ylabel="ports")
ax.spines[["top", "right"]].set_visible(False)
ax.legend()
figs.append(figure("Fig 4 · How busy the Z1–Z5 candidates were in 2024", fig64(f),
                   f"{len(zp)} ports in the boxes; {n1} / {n15} / {n2} pass cutoffs of 1 / 1.5 / 2.",
                   "This is the evidence for the cutoff choice (Q-E-18)."))

rpp = d.groupby("portid").size()
f, ax = plt.subplots(figsize=(11, 2.6))
ax.bar(range(len(rpp)), rpp.values, color=BLUE, width=.7)
ax.set(xlabel=f"{len(rpp)} downloaded ports", ylabel="rows")
ax.spines[["top", "right"]].set_visible(False)
ndays = (freeze - pd.Timestamp("2024-01-01")).days + 1
figs.append(figure("Fig 5 · Rows per downloaded port", fig64(f),
                   f"Minimum {rpp.min():,}, maximum {rpp.max():,}; calendar days 2024-01-01 → {fz} = {ndays:,}.",
                   "A shorter bar would mean missing days in the evidence."))

# ---------------- control evidence ----------------
priority = list(C.PRIORITY)
d["month"] = d.date.dt.to_period("M").dt.to_timestamp()


def index_series(i, col):
    g = d[d.portid == i]
    base = g[g.date.dt.year == 2024][col].mean()
    return g.groupby("month")[col].mean() / base * 100 if base > 0 else None


median_idx = pd.concat([index_series(i, "portcalls") for i in priority], axis=1).median(axis=1)
CH = ["all_vs2024_pct", "all_vs2025_pct", "tanker_vs2024_pct", "tanker_vs2025_pct"]
med = m.loc[priority, CH + ["tanker_export_t_vs2025_pct"]].median()
MARK_ALL, MARK_TANKER = 10, 20


def look(i):
    why = []
    for lab, cols, lim in (("all ships", CH[:2], MARK_ALL), ("tankers", CH[2:], MARK_TANKER)):
        gap = [m.loc[i, c] - med[c] for c in cols]
        if all(x > lim for x in gap):
            why.append(f"{lab} above median")
        if all(x < -lim for x in gap):
            why.append(f"{lab} below median")
    return "; ".join(why)


def flags(i):
    out = []
    if i in C.IMPORTER_IDS or p.set_index("portid").ISO3[i] in C.IMPORTER_ISO3:
        out.append("(a) Gulf-crude importer")
    if i in C.FLAGGED_EXPORTERS:
        out.append("(b) oil exporter that may have gained")
    return "; ".join(out)


def group(i):
    return ("priority" if i in C.PRIORITY else "to check" if i in C.TO_CHECK
            else "flagged comparator" if i in C.FLAGGED_EXPORTERS else "extra (screen)")


def pct(v):
    return "n/a" if pd.isna(v) else f"{v:+.1f}%"


def share(v):
    return "n/a" if pd.isna(v) else f"{100 * v:.0f}%"


ctrl_rows, cards = [], []
reg = extras.set_index("portid").region
for i in controls:
    r = m.loc[i]
    ctrl_rows.append({
        "port_id": i, "port": name[i], "ISO3": p.set_index("portid").ISO3[i], "group": group(i),
        "avg calls/day 2024": round(r.avg_calls_2024, 1), "tanker share of calls 2024": share(r.tanker_share_2024),
        "container share of calls 2024": share(r.container_share_2024),
        "tanker share of import t": share(r.tanker_share_of_import_t_2024),
        "tanker share of export t": share(r.tanker_share_of_export_t_2024),
        "all vs 2024": pct(r.all_vs2024_pct), "all vs 2025": pct(r.all_vs2025_pct),
        "tanker vs 2024": pct(r.tanker_vs2024_pct), "tanker vs 2025": pct(r.tanker_vs2025_pct),
        "tanker export t vs 2025": pct(r.tanker_export_t_vs2025_pct),
        "tanker calls/day 2024": round(r.avg_tanker_calls_2024, 2),
        "flag": flags(i), "look closely": look(i)})
    a, t = index_series(i, "portcalls"), index_series(i, "portcalls_tanker")
    f, (ax, side) = plt.subplots(1, 2, figsize=(11, 2.5), gridspec_kw={"width_ratios": [2.4, 1]})
    ax.plot(median_idx.index, median_idx, color="#6f6e69", lw=1.3, ls="--", label="median of 5 priority, all ships")
    if t is not None:
        ax.plot(t.index, t, color=ORANGE, lw=1.2, label="this port, tankers")
    ax.plot(a.index, a, color=BLUE, lw=2, label="this port, all ships")
    ax.axvline(pd.Timestamp("2026-02-28"), color="black", lw=1)
    ax.axhline(100, color="#b8b7b2", lw=.8)
    top = max(a.max(), 140)
    if t is not None:
        top = max(top, min(t.max(), 260))
    ax.set_ylim(0, top * 1.05)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    ax.tick_params(labelsize=7)
    ax.set_ylabel("2024 = 100", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(f"{name[i]} ({p.set_index('portid').ISO3[i]}) · {group(i)}" + (f" · {reg[i]}" if i in reg else ""),
                 fontsize=10, loc="left")
    ax.legend(fontsize=6.5, ncol=3, loc="lower left", frameon=False)
    side.axis("off")
    txt = (f"% change, 1 Mar → {freeze:%d %b}, 2026 vs\n"
           f"              2024      2025\n"
           f"all ships  {pct(r.all_vs2024_pct):>8}  {pct(r.all_vs2025_pct):>8}\n"
           f"tankers    {pct(r.tanker_vs2024_pct):>8}  {pct(r.tanker_vs2025_pct):>8}\n"
           f"median-5 all {pct(med.all_vs2024_pct)} / {pct(med.all_vs2025_pct)}\n"
           f"median-5 tank {pct(med.tanker_vs2024_pct)} / {pct(med.tanker_vs2025_pct)}\n\n"
           f"tanker share of calls 2024: {share(r.tanker_share_2024)}\n"
           f"avg calls/day 2024: {r.avg_calls_2024:.1f}\n"
           + (f"FLAG {flags(i)}\n" if flags(i) else "")
           + (f"LOOK CLOSELY:\n" + look(i).replace('; ', '\n') if look(i) else ""))
    side.text(0, 1, txt, va="top", family="monospace", fontsize=7.5)
    cards.append(fig64(f))
ctrl = pd.DataFrame(ctrl_rows)
looked = ctrl[ctrl["look closely"] != ""]

# ---------------- tables ----------------
dist = zp.sort_values("dist_hormuz_km")[["port_id", "portname_raw", "ISO3", "proposed_zone", "lat", "lon", "dist_hormuz_km", "avg_calls_2024"]].round(
    {"lat": 4, "lon": 4, "avg_calls_2024": 2})
mt = matches.copy()
mt["2024 calls/day"] = [round(m.avg_calls_2024[i], 2) if i in m.index else "" for i in mt.port_id]
mt["proposed zone"] = [dict(zip(draft.port_id, draft.proposed_zone)).get(i, "") for i in mt.port_id]
border = full[full.port_id.isin(BORDERLINE)].copy()
border["group"] = border.port_id.map(BORDERLINE)
border = border.sort_values(["group", "avg_calls_2024"], ascending=[True, False])[
    ["group", "port_id", "portname_raw", "ISO3", "proposed_zone", "lat", "lon", "dist_hormuz_km", "avg_calls_2024"]].round(2)
rules = pd.DataFrame([{"order": n, "zone": z, "rule": t, "boxes (lat min, lat max, lon min, lon max)": str(b)}
                      for n, (z, t, b) in enumerate(C.ZONE_RULES, 1)])


def bgroup(g, with_calls=True):
    ids = [i for i, v in BORDERLINE.items() if v == g]
    ids.sort(key=lambda i: -m.avg_calls_2024[i])
    return ", ".join(f"{name[i]} {calls(i)}" for i in ids)


def passing(ids, c=1):
    return sum(m.avg_calls_2024[i] >= c for i in ids)


def gids(g):
    return [i for i, v in BORDERLINE.items() if v == g]


# ---------------- questions ----------------
def q(num, title, options, suggestion):
    body = "".join(f"Option {k}: {v}<br>" for k, v in zip("ABCD", options))
    return (f'<div class="q"><b>Q-E-{num}: {title}</b><br>{body}'
            f"<i>Agent's suggestion (NOT applied): {suggestion}</i><br>Status: <b>WAITING</b></div>")


sit = "port1203"  # Sitrah: not a name match; shown because of its traffic
fso = [i for i in pool if i.startswith("fso")]
screen_plain = [r["port_id"] for r in ctrl_rows if r["group"] == "extra (screen)" and not r["flag"] and not r["look closely"]]
screen_plain.sort(key=lambda i: -m.avg_calls_2024[i])
pr_flag = [name[i] for i in priority if flags(i)]
questions = [
    q(3, "Which row(s) are 'Khalifa (Abu Dhabi)'?", [f"{desc('port2025')} only → 1 port",
      f"{desc('port2025')} and {desc('port5')} as two ports → 2 ports", f"{desc('port5')} only → 1 port"],
      f"A, because the name says Khalifa. {name['port2012']} is in Bahrain and handled in Q-E-4."),
    q(4, "Which row is 'Khalifa Bin Salman (Bahrain)'?", [f"{desc('port2012')} (the name match)",
      f"{desc(sit)} instead (not a name match, located nearby)", f"both → 2 ports; also nearby: {desc('port2060')}"],
      "no choice. The name points to A, but compare the call levels before relying on it; I have no source saying which polygon captures the container terminal."),
    q(5, "'Shuwaikh/Shuaiba (Kuwait)': two database rows.", [f"keep both separately: {desc('port25')}; {desc('port2067')}",
      "Shuwaikh only", "Shuaiba only"], "A, because they are separate rows; summing them would change the grain."),
    q(6, "'Hamad (Doha)': three name matches.", [f"{desc('port2026')} only", f"{desc('port2026')} and {desc('port1342')} → 2 ports",
      f"{desc('port1342')} only"], f"B, because both are Qatar rows with traffic. {name['port445']} (port445, Japan) matched only on the letters 'Hamad'."),
    q(7, "'Yanbu': two rows.", [f"both: {desc('port570')}; {desc('port1408')}", "King Fahd Port only", "Yanbu city only"],
      "A, because the cutoff then treats each row on its own figures."),
    q(8, "'JNPT (Nhava Sheva)' and 'Mumbai' are one database row.", [f"map both names to {desc('port776')} → 1 port, labelled as combined",
      "map it to JNPT only and record Mumbai as not available", "drop the row → 0 ports"],
      "A, because the database does not separate them."),
    q(9, "'Santos': two matches.", [f"{desc('port1160')}, Brazil", "General Santos (port386, Philippines; calls not downloaded)", "neither"],
      "A, because D-02 lists Santos among distant mega-ports and General Santos only contains the string."),
    q(10, "'Singapore': main row and an offshore terminal row.", [f"{desc('port1201')} only",
      "also include Singapore - Offshore Oil Terminal 1 (fso161; calls not downloaded) as a second port",
      "exclude Singapore altogether (see Q-E-21)"], "A if Singapore is included, so one port is one row."),
    q(11, "Partial (non-exact) single matches. Accept each mapping?", [
      f"accept all: Sohar → {desc('port988')}; Sultan Qaboos (Muscat) → {desc('port745')}; Port Qasim → {desc('port775')}; "
      f"Deendayal (Kandla) → {desc('port540')}; Sikka/Vadinar → {desc('port1199')} ('Vadinar' has no match); "
      f"King Abdullah → {desc('port2031')}; Los Angeles → {desc('port664')} (includes Long Beach)",
      "accept some; reply with the ones to reject", "reject all until each is confirmed from a second source"],
      "A. Check Port Qasim = Muhammad Bin Qasim and the combined Los Angeles-Long Beach row in particular."),
    q(12, "Egyptian Red Sea / Gulf of Suez ports: in Z5?", [f"include in Z5 under the cutoff → {passing(gids('Egypt Red Sea / Gulf of Suez'))} pass ≥1: {bgroup('Egypt Red Sea / Gulf of Suez')}",
      "exclude all (Z5 = Arabian shore, Horn) → 0", "include only El Sokhna"],
      "A, because E-Q2 asks for geography and they are on the Red Sea."),
    q(13, "Eilat and the Sudan/Eritrea shore: in Z5?", [f"include all under the cutoff: {name['port2016']} {calls('port2016')}; {bgroup('African Red Sea shore (Sudan, Eritrea)')}",
      "include Eritrea (Horn) only; exclude Sudan and Eilat", "exclude all of them"], "A, same geography rule on both shores."),
    q(14, "Gulf of Aden, Yemen south coast and northern Somalia: in Z5?", [f"include under the cutoff: {bgroup('Gulf of Aden / Yemen south coast / N Somalia')}",
      "limit Z5 to west of 45.5 E (keeps Aden, Berbera, Djibouti)", "exclude all except Aden and Djibouti (named in docs)"],
      "A, because the box covers one continuous coastline."),
    q(15, "Ports just outside the boxes: keep them out?", ["keep out → 0 added",
      "add some; reply with port IDs: " + ", ".join(f"{name[i]} ({i}) {calls(i)}" for i in C.OUTSIDE_BORDERLINE)],
      "A: these are Mediterranean or open Indian Ocean coasts. Tuticorin and the rest of India's east coast stay out per E-Q2."),
    q(16, "Ports at the Strait: accept the proposed side?", [
      f"accept: Z1 = {name['port107']} (D-02), {name['port106']} {calls('port106')}, {name['port747']} {calls('port747')}; Z2 = {name['port2486']} {calls('port2486')}. Khasab has no row in the database",
      "move Mina Saqr and/or Shahid Rajaee to another zone (say which)",
      "also look for Khasab under another source (it cannot come from Daily_Ports_Data without a row)"],
      "A. Shahid Rajaee is next to Bandar Abbas, and Mina Saqr is west of the split."),
    q(17, "Offshore oil terminal rows inside the boxes (" + ", ".join(f"{name[i]} {calls(i)}" for i in fso) + ").",
      [f"treat like any port under the cutoff → {passing(fso)} pass ≥1", "exclude all offshore terminal rows"],
      "A, so that one rule applies to every row; none is dropped unless you say so."),
    q(18, "Which Z1–Z5 cutoff (2024 average calls/day)?", [f"≥ 1 (D-02 default) → {n1} ports; {n1 + 8}–{n1 + 15} with controls",
      f"≥ 1.5 → {n15} ports; {n15 + 8}–{n15 + 15} with controls", f"≥ 2 → {n2} ports; {n2 + 8}–{n2 + 15} with controls"],
      f"A, because {n1} Z1–Z5 ports is not the 'far more (90+)' case in D-02 and higher cutoffs drop more named ports; note A gives {n1 + 8}–{n1 + 15} in total, above roughly 60. Counts assume all borderline ports stay in."),
    q(19, "Which control ports (8–15)?", [
      f"5 priority + the {min(10, len(screen_plain))} busiest screen ports that have no flag and no 'look closely' mark: " + ", ".join(name[i] for i in screen_plain[:10]),
      "5 priority + 3 of those, one per region (reply with names) → 8 ports",
      "your own list from the control table"],
      f"C, using the table and charts: pick across regions. Note that priority ports {', '.join(pr_flag) or 'none'} carry an importer flag."),
    q(20, "Ports with a visible difference from the priority median ('look closely'). What do we do with them?", [
      "keep each eligible and decide one by one (reply with names to exclude)",
      "keep them eligible and footnote them if chosen",
      "none of them may be a control"],
      f"A. {len(looked)} marked: " + (", ".join(f"{r['port']} ({r['look closely']})" for _, r in looked.iterrows()) or "none") + "."),
    q(21, "Singapore, Port Klang, Durban (D-02: not assumed safe): eligible as controls?", [
      "all three eligible", "none eligible", "some eligible (say which)"],
      "decide from their charts: " + "; ".join(f"{name[i]} all ships {pct(m.all_vs2024_pct[i])} vs 2024, {pct(m.all_vs2025_pct[i])} vs 2025, tankers {pct(m.tanker_vs2024_pct[i])} / {pct(m.tanker_vs2025_pct[i])}" for i in C.TO_CHECK) + "."),
    q(22, "Importer flag (a): only Korea, Japan, China and Rotterdam (the examples in E-Q4) are flagged. Extend it?", [
      "keep as is", "add countries you name (e.g. Taiwan appears among the extras)",
      "ask Lane E to bring a cited import-by-origin source first"],
      "C if the flag will influence the choice; I have not verified any country's Gulf-crude dependence."),
]

named_fail = sorted((i for i in set(matches[matches["docs zone"] != "Z6"].port_id) & set(pool) if m.avg_calls_2024[i] < 1),
                    key=lambda i: -m.avg_calls_2024[i])
questions.insert(16, q(23, "Ports named in docs/03 that fail the ≥ 1 call/day cutoff (D-02 also says Bandar Abbas 'stays in Z1'). Keep any as exceptions?", [
    "apply the cutoff to all of them → 0 exceptions: " + ", ".join(desc(i) for i in named_fail),
    f"keep Bandar Abbas only → +1 port ({desc('port107')})",
    f"keep Bandar Abbas and Gwadar → +2 ports (Gwadar: {calls('port431')} calls/day, mostly zero days)",
    f"keep every named port → +{len(named_fail)} ports"],
    "B or C. D-02 names Bandar Abbas explicitly; Gwadar matters for the Pakistan lane but has very little signal, so check with Munazza. Answer together with Q-E-18."))

# ---------------- integrity, samples ----------------
types = ["portcalls_container", "portcalls_dry_bulk", "portcalls_general_cargo", "portcalls_roro", "portcalls_tanker"]
sumv = int((d[types].sum(axis=1) != d.portcalls).sum())
dups = int(d.duplicated(["portid", "date"]).sum())
nulls = int(d.drop(columns="month").isna().sum().sum())
neg = int((d.select_dtypes("number") < 0).sum().sum())
zeros = int((d.portcalls == 0).sum())

downloads, bad_hash = [], 0
for path in sorted(RAW.glob("laneE_calls_*_page_*.json")):
    if path.name.endswith(".meta.json"):
        continue
    meta = json.loads((RAW / (path.name + ".meta.json")).read_text(encoding="utf-8"))
    bad_hash += meta["sha256"] != sha256(path)
    downloads.append({"file": path.name, "URL": meta["url"], "HTTP": meta["http_status"], "rows": meta["rows"],
                      "size (bytes)": path.stat().st_size, "sha256 (12)": meta["sha256"][:12]})
dl = pd.DataFrame(downloads)

mismatch = matches[(matches.port_id != "") & (matches.confidence != "ambiguous")].copy()
mismatch["geo"] = mismatch.port_id.map(dict(zip(draft.port_id, draft.proposed_zone)))
mismatch = mismatch[mismatch.geo != mismatch["docs zone"]]

OK, BAD = '<span class="ok">PASS</span>', '<span class="bad">FAIL</span>'


def tr(cells):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def res(b):
    return OK if b else BAD


key = "".join([
    tr(["Ports in database", f"{len(p):,}", "2,071 (Q-E-2)", res(len(p) == 2071)]),
    tr(["Z1–Z5 ports inside proposed boxes", len(zp), "-", "proposal"]),
    tr(["Z1–Z5 passing ≥1 / ≥1.5 / ≥2", f"{n1} / {n15} / {n2}", "with controls roughly 60 (D-02)", "see Q-E-18"]),
    tr(["Control candidates", len(controls), "8–15 to be chosen", "see Q-E-19"]),
    tr(["Rows in dim_port_draft.csv", len(draft), "-", "includes outside-box matches"]),
    tr(["Daily rows downloaded", f"{len(d):,}", f"{d.portid.nunique()} × {ndays:,} = {d.portid.nunique() * ndays:,}", res(len(d) == d.portid.nunique() * ndays)]),
    tr(["Freeze date seen in this download", fz, "set officially by Lane A (D-09)", "note"]),
    tr(["Rows dropped", 0, 0, OK]),
])
checks = "".join(tr(x) for x in [
    [1, "(portid, date) unique", res(dups == 0), f"{dups} duplicates"],
    [2, "Every port has every calendar day", res(rpp.min() == ndays == rpp.max()), f"{ndays:,} days"],
    [3, "portcalls = sum of 5 type columns", res(sumv == 0), f"{sumv} violations"],
    [4, "No negative numbers", res(neg == 0), f"{neg}"],
    [5, "No missing values in daily rows", res(nulls == 0), f"{nulls}"],
    [6, "Raw file hashes match sidecars", res(bad_hash == 0), f"{len(dl)} files"],
    [7, "port_id unique in draft, all exist in ports DB", res(draft.port_id.is_unique and draft.port_id.isin(p.portid).all()), ""],
    [8, "Non-ambiguous name matches fall in the docs zone", res(len(mismatch) == 0), "; ".join(f"{r.portname_raw}: docs {r['docs zone']}, geo {r.geo or 'none'}" for _, r in mismatch.iterrows())],
    [9, "D-07 evidence: explicit zero rows exist", "info", f"{zeros:,} rows with portcalls = 0 ({100 * zeros / len(d):.1f}%)"],
])

prof = []
for c in draft.columns:
    s = draft[c]
    num = pd.api.types.is_numeric_dtype(s)
    prof.append({"column": c, "dtype": str(s.dtype), "% missing": round(100 * (s.isna() | (s.astype(str) == "")).mean(), 1),
                 "distinct": s.nunique(), "min": s.min() if num else "", "max": s.max() if num else "",
                 "top values": "; ".join(f"{k or '(blank)'} ({v})" for k, v in s.value_counts().head(3).items())[:160]})
dd = d.drop(columns="month")
cprof = []
for c in dd.columns:
    s = dd[c]
    num = pd.api.types.is_numeric_dtype(s) or c == "date"
    cprof.append({"column": c, "dtype": str(s.dtype), "% missing": round(100 * s.isna().mean(), 2), "distinct": s.nunique(),
                  "min": s.min() if num else "", "max": s.max() if num else ""})

sample = RAW / "laneE_calls_port543_page_1.json"
raw_head = html.escape("\n".join(json.dumps(json.loads(sample.read_bytes())["features"][:2], indent=1).splitlines()[:20]))


def det(summary, content):
    return f"<details><summary>{summary}</summary>{content}</details>"


figures = (
    "".join(figs[:2])
    + "<h3>Proposed zone rules (E-Q2)</h3><p>Applied in order to each port's lat/lon; lower bound included, upper excluded. A port in no box gets no zone.</p>" + table(rules)
    + "<h3>Zone counts and port-count-by-cutoff table (D-02)</h3>" + table(cut_df)
    + "<h3>Ports between 0.75 and 2.25 calls/day (the ones the cutoff choice moves)</h3>" + table(between)
    + "<h3>Ports named in docs/03 (any match) below 2 calls/day</h3>" + table(named_low)
    + figs[3]
    + "<h3>Name matching: every candidate, every match</h3><p>exact = one match with identical name; partial = one match, name differs; ambiguous = several matches, or one row claimed by two candidates.</p>" + table(mt)
    + "<h3>Borderline ports</h3>" + table(border)
    + figs[2]
    + f"<h3>Control candidates: summary table</h3><p>Extras screen (a proposal, easy to change): outside the Z1–Z5 boxes, more than {C.MIN_KM:,} km from Hormuz, container ships ≥ {int(100 * C.MIN_CONTAINER_SHARE)}% of the ports database's vessel count, then the largest by that count per region ({', '.join(f'{k} {v}' for k, v in C.TOP_N.items())}). Colombo not included (D-02). The database does not state the period of its vessel count, so it is used only for this shortlist. Houston and Corpus Christi are shown because E-Q4 names them.<br>"
    + f"<b>'Look closely' marker (my choice, not a pass/fail threshold):</b> both comparisons (vs 2024 and vs 2025) sit more than {MARK_ALL} points (all ships) or {MARK_TANKER} points (tankers) on the same side of the priority-5 median. The priority ports are themselves part of that median. Percentages on very small tanker counts are noisy.</p>" + table(ctrl)
    + f"<h3>Control small multiples: monthly mean daily calls, 2024 = 100; black line = 28 Feb 2026; data to {fz} (last month partial)</h3><p>Tanker line may be cut off above 260.</p>" + "".join(cards)
    + f"<h3>Distance table for D-06a: all Z1–Z5 candidates sorted by distance from the Hormuz point ({hz['lat']:.4f}, {hz['lon']:.4f})</h3><p>Straight-line (haversine) distance, not sailing distance. No km threshold applied.</p>" + table(dist)
    + figs[4]
)

full_candidates = full.round({"lat": 4, "lon": 4, "avg_calls_2024": 2})
head = (det(f"Download table: {len(dl)} raw files", table(dl))
        + "<h3>Full candidate table (dim_port_draft.csv + 2024 average)</h3>" + det(f"all {len(full)} rows", table(full_candidates))
        + "<h3>First 10 rows of dim_port_draft.csv</h3>" + table(draft.head(10))
        + "<h3>First 10 daily rows (evidence data)</h3>" + table(dd.head(10))
        + "<h3>Raw JSON sample, first 20 lines (Karachi page 1, re-indented)</h3><pre>" + raw_head + "</pre>")
tail = "<h3>dim_port_draft.csv</h3>" + table(draft.tail(10)) + "<h3>Daily rows</h3>" + table(dd.tail(10))
profile = "<h3>dim_port_draft.csv</h3>" + table(pd.DataFrame(prof)) + "<h3>Daily rows</h3>" + table(pd.DataFrame(cprof))

files = []
for path, n in [(INTERIM / "dim_port_draft.csv", len(draft))]:
    files.append(tr([path.relative_to(ROOT).as_posix(), n, sha256(path)[:12]]))
files.append(tr(["data/raw/portwatch/laneE_calls_*_page_*.json (+ .meta.json)", f"{len(d):,}", "per file in download table"]))

problems = [
    f"{name['port2012']} averages {calls('port2012')} calls/day in 2024 while {name[sit]} nearby has {calls(sit)} (Q-E-4).",
    "'Vadinar', 'Muscat', 'Deendayal', 'JNPT' and 'Port Qasim' have no match on their own; Khasab is not in the database.",
    "The ports database has no field for sea or coast, so zones rest on hand-drawn lat/lon boxes.",
    f"Every downloaded port has a row for every day, including {zeros:,} zero-call rows. This is evidence for D-07 on {d.portid.nunique()} ports from 2024 only; Lane A / CP3a should test the full range. A zero does not show whether there was no ship or no AIS signal.",
    "AIS gaps or spoofing in the Gulf in 2026 (docs/02) can affect any post-February figure near Hormuz. The 2024 cutoff is not affected by the 2026 events.",
    "D-09 sets the download window as 2–3 Dec; Lane A's full download waits for the port list approved here.",
    "From general knowledge, not verified from this data: several extras (e.g. Algeciras, Tangier-Mediterranean, Kingston, Balboa, Manzanillo) are transshipment hubs, the reason D-02 gave for excluding Colombo.",
    "Control screen limits: it cannot see ports whose container share is under the limit, and straight-line distance says nothing about trade links.",
]

body = {
    "CP_ID": "CP1-E1", "TITLE": "Candidate port list, zones, cutoff and control candidates", "LANE": "E",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "SCRIPTS": "E_common.py, E_candidates.py, E01, E04_download_candidate_calls.py, E05_build_dim_port_draft.py, E06_checkpoint_E1.py",
    "REVIEWER": "Fatima",
    "WHAT_I_DID": "".join(f"<li>{x}</li>" for x in [
        "Logged Q-E-1 = A and Q-E-2 = A.",
        f"Proposed geographic zone boxes; {len(zp)} ports fall in Z1–Z5. Matched every docs/03 candidate name by case-insensitive contains.",
        f"Downloaded Daily_Ports_Data 2024-01-01 → {fz} for {d.portid.nunique()} ports (evidence only).",
        f"Counted the cutoffs, compared {len(controls)} control candidates, built the distance table and data/interim/dim_port_draft.csv.",
        "Applied no cutoff and chose no ports. data/clean/dim_port.csv has not been written."]),
    "KEY_NUMBERS_ROWS": key, "CHECK_ROWS": checks, "FIGURES": figures,
    "HEAD_TABLE": head, "TAIL_TABLE": tail, "PROFILE_TABLE": profile, "PDF_SIDE_BY_SIDE": "<p>None</p>",
    "PROBLEMS": "".join(f"<li>{x}</li>" for x in problems),
    "NEXT_STEPS": "".join(f"<li>{x}</li>" for x in [
        "Log your answers in docs/05_decisions_log.md.",
        "Write data/clean/dim_port.csv with exactly the approved ports and zones.",
        "E3: events table, then stop at CP1-E2."]),
    "FILES_ROWS": "".join(files),
}

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
a = page.index("<!--\n  HOW")
page = page[:a] + page[page.index("-->", a) + 3:]
s, e = page.index('<div class="q">'), page.index("<h2>9.")
page = page[:s] + "{{QUESTIONS}}\n\n" + page[e:]
page = page.replace("<h3>First 10 rows</h3>", "").replace("<h3>Last 10 rows</h3>", "<h3>Last 10 rows</h3>")
page = page.replace("</style>", "  pre{background:#f6f8fa;padding:8px;overflow:auto;font-size:12px}\n  table.t{display:block;overflow-x:auto}\n  summary{cursor:pointer;font-weight:600}\n</style>")
body["QUESTIONS"] = "".join(questions)
for k, v in body.items():
    page = page.replace("{{" + k + "}}", str(v))
assert "{{" not in page, page[page.index("{{"):][:80]
OUT.write_text(page, encoding="utf-8")
log(SCRIPT, "dim_port_draft.csv, laneE_calls_*", "reports/checkpoints/CP1-E1.html", f"{len(draft)}",
    "CP1-E1. Open: Q-E-3 to Q-E-22. STOPPED.")
print(OUT, OUT.stat().st_size)
print(cut_df.to_string(index=False))
print(between.to_string(index=False))
print(named_low.to_string(index=False))
print(looked[["port", "all vs 2024", "all vs 2025", "tanker vs 2024", "tanker vs 2025", "look closely", "flag"]].to_string(index=False))
print("screen_plain", [name[i] for i in screen_plain])
print("mismatch", mismatch.to_string())
for x in questions:
    import re
    print(re.sub("<[^>]+>", " ", x)[:900], "\n")
if "--figs" in __import__("sys").argv:
    dest = __import__("sys").argv[-1]
    for n, b in enumerate([*figs, cards[0], cards[5]], 1):
        open(f"{dest}/e1_{n}.png", "wb").write(base64.b64decode(b.split("base64,")[1].split('"')[0]))
