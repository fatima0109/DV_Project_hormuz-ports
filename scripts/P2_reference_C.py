"""Phase 2 Part 2 (Lane C): Python REFERENCE for the approved Lane C rules (R-C1 ... R-C17).

Purpose: the expected output of the Tableau Prep flow in prep/build_sheet_incidents.md, for later comparison.
It is NOT the cleaning tool (D-11): the flow is built in Prep. Every formula below is written the way the
Prep calculated field is written (flatten, regex, lookup join), so the two can be compared step by step.

Inputs (read only):  data/interim/jmic_ukmto/incidents_extracted_raw.csv, indicators_raw.csv
                     data/interim/jmic_ukmto/p2/review_dates.csv, review_zones.csv (decisions, if filled)
                     data/interim/jmic_ukmto/p2/preview_rows.csv (Part 1 preview, used only for cross-checks)
                     data/raw/portwatch/chokepoints_db_page_1.json (chokepoint6 and chokepoint4 coordinates)
Writes:              prep/mappings/*.csv (lookup tables Prep joins to)
                     data/interim/jmic_ukmto/p2_reference/*  (expected outputs, step counts, checks)
Nothing is written to data/clean. data/raw is not touched.
Run: .venv\\Scripts\\python.exe -I -X utf8 scripts/P2_reference_C.py
"""
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INT = ROOT / "data" / "interim" / "jmic_ukmto"
P2 = INT / "p2"
OUT = INT / "p2_reference"
MAPS = ROOT / "prep" / "mappings"
LOG = ROOT / "reports" / "agent_log_C.md"
FREEZE = "2026-11-27"
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
TEXT = ["date_raw", "vessel_raw", "vessel_type_raw", "event_type_raw", "location_raw", "narrative_raw"]
LF = "\n"


# ------------------------------------------------------------------ Prep-style helpers
def flat(s):
    """REGEXP_REPLACE([x], '\\s+', ' ') then TRIM."""
    return re.sub(r"\s+", " ", s).strip()


def key(s):
    """UPPER of the flattened text: the join key of the lookup tables."""
    return flat(s).upper()


def squash(s):
    """UPPER(REGEXP_REPLACE([x], '[^A-Za-z0-9]', ''))"""
    return re.sub(r"[^A-Za-z0-9]", "", s).upper()


# ------------------------------------------------------------------ R-C14 reviewed split words
# (column, text as extracted with the line break, repaired text). Reviewed in CP2-C-profile (R-C14).
SPLIT_WORDS = [
    ("vessel_raw", "IMPERATI" + LF + "VE", "IMPERATIVE"),
    ("vessel_type_raw", "Containe" + LF + "r", "Container"),
    ("vessel_type_raw", "Unspecifie" + LF + "d", "Unspecified"),
    ("vessel_type_raw", "Multipurp" + LF + "ose", "Multipurpose"),
    ("event_type_raw", "Enforceme" + LF + "nt", "Enforcement"),
    ("event_type_raw", "Suspiciou" + LF + "s", "Suspicious"),
    ("location_raw", "Internation" + LF + "al", "International"),
    ("narrative_raw", "t a nker", "tanker"),
]

# ------------------------------------------------------------------ R-C4 / R-C5 / R-C6 rule dictionaries (as proposed in Part 1)
VT = {"Tanker": ["TANKER", "TANKERS", "PRODUCTTANKER", "PRODUCTSTANKER", "CRUDEOILTANKER", "VLCC", "CHEMICALTANKER",
                 "CHEMICALPRODUCTSTANKER"],
      "Gas carrier": ["LNGCARRIER", "LNGTANKER", "LPGTANKER", "LPGCARRIER"],
      "Bulk carrier": ["BULK", "BULKCARRIER", "DRYBULKCARRIER"],
      "Container": ["CONTAINER", "CONTAINERSHIP", "CONTAINERVESSEL"],
      "General cargo": ["GENERALCARGO", "GENERALCARGOSHIP"],
      "Other": ["CARGO", "CARGOVESSEL", "TUG", "TUGMULTIPURPOSEOFFSHOREVESSEL", "FISHINGVESSEL", "OFFSHORERIG", "LANDINGCRAFT",
                "DHOW", "LIVESTOCKCARRIER", "FISHERYRESEARCH", "OTHER"],
      "Unknown": ["UNKNOWN", "UNSPECIFIED", "MERCHANTVESSEL"]}
VT_LOOKUP = {k: cat for cat, keys in VT.items() for k in keys}
VT_NOTE = {"CARGO": "generic 'cargo' goes to Other (Q-C-13 A)", "CARGOVESSEL": "generic 'cargo' goes to Other (Q-C-13 A)",
           "MERCHANTVESSEL": "no type given", "VLCC": "very large crude carrier", "OTHER": "written as Other"}
PORTWATCH = [("Tanker", "Tanker"), ("Gas carrier", "Tanker"), ("Bulk carrier", "Dry bulk"), ("Container", "Container"),
             ("General cargo", "General cargo"), ("Other", "Other"), ("Unknown", "Other")]
