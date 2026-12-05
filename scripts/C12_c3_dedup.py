"""C3: de-duplication PROPOSAL. Candidate keys are only counted; no row is removed, merged or corrected.

Parsed fields (ref, squashed type/location/name, area) exist only in the proposal files.
Run: python -I scripts/C12_c3_dedup.py
"""
import datetime as dt
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INT = ROOT / "data" / "interim" / "jmic_ukmto"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))

raw = pd.read_csv(INT / "incidents_extracted_raw.csv", dtype=str).fillna("")
c = raw[raw.row_type == "incident"].reset_index(drop=True)
c["update_no"] = c.update_no.str.zfill(3)
c.insert(0, "row_id", [f"{r.update_no}-p{r.page}-r{r.row_in_table}-t{r.table_no}" for r in c.itertuples()])
assert c.row_id.is_unique


def squash(s):
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def refs(s):
    t = re.sub(r"\s", "", s.upper())
    return re.findall(r"(UKMTO|MSCIO)(?:WARNING)?(\d{3})[-/]\d\d(ALPHA|BRAVO|CHARLIE|DELTA|[A-D](?![A-Z]))?", t)


def main_ref(s):
    f = refs(s)
    f = [x for x in f if x[0] == "UKMTO"] or f  # UKMTO number first, else MSCIO; first one written
    return " ".join(p for p in f[0] if p) if f else ""


c["ref"] = c.date_raw.map(main_ref)
c["all_refs"] = c.date_raw.map(lambda s: "; ".join(" ".join(p for p in x if p) for x in refs(s)))
c["date"] = c.incident_date_check  # first date written in the row (usually the report date)
c["type_n"] = c.vessel_type_raw.map(squash)
c["loc_n"] = c.location_raw.map(squash)
c["name_n"] = c.vessel_raw.map(squash).map(lambda s: "" if re.search("WITHH|UNDISCL|UNKNOWN|UNIDENT|MULTIPLE", s) else s)

fallback = c.date + "|" + c.name_n + "|" + c.loc_n + "|" + c.row_id.where(c.name_n == "", "")
KEYS = {
    "K0": ("all six cells identical (spaces and punctuation ignored)",
           c.date_raw.map(squash) + "|" + c.name_n + "|" + c.type_n + "|" + c.event_type_raw.map(squash) + "|" + c.loc_n
           + "|" + c.narrative_raw.map(squash)),
    "K1": ("date + vessel type + reference + location (the example in the task)",
           c.date + "|" + c.type_n + "|" + c.ref + "|" + c.loc_n),
    "K2": ("reference only (fallback date + name + location)", c.ref.where(c.ref != "", fallback)),
    "K3": ("reference + vessel name; withheld or unknown name = blank", (c.ref + "|" + c.name_n).where(c.ref != "", fallback)),
    "L": ("date + vessel type + location, NO reference (shown only to find near-misses)",
          c.date + "|" + c.type_n + "|" + c.loc_n),
}
for k, (_, series) in KEYS.items():
    c[f"group_{k}"] = pd.factorize(series)[0]

# rows that JMIC's own running total does not appear to count
c["counted_by_jmic"] = "yes"
c.loc[(c.update_no == "094"), "counted_by_jmic"] = "no: Update 094 states NIL new incidents"
c.loc[(c.update_no == "107") & (c.ref == "UKMTO 178"), "counted_by_jmic"] = "no: Update 107 says 178-26 is not counted"
c.loc[(c.update_no == "111") & (c.ref == "MSCIO 168"), "counted_by_jmic"] = "inferred no: not among the six refs Update 111 lists"
c.loc[(c.update_no == "111") & (c.ref == "UKMTO 190"), "counted_by_jmic"] = "inferred no: repeat of 190-26 counted in Update 110"

