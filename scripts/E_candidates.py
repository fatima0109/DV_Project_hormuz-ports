"""PROPOSED zone rules, name matching and control screening for CP1-E1. Nothing here is approved."""
import json

import pandas as pd

from E_common import INTERIM, RAW, haversine_km

# ---- geographic zone rules (E-Q2), applied in this order; boxes are (lat_min, lat_max, lon_min, lon_max)
ZONE_RULES = [
    ("Z3", "Pakistan coast", [(23.0, 26.0, 61.6, 68.2)]),
    ("Z4", "India west coast (Gulf of Kutch to the southern tip; east of 77.6 E excluded)", [(8.0, 24.0, 68.2, 77.6)]),
    ("Z1", "Inside the Gulf: west of 56.2 E; plus Iran's north shore (north of 26.7 N) up to 57.0 E",
     [(23.8, 31.0, 47.0, 56.2), (26.7, 31.0, 56.2, 57.0)]),
    ("Z2", "Gulf of Oman / Arabian Sea: 56.2-61.6 E south of 26.7 N; plus Oman's south coast (53-56.2 E, 16-20 N)",
     [(16.0, 26.7, 56.2, 61.6), (16.0, 20.0, 53.0, 56.2)]),
    ("Z5", "Red Sea (12.5-30.1 N, 32-44 E) and Gulf of Aden / Yemen south coast (10-16 N, 43-52 E)",
     [(12.5, 30.1, 32.0, 44.0), (10.0, 16.0, 43.0, 52.0)]),
]
ZONE_NAMES = {"Z1": "Inside the Gulf", "Z2": "Just outside Hormuz", "Z3": "Pakistan",
              "Z4": "West India", "Z5": "Red Sea / W Arabia / Horn", "Z6": "Control candidate"}


def zone_of(lat, lon):
    for code, _, boxes in ZONE_RULES:
        for a, b, c, d in boxes:
            if a <= lat < b and c <= lon < d:
                return code
    return None


# ---- candidate names from docs/03 section 3: (zone in docs, name as written, search terms)
CANDIDATES = [
    ("Z1", "Jebel Ali", ["Jebel Ali"]), ("Z1", "Khalifa (Abu Dhabi)", ["Khalifa", "Abu Dhabi"]),
    ("Z1", "Dammam", ["Dammam"]), ("Z1", "Jubail", ["Jubail"]),
    ("Z1", "Shuwaikh/Shuaiba (Kuwait)", ["Shuwaikh", "Shuaiba"]), ("Z1", "Umm Qasr", ["Umm Qasr"]),
    ("Z1", "Hamad (Doha)", ["Hamad", "Doha"]), ("Z1", "Ras Laffan", ["Ras Laffan"]),
    ("Z1", "Khalifa Bin Salman (Bahrain)", ["Khalifa Bin Salman"]),
    ("Z1", "Bandar Abbas", ["Bandar Abbas"]), ("Z1", "Bushehr", ["Bushehr"]),
    ("Z2", "Fujairah", ["Fujairah"]), ("Z2", "Khor Fakkan", ["Khor Fakkan"]), ("Z2", "Sohar", ["Sohar"]),
    ("Z2", "Sultan Qaboos (Muscat)", ["Sultan Qaboos", "Muscat"]), ("Z2", "Duqm", ["Duqm"]),
    ("Z2", "Salalah", ["Salalah"]), ("Z2", "Chabahar", ["Chabahar"]),
    ("Z3", "Karachi", ["Karachi"]), ("Z3", "Port Qasim", ["Port Qasim", "Qasim"]), ("Z3", "Gwadar", ["Gwadar"]),
    ("Z4", "Mundra", ["Mundra"]), ("Z4", "Deendayal (Kandla)", ["Deendayal", "Kandla"]),
    ("Z4", "JNPT (Nhava Sheva)", ["JNPT", "Nhava Sheva"]), ("Z4", "Mumbai", ["Mumbai"]),
    ("Z4", "Sikka/Vadinar", ["Sikka", "Vadinar"]),
    ("Z5", "Jeddah", ["Jeddah"]), ("Z5", "King Abdullah", ["King Abdullah"]), ("Z5", "Yanbu", ["Yanbu"]),
    ("Z5", "Aqaba", ["Aqaba"]), ("Z5", "Djibouti", ["Djibouti"]), ("Z5", "Aden", ["Aden"]),
    ("Z6", "Rotterdam", ["Rotterdam"]), ("Z6", "Antwerp", ["Antwerp"]), ("Z6", "Busan", ["Busan"]),
    ("Z6", "Santos", ["Santos"]), ("Z6", "Los Angeles", ["Los Angeles"]),
    ("Z6", "Singapore", ["Singapore"]), ("Z6", "Port Klang", ["Port Klang"]), ("Z6", "Durban", ["Durban"]),
]

