# Build sheet · branch `ports` (Lane A)

Phase 2, Part 2, step 2.3. **Only approved rules** (type G rules meeting, 5 Dec 2026, plus the Q-A-10 check row): R-A1, R-A2, R-A3, R-A4, R-A5, R-A6, R-A9, R-A10, R-A12, Q-A-6 A (region rule, X = 300 km), Q-A-7 A (day rule, 30 days before the tested day), Q-A-8 A and Q-A-9 B (zero-runs), Q-A-10 B and Q-A-11 B (outlier flag, MAD = 0 fallback, 2026 split at 28 Feb).
Python reference: `scripts/P2_reference_A.py` → `data/interim/A/p2_reference/ports_clean_ref.csv` (202,160 rows × 34 fields), `zero_runs_ge14_ref.csv`, `P2_expected_counts_A.json`. Every "Expected rows" and "Expected value" below comes from that script.

**Prep version.** The calculation features used (FIXED LOD, `ROW_NUMBER`, `LOOKUP`, `RUNNING_SUM`, calculation filter, inequality join) are described on Tableau's Prep help site (read 6 Dec 2026): `prep_calculations.htm` (FIXED LOD and analytic functions, "starting in version 2020.1.3"), `prep_function_reference.htm` (function list: MEDIAN, ABS, ZN, IFNULL, IIF, MAKEDATE, DATENAME, DATETRUNC, LOOKUP, RUNNING_SUM, ROW_NUMBER), `prep_filter.htm` (calculation filter), `prep_combine.htm` (aggregate, join). Check **Help > About**; tell Claude if the version is older than 2025.1.

**Limits of Prep calculations that shape this sheet** (from `prep_calculations.htm`):
- Only the **FIXED** level-of-detail form exists (no INCLUDE/EXCLUDE). An aggregation is allowed **only inside** `{FIXED … : …}`, and the LOD expression can't be nested in or combined with another expression. So every LOD and every analytic calculation below is **one calculated field on its own**, and the next calculation that uses it is created in a **later step or a later field**.
- There is **no rolling-window function** (no `WINDOW_AVG`). `RUNNING_SUM` runs from the first row of the partition to the current row. `LOOKUP`'s offset must be a literal integer. The 30-day and 90-day sums are therefore built as a **difference of two running sums**, which is exact because every port has exactly one row per day (2,888 days, no gaps: checked by the reference and by step 15).

**Before you start (once):** in each Input step open the **Data Sample** tab and choose to use **all data**. Prep samples large inputs for speed, and `ROW_NUMBER`, `RUNNING_SUM`, `LOOKUP` and the FIXED calculations are only right on the full table. Take the screenshot of the Input step with the row count visible.

## Inputs and output

| | |
|---|---|
| Input 1 | `data\raw\portwatch\ports_daily_raw.csv`: 202,160 rows, 30 fields (70 ports × 2,888 days). **Read-only; never overwrite.** |
| Input 2 | `data\clean\dim_port.csv`: 70 rows, 13 fields, sha256 `74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446` (after Q-E-39 A). **Read-only.** |
| Output | `data\clean\ports_clean.csv` and `data\clean\ports_clean.hyper`: **202,160 rows × 34 fields** (names: see Q-A-12). Field order: `date, port_id, port_name_std, country, ISO3, portcalls_container, portcalls_dry_bulk, portcalls_general_cargo, portcalls_roro, portcalls_tanker, portcalls_cargo, portcalls, import_container, import_dry_bulk, import_general_cargo, import_roro, import_tanker, import_cargo, import, export_container, export_dry_bulk, export_general_cargo, export_roro, export_tanker, export_cargo, export, zone, dist_hormuz_km, context_only, lc_region, lc_day, zero_run, low_confidence, outlier_flag` |

## Steps

