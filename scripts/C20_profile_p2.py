"""Phase 2 Part 1 (Lane C): profile the JMIC interim files and PREVIEW proposed rules R-C1..R-C17.

NO RULE IS APPLIED. Inputs are read only. Proposed values are written only to preview files under
data/interim/jmic_ukmto/p2/, for the rules meeting. Nothing goes to data/clean.
Run: .venv\\Scripts\\python.exe -I scripts/C20_profile_p2.py
"""
import base64
import datetime as dt
import hashlib
import html
import io
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pdfplumber
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
INT = ROOT / "data" / "interim" / "jmic_ukmto"
P2 = INT / "p2"
OUT = ROOT / "reports" / "checkpoints" / "CP2-C-profile.html"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
FREEZE = "2026-11-27"
CELLS = ["date_raw", "vessel_raw", "vessel_type_raw", "event_type_raw", "location_raw", "narrative_raw"]
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
P2.mkdir(exist_ok=True)


def load(name):
    return pd.read_csv(INT / name, dtype=str, keep_default_na=False)


raw, ind = load("incidents_extracted_raw.csv"), load("indicators_raw.csv")
man, per_pdf, samples = load("c2_manifest.csv"), load("c2_per_pdf.csv"), load("sample_summary.csv")
for frame in (raw, ind, man, per_pdf):
    frame["update_no"] = frame.update_no.str.zfill(3)
raw_hash = {n: hashlib.sha256((INT / n).read_bytes()).hexdigest() for n in ("incidents_extracted_raw.csv", "indicators_raw.csv")}


def squash(s):
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def flat(s):
    return " ".join(s.split())


def shown(s):
    return s.replace("\n", " | ")


def rid(r):
    return f"{r.update_no}-p{r.page}-r{r.row_in_table}-t{r.table_no}"


def table(frame, escape=True):
    f = frame.copy()
    for col in f.columns:
        if f[col].dtype == object:
            f[col] = f[col].map(lambda v: shown(v) if isinstance(v, str) else v)
    return f.to_html(classes="t", index=False, escape=escape, na_rep="")


def row(*cells):
    return "<tr>" + "".join(f"<td>{x}</td>" for x in cells) + "</tr>"


def png(fig):
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=105)
    plt.close(fig)
    return f"<img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}'>"


def page_image(update, page_no):
    doc = pdfium.PdfDocument(BASE / "pdf" / man.loc[man.update_no == update, "file"].iloc[0])
    buf = io.BytesIO()
    doc[page_no - 1].render(scale=100 / 72).to_pil().save(buf, format="PNG")
    doc.close()
    return f"<img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}'>"


raw.insert(0, "row_id", [rid(r) for r in raw.itertuples()])
assert raw.row_id.is_unique

# ---------------------------------------------------------------- R-C1 fragments (preview)
work = raw.copy()
work["_order"] = list(zip(work.update_no, work.page.astype(int), work.table_no.astype(int), work.row_in_table.astype(int)))
work = work.sort_values("_order").reset_index(drop=True)
c1_examples = []
for i in work.index[work.row_type == "continuation"]:
    j = i - 1
    while work.row_type[j] != "incident":
        j -= 1
    assert work.source_pdf[j] == work.source_pdf[i] and int(work.page[i]) == int(work.page[j]) + 1, work.row_id[i]
    for col in CELLS:
        if work.at[i, col].strip():
            before = work.at[j, col]
            work.at[j, col] = (before + "\n" + work.at[i, col]).strip()
            c1_examples.append({"parent": work.row_id[j], "fragment": work.row_id[i], "column": col,
                                "parent text, end (before)": "..." + flat(before)[-90:], "fragment": flat(work.at[i, col]) if False else flat(raw.loc[raw.row_id == work.row_id[i], col].iloc[0]),
                                "joined, end (preview)": "..." + flat(work.at[j, col])[-150:]})
n_frag = int((raw.row_type == "continuation").sum())
nstr = raw[raw.row_type == "no_date_text"]
prev = work[work.row_type == "incident"].drop(columns="_order").reset_index(drop=True)
assert len(prev) == int((raw.row_type == "incident").sum())

# ---------------------------------------------------------------- R-C3 date and reference
REF = re.compile(r"(UKMTO|MSCIO|NAVAREAIX)(?:WARNING)?(\d{3})[-/](\d\d)(ALPHA|BRAVO|CHARLIE|DELTA|[A-D](?![A-Z]))?")


def refs(s):
    return REF.findall(re.sub(r"\s", "", s.upper()).replace("NAVAREAIX", " NAVAREAIX "))


def main_ref(s):
    found = refs(s)
    found = [x for x in found if x[0] == "UKMTO"] or [x for x in found if x[0] == "MSCIO"]
    return f"{found[0][0]} {found[0][1]}{' ' + found[0][3] if found[0][3] else ''}" if found else ""


def as_written(f):
    return f"{f[0].replace('NAVAREAIX', 'NAVAREA IX')} {f[1]}-{f[2]}{' ' + f[3] if f[3] else ''}"


def date_with_ref(cell):
    """The date written just before the first UKMTO number (else the first date in the cell)."""
    t = flat(cell)
    found = []
    for m in re.finditer(r"(\d{2})/(\d{2})/(\d{4})|(\d{1,2}) ?([A-Z][a-z]{2})[a-z]* ?(\d{4})", t):
        d = (dt.date(int(m[3]), int(m[2]), int(m[1])) if m[1]
             else dt.date(int(m[6]), MONTHS.index(m[5].upper()) + 1, int(m[4])))
        found.append((m.start(), d.isoformat()))
    assert found, cell
    at_ref = re.search(r"UKMTO", t)
    before = [d for pos, d in found if at_ref and pos < at_ref.start()]
    return before[-1] if before else found[0][1]


prev["first_date"] = prev.incident_date_check
prev["date"] = prev.date_raw.map(date_with_ref)
prev["ukmto_ref"] = prev.date_raw.map(main_ref)
two_dates = prev[prev.date != prev.first_date]
prev["refs_as_written"] = prev.date_raw.map(lambda s: "; ".join(as_written(f) for f in refs(s)))
prev["ref_note"] = ""
for r in prev.itertuples():
    notes = []
    if any(f[0] != "NAVAREAIX" and f[2] != "26" for f in refs(r.date_raw)):
        notes.append("year part is not 26")
    if sum(f[0] == "UKMTO" for f in refs(r.date_raw)) > 1:
        notes.append("two UKMTO numbers in one cell")
    prev.at[r.Index, "ref_note"] = "; ".join(notes)
for ref, group in prev.groupby("ukmto_ref"):
    if len(group) > 1:
        for i in group.index:
            prev.at[i, "ref_note"] = "; ".join(filter(None, [prev.at[i, "ref_note"], f"number used on {len(group)} rows"]))


def narrative_date(text, report):
    """Event date written in the narrative, only for the three explicit patterns. Returns (iso, pattern)."""
    t = flat(text)
    rd = dt.date.fromisoformat(report)
    month = "(" + "|".join(m.title() for m in MONTHS) + r")[a-z]*"
    found = []
    m = re.search(r"\b(?:[Oo]n|[Aa]t) (\d{1,2})(?:st|nd|rd|th)? " + month, t)
    if m:
        found.append((m.start(), dt.date(2026, MONTHS.index(m[2].upper()) + 1, int(m[1])).isoformat(), "on D Month"))
    m = re.search(r"\b(?:[Oo]n|[Aa]t)(?: the)? " + month + r" (\d{1,2})(?:st|nd|rd|th)?\b", t)
    if m:
        found.append((m.start(), dt.date(2026, MONTHS.index(m[1].upper()) + 1, int(m[2])).isoformat(), "on Month D"))
    m = re.search(r"\b(\d{2})(\d{4})\s?(?:UTC|Z)\b", t)
    if m and 1 <= int(m[1]) <= 31:
        day, mon = int(m[1]), rd.month
        if day > rd.day + 1:
            mon -= 1
        try:
            found.append((m.start(), dt.date(2026, mon, day).isoformat(), "time group DDHHMM"))
        except ValueError:
            pass
    if found:
        return min(found)[1:]
    return "", ""


