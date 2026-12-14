import sys; sys.path.insert(0,"scripts")
from EDA_common import *
m,c,ev,inc,meta=load()
pg=Page("EDA · Lane S1 · The Hormuz shock","Questions: how fast did Hormuz traffic fall, which ship types, did oil or incidents move with it, did other chokepoints change, and is the drop seasonal?")
H=c[c.choke_name=="Strait of Hormuz"].sort_values("date").set_index("date")
h=H.n_total; r7=h.rolling(7).mean(); m25=h["2025"].mean()
hi=ev[ev.confidence=="high"]
# E1.1
fig,ax=plt.subplots(2,1,figsize=(11,7))
ax[0].plot(h.index,h,color="#c5c8cc",lw=.5); ax[0].plot(r7.index,r7,color="#202124",lw=1.4); ax[0].set_title("Hormuz daily transits, 2019 to freeze (grey = daily, black = 7-day mean)"); ax[0].set_ylabel("transits / day")
for ph,col in PCOL.items():
    s=H[H.crisis_phase==ph]
    if ph!="Pre-war" and len(s): ax[0].axvspan(s.index.min(),s.index.max(),color=col,alpha=.12)
z=h["2025-10-01":]; zr=r7["2025-10-01":]
# band: range of the 7-day mean over 2019-2025 by calendar day
b=r7[:"2025-12-31"].dropna().to_frame("v"); b["doy"]=b.index.month*100+b.index.day
band=b.groupby("doy").v.agg(["min","max"])
d26=zr.index; lo=[band["min"].get(x.month*100+x.day,np.nan) for x in d26]; hi_=[band["max"].get(x.month*100+x.day,np.nan) for x in d26]
ax[1].fill_between(d26,lo,hi_,color="#dadce0",label="2019–2025 range of the 7-day mean (same calendar day)")
ax[1].plot(z.index,z,color="#c5c8cc",lw=.6); ax[1].plot(zr.index,zr,color="#202124",lw=1.6,label="7-day mean")
for _,e in hi.iterrows():
    if e.event_date>=pd.Timestamp("2025-10-01"): ax[1].axvline(e.event_date,color=PCOL.get(e.crisis_phase,"#555"),lw=.8,ls=":"); ax[1].text(e.event_date,ax[1].get_ylim()[1]*.97,e.event_id,fontsize=6,rotation=90,va="top")
ax[1].set_title("Zoom: Oct 2025 to freeze, high-confidence events marked (E01 = 28 Feb 2026)"); ax[1].legend(loc="upper right",fontsize=7)
below=r7["2026-02-28":][r7["2026-02-28":]<0.2*m25]; days20=(below.index.min()-pd.Timestamp("2026-02-28")).days
ph_mean=H.groupby("crisis_phase").n_total.mean()
pg.add("E1.1","Daily Hormuz transits, 7-day mean, events marked",fig,
 obs=f"2025 averaged {m25:.1f} transits/day. The 7-day mean first fell below 20% of that on {below.index.min():%d %b %Y}, {days20} days after 28 Feb. Mean per phase: Pre-war {ph_mean['Pre-war']:.1f}, Shock {ph_mean['Shock']:.1f}, Blockade {ph_mean['Blockade']:.1f}, MoU window {ph_mean['MoU window']:.1f}, Renewed conflict {ph_mean['Renewed conflict']:.1f}. The last 30 days averaged {h[-30:].mean():.1f}; {int((h['2026-02-28':]==0).sum())} of {len(h['2026-02-28':])} days since 28 Feb had zero transits.",
 why="The timing follows the start of the conflict and the closure statements in the event table. The MoU window is the only phase with a partial recovery.",
 wrong="AIS coverage in the Gulf may fall in a conflict (jamming, ships switching transponders off), so some of the fall could be missing counts rather than missing ships. Hormuz days from 28 Feb are marked low-confidence for that reason.",
 keep="Yes: this is V1.")
# E1.2
types=["n_tanker","n_container","n_dry_bulk","n_general_cargo","n_roro"]; lab=["Tanker","Container","Dry bulk","General cargo","RoRo"]
pm=H.groupby("crisis_phase")[types].mean().reindex(PHASES)
fig,ax=plt.subplots(figsize=(9,4)); w=.16
for i,t in enumerate(types): ax.bar(np.arange(5)+i*w-0.32,pm[t],w,label=lab[i])
ax.set_xticks(range(5)); ax.set_xticklabels(PHASES); ax.set_ylabel("mean transits / day"); ax.legend(fontsize=7); ax.set_title("Hormuz transits per day by ship type and phase")
tk=pm.loc["MoU window","n_tanker"]; 
pg.add("E1.2","Transits by ship type, pre-war vs each phase",fig,
 obs=f"Every type fell. Tankers went from {pm.loc['Pre-war','n_tanker']:.1f}/day pre-war to {pm.loc['Shock','n_tanker']:.1f} in the Shock phase; containers from {pm.loc['Pre-war','n_container']:.1f} to {pm.loc['Shock','n_container']:.1f}. In the MoU window tankers recovered to {tk:.1f}/day; the other types stayed below {pm.loc['MoU window',['n_container','n_dry_bulk','n_general_cargo','n_roro']].max():.1f}.",
 why="Tankers are the largest pre-war group, so they dominate any recovery.",
 wrong="Counts are transits, not tonnage; type shares by size may differ. Phase lengths differ (27 to 2,615 days).",
 keep="Yes: this is V2 (as indexed small multiples).")
