# Build sheet · branch `official` (Lane D, Pakistan official statistics)

Phase 2, Part 2, step 2.3. Rules covered, all approved at the rules meeting (type G, 5 Dec 2026):
**R-D1** (Q-D-17 A, Q-D-18 A) · **R-D2** (Q-D-19 A, Q-D-20 A, Q-D-21 A) · **R-D3** (Q-D-22 A) · **R-D4** (Q-D-23 A, Q-D-24 A, Q-D-25 A, Q-D-26 A, Q-D-27 B) · **R-D5** (Q-D-8 A, Q-D-10 A, Q-D-14 B) · **R-D6** (Q-D-28 A, built on Q-D-12 A). Nothing else is approved for this branch.
Python reference: `scripts/P2_reference_D.py` → `data/interim/D/p2_reference/` (`official_clean.csv`, `validation_periods.csv`, `D_expected_counts.json`, `D_step_counts.csv`, `source_rank_audit.csv`). Lookup tables: `scripts/P2_mappings_D.py` → `prep/mappings/`.

**Prep version assumed:** the current Tableau Prep Builder. The help pages read on 6 Dec 2026 describe features up to version 2026.3; check **Help > About**. Features used here need at least 2020.1.3 (FIXED and ROW_NUMBER, per `prep_calculations`). No step needs 2026.x.
**Help pages used:** `prep_function_reference.htm` (FLOAT, REPLACE, STARTSWITH, STR, DATE, DATEDIFF, IIF, IFNULL, ISNULL, IF/ELSEIF/ELSE/END), `prep_calculations.htm` (FIXED, ROW_NUMBER, restrictions), `prep_combine.htm` (join types, union), `prep_filter.htm` (calculation filter, null filter), `prep_clean.htm` (cleaning operations), `prep_save_share.htm` (output file types), all under `help.tableau.com/current/prep/en-us/`.

**Design choices that follow from the help pages**
- Every join is an **equality join on one plain field** (`=`). The pages show `=`, `<=` and `>=` in a tutorial but do not say that a join clause can use a calculated field, so each key is made in a Clean step *before* the join (key field `row_key`).
- There is **no Aggregate step**. Counts are read in the Clean step's profile pane; the one count needed inside the data (`n_sources`) uses a FIXED level-of-detail calculation.
- A FIXED or ROW_NUMBER calculation must stand **alone** in its own calculated field (the page forbids combining it with another expression) and ROW_NUMBER is **not available in the visual calculation editor**: type it in the calculation editor.
- The date literal is written `DATE("2026-11-27")`, the form the function reference gives for DATE.
- The text key separator is `~` (no field of the raw file contains it; checked in `P2_mappings_D.py`).

## Inputs and outputs