pairs = [narrative_date(r.narrative_raw, r.date) for r in prev.itertuples()]
prev["narrative_date"] = [p[0] for p in pairs]
prev["narrative_date_pattern"] = [p[1] for p in pairs]
prev["date_option_B"] = prev.narrative_date.where((prev.narrative_date != "") & (prev.narrative_date < prev.date), prev.date)
later = prev[(prev.narrative_date != "") & (prev.narrative_date > prev.date)]


def phase(d):
    return ("Pre-war" if d < "2026-02-28" else "Shock" if d <= "2026-04-12" else "Blockade" if d <= "2026-06-17"
            else "MoU window" if d <= "2026-07-14" else "Renewed conflict" if d <= FREEZE else "after freeze")


moved = prev[prev.date_option_B != prev.date]
moved_month = int((moved.date.str[:7] != moved.date_option_B.str[:7]).sum())
moved_phase = int((moved.date.map(phase) != moved.date_option_B.map(phase)).sum())

# ---------------------------------------------------------------- R-C4 vessel type
VT = {"Tanker": ["TANKER", "TANKERS", "PRODUCTTANKER", "PRODUCTSTANKER", "CRUDEOILTANKER", "VLCC", "CHEMICALTANKER",
                 "CHEMICALPRODUCTSTANKER"],
      "Gas carrier": ["LNGCARRIER", "LNGTANKER", "LPGTANKER", "LPGCARRIER"],
      "Bulk carrier": ["BULK", "BULKCARRIER", "DRYBULKCARRIER"],
      "Container": ["CONTAINER", "CONTAINERSHIP", "CONTAINERVESSEL"],
      "General cargo": ["GENERALCARGO", "GENERALCARGOSHIP"],
      "Other": ["CARGO", "CARGOVESSEL", "TUG", "TUGMULTIPURPOSEOFFSHOREVESSEL", "FISHINGVESSEL", "OFFSHORERIG", "LANDINGCRAFT",
                "DHOW", "LIVESTOCKCARRIER", "FISHERYRESEARCH", "OTHER"],
      "Unknown": ["UNKNOWN", "UNSPECIFIED", "MERCHANTVESSEL"]}
vt_lookup = {k: cat for cat, keys in VT.items() for k in keys}
unmapped = sorted(set(prev.vessel_type_raw.map(squash)) - set(vt_lookup))
assert not unmapped, unmapped
prev["vessel_type_cat"] = prev.vessel_type_raw.map(squash).map(vt_lookup)
VT_NOTE = {"CARGO": "generic 'cargo': see Q-C-13", "CARGOVESSEL": "generic 'cargo': see Q-C-13", "MERCHANTVESSEL": "no type given",
           "LNGCARRIER": "see Q-C-13", "LNGTANKER": "see Q-C-13", "LPGTANKER": "see Q-C-13", "LPGCARRIER": "see Q-C-13",
           "VLCC": "very large crude carrier", "OTHER": "written as Other"}
vt_map = prev.groupby(["vessel_type_raw", "vessel_type_cat"]).size().reset_index(name="incident_rows")
vt_map["note"] = vt_map.vessel_type_raw.map(lambda s: VT_NOTE.get(squash(s), ""))
vt_map = vt_map.sort_values(["vessel_type_cat", "incident_rows"], ascending=[True, False])
vt_map.to_csv(P2 / "mapping_vessel_type.csv", index=False)

# ---------------------------------------------------------------- R-C5 event type
ET = {"Attack": ["ATTACK", "ATTACKSERIOUS"], "Attempted attack": ["NEARMISS", "NEARMISSSERIOUS"],
      "Seizure/Hijack": ["HIJACK", "ILLEGALBORDING", "ARMEDROBBERY"], "Harassment/Suspicious": ["SUSPICIOUSACTIVITY"],
      "Advisory": ["ADVISORY"], "Other": ["BLOCKADEENFORCEMENT", "MILITARYINTERACTION", "INCIDENT", "UNKNOWN", ""]}
et_lookup = {k: cat for cat, keys in ET.items() for k in keys}
unmapped = sorted(set(prev.event_type_raw.map(squash)) - set(et_lookup))
assert not unmapped, unmapped
prev["event_type_cat"] = prev.event_type_raw.map(squash).map(et_lookup)
ET_NOTE = {"ILLEGALBORDING": "spelling as written", "ARMEDROBBERY": "narrative: hijacking of a fishing vessel",
           "BLOCKADEENFORCEMENT": "see Q-C-14", "": "blank: extraction loss, see R-C12", "INCIDENT": "no type given"}
et_map = prev.groupby(["event_type_raw", "event_type_cat"]).size().reset_index(name="incident_rows")
et_map["note"] = et_map.event_type_raw.map(lambda s: ET_NOTE.get(squash(s), ""))
et_map = et_map.sort_values(["event_type_cat", "incident_rows"], ascending=[True, False])
et_map.to_csv(P2 / "mapping_event_type.csv", index=False)
HIT = r"\b(struck|was hit|been hit|being hit|hit by|attacked|boarded|hijacked|fired upon)\b"
prev["narrative_says_hit"] = prev.narrative_raw.map(lambda s: bool(re.search(HIT, flat(s), re.I)))
soft = prev[prev.event_type_cat.isin(["Harassment/Suspicious", "Advisory", "Other"]) & prev.narrative_says_hit]

# ---------------------------------------------------------------- R-C6 incident zone
SEA = [("Strait of Hormuz", ["STRAITOFHORMUZ"]), ("Arabian Gulf", ["ARABIANGULF"]), ("Gulf of Oman", ["GULFOFOMAN"]),
       ("Arabian Sea", ["ARABIANSEA"]), ("Red Sea/Gulf of Aden", ["REDSEA", "GULFOFADEN", "BABELMANDEB", "BABALMANDAB", "IRTC"]),
       ("Other", ["SOMALIBASIN", "SOMALICOAST", "COASTOFSOMALIA", "INDIANOCEAN", "DAMIETTA"])]
PLACE = [("Arabian Gulf", ["DUBAI", "JEBELALI", "PORTRASHID", "DOHA", "QATAR", "RASLAFFAN", "BAHRAIN", "UMMQASR", "ALFAW", "KHARG"]),
         ("Gulf of Oman", ["FUJAIRAH", "KHORFAKKAN", "SOHAR", "DIBBA", "MUSCAT", "QALHAT", "JASK"]),
         ("Strait of Hormuz", ["LIMAH", "LIMA", "KUMZAR", "KHASAB", "MUSANDAM", "SIRIK"]),
         ("Arabian Sea", ["MASIRAH", "RASALHADD"]),
         ("Red Sea/Gulf of Aden", ["YEMEN", "ADEN", "BALHAF", "MUKALLA", "ALSHIH", "HUDAYDAH"])]


def zone(location):
    s = squash(location)
    for tier, rules in (("1 sea name", SEA), ("2 place name", PLACE)):
        hits = sorted((s.find(k), -len(k), name, k) for name, keys in rules for k in keys if k in s)
        if hits:
            others = sorted({h[2] for h in hits} - {hits[0][2]})
            return hits[0][2], f"{tier}: {hits[0][3]}", "; ".join(others)
    return "Unknown", "no keyword", ""


z = prev.location_raw.map(zone)
prev["incident_zone"], prev["zone_rule"], prev["zone_also_matched"] = [x[0] for x in z], [x[1] for x in z], [x[2] for x in z]
rules_table = pd.DataFrame([{"tier": t, "incident_zone": name, "keywords (spaces and punctuation ignored)": ", ".join(keys),
                             "incident rows decided by it": int(((prev.incident_zone == name) & prev.zone_rule.str.startswith(t[0])).sum())}
                            for t, rules in (("1 sea name", SEA), ("2 place name", PLACE)) for name, keys in rules])
rules_table.to_csv(P2 / "zone_rules.csv", index=False)
values = prev.groupby(["location_raw", "incident_zone", "zone_rule", "zone_also_matched"]).size().reset_index(name="rows")
values.sort_values(["incident_zone", "location_raw"]).to_csv(P2 / "zone_values.csv", index=False)
unknown = prev[prev.incident_zone == "Unknown"]

