# Build sheet · branch `ports_static` (Lane F1)

Design v2 (`docs/06_design_v2_chokepoint_shocks.md` §4), visuals **2.1** (maritime import / export shares), **2.2** (treemap of `industry_top1/2/3`), **2.3** (vessel-class profiles, Karachi port543 vs Gwadar port431 and hubs). Rule covered: **R-F10**, plus typing of the share and vessel fields and the Pakistan / study-port flags. **Status: PROPOSED, not approved** (open questions in `reports/pending_decisions_F1.md`).

Python reference: `scripts/F10_reference_disruptions.py` → `data/interim/F/p2_reference/ports_static_clean.csv` (2,071 × 29) and `expected_counts.json` (keys `T…`).
Prep flow: `prep/flow_ports_static.tfl`, written by `scripts/F11_write_flows_F1.py` (Input/Output nodes copied from `skeleton_chokepoints.tfl`; `prep/tfl_format_notes.md` §13). Checker: `scripts/P00_scan_tfl_expressions.py prep/flow_ports_static.tfl` → exit 0.

**Prep version:** Tableau Prep Builder 2026.3. **Data Sample:** use all data (set in the flow).

## Inputs and outputs

| | |
|---|---|
| Inputs (read-only) | `D:\DV_Project_hormuz-ports-main\data\interim\ports_db.csv` (2,071 rows × 23 fields; PortWatch ports database, updated Nov 2026); `...\data\clean\dim_port_typed.csv` (70 × 13; our study ports, lookup only). |
| Output | `...\data\clean\ports_static_clean.csv` / `.hyper`: 2,071 rows × 29 fields (23 raw + `industry_top1_label`, `industry_top2_label`, `industry_top3_label`, `industry_reported`, `is_pakistan`, `in_study_70`). Not in `data\clean` today. |

**What the share fields are** (checked, T4): `share_country_maritime_import` / `_export` are each **port's percentage of its own country's maritime imports / exports**: values 0–100, and the ports of one country add up to 100 (180 countries, sums 99.96–100.05). Karachi 46.01 / 71.78, Muhammad Bin Qasim 53.57 / 28.14, Gwadar 0.42 / 0.08. They are **not** a country's dependence on maritime trade, which is how the design doc describes visual 2.1 (Q-F1-7).

