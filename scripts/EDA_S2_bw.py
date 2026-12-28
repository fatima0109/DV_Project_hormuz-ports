"""EDA 2 (Winners and losers), black-and-white print edition.
Reads data/clean/port_day_master.csv only and writes reports/eda/formal/EDA_S2_formal.html.
Run from the repository root: python scripts/EDA_S2_bw.py"""
import base64, io
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"figure.dpi": 150, "font.family": "serif", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 11})
K, G, L = "black", "0.55", "0.85"
ZN = {"Z1": "Inside the Gulf", "Z2": "Just outside the strait", "Z3": "Pakistan", "Z4": "West India",
      "Z5": "Red Sea and Aden", "Z6": "Distant control ports"}
TYPES = {"portcalls_tanker": "Tanker", "portcalls_container": "Container", "portcalls_dry_bulk": "Dry bulk",
         "portcalls_general_cargo": "General cargo", "portcalls_roro": "RoRo"}

# ---------------- data ----------------
m = pd.read_csv("data/clean/port_day_master.csv", encoding="utf-8-sig", low_memory=False)
m["date"] = pd.to_datetime(m[["year", "month", "day"]])
a = m[~m.context_only].copy()
w = a[(a.month*100 + a.day).between(301, 1127)]
def change(b):
    n = w[w.year.isin(b)].groupby("port_id").portcalls.mean(); p = w[w.year == 2026].groupby("port_id").portcalls.mean()
    return (p - n)/n*100, n
t = m.drop_duplicates("port_id").set_index("port_id")[["port_name_std", "zone", "dist_hormuz_km", "lat", "lon", "control_group"]]
t["chg"], t["base"] = change([2022, 2023, 2024]); t["chg25"], _ = change([2025]); t = t.dropna(subset=["chg"])
t.loc["port775", "port_name_std"] = "Port Qasim"
def corr(s): return s.dist_hormuz_km.corr(s.chg), s.dist_hormuz_km.rank().corr(s.chg.rank())
f0 = lambda v: f"{v:+.0f}%".replace("-", "−")
f2 = lambda v: f"{v:.2f}".replace("-", "−")

# ---------------- page helpers ----------------
parts, nf, nt = [], [0], [0]
def fig_(fig, cap):
    b = io.BytesIO(); fig.savefig(b, format="png", bbox_inches="tight"); plt.close(fig); nf[0] += 1
    return f"<figure><img src='data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}'><figcaption><b>Figure {nf[0]}.</b> {cap}</figcaption></figure>"
def tab(head, rows, cap):
    nt[0] += 1
    return f"<table><caption><b>Table {nt[0]}.</b> {cap}</caption><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sec(title, body, find, inter, lim):
    parts.append(f"<section><h2>{len(parts)+1}. {title}</h2>{body}<p><b>Findings.</b> {find}</p><p><b>Interpretation.</b> {inter}</p><p><b>Limitations.</b> {lim}</p></section>")

# 1 profile
z0 = (m.portcalls == 0).mean()*100
sec("Data profile and quality", tab(["Property", "Value"], [
    ["Unit of analysis", "One port on one day"], ["Rows", f"{len(m):,}"], ["Ports", f"{m.port_id.nunique()} ({len(t)} compared, 2 shown for context only)"],
    ["Period", "1 January 2019 to 27 November 2026 (2,888 days)"], ["Duplicate port-days", int(m.duplicated(["port_id", "date"]).sum())],
    ["Missing values in ship calls", int(m.portcalls.isna().sum())], ["Port-days with zero calls", f"{z0:.1f}%"],
    ["Low-confidence port-days", f"{int(m.low_confidence.sum()):,}"], ["Outlier port-days", int(m.outlier_flag.sum())]], "Profile of the analysis table (port_day_master)"),
    "The table is complete: there are no duplicate port-days and no missing ship counts. The quality problem is of a different kind, because a recorded zero may be a real zero or a failure to detect ships.",
    "Uncertain days are flagged and retained. Deleting them would remove most Gulf observations after 28 February 2026 and hide the main effect.",
    "The low-confidence flag identifies days that may be unreliable. It cannot establish which individual zeros are wrong.")