# ---------------------------------------------------------------- R-C10 coordinates
NM = r"\d+(?:\.\d+)?(?:\s*[–-]\s*\d+)?\s*N\s?M\b"
BEAR = r"\b(north\s?east|north\s?west|south\s?east|south\s?west|north|south|east|west|NE|NW|SE|SW|N|S|E|W)\b"
POINTS = ["LIMAH", "LIMA", "KHORFAKKAN", "FUJAIRAH", "DUBAI", "DOHA", "SIRIK", "UMMQASR", "MASIRAH", "SOHAR", "MUSCAT", "QALHAT",
          "KUMZAR", "DIBBA", "ADEN", "BALHAF", "ALSHIH", "HUDAYDAH", "MUKALLA", "SOCOTRA", "RASALHADD", "YANBU", "ALMOKHA",
          "PORTRASHID", "ALFAW", "KHASAB", "JEBELALI", "RASLAFFAN", "KHARG", "JASK", "KHORFAKKAN", "MADINATASHSHAMAL"]
POS = re.compile(r"\b\d{4,6}(?:\.\d+)?\s?[NS]\s*,?\s*0?\d{5,7}(?:\.\d+)?\s?E\b|\d{1,2}°\s?\d{1,2}(?:\.\d+)?[’']\s?N")


def places(text):
    s = squash(text.replace("coast of Lima. The", "coast of Lima "))
    found = [p for p in dict.fromkeys(POINTS) if p in s and not (p == "LIMA" and "LIMAH" in s) and not (p == "ADEN" and "GULFOFADEN" in s and s.count("ADEN") == 1)]
    return found


def locate(location, narrative):
    loc, nar = flat(location), flat(narrative)
    if POS.search(loc) or POS.search(nar):
        return "A position written (lat/lon)"
    for where, text in (("location", loc), ("narrative", nar)):
        if re.search(NM, text, re.I) and places(text):
            bearing = re.search(BEAR, text[re.search(NM, text, re.I).start():], re.I)
            return f"{'B' if where == 'location' else 'C'} distance{' + bearing' if bearing else ', no bearing'} + place, in {where}"
    if re.search(NM, loc, re.I):
        return "D distance from a coast or country only"
    return "E no distance with a place"


prev["coord_evidence"] = [locate(r.location_raw, r.narrative_raw) for r in prev.itertuples()]
prev["places_found"] = [", ".join(dict.fromkeys(places(r.location_raw) + places(r.narrative_raw))) for r in prev.itertuples()]
coord_counts = prev.coord_evidence.value_counts().sort_index()

# ---------------------------------------------------------------- R-C12 ZEFYROS cell, R-C15 vessel names
zef = prev[prev.event_type_raw == ""]
assert len(zef) == 1
with pdfplumber.open(BASE / "pdf" / man.loc[man.update_no == "080", "file"].iloc[0]) as pdf:
    pg = pdf.pages[int(zef.page.iloc[0]) - 1]
    t = pg.find_tables()[0]
    header = next(r for r in t.rows if all(r.cells))
    zef_crop = pg.crop((header.cells[3][0], t.rows[0].bbox[1], header.cells[3][2], t.rows[0].bbox[3])).extract_text() or ""
PLACEHOLDER = "WITHH|UNDISCL|UNKNOWN|UNIDENT|MULTIPLE"
prev["vessel_name_placeholder"] = prev.vessel_raw.map(lambda s: bool(re.search(PLACEHOLDER, squash(s))))
names_tbl = prev[prev.vessel_name_placeholder].groupby("vessel_raw").size().reset_index(name="rows")

# ---------------------------------------------------------------- R-C9, R-C7 K3, R-C8
after = prev[prev.date > FREEZE]
use = prev[prev.date <= FREEZE].copy()
name_n = use.vessel_raw.map(squash).where(~use.vessel_name_placeholder, "")
use["k3"] = use.ukmto_ref + "|" + name_n
assert (use.ukmto_ref != "").all()
size = use.k3.value_counts()
merged = use[use.k3.isin(size[size > 1].index)].sort_values("update_no")
n_k3 = use.k3.nunique()
prev["k3_group"] = use.k3.reindex(prev.index).fillna("")
prev["jmic_uncounted"] = ""
prev.loc[prev.update_no == "094", "jmic_uncounted"] = "stated: Update 094 says NIL new incidents"
prev.loc[(prev.update_no == "107") & (prev.ukmto_ref == "UKMTO 178"), "jmic_uncounted"] = "stated: Update 107 says 178-26 is not counted"
prev.loc[(prev.update_no == "111") & (prev.ukmto_ref == "MSCIO 168"), "jmic_uncounted"] = "inferred: not among the six refs Update 111 lists"
flagged = prev[prev.jmic_uncounted != ""]
assert len(flagged) == 5
use["jmic_uncounted"] = prev.jmic_uncounted.reindex(use.index)
prev.to_csv(P2 / "preview_rows.csv", index=False)

SIDE = ["update_no", "date", "ukmto_ref", "vessel_raw", "vessel_type_raw", "event_type_raw", "location_raw", "narrative_raw",
        "narrative_date", "incident_zone"]


def side_by_side(a, b):
    f = pd.concat([a, b])[SIDE]
    t = f.T.reset_index()
    t.columns = ["field", "record 1", "record 2"]
    same = ["same" if squash(str(x)) == squash(str(y)) else "differs" for x, y in zip(t["record 1"], t["record 2"])]
    t["compare"] = same
    return table(t)


def one(update, ref):
    f = prev[(prev.update_no == update) & (prev.ukmto_ref == ref)]
    assert len(f) == 1, (update, ref, len(f))
    return f


azini = side_by_side(one("110", "UKMTO 190"), one("111", "UKMTO 190"))
pair1 = side_by_side(one("080", "UKMTO 097"), one("080", "UKMTO 098"))
pair2 = side_by_side(one("085", "UKMTO 113"), one("087", "UKMTO 116"))

# ---------------------------------------------------------------- 080 surplus, 094/095
l80 = prev[prev.update_no == "080"]
cuts = []
last_rows, last_total = 0, 0
for update, cut in [("040", "2026-05-03"), ("053", "2026-06-02"), ("073", "2026-07-17"), ("080", "2026-08-03")]:
    total = int(samples.loc[samples.update_no.str.zfill(3) == update, "reported_total"].iloc[0])
    have = int((l80.date <= cut).sum())
    cuts.append({"stated total of Update": update, "list dates up to": cut, "stated total": total, "080 list rows to that date": have,
                 "surplus so far": have - total, "surplus added in this stretch": (have - total) - (last_rows - last_total)})
    last_rows, last_total = have, total
cuts = pd.DataFrame(cuts)
blockade = l80[l80.narrative_raw.map(lambda s: bool(re.search("BLOCKADE|USFORCES|CENTCOM", squash(s))))
               | l80.event_type_raw.map(lambda s: "BLOCKADE" in squash(s))]
mismatch = per_pdf[per_pdf.update_no.isin(["094", "095"])].copy()
mismatch["incident rows"] = mismatch.update_no.map(prev.groupby("update_no").size())
mismatch["total of previous update"] = [int(per_pdf.stated_total.iloc[i - 1]) for i in mismatch.index]
mismatch["total rose by"] = mismatch.stated_total.astype(int) - mismatch["total of previous update"]

