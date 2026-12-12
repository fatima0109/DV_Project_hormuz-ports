import sys; sys.path.insert(0,"scripts")
from EDA_common import *
m,c,ev,inc,meta=load()
pg=Page("EDA · Lane S3 · Pakistan, the core question","Questions: did Karachi and Port Qasim really gain ship calls after 28 Feb 2026, how much depends on the baseline chosen, and do ship-tracking counts agree with official port figures?")
K,Q,G="port543","port775","port431"; nm={K:"Karachi",Q:"Port Qasim",G:"Gwadar (raw counts only)"}
ctrl=meta.index[meta.control_group]
res={}
for w in ["Mar-freeze","May-Oct"]:
    t,base,cmp_=pct_table(m,w=w); cm=t.loc[t.index.intersection(ctrl)].median()
    res[w]=(t,cm)
# E3.1
fig,ax=plt.subplots(3,1,figsize=(11,9),sharex=True)
for a,pid in zip(ax,[K,Q,G]):
    s=m[m.port_id==pid].sort_values("date").set_index("date").portcalls; r=s.rolling(7).mean()
    hist=r[r.index.year.isin([2019,2022,2023,2024])].dropna().to_frame("v"); hist["doy"]=hist.index.month*100+hist.index.day; band=hist.groupby("doy").v.agg(["min","max"])
    z=r["2025-07-01":]; lo=[band["min"].get(x.month*100+x.day,np.nan) for x in z.index]; hi=[band["max"].get(x.month*100+x.day,np.nan) for x in z.index]
    a.fill_between(z.index,lo,hi,color="#dadce0",label="range of the 7-day mean, 2019 and 2022–24, same calendar day"); a.plot(z.index,z,color="#202124",lw=1.4,label="7-day mean"); a.axvline(pd.Timestamp("2026-02-28"),color="#555",ls=":")
    a.set_title(nm[pid]); a.set_ylabel("calls / day")
ax[0].legend(fontsize=7)
kr=m[(m.port_id==K)].sort_values("date").set_index("date").portcalls.rolling(7).mean()
band_hi=kr["2026-03-01":]; 
hist=kr[kr.index.year.isin([2019,2022,2023,2024])].dropna().to_frame("v"); hist["doy"]=hist.index.month*100+hist.index.day; bnd=hist.groupby("doy").v.max()
above=sum(1 for d,v in band_hi.dropna().items() if v>bnd.get(d.month*100+d.day,np.inf)); share=above/len(band_hi.dropna())*100
pg.add("E3.1","Karachi, Port Qasim and Gwadar against their own history",fig,
 obs=f"Karachi's 7-day mean is above the highest value seen on the same calendar day in 2019 and 2022–24 on {share:.0f}% of the days from 1 Mar 2026. Gwadar stays near zero throughout (raw counts only, context port).",
 why="Pakistan's ports sit outside the Gulf and are reached without passing the strait.",wrong="Comparing against four chosen years: 2020 and 2021 (pandemic) and 2025 are left out of the band. Calls rose before the conflict too in some months.",keep="Yes: this is V9.")
# E3.2 weak 2025
rows=[]
for pid in (K,Q):
    s=m[m.port_id==pid]
    for yr in range(2019,2027):
        d=s[s.yr==yr]
        rows.append((nm[pid],yr,d[d.doy<=228].portcalls.mean(),window(d).portcalls.mean(),window(d,"May-Oct").portcalls.mean()))
t2=pd.DataFrame(rows,columns=["port","year","Jan–Feb","Mar–freeze","May–Oct"])
fig,ax=plt.subplots(1,2,figsize=(10,4),sharey=True)
for a,pid in zip(ax,[K,Q]):
    s=t2[t2.port==nm[pid]]
    for col,lc in [("Jan–Feb","#9aa0a6"),("Mar–freeze","#1a73e8"),("May–Oct","#e8710a")]: a.plot(s.year,s[col],marker="o",color=lc,label=col)
    a.set_title(nm[pid]); a.set_xlabel("year")