| | |
|---|---|
| Input 1 | `data\raw\pakistan_official\official_monthly_raw.csv`: 1,589 rows, 10 fields. **Open read-only, never overwrite.** Character set UTF-8 (the file holds en dashes). |
| Input 2 | `prep\mappings\pbs_gap_fill.csv`: 70 rows, 12 fields (Q-D-8 A). |
| Lookup tables (joined) | `entity_map.csv` (3 rows), `unit_map.csv` (25), `period_map.csv` (95: 90 labels in the raw file + 5 labels of the Q-D-8 fill rows), `row_flags.csv` (114), `source_rank.csv` (33), `vcall_map.csv` (8). All in `prep\mappings\`, key columns named like the raw columns so Prep suggests the join clause itself. |
| Output 1 | `data\clean\official_clean.csv` and `.hyper`: **1,623 rows**, 29 fields: the 10 raw fields + `row_key, entity, port_id, unit_std, unit_multiplier, unit_assumption, value_std, period_start, period_end, period_type, source_class, freeze_status, pre_2024, filled, fill_source_file, figure_id, source_rank, check_flag, revision_note`. |
| Output 2 | `data\clean\validation_periods.csv` and `.hyper`: **19 rows**, 15 fields: `entity, port_id, period_start, period_end, days, v12_class, calls_reported, source_rank_v12, n_sources, metric, unit_std, source_name, page_or_table, source_url, check_flag`. |
| Names | **Confirmed (Munazza, type R, 6 Dec 2026): `official_clean` and `validation_periods`**, in line with the _clean naming decided for Lanes A and C. The sheet already used exactly these names, so no step changed. No file of these names exists in `data\clean` now. |

## What each lookup table encodes

| Table | Key | Adds | Decision |
|---|---|---|---|
| `entity_map.csv` | `port_or_country` | `entity` (port543 / port775 / Pakistan), `port_id` (blank for Pakistan), `entity_name` | R-D3, Q-D-22 A |
| `unit_map.csv` | `unit` | `unit_std` (tonnes / TEU / ship calls / PKR million / USD thousand), `unit_multiplier` (1, 1,000, 1,000,000), `unit_assumption` | R-D2, Q-D-19 A ("tons" = metric tonnes), Q-D-20 A (PQA "TEUS" ×1,000, "scale inferred"), Q-D-21 A (no currency conversion) |
| `period_map.csv` | `period_label_as_written` | `period_start`, `period_end`, `period_type`, `period_note`. The two "month not named" labels (8 rows) have **empty dates** | R-D1, Q-D-17 A |
| `row_flags.csv` | `row_key` | `revision_note` (110 PBS rows), `check_flag` (3 PQA ship totals; KPT Dec 2025 combined Total Dry Cargo), `value_override` (3.469, one row) | Q-D-25 A, Q-D-26 A, Q-D-27 B |
| `source_rank.csv` | `row_key` | `figure_id`, `figure`, `source_rank` (1 = preferred), `rank_reason`; 12 conflicting figures, 33 rows | R-D4, Q-D-23 A, Q-D-24 A. The ranking is worked out in `P2_mappings_D.py`; the date used per source is in `source_rank_audit.csv` |
| `vcall_map.csv` | `metric` | `v12_class` (official / press), `v12_note` | R-D6, Q-D-28 A, Q-D-12 A |
| `pbs_gap_fill.csv` | (input, not a join) | 70 rows = 5 missing PBS months × 14 rows, from next year's "same month" column, marked by `fill_source_file` | R-D5, Q-D-8 A |

## Steps · branch `official_clean` (main flow)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| S01 | `Input official_monthly_raw` | Input | Connections pane > **Connect to Data** > **To a File** > **Text file** > `official_monthly_raw.csv`. Settings: field separator comma, text qualifier `"`, character set UTF-8, first row = headers. Expect 10 string fields. In `value_as_written`, 6 values are an en dash. | none | 1,589 | `official_S01_input_raw.png` |
| S02 | `Input pbs_gap_fill` | Input | Connect to Data > Text file > `prep\mappings\pbs_gap_fill.csv`. 12 fields, same settings. | none | 70 | `official_S02_input_fill.png` |
| S03 | `R-D5 Q-D-8 union gap fill` | Union | Drag S02 onto S01 > **Union**. The 10 shared fields match by name. `fill_source_file` and `fill_source_column` exist only in S02, so they are null for the 1,589 raw rows (that is intended; do not merge them into other fields). Screenshot the union profile. | none | 1,659 | `official_S03_union_fill.png` |
| S04 | `R-D5 row_key and filled` | Clean | Click + after S03 > **Clean Step**. Toolbar > **Create Calculated Field**: make the two fields below. Then set `fill_source_file` and `fill_source_column` to String if they show another type. | `row_key` = `[port_or_country] + "~" + [metric] + "~" + [period_label_as_written] + "~" + [page_or_table] + "~" + [source_url]` <br> `filled` = `IF ISNULL([fill_source_file]) THEN "no" ELSE "yes" END` | 1,659 | `official_S04_key_filled.png` |
| S05 | `R-D2 value_num` | Clean | New Clean step. Create the calculated field. The comma is a thousands separator in the text; the en dash marks a missing value. Expect **6 null** `value_num` and no 0 in their place. The help pages do not say what FLOAT does with empty text: if it errors or gives 0, **stop and send the screenshot** (a question for us, no workaround is assumed). `value_as_written` stays unchanged. | `value_num` = `FLOAT(REPLACE(REPLACE([value_as_written], ",", ""), "–", ""))` | 1,659 | `official_S05_value_num.png` |
| S06 | `R-D3 join entity_map` | Join | Input `entity_map.csv` (3 rows). Drag it onto S05 > **Join**. Join type **Left** (S05 side kept). Clause: `port_or_country = port_or_country`. Then Remove Fields: the duplicate `port_or_country-1` and `entity_name`. Profile `entity`: port543 508, port775 507, Pakistan 644 (574 + 70 filled), 0 null. | none | 1,659 | `official_S06_join_entity.png` |
| S07 | `R-D2 join unit_map` | Join | Input `unit_map.csv` (25 rows). Join **Left**; clause `unit = unit`. Remove the duplicate key field. Profile `unit_std`: tonnes 814, TEU 141, ship calls 152, PKR million 276, USD thousand 276, 0 null. Set `unit_multiplier` to Decimal if it is not. | none | 1,659 | `official_S07_join_unit.png` |
| S08 | `R-D1 join period_map` | Join | Input `period_map.csv` (95 rows). Join **Left**; clause `period_label_as_written = period_label_as_written`. Remove the duplicate key field and `period_note`. Set `period_start` and `period_end` to **Date** (fallback below). Profile `period_type`: month 810, fiscal year 719, multi-month 86, rolling window 17, single day 19, month not named 8; 8 null dates (the "month not named" rows, Q-D-17 A), 0 null `period_type`. | Fallback if a date stays String: `DATE([period_start])` and `DATE([period_end])` (DATE of an empty value gives null) | 1,659 | `official_S08_join_period.png` |
| S09 | `R-D5 flags` | Clean | New Clean step; create the three fields (Q-D-10 A needs `freeze_status`; Q-D-14 B needs `pre_2024`, flag only, nothing is removed). Profile: `source_class` official 1,631 / press 28; `freeze_status` within 1,623 / after freeze 19 / straddles freeze 17; `pre_2024` yes 386 / no 1,273. | `source_class` = `IF STARTSWITH([source_name], "press") THEN "press" ELSE "official" END` <br> `freeze_status` = `IF ISNULL([period_start]) THEN "within" ELSEIF [period_start] > DATE("2026-11-27") THEN "after freeze" ELSEIF [period_end] > DATE("2026-11-27") THEN "straddles freeze" ELSE "within" END` <br> `pre_2024` = `IF ISNULL([period_end]) THEN "no" ELSEIF [period_end] < DATE("2024-01-01") THEN "yes" ELSE "no" END` | 1,659 | `official_S09_flags.png` |
| S10 | `R-D5 Q-D-10 freeze filter` | Clean | New Clean step. Filter > **Calculation** > enter the test > Save. This removes the 19 "after freeze" and 17 "straddles freeze" rows (36). The earlier S09 screenshot is the "before"; this one shows `freeze_status` with only "within". | Filter: `[freeze_status] = "within"` | 1,623 | `official_S10_freeze_filter.png` |
| S11 | `R-D4 join row_flags` | Join | Input `row_flags.csv` (114 rows). Join **Left**; clause `row_key = row_key`. Remove the duplicate `row_key-1`. Profile: `revision_note` non-empty 110; `check_flag` non-empty 4; `value_override` non-empty 1. Blank cells are null. | none | 1,623 | `official_S11_join_flags.png` |
| S12 | `R-D4 join source_rank` | Join | Input `source_rank.csv` (33 rows). Join **Left**; clause `row_key = row_key`. Remove the duplicate `row_key-1`, `figure` and `rank_reason`. Profile: `source_rank` non-null 33; `figure_id` C01 2, C02 2, C03 2, C04 4, C05 3, C06 3, C07 4, C08 3, C09 2, C10 2, C11 4, C12 2. | none | 1,623 | `official_S12_join_rank.png` |
| S13 | `R-D2 value_std` | Clean | New Clean step. Create the calculated field. Q-D-27 B: the one row with `value_override` = 3.469 gets `value_std` 3,469,000 while `value_as_written` stays 3.496. Then Remove Fields: `value_num`, `value_override`, `fill_source_column`, and any other join leftovers not in the output list above. Expect **6 null** `value_std` (the en-dash rows); 15 PQA "TEUS" rows are ×1,000 (e.g. 643 → 643,000). | `value_std` = `IFNULL(FLOAT([value_override]), [value_num]) * FLOAT([unit_multiplier])` | 1,623 | `official_S13_value_std.png` |
| S14a | `Output official_clean (CSV)` | Output | Click + after S13 > **Output**. Save to **file**; type **Comma Separated Values (.csv)**; `data\clean\official_clean.csv`; write option **Create table**. The help says the CSV is written as UTF-8 with BOM. | none | 1,623 | `official_S14a_output_csv.png` |
| S14b | `Output official_clean (Hyper)` | Output | A second Output from S13: type **Tableau Data Extract (.hyper)**; `data\clean\official_clean.hyper`; **Create table**. | none | 1,623 | `official_S14b_output_hyper.png` |