ET = {"Attack": ["ATTACK", "ATTACKSERIOUS"], "Attempted attack": ["NEARMISS", "NEARMISSSERIOUS"],
      "Seizure/Hijack": ["HIJACK", "ILLEGALBORDING", "ARMEDROBBERY"], "Harassment/Suspicious": ["SUSPICIOUSACTIVITY"],
      "Advisory": ["ADVISORY"], "Other": ["BLOCKADEENFORCEMENT", "MILITARYINTERACTION", "INCIDENT", "UNKNOWN", ""]}
ET_LOOKUP = {k: cat for cat, keys in ET.items() for k in keys}
ET_NOTE = {"ILLEGALBORDING": "spelling as written", "ARMEDROBBERY": "narrative: hijacking of a fishing vessel",
           "BLOCKADEENFORCEMENT": "Other (Q-C-14 A); the raw label stays available", "INCIDENT": "no type given"}
SEA = [("Strait of Hormuz", ["STRAITOFHORMUZ"]), ("Arabian Gulf", ["ARABIANGULF"]), ("Gulf of Oman", ["GULFOFOMAN"]),
       ("Arabian Sea", ["ARABIANSEA"]), ("Red Sea/Gulf of Aden", ["REDSEA", "GULFOFADEN", "BABELMANDEB", "BABALMANDAB", "IRTC"]),
       ("Other", ["SOMALIBASIN", "SOMALICOAST", "COASTOFSOMALIA", "INDIANOCEAN", "DAMIETTA"])]
PLACE = [("Arabian Gulf", ["DUBAI", "JEBELALI", "PORTRASHID", "DOHA", "QATAR", "RASLAFFAN", "BAHRAIN", "UMMQASR", "ALFAW", "KHARG"]),
         ("Gulf of Oman", ["FUJAIRAH", "KHORFAKKAN", "SOHAR", "DIBBA", "MUSCAT", "QALHAT", "JASK"]),
         ("Strait of Hormuz", ["LIMAH", "LIMA", "KUMZAR", "KHASAB", "MUSANDAM", "SIRIK"]),
         ("Arabian Sea", ["MASIRAH", "RASALHADD"]),
         ("Red Sea/Gulf of Aden", ["YEMEN", "ADEN", "BALHAF", "MUKALLA", "ALSHIH", "HUDAYDAH"])]
ZONES = ["Strait of Hormuz", "Arabian Gulf", "Gulf of Oman", "Arabian Sea", "Red Sea/Gulf of Aden", "Other"]
GULF3 = ["Strait of Hormuz", "Arabian Gulf", "Gulf of Oman"]


def zone_of(location):
    s = squash(location)
    for tier, rules in (("1 sea name", SEA), ("2 place name", PLACE)):
        hits = sorted((s.find(k), -len(k), name, k) for name, keys in rules for k in keys if k in s)
        if hits:
            return hits[0][2], f"{tier}: {hits[0][3]}"
    return "Unknown", "no keyword"


# ------------------------------------------------------------------ R-C3 date and reference (Prep-style)
DATEPAT = r"(\d{1,2} ?[A-Za-z]{3,9} ?\d{4}|\d{2}/\d{2}/\d{4})"
RE_BEFORE = re.compile(r"^.*\D" + DATEPAT + r"\D*$")  # applied to " " + the text before the first UKMTO
RE_FIRST = re.compile(DATEPAT)


def report_date(cell_flat):
    pre = cell_flat[: cell_flat.find("UKMTO")] if "UKMTO" in cell_flat else ""
    m = RE_BEFORE.match(" " + pre) if pre else None
    text = m[1] if m else RE_FIRST.search(cell_flat)[1]
    if "/" in text:
        return dt.date(int(text[-4:]), int(text[3:5]), int(text[:2])).isoformat()
    mon = re.search(r"\d{1,2} ?([A-Za-z]{3})", text)[1].upper()
    day = int(re.match(r"\d{1,2}", text)[0])
    month = ("JANFEBMARAPRMAYJUNJULAUGSEPOCTNOVDEC".find(mon) + 3) // 3  # Prep: DIV(FIND(...)+2, 3), FIND is 1-based
    return dt.date(int(text[-4:]), month, day).isoformat()


def ukmto_ref(cell_flat):
    sq = re.sub(r"\s", "", cell_flat).upper()
    for typ in ("UKMTO", "MSCIO"):
        num = re.search(typ + r"(\d{3})[-/]\d\d", sq)
        if num:
            suf = re.search(typ + r"\s?\d{3}[-/]\d\d\s?(ALPHA|BRAVO|CHARLIE|DELTA|[A-D])(?:\s|$)", cell_flat.upper())
            return f"{typ} {num[1]}" + (f" {suf[1]}" if suf else "")
    return ""


def ref_note_parts(cell_flat):
    sq = re.sub(r"\s", "", cell_flat).upper()
    year = bool(re.search(r"(UKMTO|MSCIO)\d{3}[-/]([013-9]\d|2[0-57-9])", sq))
    two = bool(re.search(r"UKMTO\d{3}[-/]\d\d.*UKMTO\d{3}[-/]\d\d", sq))
    return ("year part is not 26" if year else ""), ("two UKMTO numbers in one cell" if two else "")