# ---------------------------------------------------------------- R-C11 reconciliation at 27 Oct
D = "2026-10-27"
at = use[use.date <= D].drop_duplicates("k3")
j = per_pdf[per_pdf.report_date <= D].iloc[-1]
jmic = int(j.stated_total)
at25 = use[use.update_no <= j.update_no].drop_duplicates("k3")
late = at[at.update_no > j.update_no]
surplus080 = int(cuts["surplus so far"].iloc[-1])
f25 = at25[at25.jmic_uncounted != ""]
n094, n178 = int((f25.update_no == "094").sum()), int((f25.update_no == "107").sum())
residual = len(at25) - surplus080 - n094 - n178 - jmic
GULF3 = ["Strait of Hormuz", "Arabian Gulf", "Gulf of Oman"]
CATS = ["Attack", "Attempted attack", "Seizure/Hijack", "Harassment/Suspicious", "Advisory", "Other"]
ZONES = GULF3 + ["Unknown", "Arabian Sea", "Red Sea/Gulf of Aden", "Other"]
matrix = pd.crosstab(at.incident_zone, at.event_type_cat).reindex(index=ZONES, columns=CATS, fill_value=0)
matrix["total"] = matrix.sum(axis=1)
matrix.loc["total"] = matrix.sum()
matrix = matrix.reset_index().rename(columns={"incident_zone": "zone (proposed) / event category (proposed)"})
area = at[at.incident_zone.isin(GULF3)]
unk = at[at.incident_zone == "Unknown"]
IMO = 121
scen = []
for label, frame in [
    ("all areas, all rows (K3 groups)", at),
    ("three IMO areas (Strait, Gulf, Gulf of Oman), all categories", area),
    ("three areas, Attack only", area[area.event_type_cat == "Attack"]),
    ("three areas, Attack + Attempted + Seizure/Hijack", area[area.event_type_cat.isin(CATS[:3])]),
    ("three areas, Attack category OR narrative says struck/hit/attacked/boarded",
     area[(area.event_type_cat == "Attack") | area.narrative_says_hit]),
    ("as the line above, plus Unknown-zone rows on the same test",
     pd.concat([area, unk])[lambda f: (f.event_type_cat == "Attack") | f.narrative_says_hit])]:
    scen.append({"our definition (preview)": label, "ours up to 27 Oct": len(frame), "IMO": IMO, "ours minus IMO": len(frame) - IMO})
scen = pd.DataFrame(scen)
recon = pd.DataFrame([
    ("extracted incident rows dated up to 27 Oct", int((use.date <= D).sum()), "after R-C1, R-C2, R-C9 (preview)"),
    ("ours: K3 groups up to 27 Oct", len(at), "AZINI repeat is in November, so no change here"),
    (f"ours: K3 groups from Updates 080 to {j.update_no} (25 Oct)", len(at25), f"{len(late)} groups dated up to 27 Oct first appear in later updates: " + ", ".join(late.ukmto_ref)),
    ("minus Update 080 list rows above its stated 80", -surplus080, "reason not identified; see surplus table"),
    ("minus Update 094 rows (states NIL)", -n094, "stated by JMIC"),
    ("minus 178-26 (not counted)", -n178, "stated by JMIC"),
    ("unexplained", -residual, ""),
    (f"JMIC stated total, Update {j.update_no} (25 Oct)", jmic, "includes all incident types and areas"),
    ("IMO verified attacks up to 27 Oct (Seatrade)", IMO, "Strait, Arabian Gulf, Gulf of Oman; includes Iranian attacks and US blockade action"),
    ("JMIC total minus IMO", jmic - IMO, "different areas and definitions; dates differ by 2 days; not a like-for-like pair")],
    columns=["line", "value", "reason / note"])
recon.to_csv(P2 / "reconciliation.csv", index=False)
scen.to_csv(P2 / "reconciliation_scenarios.csv", index=False)
matrix.to_csv(P2 / "reconciliation_zone_by_event.csv", index=False)
win = use[(use.date >= "2026-09-28") & (use.date <= D)].drop_duplicates("k3")
win_a = win[win.incident_zone.isin(GULF3)]
window = pd.DataFrame([{"period": "28 Sep - 27 Oct", "IMO (Seatrade)": "at least 34", "ours all": len(win), "ours three areas": len(win_a),
                        "three areas, Attack": int((win_a.event_type_cat == "Attack").sum())}])
wording = (f"At 27 October IMO had verified 121 attacks in the Strait of Hormuz, Arabian Gulf and Gulf of Oman. From JMIC advisory "
           f"tables we count {len(at)} incidents of all types and areas, {len(area)} of them in those three areas and "
           f"{int((area.event_type_cat == 'Attack').sum())} labelled as attacks there. JMIC's own running total was {jmic} on 25 October. "
           "The sources differ in area, in what counts as an incident and in verification; we report the gap and do not adjust our data to close it.")

# ---------------------------------------------------------------- profiles


def profile(frame, ordered):
    out = []
    for col in frame.columns:
        s = frame[col]
        filled = s[s != ""]
        numeric = len(filled) and filled.str.fullmatch(r"-?\d+(\.\d+)?").all()
        kind = "whole number (as text)" if numeric else "date (as text)" if len(filled) and filled.str.fullmatch(r"\d{4}-\d\d-\d\d").all() else "text"
        lo = hi = ""
        if numeric:
            lo, hi = filled.astype(float).min(), filled.astype(float).max()
        elif kind.startswith("date") or col in ordered:
            lo, hi = filled.min(), filled.max()
        top = "; ".join(f"{html.escape(flat(str(k))[:45]) or '(blank)'} ({v})" for k, v in s.value_counts().head(10).items())
        out.append({"column": col, "type": kind, "% missing": round(100 * (s == "").mean(), 1), "distinct": s.nunique(), "min": lo,
                    "max": hi, "top 10 values (count)": top})
    return pd.DataFrame(out).to_html(classes="t", index=False, escape=False)


rawp = raw.drop(columns="row_id")
prof_inc = profile(rawp, ["update_no"])
prof_ind = profile(ind, ["update_no"])

fig, axes = plt.subplots(1, 3, figsize=(10.5, 2.6))
for ax, col in zip(axes, ["page", "row_in_table", "table_no"]):
    v = rawp[col].astype(int)
    ax.hist(v, bins=range(v.min(), v.max() + 2), color="#0969da")
    ax.set_title(col)
h_inc = png(fig)
fig, axes = plt.subplots(1, 2, figsize=(10.5, 2.6))
for ax, name in zip(axes, ["4A total since 01 March", "4A new since last report"]):
    v = pd.to_numeric(ind[ind.indicator == name].value, errors="coerce").dropna()
    ax.hist(v, bins=15, color="#57606a")
    ax.set_title(f"{name} (n={len(v)})", fontsize=9)
h_ind = png(fig)

month = prev[prev.date <= FREEZE].assign(month=lambda f: f.date.str[:7])
months = sorted(month.month.unique())
fig, axes = plt.subplots(len(ZONES), 1, figsize=(10, 9), sharex=True)
for ax, name in zip(axes, ZONES):
    s = month[month.incident_zone == name].groupby("month").size().reindex(months, fill_value=0)
    ax.plot(months, s, marker="o", color="#0969da")
    ax.set_title(f"{name} ({s.sum()})", fontsize=9, loc="left")
    ax.set_ylim(0, max(s.max() * 1.25, 3))
small = png(fig)

allm = raw.assign(month=raw.update_no.map(per_pdf.set_index("update_no").report_date).str[:7])
allm.loc[raw.incident_date_check != "", "month"] = raw.incident_date_check.str[:7]
blank = allm.groupby("month")[CELLS].agg(lambda s: 100 * (s == "").mean()).T


def heat(frame, title, size, fmt):
    fig, ax = plt.subplots(figsize=size)
    ax.imshow(frame.values.astype(float), aspect="auto", cmap="Reds", vmin=0, vmax=max(float(frame.values.max()), 1))
    ax.set_yticks(range(len(frame.index)), frame.index, fontsize=8)
    ax.set_xticks(range(len(frame.columns)), frame.columns, fontsize=7, rotation=90 if len(frame.columns) > 12 else 0)
    if fmt:
        for a in range(frame.shape[0]):
            for b in range(frame.shape[1]):
                ax.text(b, a, fmt.format(frame.values[a, b]), ha="center", va="center", fontsize=7)
    ax.set_title(title, fontsize=10)
    return png(fig)


heat_inc = heat(blank, "% blank cells, raw rows, by column and month", (10, 2.8), "{:.0f}")
miss = ind.assign(m=(ind.value == "").astype(int))
miss = miss[miss.indicator != "4C traffic trends (text block)"].pivot(index="indicator", columns="update_no", values="m")
heat_ind = heat(miss, "Indicators: blank value (red) by update", (10.5, 1.9), "")
blank_new = ind[(ind.indicator == "4A new since last report") & (ind.value == "")][["update_no", "date"]].copy()
blank_new["section 4A as written"] = [flat(ind[(ind.update_no == u) & (ind.indicator == "4A total since 01 March")].indicator_text.iloc[0])[:230] for u in blank_new.update_no]
blank_new["incident rows in update"] = blank_new.update_no.map(prev.groupby("update_no").size()).fillna(0).astype(int)

