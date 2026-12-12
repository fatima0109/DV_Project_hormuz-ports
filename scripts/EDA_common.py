"""Shared helpers for the Phase 4 exploratory analysis. Reads the frozen data/clean files only (read-only)."""
import base64, io, html, datetime
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"figure.dpi":110,"axes.spines.top":False,"axes.spines.right":False,"font.size":9,"axes.titlesize":10})
PHASES=["Pre-war","Shock","Blockade","MoU window","Renewed conflict"]
PCOL={"Pre-war":"#9aa0a6","Shock":"#d93025","Blockade":"#e8710a","MoU window":"#12a4af","Renewed conflict":"#7b3fa0"}
ZCOL={"Z1":"#b3261e","Z2":"#e8710a","Z3":"#1a73e8","Z4":"#188038","Z5":"#9334e6","Z6":"#5f6368"}
UP,DOWN="#1a73e8","#e8710a"   # diverging gain / loss, colour-blind safe
BASES=["2019","2022","2023","2024","2025","Mean 2022-24"]
def rd(p, dayfirst=False):
    d=pd.read_csv(p,encoding="utf-8-sig",low_memory=False); return d
def load():
    m=pd.read_pickle("data/interim/EDA/master.pkl"); c=pd.read_pickle("data/interim/EDA/choke.pkl")
    for d in (m,c):
        d["yr"]=d.date.dt.year; d["doy"]=d.date.dt.month*100+d.date.dt.day
    ev=pd.read_csv("data/clean/events_typed.csv",encoding="utf-8-sig"); ev["event_date"]=pd.to_datetime(ev.event_date,format="%m/%d/%Y")
    inc=pd.read_csv("data/clean/incidents_clean.csv",encoding="utf-8-sig"); inc["incident_date"]=pd.to_datetime(inc.incident_date,dayfirst=True)
    meta=m.drop_duplicates("port_id").set_index("port_id")[["port_name_std","country","zone","inside_hormuz","control_group","context_only","dist_hormuz_km","lat","lon"]]
    return m,c,ev,inc,meta
def window(df,w="Mar-freeze"):
    return df[(df.doy>=301)&(df.doy<=1127)] if w=="Mar-freeze" else df[(df.doy>=501)&(df.doy<=1031)]
def pct_table(m,col="portcalls",w="Mar-freeze"):
    d=window(m,w); d=d[~d.context_only]
    cmp_=d[d.yr==2026].groupby("port_id")[col].mean(); out={}; basev={}
    for b in BASES:
        bd=d[d.yr.isin([2022,2023,2024])] if b.startswith("Mean") else d[d.yr==int(b)]
        ba=bd.groupby("port_id")[col].mean(); basev[b]=ba
        out[b]=(cmp_-ba)/ba.replace(0,np.nan)
    return pd.DataFrame(out), pd.DataFrame(basev), cmp_
def b64(fig):
    buf=io.BytesIO(); fig.savefig(buf,format="png",bbox_inches="tight"); plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()
class Page:
    def __init__(s,title,intro): s.title=title; s.intro=intro; s.parts=[]; s.n=0
    def add(s,cid,title,fig=None,table=None,obs="",why="",wrong="",keep="",extra=""):
        s.n+=1
        img=f"<img src='data:image/png;base64,{b64(fig)}' style='max-width:100%'>" if fig is not None else ""
        tb=table if isinstance(table,str) else (table.to_html(border=0,classes='t',float_format=lambda x:f"{x:,.2f}") if table is not None else "")
        s.parts.append(f"<section><h3>{cid} · {html.escape(title)}</h3>{img}{tb}{extra}<ul class='four'><li><b>Observation:</b> {obs}</li><li><b>Possible explanation:</b> {why}</li><li><b>What could make this wrong:</b> {wrong}</li><li><b>Keep for dashboard? (suggestion, the group decides):</b> {keep}</li></ul></section>")
    def note(s,text): s.parts.append(f"<section><h3>Not done in this pass</h3><p>{text}</p></section>")
    def save(s,path):
        css="body{font:15px/1.5 system-ui;margin:2rem auto;max-width:1100px;padding:0 1rem;color:#202124}section{border-top:1px solid #ddd;padding:1rem 0}h1{margin-bottom:.2rem}ul.four{margin:.6rem 0;padding-left:1.1rem}ul.four li{margin:.2rem 0}table.t{border-collapse:collapse;font-size:13px}table.t td,table.t th{border-bottom:1px solid #ddd;padding:.2rem .6rem;text-align:right}.meta{color:#5f6368;font-size:13px}"
        open(path,"w",encoding="utf-8").write(f"<!doctype html><meta charset='utf-8'><title>{html.escape(s.title)}</title><style>{css}</style><h1>{html.escape(s.title)}</h1><p class='meta'>Generated {datetime.datetime.now():%d %b %Y %H:%M} from the frozen files in data/clean (freeze date 27 Nov 2026). Descriptive only: no cause is claimed. Windows: Mar–freeze = 1 Mar to 27 Nov; the default baseline is the pooled mean of 2022–24 over the same calendar window; context-only ports (Bandar Abbas, Gwadar) are left out of % change; low-confidence days are kept.</p><p>{s.intro}</p>{''.join(s.parts)}")