def narrative_date_candidate(text, report):
    """Part 1 rule (three explicit patterns, earliest wins). Used only to build review_dates.csv."""
    t = flat(text)
    rd = dt.date.fromisoformat(report)
    month = "(" + "|".join(m.title() for m in MONTHS) + r")[a-z]*"
    found = []
    m = re.search(r"\b(?:[Oo]n|[Aa]t) (\d{1,2})(?:st|nd|rd|th)? " + month, t)
    if m:
        found.append((m.start(), dt.date(2026, MONTHS.index(m[2].upper()) + 1, int(m[1])).isoformat()))
    m = re.search(r"\b(?:[Oo]n|[Aa]t)(?: the)? " + month + r" (\d{1,2})(?:st|nd|rd|th)?\b", t)
    if m:
        found.append((m.start(), dt.date(2026, MONTHS.index(m[1].upper()) + 1, int(m[2])).isoformat()))
    m = re.search(r"\b(\d{2})(\d{4})\s?(?:UTC|Z)\b", t)
    if m and 1 <= int(m[1]) <= 31:
        day, mon = int(m[1]), rd.month
        if day > rd.day + 1:
            mon -= 1
        try:
            found.append((m.start(), dt.date(2026, mon, day).isoformat()))
        except ValueError:
            pass
    return min(found)[1] if found else ""


HIT = r"\b(struck|was hit|been hit|being hit|hit by|attacked|boarded|hijacked|fired upon)\b"
HIT_WORDS = ["struck", "was hit", "been hit", "being hit", "hit by", "attacked", "boarded", "hijacked", "fired upon"]
PLACEHOLDER = r"(WITHH|UNDISCL|UNKNOWN|UNIDENT|MULTIPLE)"


def load(name, base=INT):
    return pd.read_csv(base / name, dtype=str, keep_default_na=False)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------ written positions (R-C10, Q-C-18 A)
def parse_position(text):
    """First written lat/lon in the text -> (lat, lon, as_written) or None. Four formats seen in the 7 rows."""
    t = flat(text).replace("’", "'").replace("′", "'")
    m = re.search(r"(\d{1,2})°\s?(\d{1,2}(?:\.\d+)?)'\s?N\s*,?\s*(\d{1,3})°\s?(\d{1,2}(?:\.\d+)?)'\s?E", t)
    if m:
        return (int(m[1]) + float(m[2]) / 60, int(m[3]) + float(m[4]) / 60, m[0])
    m = re.search(r"\b(\d{2})(\d{2})(\d{2})N\s*,?\s*(\d{3})(\d{2})(\d{2})E\b", t)
    if m:
        return (int(m[1]) + int(m[2]) / 60 + int(m[3]) / 3600, int(m[4]) + int(m[5]) / 60 + int(m[6]) / 3600, m[0])
    m = re.search(r"\b(\d{2})(\d{2})N\s*,?\s*(\d{3})(\d{2})E\b", t)
    if m:
        return (int(m[1]) + int(m[2]) / 60, int(m[3]) + int(m[4]) / 60, m[0])
    return None