OTHER = "REDSEA|BABELMANDEB|BABALMANDAB|ADEN|SOMAL|SOCOTRA|DAMIETTA|YEMEN|ALSHIH|BALHAF|MUKALLA|HUDAYDAH|IRTC|INDIANOCEAN|ARABIANSEA|MOCHA|MOKHA"
GULF = ("HORMUZ|SOH|ARABIANGULF|GULFOFOMAN|OMAN|UAE|UNITEDARAB|EMIRATES|QATAR|DOHA|IRAQ|ALFAW|UMMQASR|KUWAIT|SAUDI|BAHRAIN|"
        "DUBAI|KHARG|JASK|SIRIK|IRAN|KHORFAKKAN|FUJAIRAH|LAFFAN|JEBELALI|MUSANDAM|KUMZAR|LIMAH|DIBBA|SOHAR|MUSCAT|QALHAT|MASIRAH")
c["area_for_comparison"] = ["other (Red Sea, Aden, Somalia, etc.)" if re.search(OTHER, s) else
                            "Hormuz / Arabian Gulf / Gulf of Oman" if re.search(GULF, s) else "unclassified" for s in c.loc_n]
c.to_csv(INT / "c3_candidate_keys.csv", index=False)

use = c[c.after_freeze != "yes"]
summary = []
for k, (text, _) in KEYS.items():
    size = use.groupby(f"group_{k}").size()
    multi = use[use[f"group_{k}"].isin(size[size > 1].index)]
    different_ref = int((multi.groupby(f"group_{k}").ref.nunique() > 1).sum())
    different_name = int((multi[multi.name_n != ""].groupby(f"group_{k}").name_n.nunique() > 1).sum())
    summary.append({"key": k, "definition": text, "rows": len(use), "groups": len(size), "groups_with_2plus": int((size > 1).sum()),
                    "rows_folded": len(use) - len(size), "merged_groups_with_different_refs": different_ref,
                    "merged_groups_with_different_names": different_name})
summary = pd.DataFrame(summary)
summary.to_csv(INT / "c3_key_summary.csv", index=False)

# IMO figures. 'access' says how each was read on 2026-12-05; only the Seatrade page is saved in data/raw (C14).
IMO = "https://www.imo.org/en/mediacentre/pressbriefings/pages/"
figures = pd.DataFrame([
    ("2026-08-28", "2026-08-28", 70, "at least", "IMO statement; attacks on international shipping, Strait of Hormuz", "page read",
     IMO + "statement-on-the-ongoing-crisis-in-the-strait-of-hormuz.aspx"),
    ("2026-09-16", "2026-09-15", 80, "exact", "IMO statement; 'in and around the Strait of Hormuz'. As-of date 15 Sep is from gCaptain",
     "page read", IMO + "stop-attacking-ships-and-seafarers-imo-secretary-general.aspx"),
    ("2026-10-28", "2026-10-27", 121, "exact", "Seatrade citing IMO; Hormuz, Arabian Gulf, Gulf of Oman; includes US blockade action",
     "user-saved page (Q-C-11 B)", "https://www.seatrade-maritime.com/security/iran-war-8-months-on-121-vessels-attacked-24-seafarers-killed"),
    ("2026-11-11", "2026-11-11", 130, "more than", "IMO statement; internationally-trading commercial vessels, Strait of Hormuz",
     "page read", IMO + "imo-secretary-general-calls-for-enforcement-of-maritime-rules.aspx"),
    ("2026-12-04", "2026-12-02", 150, "at least", "AFTER FREEZE. IMO count as reported in news results", "SEARCH EXCERPT ONLY (page not loaded)",
     "https://www.aljazeera.com/news/2026/12/4/mapping-150-ship-attacks-in-strait-of-hormuz-and-beyond-amid-iran-us-war"),
], columns=["published", "as_of", "imo_attacks", "qualifier", "scope", "access", "url"])
figures.to_csv(INT / "c3_imo_figures.csv", index=False)