## Steps

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| T0 | `T0 ports_db` | Input | Connect > Text file > `data\interim\ports_db.csv`. 23 fields. Expected types: 6 `vessel_count_*` and `ObjectId` whole number; `lat`, `lon`, both `share_*` decimal; others text. NULL: `industry_top1` 698, `industry_top2` 698, `industry_top3` 699, `LOCODE` 591. | none | 2,071 | `pstat_T00_input.png` |
| T1 | `R-F10 types` | Clean | Change type (one per field): both `share_*`, `lat`, `lon` → Number (decimal); the 6 `vessel_count_*` → Number (whole). If the Input already shows these types, the step confirms them. Profile: shares 0 → 100. | none | 2,071 | `pstat_T01_types.png` |
| T2 | `R-F10 industries not reported` | Clean | **No imputation:** `industry_top1/2/3` keep their NULLs. Add three label fields (display text for the 2.2 treemap, so "not reported" is counted as its own box) and one flag. `industry_reported` True **1,373**, False 698. One port (port403 Gomen) has top1 and top2 but no top3. | `industry_top1_label` = `IFNULL([industry_top1], "Not reported")`<br>`industry_top2_label` = `IFNULL([industry_top2], "Not reported")`<br>`industry_top3_label` = `IFNULL([industry_top3], "Not reported")`<br>`industry_reported` = `NOT ISNULL([industry_top1])` | 2,071 | `pstat_T02_R-F10_industries.png` |
| K0–K1 | `K0 dim_port_typed` → `Lookup study ports keys` | Input + Clean | Connect `data\clean\dim_port_typed.csv` (70 rows). Rename `port_id` → `study_port_id`; remove the other 12 fields. | none | 70 | `pstat_K01_lookup_study.png` |
| T3 | `Study port lookup join` | Join | T2 (left) with K1 (right), **Left** join, `portid = study_port_id`. All 70 study ports match. | none | 2,071 | `pstat_T03_join_study.png` |
| T4 | `Pakistan and study flags` | Clean | Add two fields; remove `study_port_id`. `is_pakistan` True **3** (port431 Gwadar, port543 Karachi, port775 Muhammad Bin Qasim). `in_study_70` True **70**. 29 fields. | `is_pakistan` = `[ISO3] = "PAK"`<br>`in_study_70` = `NOT ISNULL([study_port_id])` | 2,071 | `pstat_T04_flags.png` |
| T5 | `T6 Output ports_static_clean csv` / `hyper` | Output | CSV `data\clean\ports_static_clean.csv`, Hyper `data\clean\ports_static_clean.hyper`. | none | 2,071 | `pstat_T05_output.png` |
| Q1–Q2 | `R-F10 check ports (calc)` → `R-F10 check ports` | Clean + Aggregate (check branch) | From T4. Q1 adds the counters; Q2 groups by `grp1`: COUNT `portid` (`n_ports`), COUNTD `portid` (`n_portid_distinct`), SUM of the others. Expect **one row: 2,071 / 2,071 / 2,071 / 93 / 698 / 698 / 699 / 3 / 70** (ports, distinct ids, vessel classes add up to the total, total = 0, industry 1/2/3 NULL, Pakistan, study). | `grp1` = `1`; `n_vessel_sum_ok` = `IIF([vessel_count_container] + [vessel_count_dry_bulk] + [vessel_count_general_cargo] + [vessel_count_RoRo] + [vessel_count_tanker] = [vessel_count_total], 1, 0)`; `n_total_zero` = `IIF([vessel_count_total] = 0, 1, 0)`; `n_ind1_null` = `IIF(ISNULL([industry_top1]), 1, 0)` (same for 2, 3); `n_pakistan` = `IIF([is_pakistan], 1, 0)`; `n_study` = `IIF([in_study_70], 1, 0)` | 1 | `pstat_Q02_check.png` |
| Q3–Q4 | `Share check per country` → `Share check verdict` | Aggregate + Clean (check branch) | From T4. Group by `ISO3`; SUM of the two share fields (`import_share_sum`, `export_share_sum`) → **180** rows; Q4 adds `share_sum_ok`: **True on all 180**. Proves what the share fields mean (Q-F1-7). | `share_sum_ok` = `ABS([import_share_sum] - 100) <= 0.051 AND ABS([export_share_sum] - 100) <= 0.051` | 180 | `pstat_Q04_share_check.png` |
| Q5 | `R-F10 treemap counts top1` | Aggregate (check branch) | From T4. Group by `industry_top1_label`; COUNT `portid` (`n_ports`). **12 rows**: Mineral Products 1,126; Not reported 698; Vegetable Products 96; Wood & Wood Products 66; Prepared Foodstuffs & Beverages 39; Metals 13; Chemical & Allied Industries 13; Animal & Animal Products 10; Machinery & Electrical Equipment 4; Vehicles & Equipment 4; Textiles & Footwear 1; Plastics, Rubber, Leather 1. | none | 12 | `pstat_Q05_treemap_counts.png` |

If any count differs, **stop and send the screenshot**.

## Feasibility tag per rule

| Rule | What | Tag | Note |
|---|---|---|---|
| R-F10 | `industry_top1/2/3` empty for 698 ports: keep; treemap counts "not reported" separately | **Prep + Desktop** | Prep keeps NULL and adds `_label` fields (display text, the original fields unchanged). The treemap itself (2.2) is Desktop. Whether 2.2 counts top1 only or all three ranks (needs a Pivot to long form) is Q-F1-9. |
| typing | share and vessel fields | **Prep** | `ChangeColumnType` (flow_chokepoints / flow_dim_date form). |
| derived | `is_pakistan`, `in_study_70`, `industry_reported` | **Prep** | Definitions only. |
| 2.1 meaning | share fields are port share of the country | **Prep check, Desktop visual** | Q3–Q4 proves it; the visual's definition is a design question (Q-F1-7). |

**Not feasible in Prep:** none. **To confirm on screen:** COUNTD in Q2 (first use in a run); T0 types.

## Open questions

Q-F1-7 (meaning of the share fields for 2.1), Q-F1-8 (columns to drop), Q-F1-9 (treemap ranks): see `reports/pending_decisions_F1.md`. Status: WAITING.