def main():
    OUT.mkdir(exist_ok=True)
    MAPS.mkdir(parents=True, exist_ok=True)
    counts = {}
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})

    raw = load("incidents_extracted_raw.csv")
    ind = load("indicators_raw.csv")
    raw["update_no"] = raw.update_no.str.zfill(3)
    ind["update_no"] = ind.update_no.str.zfill(3)
    counts["input_rows"] = len(raw)

    # ---- row_id (step 2): update_no + p + page + r + row_in_table + t + table_no
    raw["row_id"] = raw.update_no + "-p" + raw.page + "-r" + raw.row_in_table + "-t" + raw.table_no
    check("row_id unique", raw.row_id.is_unique)
    for c in ("page", "row_in_table", "table_no"):
        raw[c + "_n"] = raw[c].astype(int)

    # ---- R-C2: remove NSTR/NIL rows, count them
    nstr = raw[raw.row_type == "no_date_text"]
    counts["R-C2_removed_nstr"] = len(nstr)
    counts["R-C2_rows_containing_NIL"] = int(raw.date_raw.str.upper().str.contains(r"\bNIL\b").sum())
    work = raw[raw.row_type != "no_date_text"].copy()
    counts["after_R-C2"] = len(work)

    # ---- R-C1: join fragments to the last incident row of the previous page (same PDF, same table)
    # Prep method: row_seq = table_no * 1000 + row_in_table; the parent is the incident row with the highest row_seq
    # on the PREVIOUS page of the same PDF (the table number can change between pages: Updates 111 and 112).
    work["row_seq"] = work.table_no_n * 1000 + work.row_in_table_n
    frag = work[work.row_type == "continuation"]
    inc = work[work.row_type == "incident"]
    last = inc.groupby(["update_no", "page_n"]).row_seq.max().reset_index().rename(columns={"row_seq": "last_seq"})
    last["page_next"] = last.page_n + 1
    parents = inc.merge(last[["update_no", "page_n", "last_seq", "page_next"]], on=["update_no", "page_n"])
    parents = parents[parents.row_seq == parents.last_seq][["update_no", "page_next", "row_id"]].rename(columns={"row_id": "parent_row_id"})
    j = frag.merge(parents, left_on=["update_no", "page_n"], right_on=["update_no", "page_next"], how="left")
    check("R-C1 every fragment found a parent", j.parent_row_id.notna().all(), f"{len(j)} fragments")
    # cross-check against 'previous incident row in reading order' (Part 1 method)
    order = work.sort_values(["update_no", "page_n", "table_no_n", "row_in_table_n"]).reset_index(drop=True)
    prev_parent = {}
    for i in order.index[order.row_type == "continuation"]:
        k = i - 1
        while order.row_type[k] != "incident":
            k -= 1
        prev_parent[order.row_id[i]] = order.row_id[k]
    check("R-C1 parent = last incident row of previous page (same as reading-order method)",
          all(prev_parent[r.row_id] == r.parent_row_id for r in j.itertuples()),
          "; ".join(f"{r.row_id} -> {r.parent_row_id}" for r in j.itertuples()))
    cells = work[work.row_type == "incident"].set_index("row_id")[TEXT].copy()
    for r in j.itertuples():
        for c in TEXT:
            add = getattr(r, c)
            if add.strip():
                cells.at[r.parent_row_id, c] = cells.at[r.parent_row_id, c] + " " + add
    inc = inc.set_index("row_id")
    inc[TEXT] = cells
    inc = inc.reset_index()
    counts["after_R-C1"] = len(inc)
    counts["R-C1_pages_with_incident_rows"] = int(inc.groupby(["update_no", "page_n"]).ngroups)
    counts["R-C1_fragments_joined"] = len(j)

    # ---- R-C14: reviewed split words repaired (before flattening), then line breaks -> spaces
    split_rows = {}
    for col, broken, fixed in SPLIT_WORDS:
        hit = inc[col].str.contains(broken, regex=False)
        split_rows[(col, fixed)] = int(hit.sum())
        inc[col] = inc[col].str.replace(broken, fixed, regex=False)
    for c in TEXT:
        inc[c] = inc[c].map(flat)
    counts["R-C14_split_word_hits"] = {f"{c}:{f}": n for (c, f), n in split_rows.items()}
    counts["R-C14_rows_with_any_listed_split_word"] = sum(split_rows.values())
    # Q-C-25: words of 21 or more letters left after the repairs, so they can be spotted on screen
    longw = []
    for c in TEXT:
        for r in inc.itertuples():
            for w in re.findall(r"[A-Za-z]{21,}", getattr(r, c)):
                longw.append({"row_id": r.row_id, "field": c, "word": w, "letters": len(w)})
    pd.DataFrame(longw, columns=["row_id", "field", "word", "letters"]).to_csv(OUT / "long_words.csv", index=False)
    counts["Q-C-25_words_over_20_letters"] = len(longw)
    check("R-C14 no line break left in a text cell", not any(("\n" in v) for c in TEXT for v in inc[c]))

    # ---- R-C12: restore the event type lost in extraction (lookup table event_type_fix.csv, joined on row_id)
    blank = inc[inc.event_type_raw == ""]
    check("R-C12 exactly one blank event type", len(blank) == 1, str(blank.row_id.tolist()))
    zef = blank.iloc[0]
    fix = pd.DataFrame([{"row_id": zef.row_id, "event_type_restored": "Attack (serious)",
                         "source": "Update 080 PDF page 13, event type cell reads 'Attack (serious)' (CP2-C-profile R-C12; Q-C-20 A)"}])
    fix.to_csv(MAPS / "event_type_fix.csv", index=False)
    inc = inc.merge(fix[["row_id", "event_type_restored"]], on="row_id", how="left")
    inc["event_type_src"] = inc.event_type_restored.where(inc.event_type_restored.notna(), inc.event_type_raw)
    inc = inc.drop(columns="event_type_restored")

    # ---- mapping tables (lookup tables Prep joins to): key = UPPER of the flattened text
    def build_map(series, lookup, notes, valcol, keycol, exkey):
        d = pd.DataFrame({"k": series.map(key), "v": series}).drop_duplicates("k")
        out = pd.DataFrame({keycol: d.k, exkey: d.v})
        sq = out[keycol].map(squash)
        unmapped = sorted(set(sq) - set(lookup))
        assert not unmapped, unmapped
        out[valcol] = sq.map(lookup)
        out["note"] = sq.map(lambda s: notes.get(s, ""))
        rows = series.map(key).value_counts()
        out["incident_rows"] = out[keycol].map(rows)
        return out.sort_values([valcol, keycol]).reset_index(drop=True)

    vt_map = build_map(inc.vessel_type_raw, VT_LOOKUP, VT_NOTE, "vessel_type_cat", "vessel_type_key", "vessel_type_as_extracted")
    et_map = build_map(inc.event_type_src, ET_LOOKUP, ET_NOTE, "event_type_cat", "event_type_key", "event_type_as_extracted")
    vt_map.to_csv(MAPS / "vessel_type_map.csv", index=False)
    et_map.to_csv(MAPS / "event_type_map.csv", index=False)
    pd.DataFrame(PORTWATCH, columns=["vessel_type_cat", "portwatch_type"]).to_csv(MAPS / "portwatch_type_map.csv", index=False)
    zd = pd.DataFrame({"k": inc.location_raw.map(key), "v": inc.location_raw}).drop_duplicates("k")
    zone_map = pd.DataFrame({"location_key": zd.k, "location_as_extracted": zd.v})
    zres = zone_map.location_key.map(zone_of)
    zone_map["incident_zone"], zone_map["zone_rule"] = [z[0] for z in zres], [z[1] for z in zres]
    zone_map["incident_rows"] = zone_map.location_key.map(inc.location_raw.map(key).value_counts())
    zone_map = zone_map.sort_values(["incident_zone", "location_key"]).reset_index(drop=True)
    zone_map.to_csv(MAPS / "location_zone_map.csv", index=False)
    pd.DataFrame(SPLIT_WORDS, columns=["column", "as_extracted_with_line_break", "repaired"]).assign(
        as_extracted_with_line_break=lambda d: d.as_extracted_with_line_break.str.replace(LF, "<LF>"),
        rows=[split_rows[(c, f)] for c, _, f in SPLIT_WORDS]).to_csv(MAPS / "split_words.csv", index=False)
    counts["mapping_rows"] = {"vessel_type_map": len(vt_map), "event_type_map": len(et_map), "location_zone_map": len(zone_map),
                              "portwatch_type_map": len(PORTWATCH)}

    # ---- R-C3 (parse), R-C13 (notes), R-C4/R-C5/R-C15 via the lookup tables
    inc["report_date"] = inc.date_raw.map(report_date)
    inc["ukmto_ref"] = inc.date_raw.map(ukmto_ref)
    parts = inc.date_raw.map(ref_note_parts)
    inc["_p1"], inc["_p2"] = [p[0] for p in parts], [p[1] for p in parts]
    inc["_n"] = inc.groupby("ukmto_ref").row_id.transform("count")
    inc["_p3"] = ((inc._n > 1) & (inc.ukmto_ref != "")).map({True: "x", False: ""})
    inc["_p3"] = inc.apply(lambda r: f"number used on {r._n} rows" if r._p3 else "", axis=1)
    inc["ref_note"] = inc.apply(lambda r: "; ".join(p for p in (r._p1, r._p2, r._p3) if p), axis=1)
    inc = inc.drop(columns=["_p1", "_p2", "_p3", "_n"])
    inc["date_cell_as_written"] = inc.date_raw
    inc["vessel_type_key"] = inc.vessel_type_raw.map(key)
    inc["event_type_key"] = inc.event_type_src.map(key)
    inc["location_key"] = inc.location_raw.map(key)
    n0 = len(inc)
    inc = inc.merge(vt_map[["vessel_type_key", "vessel_type_cat"]], on="vessel_type_key", how="left")
    inc = inc.merge(pd.DataFrame(PORTWATCH, columns=["vessel_type_cat", "portwatch_type"]), on="vessel_type_cat", how="left")
    inc = inc.merge(et_map[["event_type_key", "event_type_cat"]], on="event_type_key", how="left")
    inc = inc.merge(zone_map[["location_key", "incident_zone", "zone_rule"]], on="location_key", how="left")
    check("lookup joins keep the row count", len(inc) == n0)
    check("every row matched vessel_type_map, event_type_map, location_zone_map",
          inc[["vessel_type_cat", "event_type_cat", "incident_zone", "portwatch_type"]].notna().all().all())
    inc["narrative_says_hit"] = inc.narrative_raw.map(lambda s: bool(re.search(HIT, s, re.I)))
    alt = inc.narrative_raw.map(lambda s: any(w in s.lower() for w in HIT_WORDS))
    check("narrative_says_hit: regex and CONTAINS fallback agree", (alt == inc.narrative_says_hit).all(),
          f"{int((alt != inc.narrative_says_hit).sum())} rows differ")
    inc["name_withheld"] = inc.vessel_raw.map(lambda s: bool(re.search(PLACEHOLDER, squash(s))))
    inc["vessel_name"] = inc.vessel_raw.where(~inc.name_withheld, "")

    # ---- Q-C-12 C: incident date after the person's review (review_dates.csv); blank = not reviewed yet
    rd_path = P2 / "review_dates.csv"
    rd = load("review_dates.csv", P2) if rd_path.exists() else pd.DataFrame(columns=["row_id", "narrative_date_candidate", "decision"])
    rd = rd[["row_id", "narrative_date_candidate", "decision"]].rename(columns={"decision": "date_decision"})
    inc = inc.merge(rd, on="row_id", how="left")
    inc["date_decision"] = inc.date_decision.fillna("").str.strip()
    inc["narrative_date_candidate"] = inc.narrative_date_candidate.fillna("")

    def final_date(r):
        d = r.date_decision
        if d == "narrative":
            return r.narrative_date_candidate, "narrative (reviewed)"
        if d.startswith("other:"):
            return d[6:], "other (reviewed)"
        if d == "report":
            return r.report_date, "report (reviewed)"
        return r.report_date, "report (waiting for review)" if r.narrative_date_candidate else "report"

    fd = inc.apply(final_date, axis=1)
    inc["incident_date"], inc["date_source"] = [x[0] for x in fd], [x[1] for x in fd]
    counts["R-C3_rows_waiting_for_date_review"] = int((inc.date_source == "report (waiting for review)").sum())
    counts["R-C3_rows_in_review_dates_file"] = int((inc.narrative_date_candidate != "").sum())

    # ---- Q-C-16 B: Unknown zones assigned by a person (review_zones.csv); blank = still Unknown
    rz_path = P2 / "review_zones.csv"
    rz = load("review_zones.csv", P2) if rz_path.exists() else pd.DataFrame(columns=["row_id", "zone"])
    rz = rz[["row_id", "zone"]].rename(columns={"zone": "zone_review"})
    inc = inc.merge(rz, on="row_id", how="left")
    inc["zone_review"] = inc.zone_review.fillna("").str.strip()
    use_rev = (inc.incident_zone == "Unknown") & (inc.zone_review != "")
    inc["zone_source"] = "keyword"
    inc.loc[inc.incident_zone == "Unknown", "zone_source"] = "Unknown (waiting for review)"
    inc.loc[use_rev, "zone_source"] = "review"
    inc.loc[use_rev & (inc.zone_review == "Unknown"), "zone_source"] = "review (left Unknown)"
    inc.loc[use_rev, "incident_zone"] = inc.zone_review[use_rev]
    counts["Q-C-16_unknown_rows"] = int((inc.zone_source == "Unknown (waiting for review)").sum()) + int(use_rev.sum())
    counts["Q-C-16_still_unknown"] = int((inc.incident_zone == "Unknown").sum())

    snap = inc.copy()  # 215 incident rows with every rule up to here applied (for the cross-check)

    # ---- R-C9: incidents dated after the freeze are removed and counted
    after = inc[inc.incident_date > FREEZE]
    counts["R-C9_removed_after_freeze"] = len(after)
    after.drop(columns=["date_raw"]).to_csv(OUT / "removed_after_freeze.csv", index=False)
    inc = inc[inc.incident_date <= FREEZE].copy()
    counts["after_R-C9"] = len(inc)

    # ---- R-C8: rows JMIC's running total does not count (flag only)
    inc["jmic_uncounted"] = ""
    inc.loc[inc.update_no == "094", "jmic_uncounted"] = "stated: Update 094 says NIL new incidents"
    inc.loc[(inc.update_no == "107") & (inc.ukmto_ref == "UKMTO 178"), "jmic_uncounted"] = "stated: Update 107 says 178-26 is not counted"
    inc.loc[(inc.update_no == "111") & (inc.ukmto_ref == "MSCIO 168"), "jmic_uncounted"] = "inferred: not among the six refs Update 111 lists"
    counts["R-C8_flagged"] = int((inc.jmic_uncounted != "").sum())

    # ---- R-C7 / Q-C-17 A: K3 = ukmto_ref + squashed vessel name (blank name for withheld names); keep the first report
    inc["k3_name"] = inc.vessel_raw.map(squash).where(~inc.name_withheld, "")
    inc["k3_key"] = inc.ukmto_ref + "|" + inc.k3_name
    inc["update_n"] = inc.update_no.astype(int)
    inc["first_update_n"] = inc.groupby("k3_key").update_n.transform("min")
    later = inc[inc.update_n > inc.first_update_n][["k3_key", "update_no", "narrative_raw"]].rename(
        columns={"update_no": "later_update_no", "narrative_raw": "later_narrative"})
    check("K3 never folds rows with a withheld name", not (inc[inc.k3_name == ""].groupby("k3_key").size() > 1).any())
    check("K3 folds exactly one row (AZINI)", len(later) == 1 and later.k3_key.iloc[0].startswith("UKMTO 190|AZINI"), str(later.k3_key.tolist()))
    inc = inc.merge(later, on="k3_key", how="left")
    inc[["later_update_no", "later_narrative"]] = inc[["later_update_no", "later_narrative"]].fillna("")
    later.to_csv(OUT / "folded_duplicates.csv", index=False)
    counts["R-C7_folded"] = len(later)
    inc = inc[inc.update_n == inc.first_update_n].copy()
    counts["after_R-C7"] = len(inc)

    # ---- R-C10 / Q-C-18 A: coordinates only from written positions (lookup table written_positions.csv); else zone level
    pos = []
    for r in inc.itertuples():
        for where, text in (("location", r.location_raw), ("narrative", r.narrative_raw)):
            p = parse_position(text)
            if p:
                pos.append({"row_id": r.row_id, "lat": round(p[0], 5), "lon": round(p[1], 5), "position_as_written": p[2],
                            "found_in": where, "check": "waiting for Saneha's check against the text"})
                break
    pos = pd.DataFrame(pos)
    all_pos = sum(1 for r in inc.itertuples() if re.search(r"\d{4,6}[NS]|\d°", r.location_raw + " " + r.narrative_raw))
    pos.to_csv(MAPS / "written_positions.csv", index=False)
    counts["R-C10_written_positions"] = len(pos)
    inc = inc.merge(pos[["row_id", "lat", "lon"]], on="row_id", how="left")
    zp = build_zone_points()
    inc = inc.merge(zp[["incident_zone", "zone_lat", "zone_lon"]], on="incident_zone", how="left")
    has_pos = inc.lat.notna()
    inc["coord_precision"] = "none"
    inc.loc[inc.zone_lat.notna(), "coord_precision"] = "zone"
    inc.loc[has_pos, "coord_precision"] = "position"
    inc["map_lat"] = inc.lat.where(has_pos, inc.zone_lat)
    inc["map_lon"] = inc.lon.where(has_pos, inc.zone_lon)
    counts["R-C10_precision"] = inc.coord_precision.value_counts().to_dict()

    # ---- output table
    cols = ["row_id", "update_no", "source_pdf", "page", "row_in_table", "table_no", "ukmto_ref", "ref_note", "date_cell_as_written",
            "report_date", "incident_date", "date_source", "narrative_date_candidate", "vessel_name", "name_withheld",
            "vessel_type_raw", "vessel_type_cat", "portwatch_type", "event_type_src", "event_type_cat", "narrative_says_hit",
            "location_raw", "incident_zone", "zone_source", "narrative_raw", "k3_key", "later_update_no", "later_narrative",
            "jmic_uncounted", "map_lat", "map_lon", "coord_precision"]
    final = inc[cols].rename(columns={"event_type_src": "event_type_raw", "location_raw": "location_text",
                                      "narrative_raw": "narrative_text", "map_lat": "lat", "map_lon": "lon"})
    final = final.sort_values("row_id").reset_index(drop=True)
    final.to_csv(OUT / "incidents_typed.csv", index=False)  # reference copy: _typed (Q-C-22); the Prep data table is incidents_clean
    counts["output_incidents"] = len(final)
    counts["final_rows_by_category"] = {"event_type_cat": final.event_type_cat.value_counts().to_dict(),
                                        "vessel_type_cat": final.vessel_type_cat.value_counts().to_dict(),
                                        "portwatch_type": final.portwatch_type.value_counts().to_dict(),
                                        "incident_zone": final.incident_zone.value_counts().to_dict()}

    # ---- R-C16: indicators
    ind["value_used"] = ind.value
    m110 = (ind.update_no == "110") & (ind.indicator == "4A total since 01 March")
    check("R-C16 Update 110 total reads 167 before the correction", ind.loc[m110, "value"].tolist() == ["167"])
    ind.loc[m110, "value_used"] = "166"
    ind["value_note"] = ""
    ind.loc[m110, "value_note"] = "JMIC corrected 167 to 166; original kept in value"
    ind.to_csv(OUT / "indicators_typed.csv", index=False)  # reference copy: _typed (Q-C-22); the Prep data table is indicators_clean
    counts["output_indicators"] = len(ind)
    counts["R-C16_blank_new_values_left_blank"] = int(((ind.indicator == "4A new since last report") & (ind.value == "")).sum())

    # ---- R-C11 / Q-C-19 A / Q-C-21 C: count table at 27 Oct (definitions side by side; no single headline)
    d = final[final.incident_date <= "2026-10-27"]
    in3 = d.incident_zone.isin(GULF3)
    atk = d.event_type_cat == "Attack"
    aas = d.event_type_cat.isin(["Attack", "Attempted attack", "Seizure/Hijack"])
    hit = atk | d.narrative_says_hit
    rec = pd.DataFrame([
        ("A  all rows dated up to 27 Oct, all areas", len(d)),
        ("B  three IMO areas (Strait of Hormuz, Arabian Gulf, Gulf of Oman), all categories", int(in3.sum())),
        ("C  three areas, Attack only", int((in3 & atk).sum())),
        ("D  three areas, Attack + Attempted attack + Seizure/Hijack", int((in3 & aas).sum())),
        ("E  three areas, Attack label or narrative says hit", int((in3 & hit).sum())),
        ("F  E plus rows whose zone is still Unknown", int(((in3 | (d.incident_zone == "Unknown")) & hit).sum())),
        ("G  rows from Updates 080-108 (JMIC's own list ends 25 Oct, Update 108)", int((d.update_no.astype(int) <= 108).sum())),
        ("H  rows still Unknown zone", int((d.incident_zone == "Unknown").sum())),
        ("I  IMO figure at 27 Oct (as written in the Seatrade article)", 121),
    ], columns=["definition", "count"])
    rec.to_csv(OUT / "reconciliation_counts.csv", index=False)
    counts["R-C11_reconciliation_counts"] = dict(zip(rec.definition.str[:1], rec["count"]))

    # ---- cross-check against the Part 1 preview (independent code, same inputs)
    pv = load("preview_rows.csv", P2).set_index("row_id")
    allrows = snap.set_index("row_id")
    check("215 incident rows before R-C9 / R-C7", len(snap) == 215 and set(snap.row_id) == set(pv.index), str(len(snap)))
    ids = list(pv.index)

    def cmp(name, mine, theirs, ids):
        bad = [i for i in ids if str(mine.loc[i]) != str(theirs.loc[i])]
        check(f"preview cross-check: {name}", not bad, f"{len(ids)} rows compared, {len(bad)} differ {bad[:4]}")

    cmp("report_date vs preview date", allrows.report_date, pv.date, ids)
    cmp("ukmto_ref", allrows.ukmto_ref, pv.ukmto_ref, ids)
    cmp("ref_note", allrows.ref_note, pv.ref_note, ids)
    cmp("vessel_type_cat", allrows.vessel_type_cat, pv.vessel_type_cat, ids)
    cmp("event_type_cat (ZEFYROS excepted: R-C12)", allrows.event_type_cat, pv.event_type_cat, [i for i in ids if i != zef.row_id])
    cmp("incident_zone (keyword stage)", allrows.incident_zone, pv.incident_zone, [i for i in ids if allrows.zone_source[i] == "keyword"])
    cmp("narrative_says_hit", allrows.narrative_says_hit, pv.narrative_says_hit, ids)
    cmp("name_withheld vs vessel_name_placeholder", allrows.name_withheld, pv.vessel_name_placeholder, ids)
    fin = final.set_index("row_id")
    cmp("jmic_uncounted (rows kept)", fin.jmic_uncounted, pv.jmic_uncounted, list(fin.index))
    check("preview cross-check: rows kept after R-C9 and R-C7 = 213", len(final) == 213, str(len(final)))
    counts["checks_failed"] = sum(c["result"] == "FAIL" for c in checks)
    pd.DataFrame(checks).to_csv(OUT / "checks.csv", index=False)
    (OUT / "expected_counts.json").write_text(json.dumps(counts, indent=2, default=int, ensure_ascii=False), encoding="utf-8")
    mine = ["vessel_type_map.csv", "event_type_map.csv", "location_zone_map.csv", "portwatch_type_map.csv", "zone_points.csv",
            "event_type_fix.csv", "split_words.csv", "written_positions.csv"]
    hashes = {n: sha(MAPS / n) for n in mine}
    (OUT / "mapping_hashes.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")
    print(json.dumps(counts, indent=2, default=int, ensure_ascii=False))
    print(pd.DataFrame(checks).to_string(index=False))
    return counts, checks, final


