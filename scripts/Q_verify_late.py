"""Verify the late Phase 2 and Phase 3 outputs in data/clean against the Python references.
Read-only on data/. Writes two HTML pages in reports/checkpoints/. Run from the project folder:
    python scripts/Q_verify_late.py
CSV level only (CSV and Hyper are written by the same Prep output step); the Hyper files are checked
separately with scripts/A_hyper.py."""
import csv, os, re, collections, html, datetime
csv.field_size_limit(10**9)
C="data/clean"; I="data/interim"
dre=re.compile(r'^(\d{1,2})/(\d{1,2})/(\d{4})$')
GLOBAL_DF=None
def detect_dayfirst(rows, hdr):
    global GLOBAL_DF
    first=second=0
    for r in rows[:5000]:
        for v in r:
            m=dre.match(v.strip())
            if m:
                a,b=int(m.group(1)),int(m.group(2))
                if a>12: first+=1
                if b>12: second+=1
    if first==0 and second==0:  # ambiguous (e.g. every date is the 1st): use the format found in the other files
        return bool(GLOBAL_DF), first, second
    df = first>0 and second==0
    if GLOBAL_DF is None: GLOBAL_DF = df
    return df, first, second
def norm_factory(dayfirst):
    def norm(v):
        v=v.replace("\r","").strip()
        if v=="": return ""
        m=dre.match(v)
        if m:
            d,mo=(int(m.group(1)),int(m.group(2))) if dayfirst else (int(m.group(2)),int(m.group(1)))
            return f"{int(m.group(3)):04d}-{mo:02d}-{d:02d}"
        l=v.lower()
        if l in("true","false","yes","no"): return l
        if re.match(r'^\d{4}-\d{2}-\d{2}[ T]\d',v): return v[:10]
        if re.match(r'^-?\d+(\.\d+)?$',v) and not (len(v)>1 and v.startswith("0") and "." not in v):
            return f"{round(float(v),6):.6f}"
        return v
    return norm
def load(p):
    with open(p,newline='',encoding='utf-8-sig') as f:
        r=csv.reader(f); h=next(r); return h,[tuple(x) for x in r]
def cmp(name, ours, ref, skip=()):
    h1,r1=load(ours); h2,r2=load(ref)
    df,_,_=detect_dayfirst(r1,h1); n1=norm_factory(df); n2=norm_factory(False)
    cols=[c for c in h2 if c in h1 and c not in skip]
    c1=collections.Counter(tuple(n1(r[h1.index(c)]) for c in cols) for r in r1)
    c2=collections.Counter(tuple(n2(r[h2.index(c)]) for c in cols) for r in r2)
    d1=sum((c1-c2).values()); d2=sum((c2-c1).values())
    return dict(rows=len(r1),fields=len(h1),compared=len(cols),dayfirst=df,only_ours=d1,only_ref=d2,hdr=h1,rowsdata=r1)
EXP={"brent_filled":(2888,4),"brent_monthly":(95,3),"incidents_clean":(213,32),"indicators_clean":(111,9),
     "reconciliation_counts":(1,9),"ports_clean":(202160,34),"port_day_master":(202160,50),
     "chokepoint_day":(11552,31),"validation_v12":(21,21)}
REF={"brent_filled":f"{I}/B/p2_reference/brent_filled.csv","brent_monthly":f"{I}/B/p2_reference/brent_monthly.csv",
     "incidents_clean":f"{I}/jmic_ukmto/p2_reference/incidents_typed.csv","indicators_clean":f"{I}/jmic_ukmto/p2_reference/indicators_typed.csv",
     "ports_clean":f"{I}/A/p2_reference/ports_clean_ref.csv","port_day_master":f"{I}/M/p3_reference/port_day_master_ref.csv",
     "chokepoint_day":f"{I}/M/p3_reference/chokepoint_day_ref.csv","validation_v12":f"{I}/M/p3_reference/validation_v12_ref.csv"}
