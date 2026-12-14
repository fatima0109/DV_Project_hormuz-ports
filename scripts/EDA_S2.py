import sys; sys.path.insert(0,"scripts")
from EDA_common import *
m,c,ev,inc,meta=load()
pg=Page("EDA · Lane S2 · Winners and losers","Questions: which ports lost and gained ship calls after 28 Feb 2026, where they are, whether distance from Hormuz relates to the change, and how robust the ranking is.")
t,base,cmp_=pct_table(m); t=t.join(meta[["port_name_std","country","zone","dist_hormuz_km","lat","lon","control_group"]])
D="Mean 2022-24"; tt=t.dropna(subset=[D]).copy(); ctrl=tt[tt.control_group]
# E2.1 ranked diverging bars, two baselines
fig,ax=plt.subplots(1,2,figsize=(13,13),sharey=False)
for a,b in zip(ax,[D,"2025"]):
    s=t.dropna(subset=[b]).sort_values(b); a.barh(s.port_name_std,s[b]*100,color=[UP if v>=0 else DOWN for v in s[b]]); a.axvline(0,color="#202124",lw=.8)
    a.tick_params(axis="y",labelsize=6); a.set_title(f"% change in daily calls, Mar–freeze 2026 vs baseline {b}"); a.set_xlabel("% change")
rk=tt[D].rank().corr(t["2025"].reindex(tt.index).rank())
loss=(tt[D]<-0.5).sum(); gain=(tt[D]>0.2).sum()
pg.add("E2.1","% change per port, two baselines",fig,
 obs=f"Of {len(tt)} ports, {int((tt[D]<0).sum())} fell and {int((tt[D]>=0).sum())} rose against the 2022–24 baseline; {loss} fell by more than half. The largest falls are in {', '.join(tt.sort_values(D).head(4).port_name_std)} (all Zone 1). The largest rises are {', '.join(f'{n} ({v*100:+.0f}%)' for n,v in tt.sort_values(D,ascending=False)[['port_name_std',D]].head(4).values)}. The ranking under the 2025 baseline correlates {rk:.2f} with the default ranking (Spearman).",
 why="The biggest losses are ports inside the Gulf; many gains are ports on the Red Sea and Indian west coast.",
 wrong="Ports with small baselines produce large percentages (a rise from 0.4 to 0.8 calls/day is +100%); use the baseline volume alongside. Some Gulf ports also have long zero runs and low-confidence days.",
 keep="Yes: this is V6.")
# E2.2 map-like scatter
fig,ax=plt.subplots(figsize=(11,6)); s=tt.dropna(subset=["lat","lon"])
sc=ax.scatter(s.lon,s.lat,c=s[D]*100,cmap="coolwarm_r",vmin=-100,vmax=100,s=20+s.index.map(lambda i:base.loc[i,D]*6),edgecolor="#202124",linewidth=.3)
ax.scatter([56.86],[26.3],marker="*",s=250,color="#202124"); ax.text(57.2,26.5,"Strait of Hormuz",fontsize=7)
plt.colorbar(sc,label="% change"); ax.set_xlabel("longitude"); ax.set_ylabel("latitude"); ax.set_title("% change by port location (no base map here; the dashboard map uses Tableau's)")
zmed=tt.groupby("zone")[D].median()
pg.add("E2.2","The same values on a map",fig,
 obs="Median % change by zone: "+", ".join(f"{z} {v*100:+.0f}%" for z,v in zmed.items())+". Zone 1 (inside or next to the Gulf) is far below the others; Zone 3 (Pakistan) has the highest median and Zone 4 is about zero.",
 why="Spatial pattern follows proximity to the strait and, for Pakistan, a route that avoids it.",
 wrong="Zones are our own boxes (decision D-03); the pattern depends on where the borders fall. Ports are not equally important.",keep="Yes: this is V5 (symbol map).")
# E2.3 distance vs change
x=tt.dist_hormuz_km; y=tt[D]*100
fig,ax=plt.subplots(figsize=(7,5))
for z,col in ZCOL.items():
    s=tt[tt.zone==z]; ax.scatter(s.dist_hormuz_km,s[D]*100,s=18,color=col,label=z)