# 2 distribution
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
ax[0].hist(m.portcalls.clip(upper=60), bins=range(0, 62, 2), color=L, edgecolor=K, lw=.6); ax[0].set(title="(a) Daily calls, all port-days", xlabel="ship calls per day (60 = 60 or more)", ylabel="port-days")
ax[1].hist(t.base, bins=np.logspace(-.2, 2.2, 22), color=L, edgecolor=K, lw=.6); ax[1].set_xscale("log"); ax[1].set(title="(b) Normal level of each port", xlabel="mean calls per day, 2022–24 (log scale)", ylabel="ports")
d = m.portcalls.describe()
sec("Distribution of ship calls", fig_(fig, "Distribution of daily ship calls and of the normal level of each port"),
    f"Daily calls are strongly right-skewed (skewness {m.portcalls.skew():.1f}). The median is {d['50%']:.0f} calls, the mean is {d['mean']:.1f} and the maximum is {d['max']:.0f}. The normal level of a port ranges from {t.base.min():.1f} to {t.base.max():.0f} calls per day.",
    "Raw counts would allow a few very large ports to dominate every comparison. The analysis therefore uses percentage change from each port's own normal level, and medians to summarise groups.",
    "Percentages can overstate change at small ports. Three ports have a normal level below one call per day (Berbera, Aden and Hudaydah).")

# 3 ranking
s = t.sort_values("chg"); h = len(s)//2
fig, ax = plt.subplots(1, 2, figsize=(10, 8.6), sharex=True)
for x, q, ti in [(ax[0], s.iloc[:h], "(a) Lower half"), (ax[1], s.iloc[h:], "(b) Upper half")]:
    x.barh(q.port_name_std.str.slice(0, 28), q.chg, color=[K if v < 0 else "white" for v in q.chg], edgecolor=K, lw=.8, height=.7)
    x.axvline(0, color=K, lw=.8); x.tick_params(axis="y", labelsize=8); x.set(title=ti, xlabel="% change in daily calls"); x.margins(y=.01)
fig.tight_layout()
rk = t.chg.rank().corr(t.chg25.rank()); top = s.iloc[::-1].head(4); low = s.head(4)
sec("Comparison of ports", fig_(fig, "Change in daily calls by port, March to November 2026 against 2022–24. Black bars are falls; white bars are rises"),
    f"Of {len(t)} ports, {(t.chg<0).sum()} fell and {(t.chg>=0).sum()} rose; {(t.chg<-50).sum()} fell by more than half. The largest rises were at " + ", ".join(f"{r.port_name_std} ({f0(r.chg)})" for r in top.itertuples()) + ". The largest falls were at " + ", ".join(f"{r.port_name_std} ({f0(r.chg)})" for r in low.itertuples()) + ".",
    f"The ranking does not depend on one choice of normal year. Using 2025 instead of 2022–24 gives a very similar order (Spearman {rk:.2f}).",
    "The ranking treats all ports equally, regardless of size, and measures visits and not cargo volume.")

# 4 geography
r = t[(t.lon.between(30, 82)) & (t.lat.between(5, 34))]
fig, ax = plt.subplots(figsize=(9, 4.7))
for q, mk, c in [(r[r.chg < 0], "v", K), (r[r.chg >= 0], "^", "white")]:
    ax.scatter(q.lon, q.lat, s=25+q.chg.abs()*2.2, marker=mk, facecolor=c, edgecolor="0.5" if c == K else K, lw=.7, alpha=.9, label="Fall" if c == K else "Rise")
ax.scatter([56.4], [26.6], marker="*", s=230, facecolor="white", edgecolor=K, zorder=5); ax.annotate("Strait of Hormuz", (56.4, 26.6), (58.5, 27.7), fontsize=9, arrowprops=dict(arrowstyle="-", lw=.6))
for n, dx, dy in [("El Sokhna", -1.2, -3.2), ("Aqaba", 1, 2), ("Karachi", .6, 1.5), ("Jaigad Port", -7, -.6), ("Jebel Ali", -3.5, -4.5), ("Khor Fakkan", 3.2, -2.6), ("Aden", 1, 1.6)]:
    q = r[r.port_name_std == n]
    if len(q): ax.annotate(n, (q.lon.iloc[0], q.lat.iloc[0]), (q.lon.iloc[0]+dx, q.lat.iloc[0]+dy), fontsize=8.5, arrowprops=dict(arrowstyle="-", lw=.5))
