"""CP6 insight checker: recomputes the numbers behind each insight card from data/clean and tests robustness across baselines."""
import sys; sys.path.insert(0,"scripts")
from EDA_common import *
m,c,ev,inc,meta=load()
H=c[c.choke_name=="Strait of Hormuz"].sort_values("date")
out={}
ph=H[H.date>="2026-02-28"].groupby("crisis_phase").agg(n=("n_total","mean"),tank=("n_tanker","mean"),cont=("n_container","mean"),dry=("n_dry_bulk","mean")).round(1)
pre=H[(H.yr==2025)][["n_tanker","n_container","n_dry_bulk","n_general_cargo","n_roro"]].mean()
first_low={}
for col in ["n_tanker","n_container","n_dry_bulk","n_general_cargo","n_roro"]:
    r=H.set_index("date")[col].rolling(7).mean(); b=pre[col]
    s=r["2026-02-28":]; d=s[s<0.2*b]; first_low[col]=str(d.index[0].date()) if len(d) else "never"
w=H.set_index("date").resample("W").agg({"n_total":"mean","brent_usd":"mean"})
w26=w["2026-02-28":]; r_early=w26[:"2026-04-30"].corr().iloc[0,1]; r_late=w26["2026-05-01":].corr().iloc[0,1]
t,base,cmp_=pct_table(m); ctrl=meta.index[meta.control_group]
names=meta.port_name_std if "port_name_std" in meta else None
def pc(name,b="Mean 2022-24"):
    pid=meta.index[meta.port_name_std==name][0]; return round(t.loc[pid,b]*100,1) if pid in t.index else None
bypass={n:{b:pc(n,b) for b in BASES} for n in ["Fujairah","Port of Sohar","Khor Fakkan"]}
rob={n:{b:pc(n,b) for b in BASES} for n in ["Karachi","Muhammad Bin Qasim","El Sokhna","Jebel Ali"]}
cm={b:round(t.loc[t.index.intersection(ctrl),b].median()*100,1) for b in BASES}
z1={b:round(t[t.index.isin(meta.index[meta.zone=="Z1"])][b].median()*100,1) for b in BASES}
inc_z=inc.incident_zone.value_counts().to_dict()
print("phases",ph.to_dict());print("first below 20% (7d mean)",first_low)
print("brent corr weekly: Mar-Apr",round(r_early,2),"May-Nov",round(r_late,2))
print("bypass",bypass);print("robust",rob);print("ctrl median",cm);print("Z1 median",z1);print("incidents",inc_z)