k=np.polyfit(x,y,1); xs=np.linspace(x.min(),x.max(),50); ax.plot(xs,np.polyval(k,xs),color="#202124",lw=1)
ax.set_xlabel("distance to the strait (km)"); ax.set_ylabel("% change"); ax.legend(fontsize=7,ncol=3); ax.set_title("Distance from Hormuz vs % change")
pr=np.corrcoef(x,y)[0,1]; sp=x.rank().corr(y.rank())
pg.add("E2.3","Distance to Hormuz vs % change",fig,
 obs=f"Pearson r = {pr:.2f}, Spearman rho = {sp:.2f} (n={len(tt)}). The relationship is weaker as a straight line than as a rank order, because the loss is concentrated in the nearest ports and the rest are scattered around zero.",
 why="Proximity matters mostly inside the Gulf; farther away other factors dominate.",
 wrong="n is about 60 and the points are clustered by zone, so r overstates certainty. Not a causal estimate.",keep="Yes: this is V7.")
# E2.4 distribution by zone pre vs post
d=window(m); d=d[~d.context_only]; pre=d[d.yr.isin([2022,2023,2024])]; post=d[d.yr==2026]
fig,ax=plt.subplots(2,3,figsize=(12,6),sharey=False); rows=[]
for a,z in zip(ax.flat,["Z1","Z2","Z3","Z4","Z5","Z6"]):
    p0=pre[pre.zone==z].portcalls; p1=post[post.zone==z].portcalls
    a.boxplot([p0,p1],labels=["2022–24","2026"],showfliers=False); a.set_title(f"{z} (daily calls per port)")
    rows.append((z,p0.mean(),p1.mean(),(p0==0).mean()*100,(p1==0).mean()*100,post[post.zone==z].low_confidence.mean()*100))
pg.add("E2.4","Distribution of daily calls by zone, before and after",fig,
 table=pd.DataFrame(rows,columns=["zone","mean 2022–24","mean 2026","% zero days 2022–24","% zero days 2026","% low-confidence days 2026"]).set_index("zone"),
 obs="Zone 1 shifts to far lower values with many zero days in 2026; the other zones keep similar spreads. See the table for zero-day and low-confidence shares.",
 why="Zero days at Gulf ports can be real (no ships) or missing AIS coverage; the low-confidence flag marks the second possibility.",
 wrong="Box plots hide the zero spike; the zero share is shown in the table instead.",keep="Yes: this is V8.")
# E2.5 ship-type shares by zone
cols=["portcalls_tanker","portcalls_container","portcalls_dry_bulk","portcalls_general_cargo","portcalls_roro"]; lab=["Tanker","Container","Dry bulk","General cargo","RoRo"]
fig,ax=plt.subplots(1,2,figsize=(11,4),sharey=True); sh={}
for a,yr in zip(ax,[2025,2026]):
    g=window(m); g=g[(g.yr==yr)&(~g.context_only)].groupby("zone")[cols].sum(); g=g.div(g.sum(axis=1),axis=0)*100; sh[yr]=g; bt=np.zeros(len(g))
    for i,cn in enumerate(cols): a.bar(g.index,g[cn],bottom=bt,label=lab[i]); bt+=g[cn].values
    a.set_title(f"Share of calls by ship type, Mar–freeze {yr}"); 
ax[0].legend(fontsize=7)
z1=sh[2026].loc["Z1"]-sh[2025].loc["Z1"]
pg.add("E2.5","Ship-type mix by zone, 2025 vs 2026",fig,
 obs="Largest change in share, by zone (percentage points, 2026 minus 2025): "+"; ".join(f"{z} {lab[(sh[2026].loc[z]-sh[2025].loc[z]).abs().values.argmax()]} {(sh[2026].loc[z]-sh[2025].loc[z]).values[(sh[2026].loc[z]-sh[2025].loc[z]).abs().values.argmax()]:+.1f}" for z in sh[2026].index)+".",
 why="A change in mix can come from a type that stopped calling or from another type growing.",wrong="Shares hide the totals; a zone with falling traffic can show a rising share for any type.",keep="Maybe.")