ax.set(xlabel="longitude (°E)", ylabel="latitude (°N)"); ax.grid(color="0.9", lw=.5); ax.set_axisbelow(True)
lg = ax.legend(loc="lower center", frameon=True, title="Larger symbol = larger change", fontsize=9, title_fontsize=9)
for hd in lg.legend_handles: hd.set_sizes([70])
z1 = t[t.zone == "Z1"]; up1 = z1[z1.chg >= 0]
sec("Geographical pattern", fig_(fig, "Location and direction of change in the study region (distant control ports not shown)"),
    f"Falls are concentrated inside the Gulf, where {(z1.chg<0).sum()} of {len(z1)} ports lost calls; the exception is {up1.port_name_std.iloc[0]} ({f0(up1.chg.iloc[0])}). Rises appear on the Red Sea, in Pakistan and on the west coast of India, next to ports that fell.",
    "The Gulf behaves as one affected region. Outside it, neighbouring ports moved in different directions, so location alone does not decide the outcome.",
    "The figure has no base map; the dashboard provides one. Zone boundaries were defined by the project team.")

# 5 distance
fig, ax = plt.subplots(1, 2, figsize=(10, 4)); o = t[t.zone != "Z1"]
for x, sets, ti in [(ax[0], [(z1, "o", K, "Inside the Gulf"), (o, "o", "white", "All other ports")], "(a) All ports"), (ax[1], [(o, "o", "white", "All other ports")], "(b) Without Gulf ports")]:
    al = pd.concat([q for q, *_ in sets])
    for q, mk, c, lb in sets: x.scatter(q.dist_hormuz_km, q.chg, marker=mk, s=26, facecolor=c, edgecolor=K, lw=.8, label=lb)
    k = np.polyfit(al.dist_hormuz_km, al.chg, 1); xs = np.array([al.dist_hormuz_km.min(), al.dist_hormuz_km.max()]); x.plot(xs, np.polyval(k, xs), color=K, ls="--", lw=1)
    x.axhline(0, color=G, lw=.6); x.set(title=ti, xlabel="distance to Hormuz (km)", ylabel="% change", ylim=(-105, 105)); x.legend(fontsize=8, loc="lower right")
fig.tight_layout(); ca, co = corr(t), corr(o)
sec("Relationship with distance from Hormuz", fig_(fig, "Distance from the strait and change in calls, with straight-line trend (dashed)") +
    tab(["Ports included", "Ports", "Pearson", "Spearman"], [["All", len(t), f2(ca[0]), f2(ca[1])], ["Without Gulf ports", len(o), f2(co[0]), f2(co[1])]], "Correlation between distance and change"),
    f"Across all ports there is a moderate rank relationship (Spearman {f2(ca[1])}). When the Gulf ports are removed it disappears (Spearman {f2(co[1])}).",
    "The apparent distance effect is the difference between the Gulf and everywhere else. Outside the Gulf, being farther from the strait did not make a gain more likely.",
    "Distance is measured directly and not along sea routes. Ports within a zone are not independent observations, so the coefficients are descriptive.")

# 6 before / after by zone
nb = w[w.year.between(2022, 2024)].groupby("port_id").portcalls.mean()
q = w[w.year.isin([2022, 2023, 2024, 2026])].assign(ix=lambda d: d.portcalls/d.port_id.map(nb)*100)
pm = q.groupby(["zone", "port_id", "year", "month"]).ix.mean().reset_index()
fig, ax = plt.subplots(figsize=(10, 4.2)); rows = []
for i, z in enumerate(ZN):
    b0, b1 = pm[(pm.zone == z) & (pm.year < 2026)].ix, pm[(pm.zone == z) & (pm.year == 2026)].ix
    for v, x, c in [(b0, i-.19, "white"), (b1, i+.19, "0.65")]:
        ax.boxplot(v, positions=[x], widths=.32, patch_artist=True, boxprops=dict(facecolor=c, edgecolor=K), medianprops=dict(color=K, lw=2), flierprops=dict(marker="o", ms=2.5, mfc="none", mec=G))
    y = w[(w.zone == z)]; zz = lambda s_: (s_.portcalls == 0).mean()*100
    rows.append([ZN[z], (t.zone == z).sum(), f0(t[t.zone == z].chg.median()).replace("−0%", "0%").replace("+0%", "0%"), f"{b0.median():.0f} → {b1.median():.0f}", f"{b1.quantile(.25):.0f} to {b1.quantile(.75):.0f}", f"{zz(y[y.year.between(2022,2024)]):.0f}% → {zz(y[y.year==2026]):.0f}%"])
