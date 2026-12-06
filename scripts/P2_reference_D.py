"""Phase 2 Part 2, Lane D: Python reference for the approved Lane D rules (branch `official`).

Applies the same steps as prep/build_sheet_official.md, in the same order, to the raw file and the lookup
tables in prep/mappings/. It exists only so the Tableau Prep output can be compared with it (step 2.5).
Reads data/raw and prep/mappings; writes ONLY data/interim/D/p2_reference/. Nothing goes to data/clean.
"""
import json

import pandas as pd

from D_common import INTERIM, RAW, ROOT, log, sha256

MAP = ROOT / "prep" / "mappings"
OUT = INTERIM / "p2_reference"
OUT.mkdir(parents=True, exist_ok=True)
FREEZE = pd.Timestamp("2026-11-27")

SRC = RAW / "official_monthly_raw.csv"
sha0 = sha256(SRC)


def rd(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


raw = rd(SRC)
fill = rd(MAP / "pbs_gap_fill.csv")
unit_map = rd(MAP / "unit_map.csv")
entity_map = rd(MAP / "entity_map.csv")
period_map = rd(MAP / "period_map.csv")
row_flags = rd(MAP / "row_flags.csv")
source_rank = rd(MAP / "source_rank.csv")
vcall = rd(MAP / "vcall_map.csv")
steps = []


def step(sid, name, df, expect=None):
    n = len(df)
    steps.append({"step": sid, "name": name, "rows": n})
    if expect is not None:
        assert n == expect, (sid, name, n, expect)
    return df


def left(df, m, key):
    """Prep left join on one key; each lookup key is unique, so the row count must not change."""
    assert m[key].is_unique, key
    out = df.merge(m, on=key, how="left", validate="m:1")
    assert len(out) == len(df), key
    return out


def blank_to_na(s):
    return s.replace("", pd.NA)


# ---- S1..S3 inputs and union (Q-D-8 A)
s1 = step("S01", "Input official_monthly_raw", raw, 1589)
s2 = step("S02", "Input pbs_gap_fill", fill, 70)
s3 = step("S03", "R-D5 Q-D-8 union gap fill", pd.concat([s1, s2], ignore_index=True), 1659)
s3["fill_source_file"] = s3["fill_source_file"].fillna("")
s3["filled"] = (s3.fill_source_file != "").map({True: "yes", False: "no"})

# ---- S04 row key and filled marker, S05 number text (R-D2)
s3["row_key"] = s3.port_or_country + "~" + s3.metric + "~" + s3.period_label_as_written + "~" + s3.page_or_table + "~" + s3.source_url
assert s3.row_key.is_unique
s3["value_num"] = pd.to_numeric(s3.value_as_written.where(s3.value_as_written != "–", "").str.replace(",", "", regex=False).replace("", pd.NA))
step("S04", "R-D5 row_key and filled", s3, 1659)
step("S05", "R-D2 value_num", s3, 1659)

# ---- S5 R-D3 entity (Q-D-22 A)
s5 = step("S06", "R-D3 join entity_map", left(s3, entity_map, "port_or_country"), 1659)
assert s5.entity.notna().all()
s5["port_id"] = blank_to_na(s5.port_id)

# ---- S6 R-D2 unit_std (Q-D-19 A, Q-D-20 A, Q-D-21 A)
s6 = step("S07", "R-D2 join unit_map", left(s5, unit_map, "unit"), 1659)
assert s6.unit_std.notna().all()
s6["unit_multiplier"] = s6.unit_multiplier.astype(float)

# ---- S7 R-D1 period (Q-D-17 A, Q-D-18 A: nothing to derive)
s7 = step("S08", "R-D1 join period_map", left(s6, period_map, "period_label_as_written"), 1659)
assert s7.period_type.notna().all()
s7["period_start"] = pd.to_datetime(blank_to_na(s7.period_start))
s7["period_end"] = pd.to_datetime(blank_to_na(s7.period_end))

# ---- S8 derived flags (Q-D-10 A, Q-D-14 B)
s7["source_class"] = s7.source_name.str.startswith("press").map({True: "press", False: "official"})
s7["freeze_status"] = "within"
s7.loc[s7.period_end > FREEZE, "freeze_status"] = "straddles freeze"
s7.loc[s7.period_start > FREEZE, "freeze_status"] = "after freeze"
s7["pre_2024"] = (s7.period_end < pd.Timestamp("2024-01-01")).map({True: "yes", False: "no"})
s8 = step("S09", "R-D5 flags: source_class, freeze_status, pre_2024", s7, 1659)

# the derived flags must equal the Phase 1 flags companion file on the 1,589 raw rows (check only, not an input)
fl = rd(INTERIM / "official_monthly_raw_flags.csv")
chk = s8[s8.filled == "no"].reset_index(drop=True)
for col, src in (("source_class", "source_class"), ("freeze_status", "freeze_status"), ("pre_2024", "pre_2024")):
    assert (chk[col].values == fl[src].values).all(), col

# ---- S9 Q-D-10 A: exclude rows after or straddling the freeze
excluded = s8[s8.freeze_status != "within"]
s9 = step("S10", "R-D5 Q-D-10 freeze filter", s8[s8.freeze_status == "within"].copy(), 1623)
assert len(excluded) == 36 and (s8.pre_2024 == "yes").sum() == 386

# ---- S10..S12 R-D4 (Q-D-23/24 ranks; Q-D-25/26/27 notes and the one correction)
s10 = step("S11", "R-D4 join row_flags", left(s9, row_flags, "row_key"), 1623)
s11 = step("S12", "R-D4 join source_rank", left(s10, source_rank, "row_key"), 1623)
s11["value_override"] = pd.to_numeric(blank_to_na(s11.value_override))
s11["value_std"] = s11.value_override.fillna(s11.value_num) * s11.unit_multiplier
s11["source_rank"] = pd.to_numeric(blank_to_na(s11.source_rank))
for c in ("revision_note", "check_flag", "unit_assumption", "figure_id"):
    s11[c] = s11[c].fillna("")
s12 = step("S13", "R-D2 value_std", s11, 1623)

OUTCOLS = ["port_or_country", "metric", "unit", "period_label_as_written", "value_as_written", "source_name", "source_url", "page_or_table", "retrieved_utc", "entered_by",
           "row_key", "entity", "port_id", "unit_std", "unit_multiplier", "unit_assumption", "value_std", "period_start", "period_end", "period_type", "source_class",
           "freeze_status", "pre_2024", "filled", "fill_source_file", "figure_id", "source_rank", "check_flag", "revision_note"]
clean = s12[OUTCOLS].copy()
clean["period_start"] = clean.period_start.dt.strftime("%Y-%m-%d")
clean["period_end"] = clean.period_end.dt.strftime("%Y-%m-%d")
clean.to_csv(OUT / "official_clean.csv", index=False, encoding="utf-8")
step("S14", "Output official_clean", clean, 1623)

# ---- V12 branch (R-D6, Q-D-28 A)
v1 = left_inner = s12.merge(vcall, on="metric", how="inner")
step("V01", "R-D6 join vcall_map (inner)", v1)
v2 = step("V02", "R-D6 keep rows with a period", v1[v1.period_start.notna() & v1.period_end.notna()].copy())
v2["dup_key"] = v2.port_or_country + "~" + v2.period_start.dt.strftime("%Y-%m-%d") + "~" + v2.period_end.dt.strftime("%Y-%m-%d") + "~" + v2.value_as_written + "~" + v2.v12_class
v2 = v2.sort_values(["dup_key", "source_url"], ascending=[True, True])
v2["dup_rank"] = v2.groupby("dup_key").cumcount() + 1
v2["n_sources"] = v2.groupby("dup_key").dup_key.transform("size")
step("V03", "R-D6 dup_key", v2, 22)
step("V04", "R-D6 dup_rank and n_sources", v2, 22)
v3 = step("V05", "R-D6 keep dup_rank = 1", v2[v2.dup_rank == 1].copy(), 19)
v3["days"] = (v3.period_end - v3.period_start).dt.days + 1
v3["source_rank_v12"] = [(1 if pd.isna(r) else r) if c == "official" else r for r, c in zip(v3.source_rank, v3.v12_class)]
vp = v3.rename(columns={"value_std": "calls_reported"})[["entity", "port_id", "period_start", "period_end", "days", "v12_class", "calls_reported", "source_rank_v12", "n_sources",
                                                           "metric", "unit_std", "source_name", "page_or_table", "source_url", "check_flag"]]
vp = vp.sort_values(["entity", "period_start", "period_end", "v12_class", "source_rank_v12"]).reset_index(drop=True)
vp["period_start"] = vp.period_start.dt.strftime("%Y-%m-%d")
vp["period_end"] = vp.period_end.dt.strftime("%Y-%m-%d")
vp.to_csv(OUT / "validation_periods.csv", index=False, encoding="utf-8")
step("V06", "R-D6 days, source_rank_v12, calls_reported", vp, 19)
step("V07", "Output validation_periods", vp, 19)
assert (vp.v12_class == "official").sum() == 12 and (vp.v12_class == "press").sum() == 7

# ---- expected counts for the comparison (step 2.5) and for the screenshots
exp = {
    "raw_sha256": sha0, "steps": steps,
    "official_clean": {
        "rows": len(clean), "columns": OUTCOLS,
        "by_entity": clean.groupby("entity").size().to_dict(),
        "by_source_class": clean.groupby("source_class").size().to_dict(),
        "by_period_type": clean.groupby("period_type").size().to_dict(),
        "by_unit_std": clean.groupby("unit_std").size().to_dict(),
        "null_period_start": int(clean.period_start.isna().sum()), "null_value_std": int(clean.value_std.isna().sum()),
        "pre_2024_yes": int((clean.pre_2024 == "yes").sum()), "filled_rows": int((clean.filled == "yes").sum()),
        "with_source_rank": int(clean.source_rank.notna().sum()), "with_check_flag": int((clean.check_flag != "").sum()),
        "with_revision_note": int((clean.revision_note != "").sum()), "scale_inferred_rows": int(clean.unit_assumption.str.contains("scale inferred").sum()),
        "tons_assumption_rows": int(clean.unit_assumption.str.contains("metric tonnes").sum()),
        "value_std_sum_by_unit_std": {k: round(float(v), 3) for k, v in clean.groupby("unit_std").value_std.sum().items()},
    },
    "stage_S8_1659_rows": {
        "by_entity": s8.groupby("entity").size().to_dict(), "by_source_class": s8.groupby("source_class").size().to_dict(),
        "by_freeze_status": s8.groupby("freeze_status").size().to_dict(), "pre_2024": s8.groupby("pre_2024").size().to_dict(),
        "by_unit_std": s8.groupby("unit_std").size().to_dict(), "by_period_type": s8.groupby("period_type").size().to_dict(),
        "unmapped_entity": int(s8.entity.isna().sum()), "unmapped_unit": int(s8.unit_std.isna().sum()), "unmapped_period": int(s8.period_type.isna().sum()),
        "null_value_num": int(s8.value_num.isna().sum())},
    "validation_periods": {"rows": len(vp), "official": 12, "press": 7, "rank2_rows": int((vp.source_rank_v12 == 2).sum())},
    "excluded_by_Q_D_10": 36, "joined_rows_before_dedupe": len(v2),
}
(OUT / "D_expected_counts.json").write_text(json.dumps(exp, indent=2, default=str), encoding="utf-8")
pd.DataFrame(steps).to_csv(OUT / "D_step_counts.csv", index=False, encoding="utf-8")
assert sha256(SRC) == sha0
log("scripts/P2_reference_D.py", "data/raw/pakistan_official/official_monthly_raw.csv (read only) + prep/mappings/*.csv",
    "data/interim/D/p2_reference/ (official_clean.csv 1623, validation_periods.csv 19, D_expected_counts.json, D_step_counts.csv)", 1623,
    f"reference for Prep branch official; steps S1-S13, V1-V4; derived flags equal the Phase 1 flags; raw sha256 {sha0[:12]} unchanged; nothing in data/clean")
print(pd.DataFrame(steps).to_string(index=False))
print(json.dumps({k: v for k, v in exp["official_clean"].items() if k != "columns"}, indent=1, default=str))
print(vp.to_string())