## Steps · check branches (not in any output)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| K01 | `R-D1 R-D2 R-D3 unmapped check` | Clean (check) | From S08 add a Clean step. Filter > Calculation. **Expect 0 rows**: every entity, unit and period label has a map row. If not 0, stop. | Filter: `ISNULL([entity]) OR ISNULL([unit_std]) OR ISNULL([period_type])` | 0 | `official_K01_unmapped.png` |
| K02 | `R-D1 Q-D-17 unnamed months` | Clean (check) | From S08 add a Clean step. Filter > Calculation. Expect the 8 rows labelled "monthly" / "monthly comparison" (month not named), with empty dates. | Filter: `[period_type] = "month not named"` | 8 | `official_K02_unnamed.png` |
| K03 | `R-D4 Q-D-26 Q-D-27 flagged rows` | Clean (check) | From S13 add a Clean step. Filter > Calculation. Expect 4 rows: 3 PQA ship totals (FY 2021-22, 2022-23, 2024-25) with `value_std` equal to the printed total, and KPT DEC 25 combined Total Dry Cargo with `value_std` 3,469,000. | Filter: `[check_flag] != ""` (Fallback: `NOT ISNULL([check_flag])`) | 4 | `official_K03_flagged.png` |
| K04 | `R-D2 Q-D-20 inferred scale` | Clean (check) | From S13 add a Clean step. Filter > Calculation. Expect 15 PQA "TEUS" rows, `value_std` = value × 1,000. | Filter: `CONTAINS([unit_assumption], "scale inferred")` | 15 | `official_K04_scale.png` |

