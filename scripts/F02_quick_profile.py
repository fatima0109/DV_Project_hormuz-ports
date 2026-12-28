"""Lane F: quick read-only profile of the new datasets (prints only; writes nothing).

    .venv\\Scripts\\python.exe scripts\\F02_quick_profile.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PW, SL = ROOT / "data/raw/portwatch", ROOT / "data/raw/straits_live"
PK = ["port543", "port431", "port775"]  # Karachi, Gwadar, Port Qasim
pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_colwidth", 60)


def ms(s):
    return pd.to_datetime(pd.to_numeric(s, errors="coerce"), unit="ms")


def head(title, df):
    print(f"\n===== {title}: {len(df):,} rows x {df.shape[1]} cols")
    print("nulls:", {c: int(n) for c, n in df.isna().sum().items() if n})


d = pd.read_csv(PW / "disruptions_raw.csv")
head("disruptions", d)
d["from"], d["to"] = ms(d.fromdate), ms(d.todate)
print("dates", d["from"].min(), "->", d["from"].max(), "| todate missing", d["to"].isna().sum())
print("duration days", (d["to"] - d["from"]).dt.days.describe().round(1).to_dict())
for c in ["eventtype", "alertlevel", "severitytext", "year"]:
    print(c, d[c].value_counts(dropna=False).head(12).to_dict())
print("affectedports examples", d.affectedports.dropna().head(3).tolist())
sep = d.affectedports.dropna().str.split(r"\s*[,;|]\s*")
print("ports per event (split)", sep.str.len().describe().round(1).to_dict(), "| n_affectedports mismatches",
      int((sep.str.len() != d.loc[sep.index, "n_affectedports"]).sum()))
print("geopolitical / Hormuz-like rows:")
print(d[~d.eventtype.isin(["EQ", "TC", "FL", "VO", "DR", "WF"])][["eventid", "eventtype", "eventname", "from", "to", "n_affectedports"]].to_string())
print("events touching Pakistan ports:", d[d.affectedports.fillna("").str.contains("|".join(PK))][["eventid", "eventtype", "eventname", "from"]].to_string())

dp = pd.read_csv(PW / "disruption_ports_raw.csv")
head("disruption_ports", dp)
print("distinct events", dp.eventid.nunique(), "ports", dp.portid.nunique(), "| Pakistan rows",
      dp[dp.portid.isin(PK)][["portname", "eventname"]].values.tolist())
print("distance_km", dp.distance_km.describe().round(1).to_dict())

c = pd.read_csv(PW / "climate_scenarios_raw.csv")
head("climate scenarios", c)
for col in ["scenario", "unit", "measure", "hazard"]:
    print(col, c[col].value_counts(dropna=False).to_dict())
print("ports", c.portid.nunique(), "| rows per port", c.groupby("portid").size().describe().round(1).to_dict())
print("value", c.value.describe().round(3).to_dict(), "| negative", int((c.value < 0).sum()))
print("duplicates on (portid, scenario, measure, hazard)", int(c.duplicated(["portid", "scenario", "measure", "hazard"]).sum()))
print(c[c.portid.isin(PK)].pivot_table(index=["portname", "measure", "hazard"], columns="scenario", values="value").round(2).to_string())

p = pd.read_csv(ROOT / "data/interim/ports_db.csv")
head("ports static", p)
print(p[p.portid.isin(PK)][["portid", "portname", "vessel_count_total", "vessel_count_tanker", "industry_top1",
                            "industry_top2", "industry_top3", "share_country_maritime_import", "share_country_maritime_export"]].to_string())
print("distinct industries", pd.unique(p[["industry_top1", "industry_top2", "industry_top3"]].values.ravel()).size)

ch = list(PW.glob("*chokepoints_db*.json")) + list(PW.glob("*chokepoints_db*.csv"))
print("\nchokepoints database files:", [x.name for x in ch][:5])
daily = pd.read_csv(PW / "chokepoints_daily_raw.csv", nrows=2)
print("daily chokepoint fields:", list(daily.columns))

o = pd.read_csv(SL / "oil.csv")
head("straits.live oil", o)
o["t"] = pd.to_datetime(o.timestamp_iso)
print("range", o.t.min(), "->", o.t.max(), "| distinct days", o.t.dt.date.nunique(),
      "| rows/day", o.groupby(o.t.dt.date).size().describe().round(1).to_dict())
print("brent", o.brent_usd.describe().round(2).to_dict(), "| symbols", o.brent_symbol.value_counts(dropna=False).to_dict())

e = pd.read_csv(SL / "events.csv")
head("straits.live events", e)
e["t"] = pd.to_datetime(e.occurred_at_iso)
print("range", e.t.min(), "->", e.t.max())
for col in ["type", "severity", "source_name"]:
    print(col, e[col].value_counts().head(8).to_dict())
print("titles (first 8):")
print(e[["occurred_at_iso", "type", "title"]].head(8).to_string())