# effect charts
flow = [("raw rows", len(raw)), ("R-C1 fragments joined", -n_frag), ("R-C2 NSTR rows", -len(nstr)), ("R-C9 after freeze", -len(after)),
        ("R-C7 K3 repeat", -(len(use) - n_k3))]
fig, ax = plt.subplots(figsize=(10, 3))
level = 0
for i, (label, v) in enumerate(flow + [("preview result", n_k3)]):
    if i in (0, len(flow)):
        ax.bar(i, v, color="#57606a")
        level = v
    else:
        level += v
        ax.bar(i, -v, bottom=level, color="#cf222e")
    ax.text(i, level + (0.2 if i in (0, len(flow)) else -v + 0.2), str(v), ha="center", fontsize=8)
ax.set_ylim(200, 224)
ax.set_xticks(range(len(flow) + 1), [f[0] for f in flow] + ["preview result"], fontsize=8)
ax.set_title("Row count if R-C1, C2, C9, C7 were applied (preview; axis starts at 200)")
c_flow = png(fig)


def bars(series, title, color="#0969da"):
    fig, ax = plt.subplots(figsize=(9, 0.34 * len(series) + 0.8))
    ax.barh([flat(str(i)) for i in series.index][::-1], series.values[::-1], color=color)
    for k, v in enumerate(series.values[::-1]):
        ax.text(v + 0.3, k, str(v), va="center", fontsize=8)
    ax.set_title(title, fontsize=10)
    ax.tick_params(labelsize=8)
    return png(fig)


c_vt = bars(prev.vessel_type_cat.value_counts(), "R-C4 preview: incident rows by proposed vessel category")
c_et = bars(prev.event_type_cat.value_counts().reindex(CATS), "R-C5 preview: incident rows by proposed event category")
c_zone = bars(prev.incident_zone.value_counts().reindex(ZONES), "R-C6 preview: incident rows by proposed zone")
c_coord = bars(coord_counts, "R-C10 preview: what the text offers for coordinates", "#8250df")
c_scen = bars(pd.Series(list(scen["ours up to 27 Oct"]) + [IMO], index=[s[:75] for s in scen["our definition (preview)"]] + ["IMO verified attacks"]),
              "R-C11: counts up to 27 October under different definitions", "#57606a")

# ---------------------------------------------------------------- examples and rules table


def examples(frame, cols, n=5):
    return table(frame[["row_id"] + cols].head(n))


ex3 = moved
ex3b = pd.concat([prev[prev.ref_note != ""], prev[prev.date_raw.str.count("2026") > 1]]).drop_duplicates("row_id")
joined = prev[prev.vessel_type_raw.str.contains("\n")].drop_duplicates("vessel_type_raw")
split_words = pd.DataFrame([{"row_id": r.row_id, "column": col, "before (as extracted)": shown(getattr(r, col))[:80]}
                            for col, pat in [("vessel_raw", "IMPERATI\nVE"), ("vessel_type_raw", "Containe\nr"),
                                             ("event_type_raw", "Enforceme\nnt"), ("event_type_raw", "Suspiciou\ns"),
                                             ("narrative_raw", "t a nker")]
                            for r in prev[prev[col].str.contains(pat, regex=False)].head(1).itertuples()])
n_split = int(prev[["vessel_raw", "vessel_type_raw", "event_type_raw", "location_raw"]].apply(
    lambda s: s.str.contains(r"Containe\nr|IMPERATI\nVE|Enforceme\nnt|Suspiciou\ns|Unspecifie\nd|Multipurp\nose|Internation\nal")).any(axis=1).sum())

RULES = [
    ("R-C1", "all cells", f"{n_frag} fragments left by page breaks (the plan expected 3)", "join each fragment to the last incident row of the previous page, same PDF", "A join · B keep apart · C re-type from the PDF", f"{n_frag} removed as rows; {len(set(e['parent'] for e in c1_examples))} parents extended", "PROPOSED"),
    ("R-C2", "date_raw", f"{len(nstr)} NSTR rows (091, 100); 0 rows say NIL", "remove from incidents, count them, keep for running-total checks", "A remove and count · B keep with a flag", f"{len(nstr)}", "PROPOSED"),
    ("R-C3", "date_raw → date, ukmto_ref", f"date and reference share a cell; narrative gives an earlier date in {len(ex3)} rows and a later one in {len(later)}; in {len(two_dates)} cells the first date is not the one written with the UKMTO number", "date = date written with the UKMTO number (else first date); ukmto_ref = first UKMTO number, else MSCIO; keep all refs as written", "Q-C-12", f"{len(prev)} parsed; {len(ex3)} would move under option B", "PROPOSED"),
    ("R-C4", "vessel_type_raw", f"{prev.vessel_type_raw.nunique()} spellings", "mapping table below, 7 categories; raw kept", "Q-C-13", f"{len(prev)} mapped, 0 unmapped", "PROPOSED"),
    ("R-C5", "event_type_raw", f"{prev.event_type_raw.nunique()} spellings; {len(soft)} rows labelled suspicious/advisory/other whose narrative says struck, hit, attacked or boarded", "mapping table below, 6 categories; raw kept", "Q-C-14, Q-C-15", f"{len(prev)} mapped, 0 unmapped", "PROPOSED"),
    ("R-C6", "location_raw → incident_zone", f"free text, {prev.location_raw.nunique()} distinct values", "sea name first, then place name; first mention wins; else Unknown", "Q-C-16", f"{len(prev) - len(unknown)} matched, {len(unknown)} Unknown", "PROPOSED"),
    ("R-C7", "ukmto_ref + vessel name", f"{len(use) - n_k3} repeated report (AZINI); 2 possible duplicates K3 cannot see", "K3; 097/098 and 113/116 to manual review", "Q-C-17", f"{len(use) - n_k3} folded: {len(use)} → {n_k3}", "PROPOSED (K3: Q-C-9, CP1-G4)"),
    ("R-C8", "new jmic_uncounted", "5 rows JMIC's running total appears not to count", "keep and flag (stated / inferred)", "decided", "5 flagged, 0 removed", "DECIDED (Q-C-10)"),
    ("R-C9", "date", f"{len(after)} incident dated after {FREEZE}", "remove from incidents; report it", "A remove · B keep flagged", f"{len(after)}", "PROPOSED"),
    ("R-C10", "new lat, lon, coord_precision", "no coordinate column; text quality varies", "coordinates only from a written position or place + distance + bearing; else zone centroid, coord_precision = zone", "Q-C-18", "; ".join(f"{k}: {v}" for k, v in coord_counts.items()), "PROPOSED"),
    ("R-C11", "(table)", f"ours {len(at)}, JMIC {jmic}, IMO 121 at 27 Oct", "publish the reconciliation with reasons; do not force a match", "Q-C-19, Q-C-21", "no rows", "PROPOSED"),
    ("R-C12 (new)", "event_type_raw", "1 blank cell that is not blank in the PDF (ZEFYROS, 080 page 13)", f"restore the value read from the page: '{flat(zef_crop)}'", "Q-C-20", "1", "PROPOSED"),
    ("R-C13 (new)", "ukmto_ref", f"{int((prev.ref_note != '').sum())} rows with a reference typo or reuse; 109-26 on two rows (110-26 never appears)", "keep as written, add ref_note; never renumber", "A keep + note · B correct by hand with evidence", f"{int((prev.ref_note != '').sum())} noted", "PROPOSED"),
    ("R-C14 (new)", "text cells", "words split by line wrapping inside PDF cells", "replace line breaks by spaces; repair split words only from a reviewed list", "A spaces + reviewed list · B spaces only", f"line breaks in nearly all rows; {n_split} rows with a listed split word", "PROPOSED"),
    ("R-C15 (new)", "vessel_raw", f"{int(prev.vessel_name_placeholder.sum())} placeholder names in {len(names_tbl)} spellings", "vessel_name = NULL and name_withheld = true; raw kept", "A as proposed · B one label 'Name withheld'", f"{int(prev.vessel_name_placeholder.sum())}", "PROPOSED"),
    ("R-C16 (new)", "indicators: value", f"Update 110 total 167, corrected by JMIC to 166; 'new since last report' blank for {len(blank_new)} updates", "value_used = 166 for 110 with the original kept; leave blanks blank", "A as proposed · B also derive blanks from total differences (this fills values)", "1 corrected; 0 filled", "PROPOSED"),
]
anchor = {r[0].split()[0]: r[0].split()[0].lower() for r in RULES}
rules_df = pd.DataFrame([{"Rule ID": f'<a href="#{anchor[r[0].split()[0]]}">{r[0]}</a>', "Column(s)": r[1], "Problem (count)": r[2], "Proposed fix": r[3],
                          "Options": r[4], "Rows affected": r[5], "Before/after": f'<a href="#{anchor[r[0].split()[0]]}">examples</a>', "Status": r[6]} for r in RULES])