## Steps · branch `validation_periods` (V12, Q-D-28 A)

Starts from S13 (the cleaned 1,623 rows). One row = one vessel-call total over its own dates. The AIS sum over the same dates is **not** added here: it is calculated in Phase 3.

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| V01 | `R-D6 join vcall_map` | Join | From S13 add a Join with input `vcall_map.csv` (8 rows). Join type **Inner**; clause `metric = metric`. This keeps only the vessel-call total metrics (official and press) and drops everything else, including the KPT "vessels handled" 2,182 (Q-D-12 A: left out). Remove the duplicate `metric-1` and `v12_note`. Profile `v12_class`: official 12, press 10. | none | 22 | `official_V01_join_vcall.png` |
| V02 | `R-D6 period present` | Clean | Filter on `period_start` > **Null Values** > keep non-null only. Nothing is removed from today's data; it guards against a total with no dates. | none | 22 | `official_V02_period_present.png` |
| V03 | `R-D6 dup_key` | Clean | Create the calculated field. It groups rows that report the same figure for the same port, dates and class. | `dup_key` = `[port_or_country] + "~" + STR([period_start]) + "~" + STR([period_end]) + "~" + [value_as_written] + "~" + [v12_class]` | 22 | `official_V03_dup_key.png` |
| V04 | `R-D6 dup_rank and n_sources` | Clean | Create **two** calculated fields, each alone. Type `dup_rank` in the calculation editor (ROW_NUMBER is not in the visual editor). Ascending order picks the first URL alphabetically. | `dup_rank` = `{PARTITION [dup_key]: {ORDERBY [source_url] ASC: ROW_NUMBER()}}` <br> `n_sources` = `{FIXED [dup_key] : COUNT([source_url])}` | 22 | `official_V04_dup_rank.png` |
| V05 | `R-D6 keep dup_rank 1` | Clean | Filter > Calculation. Removes the 3 duplicate press rows (the same figure from a second outlet): KPT 2,003 (arynews kept), PQA 1,161 and 1,176 (profit kept). Profile: `v12_class` official 12, press 7. | Filter: `[dup_rank] = 1` | 19 | `official_V05_keep_first.png` |
| V06 | `R-D6 days and source_rank_v12` | Clean | Create the three fields below. Rename `value_std` to `calls_reported`. Remove every field not in the 15-field output list. Expect `source_rank_v12` = 2 on three rows (KPT 1,751; KPT 514; press 1,970); official rows without a conflict get 1; press rows without a conflict stay null. | `days` = `DATEDIFF('day', [period_start], [period_end]) + 1` <br> `source_rank_v12` = `IF [v12_class] = "official" THEN IFNULL([source_rank], 1) ELSE [source_rank] END` | 19 | `official_V06_days_rank.png` |
| V07a | `Output validation_periods (CSV)` | Output | Output > file > CSV > `data\clean\validation_periods.csv` > Create table. | none | 19 | `official_V07a_output_csv.png` |
| V07b | `Output validation_periods (Hyper)` | Output | A second Output: Hyper > `data\clean\validation_periods.hyper` > Create table. | none | 19 | `official_V07b_output_hyper.png` |

