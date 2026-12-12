"""Expected values for the dashboard QA (CP5). Computed from the frozen data/clean files (pooled means over valid port-days)."""
import sys; sys.path.insert(0,"scripts")
from EDA_common import *
import csv
m,c,ev,inc,meta=load()
t,base,cmp_=pct_table(m); ctrl=meta.index[meta.control_group]
rows=[]
ports=[("port543","Karachi"),("port775","Muhammad Bin Qasim"),("port744","Jebel Ali"),("port743","Mina Al Ahmadi"),("port828","El Sokhna")]
for b in ["Mean 2022-24","2025","2019"]:
    for pid,n in ports: rows.append((f"% change, {n}, baseline {b}, window Mar-freeze, all ship types",round(t.loc[pid,b]*100,2),"%"))
for b in ["Mean 2022-24","2025","2019"]: rows.append((f"Control median % change, baseline {b}, window Mar-freeze",round(t.loc[ctrl.intersection(t.index),b].median()*100,2),"%"))
H=c[c.choke_name=="Strait of Hormuz"]; rows.append(("Hormuz mean transits per day, 2025",round(H[H.yr==2025].n_total.mean(),2),"transits/day"))
dm=m.drop_duplicates("date"); rows.append(("Brent peak (USD) on 2026-04-07",float(dm.loc[dm.date=="2026-04-07","brent_usd"].iloc[0]),"USD"))
assert len(rows)==20
import os; os.makedirs("tableau",exist_ok=True)
with open("tableau/expected_values_cp5.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["check","expected","unit"]); w.writerows(rows)
body="".join(f"<tr><td>{i+1}</td><td>{r[0]}</td><td style='text-align:right'>{r[1]}</td><td>{r[2]}</td><td>&#9744;</td></tr>" for i,r in enumerate(rows))
open("reports/checkpoints/CP5-qa.html","w",encoding="utf-8").write(f"""<!doctype html><meta charset='utf-8'><title>CP5 · Dashboard QA, expected numbers</title><style>body{{font:15px/1.5 system-ui;margin:2rem auto;max-width:1000px}}td,th{{border-bottom:1px solid #ddd;padding:.3rem .6rem;text-align:left}}</style>
<h1>CP5 · Dashboard QA: 20 expected numbers</h1><p>Computed in Python from the frozen files (pooled mean of valid port-days; context-only ports left out; control median over the 13 control ports; default parameters: window Mar–freeze, ship type All). Read the value in Tableau (parameters set as stated) and tick when it matches to rounding.</p>
<table><tr><th>#</th><th>Check</th><th>Expected</th><th>Unit</th><th>Matches</th></tr>{body}</table>""")
for r in rows: print(r)