pd.DataFrame(RULES, columns=["rule", "columns", "problem", "proposed_fix", "options", "rows_affected", "status"]).to_csv(P2 / "rules_proposed.csv", index=False)


def sec(rule, title, body):
    return f"<h3 id='{rule.lower()}'>{rule} · {title}</h3>{body}"


zef_after = zef[["row_id", "vessel_raw", "event_type_raw"]].assign(preview=flat(zef_crop))
ex12 = zef_after.rename(columns={"event_type_raw": "event_type before", "preview": "event_type read from the page"})
ex15 = prev[prev.vessel_name_placeholder].drop_duplicates("vessel_raw").head(5)[["row_id", "vessel_raw"]].assign(vessel_name="NULL", name_withheld="true")
ex16 = ind[(ind.update_no == "110") & (ind.indicator == "4A total since 01 March")][["update_no", "date", "value"]].assign(value_used="166")
ex4 = joined.head(5)[["row_id", "vessel_type_raw", "vessel_type_cat"]]
ex5 = prev.drop_duplicates("event_type_cat").head(6)[["row_id", "event_type_raw", "event_type_cat"]]
unk_list = unknown[["row_id", "location_raw", "narrative_raw"]].copy()
unk_list["narrative_raw"] = unk_list.narrative_raw.map(lambda s: flat(s)[:170])

proposals = (
    "<h2 id='rules'>Proposed rules (none applied)</h2>" + rules_df.to_html(classes="t", index=False, escape=False) + c_flow +
    sec("R-C1", "page-break fragments: all of them, before and after", table(pd.DataFrame(c1_examples))) +
    sec("R-C2", "NSTR and NIL", table(nstr[["row_id", "date_raw", "vessel_raw", "narrative_raw"]]) +
        table(pd.DataFrame([{"item": "NSTR rows", "count": len(nstr)}, {"item": "rows containing the word NIL", "count": 0},
                            {"item": "updates stating no new incident (091, 094, 100)", "count": 3},
                            {"item": "of those, 094 still lists rows", "count": int((prev.update_no == '094').sum())}]))) +
    sec("R-C3", "date and reference", "<p>Preview split (5 examples):</p>" + examples(prev, ["date_raw", "date", "ukmto_ref", "refs_as_written"]) +
        "<p>Cells where the first date is not the one written with the UKMTO number:</p>" + examples(two_dates, ["date_raw", "first_date", "date"]) +
        f"<p>The narrative gives an earlier date than the cell in <b>{len(ex3)}</b> rows ({moved_month} change month, {moved_phase} change crisis phase). "
        f"Only three explicit patterns are read; the other {int((prev.narrative_date == '').sum())} rows have none of them.</p>" +
        examples(ex3.assign(narrative_start=ex3.narrative_raw.map(lambda s: flat(s)[:120])), ["date", "narrative_date", "narrative_date_pattern", "narrative_start"], len(ex3)) +
        f"<p>Narrative date later than the cell date ({len(later)} rows; option B does not move these):</p>" +
        examples(later.assign(narrative_start=later.narrative_raw.map(lambda s: flat(s)[:120])), ["date", "narrative_date", "narrative_start"], 8)) +
    sec("R-C4", "vessel type mapping: every raw value", c_vt + table(vt_map) + "<p>5 split-cell examples:</p>" + table(ex4) +
        "<p>The 6 non-incident rows have a blank vessel type and are not in this table.</p>") +
    sec("R-C5", "event type mapping: every raw value", c_et + table(et_map) + table(ex5) +
        f"<p><b>{len(soft)}</b> rows would be Harassment/Suspicious, Advisory or Other by label although the narrative says struck, hit, attacked, "
        "boarded, hijacked or fired upon (a word search, so some may be reports of someone else's attack):</p>" +
        examples(soft.assign(narrative_start=soft.narrative_raw.map(lambda s: flat(s)[:150])), ["event_type_raw", "event_type_cat", "narrative_start"], 8)) +
    sec("R-C6", "location → incident_zone", c_zone + table(rules_table) +
        f"<h4>Every unmatched value ({unknown.location_raw.nunique()} distinct, {len(unknown)} rows)</h4>" + table(unk_list) +
        f"<h4>Values where keywords of two zones appear ({int((values.zone_also_matched != '').sum())})</h4>" +
        table(values[values.zone_also_matched != ""]) +
        "<h4>Every distinct location value and the rule that matched</h4><details><summary>open</summary>" +
        table(values.sort_values(["incident_zone", "location_raw"])) + "</details>") +
    sec("R-C7", "K3 de-duplication", f"<p>{len(use)} rows up to the freeze → <b>{n_k3}</b> K3 groups. The only merged group:</p>" +
        table(merged[SIDE]) + "<h4>AZINI, side by side</h4>" + azini +
        "<p>If K3 merges them, one record must survive. Update 111's text is later and says the vessel was liberated; Update 110's row has the earlier date.</p>"
        "<h4>Manual review 1: 097-26 / 098-26</h4>" + pair1 +
        "<p>For one event: same report date, same sea, Saudi-flagged tanker. Against: two reference numbers; one reports a splash near the vessel, "
        "the other loud explosions near Jizan; only one narrative gives a date. Not decided.</p>"
        "<h4>Manual review 2: 113-26 / 116-26</h4>" + pair2 +
        "<p>For one event: bulk carrier, Strait of Hormuz, about 15 August. Against: two reference numbers; 113 gives a time group (14th, 20:00) and no "
        "casualties, 116 reports a rocket and a fatality from open sources two days later. JMIC's totals count both. Not decided.</p>") +
    sec("R-C8", "rows JMIC appears not to count", table(flagged[["row_id", "date", "ukmto_ref", "vessel_raw", "event_type_raw", "jmic_uncounted"]]) +
        "<p>The repeated AZINI row in Update 111 is also not counted again; R-C7 handles it.</p><h4>094 and 095 mismatches</h4>" +
        table(mismatch[["update_no", "report_date", "incident rows", "stated_new", "total of previous update", "stated_total", "total rose by"]]) +
        "<p>094 lists 3 rows, states NIL, and the total does not move. 095 states 7 new, lists 8, and the total rises by 8: the stated '7' "
        "is the odd figure; no row action is proposed.</p>") +
    sec("R-C9", "after the freeze", examples(after, ["date", "ukmto_ref", "vessel_raw", "location_raw"]) +
        "<p>Kept for running-total checks. Its date does not change under either date option.</p>") +
    sec("R-C10", "approximate coordinates: evidence only, none computed", c_coord +
        table(prev.drop_duplicates("coord_evidence").sort_values("coord_evidence")[["row_id", "coord_evidence", "places_found", "location_raw"]]) +
        "<p>Place and zone-centroid coordinates are not in this lane's files; none are typed in. data/clean/dim_port.csv holds coordinates for some "
        "ports only, and matching a text place to a port name is a name mapping that needs approval. Distance classes come from a text search and "
        "need checking before use.</p>") +
    sec("R-C11", "reconciliation at 27 October", table(recon) + "<h4>Zone × event category, K3 groups up to 27 Oct</h4>" + table(matrix) +
        "<h4>Our count under different definitions, against IMO 121</h4>" + table(scen) + c_scen + table(window) +
        "<p><b>Reasons for the gaps</b></p><ul>"
        "<li><b>Ours vs JMIC:</b> rows JMIC does not count and the surplus in the 080 list (lines above).</li>"
        "<li><b>Area:</b> IMO's 121 covers three areas; JMIC's total covers the Red Sea, Gulf of Aden, Somalia and Egypt too.</li>"
        "<li><b>Definition:</b> IMO counts verified attacks; JMIC says its total includes suspicious activity and approaches.</li>"
        "<li><b>Labels:</b> some strikes are labelled suspicious activity or advisory, so 'Attack only' undercounts.</li>"
        f"<li><b>Location text:</b> {len(unk)} rows up to 27 Oct have no zone under the proposed keywords.</li>"
        f"<li><b>Close is not the same:</b> the three-area, all-category count ({len(area)}) is near 121, but it includes {int(area.event_type_cat.isin(['Advisory', 'Harassment/Suspicious']).sum())} advisory or suspicious-activity rows and leaves out Unknown-zone rows. It is not evidence of a match.</li>"
        "<li><b>Not testable here:</b> IMO's case list is not published in what was read, so no incident-by-incident match is possible.</li></ul>"
        f"<p><b>Proposed report wording (draft):</b> {html.escape(wording)}</p>"
        "<p>The documents quote 136 and 97 for the three areas; those used the Phase 1 keyword grouping, not the zones proposed here.</p>"
        "<h4>Where the 080 surplus builds up</h4>" + table(cuts) +
        f"<p>Dates only: retrospective edits to totals cannot be ruled out. The 073 list has no row for 091-26, which the 080 list adds inside that "
        f"period. {len(blockade)} rows of the 080 list mention blockade or US forces (below); nothing shows these are the surplus.</p>" +
        table(blockade[["row_id", "date", "ukmto_ref", "event_type_raw", "location_raw"]])) +
    sec("R-C12", "blank cell lost in extraction", table(ex12) + f"<div class='grid'><div>{page_image('080', int(zef.page.iloc[0]))}</div>"
        "<div>The ZEFYROS row is the first row on this page; its event cell is printed.</div></div>") +
    sec("R-C13", "reference typos and reuse", examples(ex3b, ["date_raw", "ukmto_ref", "refs_as_written", "ref_note"], 12)) +
    sec("R-C14", "split words", table(split_words) + "<p>Preview after: IMPERATIVE, Container, Enforcement, Suspicious, tanker.</p>") +
    sec("R-C15", "placeholder vessel names", table(names_tbl) + table(ex15)) +
    sec("R-C16", "indicators", table(ex16) + "<h4>Updates without a 'new since last report' value</h4>" + table(blank_new)))