# E1.3
per={"2025":h["2025"],"Mar–May 2026":h["2026-03-01":"2026-05-31"],"Jun–Jul 2026":h["2026-06-01":"2026-07-31"],"Aug–freeze 2026":h["2026-08-01":]}
fig,ax=plt.subplots(figsize=(8,4)); ax.boxplot(list(per.values()),labels=list(per.keys()),showfliers=True); ax.set_ylabel("transits / day"); ax.set_title("Distribution of daily Hormuz transits")
rows=[(k,v.median(),v.quantile(.9),v.max(),(v==0).mean()*100) for k,v in per.items()]
pg.add("E1.3","Distribution of daily transits by period",fig,
 table=pd.DataFrame(rows,columns=["period","median","90th pct","max","% days at zero"]).set_index("period"),
 obs=f"The shift is of the whole distribution, not a few busy days: 2025 median {per['2025'].median():.0f}/day, Mar–May 2026 median {per['Mar–May 2026'].median():.0f}, Jun–Jul {per['Jun–Jul 2026'].median():.0f}, Aug–freeze {per['Aug–freeze 2026'].median():.0f}. The busiest day after 28 Feb had {int(h['2026-03-01':].max())} transits.",
 why="Consistent with a sustained restriction rather than a short disruption.",wrong="Small counts per day make medians coarse.",keep="Maybe (a box plot is useful for the report, V8 uses the idea for ports).")
# E1.4 weekly transits vs Brent
dm=m.drop_duplicates("date").set_index("date").sort_index()
wk=pd.DataFrame({"transits":h.resample("W").mean(),"brent":dm.brent_usd.where(~dm.brent_imputed).resample("W").mean()}).dropna()
wk["phase"]=[H.crisis_phase.asof(i) for i in wk.index]
fig,ax=plt.subplots(figsize=(8,5))
for ph in PHASES:
    s=wk[wk.phase==ph]; ax.scatter(s.transits,s.brent,s=14,color=PCOL[ph],label=ph,alpha=.8)
s=wk["2026-02-22":]; ax.plot(s.transits,s.brent,color="#202124",lw=.6,alpha=.6)
ax.set_xlabel("Hormuz transits / day (weekly mean)"); ax.set_ylabel("Brent, USD / barrel (trading days)"); ax.legend(fontsize=7); ax.set_title("Weekly Hormuz transits vs Brent; line joins the weeks from 22 Feb 2026")
pre=wk[wk.phase=="Pre-war"]; post=wk["2026-03-01":]
bpk=dm.brent_usd.idxmax()
pg.add("E1.4","Weekly transits vs Brent",fig,
 obs=f"Pre-war weeks sit at {pre.transits.mean():.0f} transits/day and {pre.brent.mean():.0f} USD (2019 to Feb 2026). From March 2026 transits are below {post.transits.max():.0f} and Brent ranges {post.brent.min():.0f}–{post.brent.max():.0f} USD; the peak was {dm.brent_usd.max():.2f} on {bpk:%d %b %Y}. Within 2026 weeks the correlation is {post.transits.corr(post.brent):.2f} (n={len(post)}).",
 why="The fall in transits and the rise in Brent start at the same time; the data cannot separate them from other events.",
 wrong="Both series trend over time; a correlation of two trending series says little. Describe only.",keep="Yes: this is V3 (connected scatter).")
# E1.5 incidents vs transits
iw=dm.incidents_day.fillna(0).resample("W").sum(); tw=h.resample("W").mean()
d=pd.DataFrame({"inc":iw,"tr":tw})["2026-03-01":]
lag=[(k,d.inc.corr(d.tr.shift(-k)),len(d.dropna())) for k in range(4)]
fig,ax=plt.subplots(figsize=(6,4)); ax.scatter(d.inc,d.tr.shift(-1),s=14,color="#7b3fa0"); ax.set_xlabel("incidents in the week"); ax.set_ylabel("transits/day next week"); ax.set_title("Incidents vs next week's Hormuz transits (from 1 Mar 2026)")
pg.add("E1.5","Incidents per week vs transits the following week",fig,
 table=pd.DataFrame(lag,columns=["lag (weeks)","correlation","n weeks"]).set_index("lag (weeks)"),
 obs=f"Correlations between weekly incident counts (all JMIC rows) and transits {lag[0][0]}–{lag[3][0]} weeks later are {', '.join(f'{x[1]:.2f}' for x in lag)}, on {len(d)} weeks.",
 why="With transits already near zero after March there is little variation to explain.",wrong="Small n, all incidents counted (not only Hormuz), strong autocorrelation. Treat as descriptive.",keep="No (weak, small n).")