# control candidates: portid taken from the matches shown at CP1-E1 (matches that are not exact are questions)
PRIORITY = {"port1114": "Rotterdam", "port57": "Antwerp", "port1065": "Busan",
            "port1160": "Santos", "port664": "Los Angeles"}
TO_CHECK = {"port1201": "Singapore", "port960": "Port Klang", "port311": "Durban"}
FLAGGED_EXPORTERS = {"port481": "Houston", "port264": "Corpus Christi"}  # named in E-Q4
IMPORTER_ISO3 = {"KOR", "JPN", "CHN"}   # countries named in E-Q4
IMPORTER_IDS = {"port1114"}             # Rotterdam, named in E-Q4

# screening for extra proposals (E-Q4): distant, container-heavy, largest per region
MIN_KM, MIN_CONTAINER_SHARE = 5000, 0.40
TOP_N = {"Asia": 6, "Europe": 5, "North America": 6, "South America": 3, "Africa": 3, "Oceania": 2}
OCEANIA = {"AUS", "NZL", "PNG", "FJI", "NCL", "PYF", "WSM", "SLB", "VUT", "TON", "GUM"}

# ports outside the zone boxes that are shown as borderline questions
OUTSIDE_BORDERLINE = {"port274": "Mediterranean coast of Egypt", "port192": "Mediterranean end of the Suez Canal",
                      "port757": "Kenya, Indian Ocean", "port2073": "Somalia, Indian Ocean coast",
                      "port778": "Somalia, Indian Ocean coast", "port2271": "Somalia, Indian Ocean coast"}


def hormuz():
    rows = [f["attributes"] for f in json.loads((RAW / "chokepoints_db_page_1.json").read_bytes())["features"]]
    hit = [r for r in rows if "hormuz" in r["portname"].lower()]
    assert len(hit) == 1
    return hit[0]


def load_ports():
    p = pd.read_csv(INTERIM / "ports_db.csv")
    h = hormuz()
    p["dist_hormuz_km"] = [round(haversine_km(h["lat"], h["lon"], a, b), 1) for a, b in zip(p.lat, p.lon)]
    p["zone_geo"] = [zone_of(a, b) for a, b in zip(p.lat, p.lon)]
    return p


def name_matches(p):
    """All case-insensitive 'contains' matches, with a confidence per candidate name."""
    out = []
    for zone, name, terms in CANDIDATES:
        hits = {}
        for t in terms:
            for r in p[p.portname.str.contains(t, case=False, regex=False)].itertuples():
                hits.setdefault(r.portid, []).append(t)
        if not hits:
            out.append({"docs zone": zone, "candidate": name, "port_id": "", "portname_raw": "",
                        "ISO3": "", "matched term": "", "confidence": "NO MATCH"})
        for pid, used in hits.items():
            r = p.set_index("portid").loc[pid]
            if len(hits) > 1:
                conf = "ambiguous"
            elif r.portname.lower() == name.lower():
                conf = "exact"
            else:
                conf = "partial"
            out.append({"docs zone": zone, "candidate": name, "port_id": pid, "portname_raw": r.portname,
                        "ISO3": r.ISO3, "matched term": ", ".join(used), "confidence": conf})
    m = pd.DataFrame(out)
    # one database row claimed by two different candidate names is also ambiguous
    shared = m[m.port_id != ""].groupby("port_id").candidate.nunique()
    m.loc[m.port_id.isin(shared[shared > 1].index), "confidence"] = "ambiguous"
    return m


def extra_controls(p):
    taken = set(PRIORITY) | set(TO_CHECK) | set(FLAGGED_EXPORTERS)
    x = p[(p.dist_hormuz_km > MIN_KM) & p.zone_geo.isna() & ~p.portid.isin(taken)
          & ~p.portid.str.startswith("fso") & (p.ISO3 != "LKA")
          & (p.vessel_count_container / p.vessel_count_total >= MIN_CONTAINER_SHARE)].copy()
    x["region"] = x.continent.replace({"Asia & Pacific": "Asia"})
    x.loc[x.ISO3.isin(OCEANIA), "region"] = "Oceania"
    return pd.concat([x[x.region == r].nlargest(n, "vessel_count_total") for r, n in TOP_N.items()])


def download_ids(p):
    ids = list(p[p.zone_geo.notna()].portid)
    ids += list(PRIORITY) + list(TO_CHECK) + list(FLAGGED_EXPORTERS) + list(extra_controls(p).portid)
    ids += list(OUTSIDE_BORDERLINE)
    assert len(ids) == len(set(ids)) and set(ids) <= set(p.portid)
    return ids