profiling = (
    "<h3>Time series per entity: incident rows per month, by proposed zone</h3>" + small +
    "<p>Shows: monthly rows up to the freeze. Why it matters: zones are a proposal (R-C6); November is cut at the 27th.</p>"
    "<h3>Missing data: incidents file</h3>" + heat_inc +
    "<p>Shows: blanks come from the 4 fragments, 2 NSTR rows and one lost cell. An absent month-zone pair is zero incidents, not missing data.</p>"
    "<h3>Missing data: indicators file</h3>" + heat_ind + "<p>Shows: which updates have no readable 'new' figure.</p>"
    "<h3>Histograms of the numeric columns</h3>" + h_inc + h_ind +
    "<h3>indicators_raw.csv: column profile</h3>" + prof_ind +
    "<h3>indicators_raw.csv: first 10 and last 10 rows (text cut to 120 characters)</h3>" +
    table(ind.head(10).assign(indicator_text=lambda f: f.indicator_text.map(lambda s: flat(s)[:120]))) +
    table(ind.tail(10).assign(indicator_text=lambda f: f.indicator_text.map(lambda s: flat(s)[:120]))))

sides = "".join(f"<div><b>Update {u}, page {p}</b><br>{page_image(u, p)}</div><div>{table(prev[(prev.update_no == u) & prev.ukmto_ref.isin(x)][['ukmto_ref', 'vessel_raw', 'narrative_raw']])}</div>"
                for u, p, x in [(u, int(prev[(prev.update_no == u) & (prev.ukmto_ref == x[0])].page.iloc[0]), x) for u, x in
                                [("080", ["UKMTO 097", "UKMTO 098"]), ("085", ["UKMTO 113"]), ("087", ["UKMTO 116"]),
                                 ("110", ["UKMTO 190"]), ("111", ["UKMTO 190"])]])

ok, bad = "<span class='ok'>PASS</span>", "<span class='bad'>FAIL</span>"
unchanged = all(hashlib.sha256((INT / n).read_bytes()).hexdigest() == h for n, h in raw_hash.items())
numbers = "".join(row(*r) for r in [
    ("incidents_extracted_raw.csv", f"{len(raw)} rows × {raw.shape[1] - 1} columns", "215 incident rows", f"{len(prev)} incident, {n_frag} fragments, {len(nstr)} NSTR"),
    ("indicators_raw.csv", f"{len(ind)} rows × {ind.shape[1]} columns", f"{len(man)} PDFs × 3", ""),
    ("Duplicate row keys / fully identical rows", f"0 / {int(rawp.duplicated().sum())}", "0 / 0", ""),
    ("Preview: rows after C1, C2, C9, C7", n_k3, "213", ""),
    ("Zone Unknown / matched", f"{len(unknown)} / {len(prev) - len(unknown)}", "listed", ""),
    ("At 27 Oct: ours / three areas / three areas Attack", f"{len(at)} / {len(area)} / {int((area.event_type_cat == 'Attack').sum())}", f"IMO {IMO}; JMIC {jmic} (25 Oct)", "gap reported")])
checks = "".join(row(*r) for r in [
    (1, "input files unchanged by this run", ok if unchanged else bad, "sha256 compared before and after"),
    (2, "row types add up", ok if len(prev) + n_frag + len(nstr) == len(raw) else bad, f"{len(prev)} + {n_frag} + {len(nstr)} = {len(raw)}"),
    (3, "fragment count as in the plan (3)", bad if n_frag != 3 else ok, f"{n_frag} found (Update 111 was added after the plan's count)"),
    (4, "every vessel type value mapped", ok, f"{len(vt_map)} raw values"),
    (5, "every event type value mapped", ok, f"{len(et_map)} raw values"),
    (6, "every incident row has date and reference", ok if (prev.date != "").all() and (prev.ukmto_ref != "").all() else bad, f"{len(prev)} rows"),
    (7, "K3 folds only the AZINI repeat", ok if len(merged) == 2 and merged.vessel_raw.map(squash).eq("AZINI").all() else bad, f"{len(use)} → {n_k3}"),
    (8, "after-freeze incidents = 1", ok if len(after) == 1 else bad, f"{len(after)}"),
    (9, "reconciliation ours → JMIC (25 Oct) fully explained", ok if residual == 0 else bad, f"unexplained {residual}"),
    (10, "no blank cell in incident rows", bad, "1: ZEFYROS event type (R-C12)")])


def question(n, text, options, suggestion):
    return (f'<div class="q"><b>Q-C-{n}: {text}</b><br>' + "".join(o + "<br>" for o in options)
            + f"<i>Agent's suggestion (NOT applied): {suggestion}</i><br>Status: <b>WAITING</b></div>")