# E1.6 other chokepoints
fig,ax=plt.subplots(figsize=(10,4)); out=[]
for nme,col in [("Strait of Hormuz","#d93025"),("Bab el-Mandeb Strait","#1a73e8"),("Suez Canal","#188038"),("Cape of Good Hope","#5f6368")]:
    s=c[c.choke_name==nme].sort_values("date").set_index("date").n_total; base=s["2025"].mean(); w=(s.resample("W").mean()/base*100)["2024-07":]
    ax.plot(w.index,w,label=nme,color=col,lw=1.2); out.append((nme,base,s["2026-03-01":].mean()))
ax.axvline(pd.Timestamp("2026-02-28"),color="#555",ls=":"); ax.set_ylabel("index (2025 mean = 100)"); ax.legend(fontsize=7); ax.set_title("Weekly transits at four chokepoints, indexed to 2025")
pg.add("E1.6","Re-routing check: other chokepoints",fig,
 table=pd.DataFrame([(n,b,a,a/b*100) for n,b,a in out],columns=["chokepoint","2025 mean/day","Mar–freeze 2026 mean/day","2026 as % of 2025"]).set_index("chokepoint"),
 obs="; ".join(f"{n}: {a/b*100:.0f}% of its 2025 level" for n,b,a in out)+". The other three chokepoints did not fall at the same time.",
 why="No sign in this data of ships being pushed onto the Red Sea, Suez or Cape routes in larger numbers.",
 wrong="Only four chokepoints; ships that stopped sailing altogether would not appear anywhere.",keep="Maybe (supports the message that the shock was local).")
# E1.7 incidents by zone and type
t=inc.groupby(["incident_zone","event_type_cat"]).size().unstack(fill_value=0)
t=t.loc[t.sum(axis=1).sort_values().index]
fig,ax=plt.subplots(figsize=(9,4.5)); left=np.zeros(len(t))
cols=["#d93025","#e8710a","#fbbc04","#188038","#1a73e8","#9aa0a6"]
for i,cn in enumerate(t.columns): ax.barh(t.index,t[cn],left=left,label=cn,color=cols[i%6]); left+=t[cn].values
ax.legend(fontsize=7); ax.set_xlabel("incidents (213 after de-duplication)"); ax.set_title("Incidents by zone and event type")
prec=inc.coord_precision.value_counts()
pg.add("E1.7","Incident locations by zone and event type",fig,
 obs=f"The largest zones are {', '.join(f'{z} ({int(v)})' for z,v in t.sum(axis=1).sort_values(ascending=False).head(3).items())}. Coordinates: {prec.get('zone',0)} rows sit at a zone point, {prec.get('none',0)} have no coordinates and {prec.get('position',0)} carry a written position.",
 why="Locations are free text in the reports, mapped to zones by keywords and a reviewed list.",
 wrong="Most coordinates are zone points, not exact positions; the map shows zones, not ships. The review decisions (dates, zones) were assigned by cautious rules, not by a person reading each row.",keep="Yes: this is V4 (zone-level map).")
# E1.8 seasonality
fig,ax=plt.subplots(figsize=(8,4)); mm=h.groupby([h.index.year,h.index.month]).mean().unstack(0)
for y in range(2019,2026): ax.plot(mm.index,mm[y],color="#9aa0a6",lw=1)
ax.plot(mm.index,mm[2026],color="#d93025",lw=2,label="2026"); ax.plot([],[],color="#9aa0a6",label="2019–2025"); ax.legend(); ax.set_xlabel("month"); ax.set_ylabel("transits / day"); ax.set_title("Hormuz monthly transits, one line per year")
fm=[(y,mm.loc[2,y],mm.loc[3,y]) for y in range(2019,2026)]
pg.add("E1.8","Seasonality: monthly transits by year",fig,
 obs=f"In 2019–2025 March was within {max(abs(b-a)/a for _,a,b in fm)*100:.0f}% of February in every year (range {min(b/a for _,a,b in fm)*100-100:+.0f}% to {max(b/a for _,a,b in fm)*100-100:+.0f}%). In 2026 the monthly mean fell from {mm.loc[2,2026]:.0f} in February to {mm.loc[3,2026]:.0f} in March and stayed below {mm.loc[4:,2026].max():.0f}.",
 why="The Feb→Mar change in 2026 is far outside the normal seasonal movement.",wrong="Only seven comparison years.",keep="Maybe (a footnote on V1).")
pg.save("reports/eda/EDA_S1.html"); print("EDA_S1 ok",pg.n,"sections")