ax[0].set_ylabel("calls / day"); ax[0].legend(fontsize=7)
k=t2[t2.port=="Karachi"].set_index("year")
pg.add("E3.2","Was 2025 a weak year?",fig,table=t2.pivot(index="year",columns="port").round(2),
 obs=f"Karachi's mean Mar–freeze calls/day: 2022 {k.loc[2022,'Mar–freeze']:.2f}, 2023 {k.loc[2023,'Mar–freeze']:.2f}, 2024 {k.loc[2024,'Mar–freeze']:.2f}, 2025 {k.loc[2025,'Mar–freeze']:.2f}, 2026 {k.loc[2026,'Mar–freeze']:.2f}. 2025 is the lowest of 2022–25, so a baseline of 2025 gives a larger gain than 2022–24. Before the war (Jan–Feb) 2026 was {k.loc[2026,'Jan–Feb']:.2f}, below 2025's {k.loc[2025,'Jan–Feb']:.2f}.",
 why="2022 was a very busy year, 2025 a quiet one; the choice of baseline moves the answer a lot.",wrong="Single years are noisy; port calls also reflect schedule and vessel-size changes.",keep="Yes: it motivates the baseline parameter.")
# E3.3 baseline sensitivity (headline)
fig,ax=plt.subplots(1,2,figsize=(12,4.5),sharey=True); tab=[]
for a,w in zip(ax,["Mar-freeze","May-Oct"]):
    t,cm=res[w]
    for i,b in enumerate(BASES):
        a.scatter([t.loc[K,b]*100],[i],color=UP,s=60,label="Karachi" if i==0 else None); a.scatter([t.loc[Q,b]*100],[i],color="#188038",s=60,marker="s",label="Port Qasim" if i==0 else None); a.scatter([cm[b]*100],[i],color="#5f6368",s=60,marker="D",label="control median" if i==0 else None)
        tab.append((w,b,t.loc[K,b]*100,t.loc[Q,b]*100,cm[b]*100,(t.loc[K,b]-cm[b])*100))
    a.axvline(0,color="#202124",lw=.8); a.set_yticks(range(len(BASES))); a.set_yticklabels(BASES); a.set_title(f"% change, window {w}"); a.set_xlabel("% change")
ax[0].legend(fontsize=7)
T=pd.DataFrame(tab,columns=["window","baseline","Karachi %","Qasim %","control median %","Karachi excess (pp)"])
a1=T[(T.window=="May-Oct")&(T.baseline=="2025")].iloc[0]; a2=T[(T.window=="May-Oct")&(T.baseline=="2022")].iloc[0]; d1=T[(T.window=="Mar-freeze")&(T.baseline==D) if False else (T.window=="Mar-freeze")&(T.baseline=="Mean 2022-24")].iloc[0]
lo,hi=T[T.window=="Mar-freeze"]["Karachi %"].min(),T[T.window=="Mar-freeze"]["Karachi %"].max()
pg.add("E3.3","Baseline sensitivity: the headline chart",fig,table=T.set_index(["window","baseline"]),
 obs=f"Karachi's change depends strongly on the baseline: {lo:+.0f}% to {hi:+.0f}% over the Mar–freeze window, and {T[T.window=='May-Oct']['Karachi %'].min():+.0f}% to {T[T.window=='May-Oct']['Karachi %'].max():+.0f}% over May–Oct. The proposal's two figures reproduce under May–Oct: {a1['Karachi %']:+.0f}% against 2025 and {a2['Karachi %']:+.0f}% against 2022. With the default baseline (pooled 2022–24, Mar–freeze) Karachi is {d1['Karachi %']:+.0f}% and Port Qasim {d1['Qasim %']:+.0f}%. Control ports changed by {d1['control median %']:+.0f}% (median). Karachi is above zero under every baseline in both windows.",
 why="The size of the gain depends on which years count as normal; the direction does not.",
 wrong="Baselines are our choice (D-05). Port calls count visits, not cargo; larger or smaller ships change what a call means. 'Pakistan gained' is a statement about calls.",keep="Yes: this is V11, the headline.")