Expected `validation_periods` (from the reference): KPT FY 2023-24 1,767 (rank 1) and 1,751 (rank 2); KPT FY 2024-25 1,969 official and 1,970 press; KPT Jan–Mar 2025 512 (rank 1) and 514 (rank 2); KPT Jan–Mar 2026 509; KPT FY 2025-26 2,115 official and 2,115 press; KPT Oct 2024–Mar 2025 994 and Oct 2025–Mar 2026 1,045 (press); KPT 1 Jul 2025–13 Jun 2026 2,003 (press, 2 outlets); PQA FY 2021-22 1,691, 2022-23 1,490, 2023-24 1,535, 2024-25 1,544, 2025-26 1,488 (official; three carry a `check_flag`); PQA Jul–Mar 1,176 (2024-25) and 1,161 (2025-26) (press, 2 outlets each).

If any count differs, **stop and send the screenshot**: do not change a rule in Prep.

## Feasibility tag per rule

| Rule | What | Tag | Note |
|---|---|---|---|
| R-D1 · Q-D-17 A | period label → start, end, type; unnamed months get empty dates | **Prep** | Step S08: left join to `period_map.csv`, then Date typing. The 95 labels are in the table; K01 proves none is missing. |
| R-D1 · Q-D-18 A | derive months only by differencing consecutive cumulatives of one source | **Prep** (no step needed) | The raw file holds 0 such pairs, so the rule derives nothing. No Prep step; the rule stays on record. |
| R-D2 · Q-D-19 A, Q-D-20 A, Q-D-21 A | `value_std`, `unit_std`; "tons" = metric tonnes (assumption stated in the report); PQA "TEUS" ×1,000 flagged; no currency conversion; en dash → null | **Prep** | Steps S05, S07, S13. FLOAT, REPLACE, IFNULL are in the function reference. The en dash and FLOAT of empty text are to confirm on screen (S05). |
| R-D3 · Q-D-22 A | `port_id` (port543 / port775), Pakistan rows get none | **Prep** | Step S06. |
| R-D4 · Q-D-23 A, Q-D-24 A | `source_rank` for 12 conflicting figures | **Prep** (lookup) | Step S12 joins a table. The ranking itself is **not** calculated in Prep: it is written into `source_rank.csv` by `P2_mappings_D.py`, with its date basis in `source_rank_audit.csv`. See question Q-D-29. |
| R-D4 · Q-D-25 A, Q-D-26 A, Q-D-27 B | revision note on 110 PBS rows; flag on 3 PQA totals; `value_std` 3,469,000 for KPT Dec 2025 dry cargo (raw 3.496 unchanged) | **Prep** (lookup) | Steps S11 and S13. |
| R-D5 · Q-D-8 A | 5 missing PBS months filled from next year's column, flagged, processed layer only | **Prep** (Union) | Steps S02–S04. The 70-row input is a table built by `P2_mappings_D.py` from the Phase 1 interim file. See question Q-D-30. |
| R-D5 · Q-D-10 A | exclude the 36 rows after or straddling the freeze | **Prep** | Steps S09–S10 (calculation filter). |
| R-D5 · Q-D-14 B | keep the 218 pre-2024 rows (386 with PBS 2023), flag `pre_2024` | **Prep** | Step S09; no row is removed. |
| R-D6 · Q-D-28 A | `validation_periods`: 12 official + 7 press totals | **Prep** | Steps V01–V06. Uses an inner join, a ROW_NUMBER and a FIXED calculation; both are in `prep_calculations`. |
| Phase 3 (not this branch) | AIS sum over the same dates, ratio | **Desktop / Phase 3** | Needs the merged port-day table; not built here. |