pp = pd.read_csv(INT / "c2_per_pdf.csv", dtype=str)
comp = []
for f in figures[figures.as_of <= "2026-11-27"].itertuples():
    sub = use[use.date <= f.as_of].drop_duplicates("group_K3")
    gulf = sub[sub.area_for_comparison.str.startswith("Hormuz")]
    last = pp[pp.report_date <= f.as_of].iloc[-1]
    total = 166 if int(last.update_no) == 110 else int(last.stated_total)
    comp.append({"as_of": f.as_of, "IMO figure": f"{f.qualifier} {f.imo_attacks}" if f.qualifier != "exact" else str(f.imo_attacks),
                 "IMO access": f.access, "latest JMIC update by then": f"{int(last.update_no):03d} ({last.report_date})",
                 "JMIC stated total": total, "K3 groups, all areas": len(sub), "K3 groups, Hormuz/Gulf/Oman": len(gulf),
                 "of those, event text has Attack or Hijack": int(gulf.event_type_raw.map(squash).str.contains("ATTACK|HIJACK").sum()),
                 "unclassified area": int((sub.area_for_comparison == "unclassified").sum())})
comp = pd.DataFrame(comp)
comp.to_csv(INT / "c3_imo_comparison.csv", index=False)

# the one period figure in the Seatrade article: 34 confirmed attacks between 28 September and 27 October
win = use[(use.date >= "2026-09-28") & (use.date <= "2026-10-27")].drop_duplicates("group_K3")
win_gulf = win[win.area_for_comparison.str.startswith("Hormuz")]
pd.DataFrame([{"period": "2026-09-28 to 2026-10-27 (row date)", "IMO figure (Seatrade)": "at least 34", "K3 groups, all areas": len(win),
               "K3 groups, Hormuz/Gulf/Oman": len(win_gulf), "of those, event text has Attack or Hijack":
               int(win_gulf.event_type_raw.map(squash).str.contains("ATTACK|HIJACK").sum())}]).to_csv(INT / "c3_imo_window.csv", index=False)

# steps from table rows to JMIC's stated total (up to the freeze)
repeat = int(((c.update_no == "111") & (c.ref == "UKMTO 190")).sum())
n094 = int((c.update_no == "094").sum())
n178 = int(c.counted_by_jmic.str.startswith("no: Update 107").sum())
n168 = int(c.counted_by_jmic.str.contains("six refs").sum())
n080 = int((c.update_no == "080").sum()) - int(pp.stated_total.iloc[0])
after118 = int(((use.update_no == "118")).sum())
target = int(pp[pp.update_no.astype(int) == 117].stated_total.iloc[0]) + after118
steps = pd.DataFrame([("incident rows up to the freeze", len(use)), ("repeat of 190-26 (AZINI) in Update 111", -repeat),
                      ("rows of Update 094 (states NIL)", -n094), ("178-26, stated as not counted", -n178),
                      ("MSCIO 168/26, not in the listed refs (inferred)", -n168), ("Update 080: list rows above its stated 80", -n080)],
                     columns=["step", "rows"])
assert steps.rows.sum() == target, (steps.rows.sum(), target)
steps.loc[len(steps)] = ("= Update 117 stated total + pre-freeze rows of Update 118", target)
steps.to_csv(INT / "c3_reconciliation.csv", index=False)

stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C12_c3_dedup.py | incidents_extracted_raw.csv, c2_per_pdf.csv; IMO pages (page reader), "
            f"Seatrade (user-saved copy), 150 (search excerpt) | c3_candidate_keys/key_summary/imo_figures/"
            f"imo_comparison/imo_window/reconciliation.csv | {len(raw)} -> {len(c)} incident rows, none removed | Proposal only. |\n")
print(summary.drop(columns="definition").to_string(index=False))
print(comp.to_string(index=False))
print(steps.to_string(index=False))
print(c.area_for_comparison.value_counts())
print(c[c.area_for_comparison == "unclassified"][["row_id", "location_raw"]].to_string(index=False))
print("no ref:", c[c.ref == ""][["row_id", "date_raw"]].to_string(index=False))
for k in ["K1", "K2", "K3", "L"]:
    s = c.groupby(f"group_{k}").filter(lambda g: len(g) > 1)
    print(k, s.groupby(f"group_{k}").apply(lambda g: " + ".join(f"{a} {b} {v}" for a, b, v in zip(g.update_no, g.ref, g.name_n)), include_groups=False).tolist())