# E3.4 excess
fig,ax=plt.subplots(figsize=(8,4)); Tm=T[T.window=="Mar-freeze"]; x=np.arange(len(BASES))
ax.bar(x-.2,Tm["Karachi excess (pp)"],.4,color=UP,label="Karachi"); ax.bar(x+.2,(Tm["Qasim %"]-Tm["control median %"]),.4,color="#188038",label="Port Qasim"); ax.set_xticks(x); ax.set_xticklabels(BASES,fontsize=7); ax.axhline(0,color="#202124",lw=.8); ax.set_ylabel("percentage points over control median"); ax.legend(); ax.set_title("Excess change over the control median, Mar–freeze")
pg.add("E3.4","Excess change = % change minus the control median",fig,
 obs=f"Karachi's excess over the control median ranges {Tm['Karachi excess (pp)'].min():+.0f} to {Tm['Karachi excess (pp)'].max():+.0f} percentage points; Port Qasim {(Tm['Qasim %']-Tm['control median %']).min():+.0f} to {(Tm['Qasim %']-Tm['control median %']).max():+.0f}.",
 why="Subtracting the control median removes movement that all ports share (seasonal or global).",wrong="The control group is small (13) and was chosen by reasoning, not matched.",keep="Yes: the metric parameter in V6.")
# E3.5 validation
v=pd.read_csv("data/clean/validation_v12.csv",encoding="utf-8-sig"); v["period_end"]=pd.to_datetime(v.period_end,dayfirst=True)
vb=v[v.match_status=="both"].copy()
fig,ax=plt.subplots(1,2,figsize=(11,4.2)); mx=max(vb.calls_reported.max(),vb.ais_calls.max())*1.05
for cl,mk in [("official","o"),("press","^")]:
    s=vb[vb.v12_class==cl]; ax[0].scatter(s.calls_reported,s.ais_calls,marker=mk,label=cl,s=30)
ax[0].plot([0,mx],[0,mx],color="#999",lw=.8); ax[0].set_xlabel("official / press total (calls)"); ax[0].set_ylabel("AIS calls, same dates"); ax[0].legend(); ax[0].set_title("AIS vs official totals (45° line = agreement)")
s=vb.sort_values("period_end"); ax[1].scatter(s.period_end,s.ratio_ais_to_official,c=["#1a73e8" if p=="port543" else "#188038" for p in s.port_id]); ax[1].axvline(pd.Timestamp("2026-02-28"),color="#555",ls=":"); ax[1].set_ylabel("AIS ÷ official"); ax[1].set_title("Ratio by period end (blue Karachi, green Qasim)")
rb=vb[vb.period_end<"2026-03-01"].ratio_ais_to_official; ra=vb[vb.period_end>="2026-03-01"].ratio_ais_to_official
pg.add("E3.5","Validation: ship-tracking counts vs official totals",fig,
 obs=f"{len(vb)} period totals can be compared with AIS ({int((v.match_status!='both').sum())} have no dates or no AIS match). AIS is {vb.ratio_ais_to_official.min():.2f}–{vb.ratio_ais_to_official.max():.2f} of the official number; mean {rb.mean():.2f} for periods ending before March 2026 and {ra.mean():.2f} for periods ending after ({len(ra)} periods). The ratio is lower in the later periods; the data cannot say whether that is a change in ship movements or in what the two sources count.",
 why="Official counts and AIS counts use different definitions (all vessel movements vs port calls detected by AIS).",
 wrong="Periods are long and overlap the war; only a handful of comparisons exist; official figures differ between sources (e.g. 1,751 vs 1,767 for the same KPT year).",keep="Yes: this is V12.")
# E3.6 ship type mix
cols=["portcalls_tanker","portcalls_container","portcalls_dry_bulk","portcalls_general_cargo","portcalls_roro"]; lab=["Tanker","Container","Dry bulk","General cargo","RoRo"]
fig,ax=plt.subplots(1,2,figsize=(11,4)); sh={}
for pid in (K,Q):
    for yr in (2025,2026):
        d=window(m); d=d[(d.port_id==pid)&(d.yr==yr)]; sh[(pid,yr)]=d[cols].sum()/d.portcalls.sum()*100