# E2.6 zone indexed monthly
mz=m[~m.context_only].groupby(["zone","date"]).portcalls.mean().reset_index(); mz["ym"]=mz.date.dt.to_period("M").dt.to_timestamp()
mm=mz.groupby(["zone","ym"]).portcalls.mean().unstack(0)
bs=mm["2022-01":"2024-12"].mean(); ix=(mm/bs*100)["2022-01":]
fig,ax=plt.subplots(figsize=(10,4.5))
for z in ix.columns: ax.plot(ix.index,ix[z],color=ZCOL[z],label=z,lw=1.4)
ax.axvline(pd.Timestamp("2026-02-28"),color="#555",ls=":"); ax.axhline(100,color="#999",lw=.6); ax.set_ylabel("index (2022–24 mean = 100)"); ax.legend(ncol=6,fontsize=7); ax.set_title("Monthly mean daily calls per port, by zone")
nov=ix.loc["2026-03":].min(); 
pg.add("E2.6","Zone-level indexed time series",fig,
 obs="Lowest monthly index from March 2026, by zone: "+", ".join(f"{z} {v:.0f}" for z,v in nov.items())+f". Zone 1 first drops below 50 in {ix['Z1'][ix['Z1']<50].index.min():%b %Y}.",
 why="Zone 1 diverges at the start of the conflict; other zones move within ±20 of the baseline.",wrong="Index uses a pooled 2022–24 mean, so seasonal months differ from it by construction.",keep="Maybe (could replace V8).")
# E2.7 control spread
fig,ax=plt.subplots(figsize=(8,4)); cc=ctrl.sort_values(D)
ax.scatter(cc[D]*100,cc.port_name_std,color="#5f6368"); ax.axvline(cc[D].median()*100,color="#202124",ls="--",lw=.8)
for pid,nm,col in [("port543","Karachi",UP),("port775","Port Qasim",UP)]:
    ax.scatter([t.loc[pid,D]*100],[nm],color=col,marker="D")
ax.set_xlabel("% change vs 2022–24 baseline"); ax.set_title("Control ports (grey), their median (dashed), Karachi and Port Qasim (diamonds)")
pg.add("E2.7","Control-group spread",fig,
 obs=f"13 control ports (chosen in advance as unaffected by Hormuz): median {cc[D].median()*100:+.1f}%, range {cc[D].min()*100:+.0f}% to {cc[D].max()*100:+.0f}%. Karachi ({t.loc['port543',D]*100:+.0f}%) and Qasim ({t.loc['port775',D]*100:+.0f}%) are: Karachi {'above the top of' if t.loc['port543',D]>cc[D].max() else 'inside'} the control range, Port Qasim {'above the top of' if t.loc['port775',D]>cc[D].max() else 'inside (near its upper end)'} it.",
 why="Controls define normal movement over this period for ports far from the strait.",wrong="Controls were picked by reasoning, not matched statistically; 13 ports is a small reference group.",keep="Yes (feeds the excess-change measure in V6, V11).")
# E2.8 outliers
f=m[m.outlier_flag&(m.yr>=2025)].copy(); f["port_med"]=f.groupby("port_id").port_id.transform(lambda s:m[m.port_id==s.iloc[0]].portcalls.median()); f["dev"]=(f.portcalls-f.port_med).abs()
top=f.sort_values("dev",ascending=False).head(20)[["date","port_name_std","zone","portcalls","port_med","low_confidence"]].copy(); top["date"]=top.date.dt.strftime("%Y-%m-%d")
by=m[m.outlier_flag].groupby("yr").size()
pg.add("E2.8","Outlier review: top 20 flagged port-days (2025 on)",None,table=top.set_index("date"),
 obs=f"{int(m.outlier_flag.sum())} port-days are flagged in total ({', '.join(f'{y}: {n}' for y,n in by.items())}). The table lists the 20 largest deviations from the port's own median since 2025.",
 why="The flag marks values far from the port-year median (robust z above 4); values are kept, not changed.",
 wrong="The flag cannot tell real surges from counting errors.",keep="No (report section on data quality).")
pg.save("reports/eda/EDA_S2.html"); print("EDA_S2 ok",pg.n,"sections")