Constants used in calculations: freeze date 2026-11-27 (D-09); war start 2026-02-28; X = 300 km (Q-A-6 A).

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| 1 | `Input ports_daily_raw` | Input | Connect > Text file > `data\raw\portwatch\ports_daily_raw.csv`. Text qualifier `"`, separator comma, first row = header. Data Sample tab: use all data. Profile pane: 30 fields, `portid` shows 70 distinct values. | none | 202,160 | `ports_01_input_raw.png` |
| 2 | `Input dim_port` | Input | Connect > Text file > `data\clean\dim_port.csv`. Data Sample tab: use all data. 13 fields. | none | 70 | `ports_02_input_dim_port.png` |
| 3 | `R-A12 dim_port types` | Clean (on step 2) | Set `lat`, `lon`, `dist_hormuz_km` to **Number (decimal)**. Check that `context_only` shows the Boolean icon; if it shows String ("True"/"False"), use the fallback calculation, remove the string field and rename the new one back to `context_only`. | Fallback only: `[context_only] = "True"` | 70 | `ports_03_R-A12_dim_port_types.png` |
| 4 | `R-A1 date` | Clean (on step 1) | In the profile pane click the data-type icon above `date` and choose **Date**. If Prep leaves it as String or shows nulls, use the fallback. Check: 0 null dates; range 2019-01-01 to 2026-11-27. | Fallback only: `DATE([date])` (then remove the old `date` and rename the new field to `date`) | 202,160 | `ports_04_R-A1_date.png` |
| 5 | `R-A2 types` | Clean | Set to **Whole number**: `portcalls_container`, `portcalls_dry_bulk`, `portcalls_general_cargo`, `portcalls_roro`, `portcalls_tanker`, `portcalls_cargo`, `portcalls`. Set to **Number (decimal)**: the 14 fields `import_container … import_cargo`, `import`, `export_container … export_cargo`, `export` (R-A2 A: tonnes are float). No blank or non-integer cells exist (0 found), so no value changes. | none | 202,160 | `ports_05_R-A2_types.png` |
| 6 | `R-A10 window guard` | Clean | Filter > Calculation (Add Filter dialog), enter the calculation, Save. It keeps rows inside the window; **0 rows are removed**. | `[date] >= MAKEDATE(2019,1,1) AND [date] <= MAKEDATE(2026,11,27)` | 202,160 | `ports_06_R-A10_window.png` |
| 7 | `R-A6 check duplicates` | Aggregate (check branch off step 6, not in the output) | Add > Aggregate. Drag `portid` and `date` to Grouped Fields; drag `portcalls` to Aggregated Fields and set it to **COUNT**. In the profile of that count every row shows **1**. | none | 202,160 groups (max count 1) | `ports_07_R-A6_dup_check.png` |
| 8 | `R-A4 check calls sum` | Clean (check branch off step 6) | Add two calculated fields. Profile pane for `calls_bad`: **False = 202,160, True = 0**. No filter. | `calls_sum` = `[portcalls_container]+[portcalls_dry_bulk]+[portcalls_general_cargo]+[portcalls_roro]+[portcalls_tanker]`; `calls_bad` = `[calls_sum] <> [portcalls]` | 202,160 (True = 0) | `ports_08_R-A4_calls_check.png` |
| 9 | `R-A5 R-A9 checks (no action)` | Clean (check branch off step 6) | One calculated field. Profile: **True = 0** (no negative value, no NULL import or export). R-A5 A: **no action** on the 6,656 port-days with calls > 0 and zero tonnes; they stay as they are (screenshot of the step not needed for them). | `bad_value` = `[portcalls] < 0 OR [import] < 0 OR [export] < 0 OR ISNULL([import]) OR ISNULL([export])` | 202,160 (True = 0) | `ports_09_R-A5_R-A9_checks.png` |
| 10 | `R-A3 join dim_port` | Join (main line: step 6 and step 3) | Drag step 3 onto step 6, choose **Join**. Join type **Left** (left = ports, right = dim_port). Applied Join Clause: `portid` = `port_id`. Summary of Join Results: all 202,160 ports rows matched; all 70 dim_port rows matched; **0 unmatched on either side**. Join on the id, never on the name. | none | 202,160 | `ports_10_R-A3_join_dim_port.png` |
| 11 | `R-A3 fields` | Clean | Remove: `portname`, `portname_raw`, `country-1`, `ISO3-1`, `lat`, `lon`, `inside_hormuz`, `control_group`, `label_note`, and the right-hand `port_id`. Rename `portid` to `port_id`. Keep `port_name_std`, `zone`, `dist_hormuz_km`, `context_only` (R-A12 carries the flag). The names agree with the source for all 202,160 rows (0 change). | none | 202,160 | `ports_11_R-A3_fields.png` |
| 12 | `Q-A-6 region rule` | Clean | Add calculated field. Profile: **True = 8,190**. | `lc_region` = `([zone] = "Z1" OR [dist_hormuz_km] <= 300) AND [date] >= MAKEDATE(2026,2,28)` | 202,160 | `ports_12_Q-A-6_region.png` |
| 13 | `Q-A-7 row number` | Clean | Add calculated field (alone in its step). Profile: min 1, max 2,888. | `row_n` = `{PARTITION [port_id] : {ORDERBY [date] ASC : ROW_NUMBER()}}` | 202,160 | `ports_13_Q-A-7_row_n.png` |
| 14 | `Q-A-7 running sum` | Clean | New Clean step; add calculated field. | `cum_calls` = `{PARTITION [port_id] : {ORDERBY [date] ASC : RUNNING_SUM([portcalls])}}` | 202,160 | `ports_14_Q-A-7_cum_calls.png` |
| 15 | `Q-A-7 lag 1 and lag 31` | Clean | New Clean step; add the two calculated fields (each its own field). Profile: `cum_prev1` has **70 nulls**; `cum_prev31` has **2,170 nulls** (31 per port). **Check:** `row_n` max = 2,888 for every port means the rows are gap-free. | `cum_prev1` = `{PARTITION [port_id] : {ORDERBY [date] ASC : LOOKUP([cum_calls], -1)}}`; `cum_prev31` = `{PARTITION [port_id] : {ORDERBY [date] ASC : LOOKUP([cum_calls], -31)}}` | 202,160 | `ports_15_Q-A-7_lags.png` |
| 16 | `Q-A-7 sum of the 30 days before` | Clean | New Clean step; add calculated field. Profile: **2,100 nulls** (the first 30 days of each port: no full 30-day history, so never flagged). | `sum30_prior` = `IF [row_n] >= 31 THEN [cum_prev1] - ZN([cum_prev31]) END` | 202,160 | `ports_16_Q-A-7_sum30.png` |
| 17 | `Q-A-7 day rule` | Clean | Add calculated field. "Mean ≥ 2" is written as "sum ≥ 60" so no rounding can matter. Profile: **True = 3,395** (2,924 before 28 Feb 2026, 471 from 28 Feb 2026). | `lc_day` = `[portcalls] = 0 AND IFNULL([sum30_prior], 0) >= 60` | 202,160 | `ports_17_Q-A-7_day_rule.png` |
| 18 | `Q-A-8 zero flag and rank` | Clean | New Clean step; add `is_zero` (profile: **1 = 26,098**), then in a **new Clean step** add `rn_zero`. | `is_zero` = `IIF([portcalls] = 0, 1, 0)`; `rn_zero` = `{PARTITION [port_id], [is_zero] : {ORDERBY [date] ASC : ROW_NUMBER()}}` | 202,160 | `ports_18_Q-A-8_zero_rank.png` |
| 19 | `Q-A-8 run key and length` | Clean | Add `run_key` first; in a **new Clean step** add `run_len` and `run_start_row` (one FIXED calculation each). Within one port, all days of one run of consecutive same-state days share one `run_key`. | `run_key` = `[row_n] - [rn_zero]`; `run_len` = `{FIXED [port_id], [is_zero], [run_key] : COUNT([date])}`; `run_start_row` = `{FIXED [port_id], [is_zero], [run_key] : MIN([row_n])}` | 202,160 | `ports_19_Q-A-8_run_len.png` |
| 20 | `Q-A-8 check runs of 14 days or more` | Clean (check branch off step 19) | Filter > Calculation, enter the calculation: **3,970 rows** are days inside a zero-run of at least 14 days. | `[is_zero] = 1 AND [run_len] >= 14` | 3,970 | `ports_20_Q-A-8_runs_days.png` |
| 21 | `Q-A-8 check count runs` | Aggregate (check branch off step 20) | Group by `port_id` and `run_key`; aggregate `date` as COUNT. Expect **88 runs, 15 ports** (the 535-day qualifying subset comes at step 26). | none | 88 | `ports_21_Q-A-8_runs_count.png` |
| 22 | `Q-A-8 lag 91` | Clean (main line, from step 19) | New Clean step; add calculated field. Profile: **6,370 nulls** (91 per port). | `cum_prev91` = `{PARTITION [port_id] : {ORDERBY [date] ASC : LOOKUP([cum_calls], -91)}}` | 202,160 | `ports_22_Q-A-8_lag91.png` |
| 23 | `Q-A-8 mean over the 90 days before` | Clean | New Clean step; add the four fields. "Mean ≥ 1 call per day over the days before" is written as "sum ≥ number of days" (n90 is at most 90; shorter only for a run starting in the first 90 days of a port; `n90 = 0` on the 70 first rows, which can never qualify). | `sum90_prior` = `ZN([cum_prev1]) - ZN([cum_prev91])`; `n90` = `IF [row_n] - 1 > 90 THEN 90 ELSE [row_n] - 1 END`; `active_at_row` = `IIF([n90] > 0 AND [sum90_prior] >= [n90], 1, 0)`; `start_active` = `IIF([row_n] = [run_start_row], [active_at_row], NULL)` | 202,160 | `ports_23_Q-A-8_prior90.png` |
| 24 | `Q-A-8 run was active` | Clean | New Clean step; add calculated field. It copies the value from the first day of each run to every day of the run. | `run_active` = `{FIXED [port_id], [is_zero], [run_key] : MAX([start_active])}` | 202,160 | `ports_24_Q-A-8_run_active.png` |
| 25 | `Q-A-9 zero_run flag` | Clean | Add calculated field. Profile: **True = 535**. | `zero_run` = `[is_zero] = 1 AND [run_len] >= 14 AND [run_active] = 1` | 202,160 | `ports_25_Q-A-9_zero_run.png` |
| 26 | `Q-A-9 check qualifying runs` | Aggregate (check branch off step 25) | Add a Clean step with Filter > Calculation `[zero_run]`, then an Aggregate: group by `port_id`, `run_key`; aggregate `date` as COUNT. Expect **15 runs, 12 ports**; the counts add up to **535**. Compare with `zero_runs_ge14_ref.csv` (column `qualifies` = True). | none | 15 | `ports_26_Q-A-9_runs_check.png` |
| 27 | `Q-A-9 low_confidence` | Clean (main line) | Add calculated field. Profile: **True = 11,406** (11,233 from the region rule or the day rule, plus 173 run days not already covered). Rows stay in all calculations (D-06a). | `low_confidence` = `[lc_region] OR [lc_day] OR [zero_run]` | 202,160 | `ports_27_Q-A-9_low_confidence.png` |
| 28 | `Q-A-11 year group` | Clean | Add calculated field. Profile: 9 values (2019 to 2025, `2026`, `2026b`). | `yr_grp` = `IF YEAR([date]) = 2026 AND [date] >= MAKEDATE(2026,2,28) THEN "2026b" ELSE STR(YEAR([date])) END` | 202,160 | `ports_28_Q-A-11_yr_grp.png` |
| 29 | `Q-A-10 median` | Clean | New Clean step; add calculated field. | `med_calls` = `{FIXED [port_id], [yr_grp] : MEDIAN([portcalls])}` | 202,160 | `ports_29_Q-A-10_median.png` |
| 30 | `Q-A-10 deviation` | Clean | New Clean step; add calculated field. | `dev_calls` = `ABS([portcalls] - [med_calls])` | 202,160 | `ports_30_Q-A-10_dev.png` |
| 31 | `Q-A-10 MAD and mean deviation` | Clean | New Clean step; add the two calculated fields. | `mad_calls` = `{FIXED [port_id], [yr_grp] : MEDIAN([dev_calls])}`; `meanad_calls` = `{FIXED [port_id], [yr_grp] : AVG([dev_calls])}` | 202,160 | `ports_31_Q-A-10_mad.png` |
| 32 | `Q-A-10 check MAD groups` | Aggregate (check branch off step 31) | Group by `port_id`, `yr_grp`, `mad_calls`, `meanad_calls` (no aggregated field). Expect **630 groups (70 × 9)**; filter `[mad_calls] = 0` shows **35 groups**, of which **1** also has `meanad_calls` = 0 (no z possible, nothing flagged). | none | 630 | `ports_32_Q-A-10_mad_groups.png` |
| 33 | `Q-A-10 robust z` | Clean (main line) | New Clean step; add calculated field. Constants: 1.4826 (D-06b) and 1.253314 (Q-A-10 B fallback where MAD = 0). | `z_calls` = `IF [mad_calls] > 0 THEN ([portcalls] - [med_calls]) / (1.4826 * [mad_calls]) ELSEIF [meanad_calls] > 0 THEN ([portcalls] - [med_calls]) / (1.253314 * [meanad_calls]) END` | 202,160 | `ports_33_Q-A-10_z.png` |
| 34 | `R-A7 outlier_flag` | Clean | Add calculated field. Profile: **True = 964** (700 in 2019–2025; 37 in 2026 before 28 Feb; 227 from 28 Feb 2026). Values are kept (flag only). | `outlier_flag` = `IFNULL(ABS([z_calls]) > 4, FALSE)` | 202,160 | `ports_34_R-A7_outlier_flag.png` |
| 35 | `Output fields` | Clean | Remove the helper and unused fields: `year`, `month`, `day`, `ObjectId`, `row_n`, `cum_calls`, `cum_prev1`, `cum_prev31`, `cum_prev91`, `sum30_prior`, `sum90_prior`, `n90`, `active_at_row`, `start_active`, `is_zero`, `rn_zero`, `run_key`, `run_len`, `run_start_row`, `run_active`, `yr_grp`, `med_calls`, `dev_calls`, `mad_calls`, `meanad_calls`, `z_calls`. Check the field list equals the 34 fields in "Inputs and output", in that order. | none | 202,160 | `ports_35_output_fields.png` |
| 36 | `Output ports_clean` | Output | Add Output from step 35. Save to file > Comma-separated values: `data\clean\ports_clean.csv`. Add a second Output from the same step: Tableau Data Extract (.hyper): `data\clean\ports_clean.hyper`. Run the flow. | none | 202,160 | `ports_36_output.png` |