ax.set_xticks(range(6), [v.replace(" the strait", "\nthe strait").replace(" control", "\ncontrol") for v in ZN.values()], fontsize=9); ax.set_xlim(-.6, 5.6); ax.axhline(100, color=K, lw=.7, ls=":"); ax.set_ylabel("index (100 = port's normal)")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc="white", ec=K), plt.Rectangle((0, 0), 1, 1, fc="0.65", ec=K)], labels=["2022–24", "2026"], fontsize=9, loc="upper left", ncol=2)
sec("Distribution before and after, by zone", fig_(fig, "Monthly index of each port, March to November. The thick line is the median; whiskers extend to 1.5 box lengths") +
    tab(["Zone", "Ports", "Median change", "Median index", "Middle 50% in 2026", "Zero-call days"], rows, "Zone summary, 2022–24 against 2026"),
    "Inside the Gulf the whole distribution moved down. The control ports hardly moved. Pakistan moved up as a pair. Just outside the strait, in West India and on the Red Sea the spread increased, which means ports in the same zone had different outcomes.",
    "The Gulf experienced a regional shift. Elsewhere the change is specific to individual ports, so a zone average alone would be misleading.",
    "Pakistan is represented by two ports only (Karachi and Port Qasim). Zero-call days inside the Gulf may partly reflect lost tracking signals.")

# 7 time
mm = a.assign(ym=a.date.dt.to_period("M").dt.to_timestamp()).groupby(["zone", "ym"]).portcalls.mean().unstack(0)
ix = (mm/mm["2022-01":"2024-12"].mean()*100)["2024-01":]
fig, ax = plt.subplots(2, 3, figsize=(10, 5), sharex=True, sharey=True)
for x, z in zip(ax.flat, ZN):
    for o_ in ZN: x.plot(ix.index, ix[o_], color="0.85", lw=.7)
    x.plot(ix.index, ix[z], color=K, lw=1.7); x.axhline(100, color=G, lw=.6, ls=":"); x.axvline(pd.Timestamp("2026-02-28"), color=K, lw=.8, ls="--"); x.set_title(ZN[z])
    x.xaxis.set_major_locator(matplotlib.dates.YearLocator()); x.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
for x in ax[:, 0]: x.set_ylabel("index")
fig.tight_layout(); g = lambda z, d_: f"{ix.loc[d_, z]:.0f}"
sec("Development over time", fig_(fig, "Monthly calls by zone (2022–24 mean = 100). Black: named zone; grey: other zones; dashed: 28 February 2026"),
    f"The Gulf fell from {g('Z1','2026-02-01')} in February to {g('Z1','2026-03-01')} in March 2026 and stayed below 50. Ports just outside the strait fell to {g('Z2','2026-03-01')} in March and then recovered to {g('Z2','2026-10-01')} by October. Pakistan and West India were already low before the conflict ({g('Z3','2026-02-01')} and {g('Z4','2026-02-01')} in February) and rose above normal only from May. The Red Sea zone was above normal in spring but fell to {g('Z5','2026-10-01')} by October.",
    "Only the Gulf shows an immediate and lasting change. The gains in Pakistan and West India began about two months after the conflict, so they should not be described as an instant diversion of ships.",
    "The index compares each month with a three-year average, so normal seasonal variation remains in the lines. November 2026 covers 27 days.")

# 8 ship mix
sh = {y: (lambda g_: g_.div(g_.sum(axis=1), axis=0)*100)(w[w.year == y].groupby("zone")[list(TYPES)].sum()) for y in (2025, 2026)}
df = sh[2026]-sh[2025]
fig, ax = plt.subplots(figsize=(8.6, 3.6)); ax.imshow(df.abs(), cmap="Greys", vmin=0, vmax=30, aspect="auto")
for i in range(6):
    for j in range(5): ax.text(j, i, f"{df.iloc[i,j]:+.1f}".replace("-", "−"), ha="center", va="center", color="white" if abs(df.iloc[i, j]) > 17 else K)
ax.set_xticks(range(5), TYPES.values()); ax.set_yticks(range(6), ZN.values()); ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
sec("Ship types", fig_(fig, "Change in the share of each ship type, 2026 minus 2025, in percentage points. Darker cells are larger changes in either direction"),
    f"The largest change is just outside the strait, where the tanker share fell by {abs(df.loc['Z2','portcalls_tanker']):.1f} points. Inside the Gulf the general cargo share rose by {df.loc['Z1','portcalls_general_cargo']:.1f} points while total calls fell.",
    "A higher share inside the Gulf does not mean more general cargo ships. It means that other types fell more.",
    "Shares describe composition only and must be read together with total calls.")