gas = int((prev.vessel_type_cat == "Gas carrier").sum())
cargo = int(prev.vessel_type_raw.map(squash).isin(["CARGO", "CARGOVESSEL"]).sum())
blk = int(prev.event_type_raw.map(squash).eq("BLOCKADEENFORCEMENT").sum())
questions = "".join([
    question(12, "R-C3: which date is the incident date?",
             [f"<b>A:</b> the date written with the UKMTO number (the report date). Differs from the first date in the cell in {len(two_dates)} rows.",
              f"<b>B:</b> the narrative's explicit date where it is earlier than A, else A; keep report_date too. {len(ex3)} rows move, {moved_month} change month, {moved_phase} change phase.",
              "<b>C:</b> B, but only after a person has checked each of those rows."], f"C: {len(ex3)} rows can be checked by hand, and the pattern reading can pick up the wrong date."),
    question(13, "R-C4: gas carriers and generic 'cargo'",
             [f"<b>A:</b> as in the table: Gas carrier separate ({gas} rows); 'Cargo' / 'Cargo vessel' ({cargo} rows) → Other.",
              "<b>B:</b> as A, but generic cargo → General cargo.", "<b>C:</b> LNG/LPG → Tanker (no Gas carrier category); generic cargo → Other."],
             "A: it does not claim a subtype the text does not give. If charts compare with PortWatch tanker calls, consider C."),
    question(14, f"R-C5: where does 'Blockade enforcement' ({blk} rows) go?",
             ["<b>A:</b> Other, raw label kept.", "<b>B:</b> Attack (IMO's 121 includes US blockade action).", "<b>C:</b> Seizure/Hijack."],
             "A, with the raw label available so charts and R-C11 can add them."),
    question(15, f"R-C5: {len(soft)} rows whose label is soft but whose narrative describes a strike or boarding",
             ["<b>A:</b> map the label only.", "<b>B:</b> A plus a column narrative_says_hit.", "<b>C:</b> a person reviews these rows and sets the category by hand, with the reason recorded."],
             "B now, C if the V1-V4 charts split by category."),
    question(16, f"R-C6: zone rules and the {len(unknown)} Unknown rows",
             ["<b>A:</b> approve the keywords; Unknown stays Unknown.", "<b>B:</b> approve, and a person assigns the Unknown rows from the narrative at the meeting.",
              "<b>C:</b> add keywords (for example any Oman coast → Gulf of Oman); risky, Oman has coasts in three zones."],
             "B. The place-name tier (e.g. Limah, Sirik → Strait of Hormuz; Dibba → Gulf of Oman) also needs your eye."),
    question(17, "R-C7: AZINI survivor, and the two manual-review pairs",
             ["<b>A:</b> keep Update 110's row (first report), add Update 111's narrative as a later note; keep both pairs as two incidents.",
              "<b>B:</b> keep Update 111's row (latest text); keep both pairs as two.", "<b>C:</b> merge one or both pairs (name which); AZINI as A."],
             "A: JMIC counts all four pair rows, and no evidence settles either pair."),
    question(18, "R-C10: coordinates",
             ["<b>A:</b> coordinates only for written positions (class A); all others zone level.",
              "<b>B:</b> A plus place + distance + bearing (classes B and C), using a sourced gazetteer you approve first.",
              "<b>C:</b> no coordinates; maps by zone only."], "A unless a V1-V4 map needs points; B needs a new source and checking."),
    question(19, "080 list: 6 rows more than its stated total",
             ["<b>A:</b> keep all, state the difference in the reconciliation.", "<b>B:</b> a person compares 080 with the monthly reports to find them (types are colour-coded, no locations).",
              "<b>C:</b> remove rows chosen by a rule you give."], "A: nothing read so far identifies them."),
    question(20, "R-C12: the ZEFYROS event type lost in extraction",
             [f"<b>A:</b> restore '{flat(zef_crop)}' in cleaning, citing 080 page 13.", "<b>B:</b> leave blank (maps to Other)."], "A: the PDF page shows the value."),
    question(21, "R-C11: which of our counts is set against IMO's 121?",
             [f"<b>A:</b> three areas, all categories ({scen['ours up to 27 Oct'].iloc[1]}).", f"<b>B:</b> three areas, Attack only ({scen['ours up to 27 Oct'].iloc[2]}).",
              "<b>C:</b> show the whole definitions table and no single headline."], "C, with the draft wording above."),
])

problems = "".join(f"<li>{p}</li>" for p in [
    f"The plan expected 3 fragments; there are {n_frag}.",
    "The extraction lost one event-type cell (ZEFYROS). Found only because it was blank; a wrong but non-blank cell would not show up this way. No full cell-by-cell check against the PDFs was done.",
    "Narrative dates, the struck/hit search and the distance classes are text-pattern previews and can be wrong in individual rows.",
    "Dibba, Limah, Sirik and other place-to-zone assignments are my proposal from general geography, not from a project source.",
    "084 and 088 are not in the set (running totals show no counted incident lost).",
    "The 080 surplus of 6 is located by date stretch only.",
    "Update 096 states new incidents as 'two UKMTO attack products covering three vessels' while its table has " + str(int((prev.update_no == "096").sum())) + " incident rows.",
    "JMIC totals and IMO figures are dated 25 and 27 October."])

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
page = re.sub(r'<div class="q">.*?</div>', lambda m: questions, page, flags=re.S)
files = "".join(row(p.relative_to(ROOT).as_posix(), len(load(p.relative_to(INT).as_posix())), hashlib.sha256(p.read_bytes()).hexdigest()[:12])
                for p in [INT / "incidents_extracted_raw.csv", INT / "indicators_raw.csv"] + sorted(P2.glob("*.csv")))
filled = {
    "CP_ID": "CP2-C-profile", "TITLE": "JMIC incidents: profile and proposed cleaning rules (nothing applied)", "LANE": "C",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "SCRIPTS": "scripts/C20_profile_p2.py", "REVIEWER": "Saneha",
    "WHAT_I_DID": "".join(f"<li>{t}</li>" for t in [
        "Profiled both interim files; they are unchanged.",
        "Proposed R-C1 to R-C11 and added R-C12 to R-C16, with counts and examples (jump to <a href='#rules'>the rules table</a>).",
        "Built the vessel-type, event-type and zone previews, the K3 and manual-review views, and the reconciliation.",
        "Preview files only, in data/interim/jmic_ukmto/p2/. No rule applied, nothing written to data/clean."]),
    "KEY_NUMBERS_ROWS": numbers, "CHECK_ROWS": checks, "FIGURES": profiling + proposals,
    "HEAD_TABLE": table(rawp.head(10)), "TAIL_TABLE": table(rawp.tail(10)), "PROFILE_TABLE": prof_inc,
    "PDF_SIDE_BY_SIDE": sides, "PROBLEMS": problems,
    "NEXT_STEPS": "".join(f"<li>{t}</li>" for t in ["Log your answers.", "Take R-C1 to R-C16 to the rules approval meeting (7 Dec) for approve / change / reject.",
                                                  "After approval: write prep/build_sheet_incidents.md (Part 2). Not started."]),
    "FILES_ROWS": files,
}
for key, value in filled.items():
    page = page.replace("{{" + key + "}}", str(value))
assert not re.search(r"\{\{[A-Z_]+\}\}", page), "unfilled placeholder"
OUT.write_text(page, encoding="utf-8")
stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C20_profile_p2.py | incidents_extracted_raw.csv, indicators_raw.csv | data/interim/jmic_ukmto/p2/, "
            f"reports/checkpoints/CP2-C-profile.html | {len(raw)} -> {len(raw)} (preview {n_k3}) | Profile only; no rule applied. Q-C-12..21 waiting. |\n")
print("raw", len(raw), "inc", len(prev), "frag", n_frag, "nstr", len(nstr), "after", len(after), "k3", n_k3)
print(pd.DataFrame(c1_examples).to_string())
print("date moved", len(ex3), moved_month, moved_phase)
print(ex3[["row_id", "date", "narrative_date", "narrative_date_pattern"]].to_string(index=False))
print(prev.vessel_type_cat.value_counts(), prev.event_type_cat.value_counts(), prev.incident_zone.value_counts())
print("soft", len(soft)); print(unk_list.location_raw.map(flat).tolist())
print(values[values.zone_also_matched != ""].assign(location_raw=lambda f: f.location_raw.map(flat)).to_string(index=False))
print(coord_counts); print(prev[["coord_evidence", "places_found"]].drop_duplicates("coord_evidence").to_string(index=False))
print("zef", repr(zef_crop)); print(recon.to_string(index=False)); print(matrix.to_string(index=False)); print(scen.to_string(index=False)); print(window.to_string(index=False)); print(cuts.to_string(index=False)); print(len(blockade))
print(mismatch.to_string(index=False)); print(blank_new[["update_no", "incident rows in update"]].to_string(index=False))
print("split", n_split, "refnote", int((prev.ref_note != "").sum())); print(prev[prev.ref_note != ""][["row_id", "refs_as_written", "ref_note"]].to_string(index=False))