bt=np.zeros(4); xs=[nm[K]+" 2025",nm[K]+" 2026",nm[Q]+" 2025",nm[Q]+" 2026"]
for i,cn in enumerate(lab): vals=[sh[(K,2025)].iloc[i],sh[(K,2026)].iloc[i],sh[(Q,2025)].iloc[i],sh[(Q,2026)].iloc[i]]; ax[0].bar(xs,vals,bottom=bt,label=cn); bt+=np.array(vals)
ax[0].legend(fontsize=7); ax[0].set_ylabel("% of calls"); ax[0].tick_params(axis="x",labelsize=7); ax[0].set_title("Ship-type share, Mar–freeze")
for yr,col in [(2025,"#9aa0a6"),(2026,"#e8710a")]:
    d=window(m); d=d[(d.port_id==K)&(d.yr==yr)].portcalls_tanker; ax[1].hist(d,bins=range(0,8),alpha=.7,color=col,label=str(yr))
ax[1].legend(); ax[1].set_title("Karachi: daily tanker calls"); ax[1].set_xlabel("tanker calls per day")
kd={cn:(window(m)[(window(m).port_id==K)&(window(m).yr==2026)][cn].mean()-window(m)[(window(m).port_id==K)&(window(m).yr==2025)][cn].mean()) for cn in cols}
pg.add("E3.6","Ship-type mix at Karachi and Port Qasim",fig,
 obs=f"Karachi's tanker share rose from {sh[(K,2025)].iloc[0]:.1f}% (2025) to {sh[(K,2026)].iloc[0]:.1f}% (2026), container share {sh[(K,2025)].iloc[1]:.1f}% to {sh[(K,2026)].iloc[1]:.1f}%. In absolute terms the largest increase per day is in {lab[int(np.argmax(list(kd.values())))]} ({max(kd.values()):+.2f} calls/day).",
 why="More tanker calls fit fuel imports; more container calls fit trade shifting to Karachi.",wrong="A call by a ship of any size counts once; cargo volume is not known here.",keep="Yes: this is V10.")
# E3.8 petroleum imports vs Brent
try:
    o=pd.read_csv("data/clean/official_clean.csv",encoding="utf-8-sig"); o=o[(o.metric=="imports | 23. PETROLEUM CRUDE | quantity")&(o.period_type=="month")&o.value_std.notna()].copy()
    o["ms"]=pd.to_datetime(o.period_start,format="%m/%d/%Y"); o=o.sort_values("ms")
    bm=pd.read_csv("data/clean/brent_monthly.csv",encoding="utf-8-sig"); bm["ms"]=pd.to_datetime(bm.month_start,dayfirst=True)
    fig,ax=plt.subplots(2,1,figsize=(10,6),sharex=True); ax[0].plot(o.ms,o.value_std,marker="o",color="#188038"); ax[0].set_ylabel(f"crude imports ({o.unit_std.iloc[0]})"); ax[0].set_title("Pakistan crude oil imports (PBS), monthly"); ax[1].plot(bm.ms[bm.ms>=o.ms.min()],bm.brent_usd_avg[bm.ms>=o.ms.min()],color="#d93025"); ax[1].set_ylabel("Brent, USD"); ax[1].set_title("Brent monthly average (trading days)")
    ax[0].axvline(pd.Timestamp("2026-02-28"),color="#555",ls=":"); ax[1].axvline(pd.Timestamp("2026-02-28"),color="#555",ls=":")
    last=o.ms.max(); pg.add("E3.8","Pakistan crude imports vs Brent",fig,obs=f"{len(o)} monthly PBS crude-import figures, {o.ms.min():%b %Y} to {last:%b %Y}. The latest month available is {last:%b %Y}. Months PBS did not publish (Aug–Nov 2024 and May 2025) were filled from the next year's same-month column, as decided in Q-D-8.",why="Context for the Pakistan story: crude volumes against the oil price.",wrong="Different sources and months than the AIS series; the latest PBS months are not available.",keep="Maybe (context only).")
except Exception as e:
    pg.note(f"E3.8 could not be drawn from the data in this pass ({e}).")
pg.note("E3.7 (official cargo tonnes and TEU against ship calls, indexed) needs the KPT and PQA monthly series, which are available for only 9 months at KPT and as annual totals for PQA; it is left for the report team to decide whether to chart it.")
pg.save("reports/eda/EDA_S3.html"); print("EDA_S3 ok",pg.n,"sections")
print(T.round(1).to_string())