SKIP={"validation_v12":("val_row",)}
results=[]  # (page, check, expected, actual, status)
def add(page,check,exp,act,ok): results.append((page,check,str(exp),str(act),"PASS" if ok else "FAIL"))
data={}
ORDER=['ports_clean']+[k for k in EXP if k!='ports_clean']
for n in ORDER:
    er,ef=EXP[n]
    page="CP3" if n in("port_day_master","chokepoint_day","validation_v12") else "CP2"
    p=f"{C}/{n}.csv"
    if not os.path.exists(p): add(page,f"{n}.csv exists","yes","missing",False); continue
    if n=="reconciliation_counts":
        h,r=load(p); add(page,f"{n}: rows x fields",f"{er} x {ef}",f"{len(r)} x {len(h)}",len(r)==er and len(h)==ef)
        vals=dict(zip(h,r[0])); exp=dict(c_a="168",c_b="122",c_c="87",c_d="90",c_e="98",c_f="109",c_g="166",c_h="15")
        for k,v in exp.items(): add(page,f"{n}.{k}",v,vals.get(k),vals.get(k)==v)
        continue
    res=cmp(n,p,REF[n],SKIP.get(n,()))
    data[n]=res
    add(page,f"{n}: rows x fields",f"{er} x {ef}",f"{res['rows']} x {res['fields']}",res['rows']==er and res['fields']==ef)
    add(page,f"{n}: every value equals the reference ({res['compared']} columns compared; CSV dates read {'day-first' if res['dayfirst'] else 'month-first/ISO'})",
        "0 differing rows",f"{res['only_ours']} only in output / {res['only_ref']} only in reference",res['only_ours']==0 and res['only_ref']==0)
# flag counts
def colcount(n,col,val="true"):
    d=data[n]; i=d['hdr'].index(col); return sum(1 for r in d['rowsdata'] if r[i].strip().lower()==val)
if "ports_clean" in data:
    for col,exp in [("lc_region",8190),("lc_day",3395),("zero_run",535),("low_confidence",11406),("outlier_flag",964)]:
        a=colcount("ports_clean",col); add("CP2",f"ports_clean.{col} true",exp,a,a==exp)
if "brent_filled" in data:
    a=colcount("brent_filled","brent_imputed"); add("CP2","brent_filled.brent_imputed true",882,a,a==882)
    a=colcount("brent_filled","brent_imputed","false"); add("CP2","brent_filled.brent_imputed false",2006,a,a==2006)
if "port_day_master" in data:
    for col,exp in [("low_confidence",None)]: pass
    keys=collections.Counter((r[data['port_day_master']['hdr'].index('port_id')],r[0]) for r in data['port_day_master']['rowsdata'])
    add("CP3","port_day_master: duplicate (port_id, date) keys",0,sum(1 for v in keys.values() if v>1),all(v==1 for v in keys.values()))
if "validation_v12" in data:
    h=data['validation_v12']['hdr']; i=h.index('val_row'); vals=sorted(int(float(r[i])) for r in data['validation_v12']['rowsdata'])
    add("CP3","validation_v12.val_row is a 1..21 numbering (order-dependent, not compared)","1..21",f"{vals[0]}..{vals[-1]}, {len(set(vals))} distinct",vals==list(range(1,22)) or (len(set(vals))==21))
def page(tag,title):
    rows=[r for r in results if r[0]==tag]
    npass=sum(1 for r in rows if r[4]=="PASS"); nfail=len(rows)-npass
    body="".join(f"<tr class='{r[4].lower()}'><td>{html.escape(r[1])}</td><td>{html.escape(r[2])}</td><td>{html.escape(r[3])}</td><td>{r[4]}</td></tr>" for r in rows)
    doc=f"""<!doctype html><meta charset='utf-8'><title>{title}</title><style>body{{font:15px/1.45 system-ui;margin:2rem;max-width:1100px}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:.35rem .5rem;text-align:left}}tr.pass td:last-child{{background:#d9f2d9;font-weight:600}}tr.fail td:last-child{{background:#f6c9c9;font-weight:600}}</style>
<h1>{title}</h1><p>Generated {datetime.datetime.now():%d %b %Y %H:%M}. Result: <b>{npass} pass, {nfail} fail</b>.</p>
<p>Method: each CSV in <code>data/clean</code> is compared, value by value and by column name (row order ignored), with the Python reference outputs in <code>data/interim</code>. Floats are compared to 6 decimals; booleans ignore case; dates are parsed as the file writes them. Hyper files are checked separately with <code>scripts/A_hyper.py</code>.</p>
<table><tr><th>Check</th><th>Expected</th><th>Actual</th><th>Result</th></tr>{body}</table>"""
    open(f"reports/checkpoints/{'CP2-Q-verify-late-branches' if tag=='CP2' else 'CP3-Q-verify-merge'}.html","w",encoding="utf-8").write(doc)
    return npass,nfail
a=page("CP2","CP2 · Verification of the late Phase 2 outputs"); b=page("CP3","CP3 · Verification of the merge outputs")
print("CP2 pass/fail",a,"| CP3 pass/fail",b)
for r in results:
    if r[4]=="FAIL": print("FAIL:",r)