**Not feasible in Prep:** none. **Desktop-only:** none for this branch.
**To confirm on screen:** (1) FLOAT of text with an en dash removed (no fallback assumed: stop and ask); (2) that Prep types the CSV date columns as Date or accepts `DATE([period_start])`; (3) that `ROW_NUMBER` with `ORDERBY ... ASC` sorts the two outlet URLs as expected (the reference sorts byte-wise, which gives the same order for lower-case URLs); (4) that the Union does not warn about `fill_source_file` and `fill_source_column` (the page says a union with unmatched fields "produces extra fields", which is what we want).

## Open questions (answered 6 Dec 2026; see Decided)

**Decided (Munazza, type R):** Q-D-29 **A**: keep the source ranking as built (the literal reading of Q-D-24 A). Q-D-30 **A**: `pbs_gap_fill.csv` (70 rows) is a Prep lookup input. **Note for the report:** it contains only values that PBS itself published (the "same month previous year" columns of the later PBS files, from the Phase 1 extraction); `P2_mappings_D.py` only arranges them into the raw file's column layout and adds `fill_source_file` and `fill_source_column` so every filled row can be traced. Nothing is estimated. The questions are kept below as asked.

- **Q-D-29 · Do undated web pages outrank dated PDFs? (reviewer: Munazza.)** Q-D-24 A says "latest" means latest retrieved for undated pages. Read literally, the KPT statistics web page (retrieved 3 Dec 2026) outranks the dated newsletters and the Year Book (dates of 2024–2026). That makes the **web value rank 1 for 5 figures** (KPT total cargo FY 2023-24 and 2024-25, dry general cargo FY 2024-25, import TEUs FY 2023-24 and 2024-25; differences of 0.001–0.003 million), C11 (KICT) is ordered by the same date, but its rank-1 values agree at 0.675. Publication dates of the PDFs are **proxies** (end of the period they cover), because none is printed except in the file name of volume 48. Option A: keep as built (literal reading). Option B: dated PDFs outrank web pages, so the web rows get the higher rank number (only rank numbers change). Option C: no rank between a web page and a PDF; rank only within each. Suggestion: A, because it is what was approved; the choice moves no value in `value_std`, only `source_rank`.
- **Q-D-30 · Is the 70-row fill table acceptable as a Prep input? (reviewer: Munazza.)** The values are Phase 1 extraction output (`pbs_petroleum_all_columns.csv`); `P2_mappings_D.py` only arranges them into raw-file shape. Option A: accept as built (the table is a lookup, like the others). Option B: Prep reads `data\interim\D\pbs_petroleum_all_columns.csv` and builds the 70 rows itself (filter `column = same_month_previous_year` and five file months, build the metric text, unit and label with about six more steps). Suggestion: A, because the numbers are identical and B adds steps without changing a value.

## Notes for verification (step 2.5)

- `value_std` is a float product (for example 0.398 × 1,000,000): compare with a relative tolerance of 1e-9, not exact text.
- The Prep CSV is **UTF-8 with BOM** (help page `prep_save_share`); read it with `utf-8-sig`. The reference writes UTF-8 without BOM.
- Booleans and dates: the reference writes `filled` as `yes`/`no` text and dates as `YYYY-MM-DD`; compare after parsing both sides.
- Join key for the full-key diff: `row_key` (unique, 1,623 values).
- Field order may differ; compare by name.
- `period_start` and `period_end` are empty for exactly 8 rows; `value_std` is empty for exactly 6.