# 9 controls
c = t[t.control_group].sort_values("chg"); fig, ax = plt.subplots(figsize=(8, 4))
ax.axvspan(c.chg.min(), c.chg.max(), color="0.92"); ax.scatter(c.chg, c.port_name_std, color=K, s=22, label="Control port"); ax.axvline(c.chg.median(), color=K, ls="--", lw=.9, label="Control median")
kq = t[t.port_name_std.isin(["Karachi", "Port Qasim"])].sort_values("chg"); ax.scatter(kq.chg, kq.port_name_std, marker="D", facecolor="white", edgecolor=K, s=45, label="Pakistan"); ax.set_xlabel("% change in daily calls"); ax.legend(fontsize=8, loc="lower right")
kc, qs = t.loc["port543", "chg"], t.loc["port775", "chg"]
sec("Comparison with control ports", fig_(fig, "Change at distant control ports (shaded: their range) and at the two Pakistani ports"),
    f"The {len(c)} control ports changed by {f0(c.chg.min())} to {f0(c.chg.max())}, with a median of {f0(c.chg.median())}. Karachi ({f0(kc)}) lies above this range. Port Qasim ({f0(qs)}) lies inside it.",
    "Karachi's rise is larger than the ordinary movement seen at distant ports. Port Qasim's rise is not clearly distinguishable from it.",
    "Control ports were selected by reasoning and not by statistical matching, and the group is small.")

# 10 outliers
by = m[m.outlier_flag].groupby("year").size(); fig, ax = plt.subplots(figsize=(7, 2.8)); bb = ax.bar(by.index.astype(str), by, color=[L]*7+[K], edgecolor=K, lw=.8); ax.bar_label(bb, fontsize=9); ax.set_ylabel("flagged port-days")
sec("Outliers", fig_(fig, "Port-days flagged as outliers in each year (2026 in black, up to 27 November)"),
    f"In total {int(by.sum())} port-days ({by.sum()/len(m)*100:.1f}% of rows) lie far from the port's median for that year (robust z-score above 4). The number in 2026 ({by[2026]}) is more than twice that of any earlier year.",
    "The increase is itself evidence of disruption. The values were kept because removing them would delete part of the event under study.",
    "The rule cannot separate genuine surges from counting errors.")

parts.append("<section><h2>11. Summary and link to the dashboard</h2>" + tab(["Finding", "Dashboard visual"], [
    ["Losses are concentrated inside the Gulf", "V5 Port map"], ["50 of 68 ports fell; gains were scattered", "V6 Port ranking"],
    ["Distance matters only through the Gulf; outside it there is no relationship", "V7 Distance and change"], ["The Gulf moved as a group; three other zones became more varied", "V8 Box plot by zone"]], "How the exploration informed the design of dashboard D2") +
    "<p>The analysis is descriptive. It shows when and where ship calls changed; it does not prove the cause of any individual change.</p></section>")

css = """@page{size:A4;margin:18mm}body{font:11pt/1.5 'Times New Roman',Georgia,serif;color:#000;background:#fff;max-width:820px;margin:0 auto}
h1,h2,.sub{text-align:center}h1{font-size:19pt;margin:0 0 6px}h2{font-size:13.5pt;margin:22px 0 8px;break-after:avoid}.sub{margin:4px 0}hr{border:0;border-top:1px solid #000;margin:12px 0}
p{text-align:justify;margin:7px 0}figure{margin:10px 0;break-inside:avoid;text-align:center}img{max-width:100%}figcaption,caption{font-size:9.5pt;text-align:center;margin:4px 0}
table{border-collapse:collapse;margin:12px auto;font-size:10pt;border-top:1.5px solid #000;border-bottom:1.5px solid #000;break-inside:avoid}th{border-bottom:1px solid #000}th,td{padding:4px 12px;text-align:center}"""
open("reports/eda/formal/EDA_S2_formal.html", "w", encoding="utf-8").write(f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Exploratory Data Analysis 2</title><style>{css}</style><body>
<h1>Exploratory Data Analysis 2<br>Winners and Losers among Regional Ports</h1><p class="sub">Saneha Akhtar · CS 366 Data Visualization</p><p class="sub">Source: IMF PortWatch · Data to 27 November 2026</p><hr>
<p><b>Question.</b> Which ports lost or gained ship calls after 28 February 2026, where are they, and is the change related to distance from the Strait of Hormuz?</p>
<p><b>Method.</b> Mean daily calls from 1 March to 27 November 2026 are compared with the same months of 2022–24, separately for each port. Two context-only ports (Bandar Abbas and Gwadar) are excluded from percentage change. Low-confidence days are retained.</p>
{''.join(parts)}</body></html>""")
print("ok", rk, ca, co, "\n", df.round(1).to_string(), "\n", rows, "\n", by.to_dict())