def build_zone_points():
    """One representative point per incident_zone, each with a documented source (Q-C-18). PROPOSAL, needs Saneha's approval."""
    cp_path = ROOT / "data" / "raw" / "portwatch" / "chokepoints_db_page_1.json"
    feats = {f["attributes"]["portid"]: f["attributes"] for f in json.loads(cp_path.read_text(encoding="utf-8"))["features"]}
    cp_sha = sha(cp_path)
    mr_note = ("IHO Sea Area record from the Marine Regions gazetteer REST API (source field: IHO 1953, Limits of oceans and seas, "
               "3rd ed., Special Publication 23); retrieved 6 Dec 2026; the response does not describe the point as a centroid")
    rows = [
        ("Strait of Hormuz", feats["chokepoint6"]["lat"], feats["chokepoint6"]["lon"],
         "PortWatch chokepoint6 (Strait of Hormuz), fields lat/lon in data/raw/portwatch/chokepoints_db_page_1.json (sha256 " + cp_sha + ")",
         "chokepoint6", ""),
        ("Red Sea/Gulf of Aden", feats["chokepoint4"]["lat"], feats["chokepoint4"]["lon"],
         "PortWatch chokepoint4 (Bab el-Mandeb Strait), fields lat/lon in data/raw/portwatch/chokepoints_db_page_1.json (sha256 " + cp_sha + ")",
         "chokepoint4", "The zone covers the Red Sea and the Gulf of Aden; the point is the strait between them"),
        ("Arabian Gulf", 26.803307299139998, 52.046717632549999, mr_note + "; name used there: Persian Gulf",
         "Marine Regions MRGID 4266 (https://www.marineregions.org/rest/getGazetteerRecordsByName.json/Persian%20Gulf/)",
         "The project says Arabian Gulf; the IHO area is called Persian Gulf"),
        ("Gulf of Oman", 24.49666927478, 58.911055319040003, mr_note,
         "Marine Regions MRGID 4267 (https://www.marineregions.org/rest/getGazetteerRecordsByName.json/Gulf%20of%20Oman/)", ""),
        ("Arabian Sea", 13.33512865951, 63.994317934750001, mr_note,
         "Marine Regions MRGID 4268 (https://www.marineregions.org/rest/getGazetteerRecordsByName.json/Arabian%20Sea/)",
         "Centre of a very large area; the incidents in this zone are near the Omani coast"),
        ("Other", None, None, "no point proposed", "",
         "Other is a mixed class (Somali Basin, Indian Ocean, Damietta): no single representative point; shown in a table, not on the map"),
        ("Unknown", None, None, "no point", "", "no zone: no point"),
    ]
    zp = pd.DataFrame(rows, columns=["incident_zone", "zone_lat", "zone_lon", "source_of_point", "reference", "note"])
    zp["status"] = "proposal, needs Saneha's approval"
    zp.to_csv(MAPS / "zone_points.csv", index=False)
    return zp


if __name__ == "__main__":
    main()