If any "Expected rows" or profile value differs, **stop and send the screenshot**. Do not patch the data or change a rule in Prep.

## Expected intermediate values (from `P2_expected_counts_A.json`)

| Check | Expected |
|---|---|
| Rows in / after window guard | 202,160 / 202,160 |
| Duplicate (port_id, date) groups | 202,160 groups, max 1 per group |
| `portcalls` ≠ sum of 5 types | 0 |
| Negative or NULL import/export | 0 |
| Calls > 0 with import = export = 0 (R-A5 A, no action) | 6,656 (information only) |
| Join to dim_port | 202,160 rows, 0 unmatched, 0 names change |
| `context_only` rows (R-A12) | 5,776 (Bandar Abbas, Gwadar) |
| `lc_region` (X = 300) | 8,190 |
| `lc_day` | 3,395 (2,924 / 471) |
| Zero port-days / run days in runs ≥ 14 d / runs / ports | 26,098 / 3,970 / 88 / 15 |
| `zero_run` days / runs / ports | 535 / 15 / 12 |
| `low_confidence` | 11,406 |
| Port-year groups / with MAD = 0 | 630 / 35 |
| `outlier_flag` | 964 |
| Output | 202,160 rows × 34 fields |

## Feasibility tag per rule

| Rule | What | Tag | Method and note |
|---|---|---|---|
| R-A1 | date to Date type | **Prep** | Step 4. |
| R-A2 | counts integer, tonnes float | **Prep** | Step 5. |
| R-A3 | port name from `dim_port` by `port_id` | **Prep** | Steps 10–11 (left join on id). |
| R-A4 | calls = sum of 5 types | **Prep** (check) | Step 8. |
| R-A5 | negatives; calls > 0 with zero tonnes | **Prep** (check; no action) | Step 9. |
| R-A6 | no duplicate key | **Prep** (check) | Step 7. |
| R-A9 | keep NULL import/export | **Prep** (check; 0 rows) | Step 9. |
| R-A10 | date window guard | **Prep** | Step 6. |
| R-A12 | carry `context_only` | **Prep** (carry). **Desktop** (exclusion) | Steps 3, 10–11 carry the flag. Excluding the two ports from % change and rankings is a Tableau Desktop calculation or filter (Phase 3/4), not a Prep step. |
| Q-A-6 A | region rule, X = 300 km | **Prep** | Step 12. |
| Q-A-7 A | day rule, 30 days before the tested day | **Prep** (analytic functions; **confirm on screen**) | Steps 13–17: `ROW_NUMBER`, `RUNNING_SUM`, `LOOKUP` with literal offsets, all inside `{PARTITION … : {ORDERBY … : …}}`, no join. Needs one row per port-day (true). **Fallback if Prep refuses an analytic calculation:** bounded self-join, port-days joined to the same table with `date_b` from `date − 30` to `date − 1` (two inequality join clauses; Prep's hospital-beds tutorial shows an "=" clause changed to "<="), then Aggregate AVG: **6,032,250 join rows**, then 202,160 after the aggregate. Slower; see Q-A-15. |
| Q-A-8 A | "previously active": mean ≥ 1 call/day in the 90 days before the run | **Prep** (analytic + FIXED; confirm on screen) | Steps 19–24. Fallback: run table (88 rows) joined to port-days with `date_b` from `start − 90` to `start − 1`: 7,716 join rows. |
| Q-A-9 B | `zero_run` flag and `low_confidence` on run days | **Prep** for the flags (steps 25–27). **Desktop** for the footnote | The footnote text on V5–V8 is dashboard work (Phase 5). |
| Q-A-10 B | MAD = 0 fallback (portcalls only) | **Prep** (confirm on screen) | Steps 29–34. |
| Q-A-11 B | 2026 split at 28 Feb | **Prep** | Step 28 (`yr_grp`). |
| R-A7 | outlier flag, values kept | **Prep** (confirm on screen) | Steps 28–34. **To confirm at step 29:** that Prep's `MEDIAN` of an even number of values returns the average of the two middle values (pandas does). If it returns a middle value instead, the reference shows the effect: **962 or 957 flags instead of 964 (8 or 7 rows differ)**. See Q-A-16. |

**Not feasible in Prep:** none found. **Desktop only:** the R-A12 exclusion from % change and rankings, and the footnote of Q-A-9 B.

## Questions for the group

- **Q-A-12 · Output and field names.** This sheet proposes `ports_clean`, `chokepoints_clean`, `dim_date`; keys `port_id`, `choke_id`, `choke_name`; flags `lc_region`, `lc_day`, `zero_run`, `low_confidence`, `outlier_flag`; and it drops `year`, `month`, `day`, `ObjectId`. Option A: as proposed (suggested; the component flags show why a row is low-confidence). Option B: keep only `low_confidence` and `outlier_flag`. Option C: other names. Lead: Fatima (ports), Saneha (chokepoints).
- **Q-A-15 · Fallback if an analytic calculation fails in Prep.** Option A: the bounded self-joins above (6,032,250 rows for the day rule; slow but inside Prep; suggested). Option B: do that rule as a Tableau Desktop calculation. Not an option: Python (D-11). Settle before Mon/Tue so nobody is stuck.
- **Q-A-16 · MEDIAN with an even count.** If step 29 shows Prep's `MEDIAN` differs from pandas, up to 8 of 964 flags change. Option A: accept the Prep result and record the differences in the verify page (suggested; the flag is only a marker, values stay). Option B: stop and discuss.
- **Q-A-17 · Where the Desktop items go.** Confirm that the R-A12 exclusion and the Q-A-9 B footnote go to the Phase 3/4/5 build sheets, not into this flow.
- Q-A-13 and Q-A-14 (calendar source and columns) are in `build_sheet_dim_date.md`.
