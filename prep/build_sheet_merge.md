# Build sheet · Phase 3 merge flow `merge` (Lane M)

Phase 3, prepared **before** the Prep outputs exist (7 Dec 2026). Every "Expected rows" below comes from `scripts/P3_reference_merge.py`, which ran the same steps on the Phase 2 Python reference outputs (stand-ins for the Prep outputs). Its files are in `data/interim/M/p3_reference/` (`step_counts.csv`, `checks.csv`, `P3_expected_counts.json`, the three reference outputs). Checkpoint page: `reports/checkpoints/CP3-plan.html`.

**What this sheet replaces.** The older plan (`docs/03_…`, `docs/phases/phase3_merge.md`) had a cross-join spine, a `row_was_missing` column and a monthly full outer join. These are superseded by the Phase 1–2 decisions:
- every port already has one row per day (70 × 2,888 = 202,160; Q-A-1, D-07 answered), so the spine is a **check only** (X1, X2), not a cross join;
- `low_confidence`, `zero_run`, `outlier_flag` are already in `ports_clean` (Lane A flow), so nothing is recalculated here;
- V12 compares AIS calls with official **period** totals (D1-A4, CP1-G5), so `validation_v12` sums AIS calls over each period's own dates, not per month.

**Prep features used and where the help documents them** (Tableau Prep help, read 7 Dec 2026; help.tableau.com now redirects to `docs.salesforce.com/tableau/current/en-us/prep/`):
- `prep_combine`: join types Left, Inner, Right, leftOnly, rightOnly, notInner, Full; the Summary of Join Results (included / excluded values); the Aggregate step.
- `prep_calculations`: FIXED LOD; ORDERBY "one or more fields" (the page's example uses two fields with RANK; `ROW_NUMBER` "isn't available in the visual calculation editor", so type it in the normal calculation editor); the default sort is **DESC**, so write `ASC`.
- `prep_function_reference`: `IIF`, `IF … THEN … END`, `ISNULL`, `IFNULL`, `MAKEDATE`, `ABS`, `LOWER`; aggregates SUM, AVG, COUNT, COUNTD (SUM/AVG for numbers only).
- **Not in the help:** join clauses with `<`, `<=`, `>=`, `>` (the combine page names no comparison operator). So **no step depends on one**: the date-range joins use a constant-key join plus a calculation filter (phases, as in `build_sheet_events.md`), or an equality join plus an `IIF` (validation periods). Method 1 (operator join) is given only as an optional shortcut in C3.

**Before you start:** in every Input step open the **Data Sample** tab and choose **use all data** (ROW_NUMBER, the checks and the counts are only right on the full table). Check **Help > About**; tell Claude if the version is older than 2025.1.

## Inputs and outputs

| | |
|---|---|
| Inputs (all Prep outputs of Phase 2, in `data\clean\`; read-only) | I1 `ports_clean.csv` 202,160 × 34 · I2 `dim_port_typed.csv` 70 × 13 · I3 `dim_date.csv` 2,888 × 8 · I4 `crisis_phase_typed.csv` 5 × 6 · I5 `brent_filled.csv` 2,888 × 4 · I6 `incidents_clean.csv` 213 × 32 · I7 `chokepoints_clean.csv` 11,552 × 19 · I8 `validation_periods.csv` 19 × 15. For check X11 only: `data\raw\portwatch\ports_daily_raw.csv` (202,160, read-only). |
| Not merged (stay separate tables, related by date in Tableau Desktop) | `incidents_clean` (213) and `events_typed` (17): no Prep step; checks S1, S2 only. |
| Output 1 | `data\clean\port_day_master.csv` + `.hyper`: **202,160 rows × 50 fields** |
| Output 2 | `data\clean\chokepoint_day.csv` + `.hyper`: **11,552 rows × 29 fields** |
| Output 3 | `data\clean\validation_v12.csv` + `.hyper`: **19 rows × 21 fields** |
| Nothing is written to `data\clean` until CP3 is approved. | |

**Field order, port_day_master (50):** `port_id, date, port_name_std, country, ISO3, zone, inside_hormuz, control_group, context_only, dist_hormuz_km, lat, lon, label_note, portcalls_container, portcalls_dry_bulk, portcalls_general_cargo, portcalls_roro, portcalls_tanker, portcalls_cargo, portcalls, import_container, import_dry_bulk, import_general_cargo, import_roro, import_tanker, import_cargo, import, export_container, export_dry_bulk, export_general_cargo, export_roro, export_tanker, export_cargo, export, lc_region, lc_day, zero_run, low_confidence, outlier_flag, year, month, day, year_month, month_start, weekday_name, is_weekend, crisis_phase, brent_usd, brent_imputed, incidents_day` (dim_port fields kept: Q-M-1).

**Field order, chokepoint_day (29):** the 19 fields of `chokepoints_clean`, then `year, month, day, year_month, month_start, weekday_name, is_weekend, crisis_phase, brent_usd, brent_imputed` (no `incidents_day`: Q-M-2).

**Field order, validation_v12 (21):** `val_row`, the 15 fields of `validation_periods`, then `ais_calls, ais_days, ratio_ais_to_official, abs_diff, match_status`.

**Input typing (every Input step).** Dates: `date`, `month_start`, `start_date`, `end_date`, `last_trading_date`, `incident_date`, `report_date`, `period_start`, `period_end`, `event_date` → **Date**. Booleans (`context_only`, `inside_hormuz`, `control_group`, `lc_region`, `lc_day`, `zero_run`, `low_confidence`, `outlier_flag`, `is_weekend`, `brent_imputed`, `name_withheld`, `narrative_says_hit`) → must show the Boolean icon; if one shows String, fallback `LOWER([x]) = "true"`, remove the string field, rename back. `port_id`, `choke_id`, `row_id` stay String. If you prefer, connect to the `.hyper` outputs instead of the CSVs (types kept): Q-M-6.

## Steps

### Calendar branch: dim_date + crisis phase + Brent (+ incidents_day for the ports)

| Step # | Step name in Prep | Step type | Exact clicks | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| I3 | `Input dim_date` | Input | Connect > Text file > `data\clean\dim_date.csv`. Use all data. `date`, `month_start` = Date; `is_weekend` = Boolean. | none | 2,888 | `merge_I03_input_dim_date.png` |
| I4 | `Input crisis_phase_typed` | Input | Connect > Text file > `data\clean\crisis_phase_typed.csv`. `start_date`, `end_date` = Date. Pre-war starts **2019-01-01** (Q-E-40 A). | none | 5 | `merge_I04_input_phase.png` |
| I5 | `Input brent_filled` | Input | Connect > Text file > `data\clean\brent_filled.csv`. `date`, `last_trading_date` = Date; `brent_imputed` = Boolean. | none | 2,888 | `merge_I05_input_brent.png` |
| C1 | `phase key on dim_date` | Clean (after I3) | Create Calculated Field. | `one` = `1` | 2,888 | `merge_C01_key_dim_date.png` |
| C2 | `phase key on crisis_phase` | Clean (after I4) | Create Calculated Field. | `one` = `1` | 5 | `merge_C02_key_phase.png` |
| C3 | `phase cross join` | Join | Drag C2 onto C1 > Join. Type **Inner**; clause `one = one`. (Optional Method 1, only if the clause box offers operators: Left join C1–I4 with `date >= start_date` AND `date <= end_date`, giving 2,888 directly; then skip C4. The reference shows both give the same phase on all 2,888 days.) | none | 14,440 (2,888 × 5) | `merge_C03_phase_cross_join.png` |
| C4 | `phase date filter` | Clean | Filter > Calculation (keep true). | `[date] >= [start_date] AND [date] <= [end_date]` | 2,888 | `merge_C04_phase_filter.png` |
| C5 | `phase fields` | Clean | Remove `one`, `one-1`, `start_date`, `end_date`, `days`, `start_event_id`, `start_event_confidence`. Rename `phase` to `crisis_phase`. 9 fields. | none | 2,888 | `merge_C05_phase_fields.png` |
| C6 | `check phases` | Aggregate (check branch off C5) | Group by `crisis_phase`; aggregated COUNT of `date`. Expect Pre-war 2,615 · Shock 44 · Blockade 66 · MoU window 27 · Renewed conflict 136 (sum 2,888: no day lost, none doubled). | none | 5 | `merge_C06_check_phases.png` |
| C7 | `brent join` | Join + Clean | Drag I5 onto C5 > Join. Type **Left** (calendar left); clause `date = date`. Summary: 0 excluded on either side. Then remove `date-1` and `last_trading_date` (Q-M-3). 11 fields. | none | 2,888 | `merge_C07_brent_join.png` |
| C8 | `check brent` | Clean + Aggregate (check branch off C7) | Create the three fields, then Aggregate: group by `grp1`; SUM `null_b`, SUM `imp`, COUNT `date`. Expect **0 / 882 / 2,888**. | `grp1` = `1`<br>`null_b` = `IIF(ISNULL([brent_usd]), 1, 0)`<br>`imp` = `IIF([brent_imputed], 1, 0)` | 1 | `merge_C08_check_brent.png` |
| I6 | `Input incidents_clean` | Input | Connect > Text file > `data\clean\incidents_clean.csv`. `incident_date`, `report_date` = Date; `update_no` String. | none | 213 | `merge_I06_input_incidents.png` |
| N1 | `incidents aggregate FIRST` | Aggregate (after I6) | Add > Aggregate. Group by `incident_date`; aggregated **COUNT** of `row_id`, rename `n_incidents`. One row per day that had an incident. | none | 122 | `merge_N01_incidents_aggregate.png` |
| N2 | `incidents join` | Join | Drag N1 onto C7 > Join. Type **Left** (calendar left); clause `date = incident_date`. Summary: N1 side **0 excluded** (every incident day is in the calendar). Remove `incident_date`. | none | 2,888 | `merge_N02_incidents_join.png` |
| N3 | `incidents_day` | Clean | Create the field, then remove `n_incidents`. NULL before 1 Mar 2026 = "not covered by JMIC"; 0 = covered, no incident. 12 fields. | `incidents_day` = `IF [date] >= MAKEDATE(2026,3,1) THEN IFNULL([n_incidents], 0) END` | 2,888 | `merge_N03_incidents_day.png` |
| N4 | `check incidents_day` | Clean + Aggregate (check branch off N3) | Create `grp1`; Aggregate: group by `grp1`; SUM `incidents_day`, COUNT `incidents_day` (counts non-NULL), COUNT `date`. Expect **213 / 272 / 2,888** (272 = days 1 Mar → 27 Nov; 2,616 NULL days). | `grp1` = `1` | 1 | `merge_N04_check_incidents_day.png` |
| N5 | `check incident dates` | Clean (check branch off I6) | Filter > Calculation. **Expect 0 rows** (an incident before 1 Mar or after the freeze would vanish under the N3 rule). | `[incident_date] < MAKEDATE(2026,3,1) OR [incident_date] > MAKEDATE(2026,11,27)` | 0 | `merge_N05_check_incident_dates.png` |

### Port branch: `port_day_master`

| Step # | Step name in Prep | Step type | Exact clicks | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| I1 | `Input ports_clean` | Input | Connect > Text file > `data\clean\ports_clean.csv`. Use all data. 34 fields; types as above. | none | 202,160 | `merge_I01_input_ports.png` |
| I2 | `Input dim_port_typed` | Input | Connect > Text file > `data\clean\dim_port_typed.csv`. 13 fields; `lat`, `lon`, `dist_hormuz_km` decimal; 3 Booleans. | none | 70 | `merge_I02_input_dim_port.png` |
| X1 | `check spine` | Aggregate (check branch off I1) | Group by `port_id`; aggregated COUNT of `date`. Expect **70 rows, every count 2,888** (70 × 2,888 = 202,160; no cross join needed). | none | 70 | `merge_X01_check_spine.png` |
| X2 | `check key unique` | Aggregate (check branch off I1) | Group by `port_id`, `date`; aggregated COUNT of `portcalls`. Profile of the count: only the value **1**. | none | 202,160 | `merge_X02_check_key.png` |
| P2 | `join dim_port` | Join | Drag I2 onto I1 > Join. Type **Left** (ports left); clause `port_id = port_id`. Summary: **0 excluded** on both sides (every port_id is in dim_port and every dim_port row is used). Join on the id, never on a name. | none | 202,160 | `merge_P02_join_dim_port.png` |
| X3 | `check dim_port agrees` | Clean (check branch off P2) | Create the field. Profile: **True = 202,160**, False = 0 (the six fields that exist on both sides are the same). | `dim_agree` = `[port_name_std] = [port_name_std-1] AND [country] = [country-1] AND [ISO3] = [ISO3-1] AND [zone] = [zone-1] AND [dist_hormuz_km] = [dist_hormuz_km-1] AND [context_only] = [context_only-1]` | 202,160 | `merge_X03_check_dim_agree.png` |
| P3 | `dim_port fields` | Clean (main line, after P2) | Remove `port_id-1`, `port_name_std-1`, `country-1`, `ISO3-1`, `zone-1`, `dist_hormuz_km-1`, `context_only-1`, `portname_raw`. Kept from dim_port: `lat`, `lon`, `inside_hormuz`, `control_group`, `label_note` (Q-M-1). 39 fields. | none | 202,160 | `merge_P03_dim_port_fields.png` |
| P4 | `join calendar` | Join + Clean | Drag N3 onto P3 > Join. Type **Left** (ports left); clause `date = date`. Summary: 0 excluded on either side. Remove `date-1`. 50 fields. | none | 202,160 | `merge_P04_join_calendar.png` |
| P5 | `master field order` | Clean | Drag the fields into the order listed under "Inputs and outputs" (50 fields). | none | 202,160 | `merge_P05_field_order.png` |
| X4 | `check master key and brent` | Clean + Aggregate (check branch off P5) | Create the fields; Aggregate: group by `grp1`; COUNT `date`, COUNTD `pk`, SUM `null_b`, SUM `n_lc`, SUM `n_out`, SUM `n_zr`. Expect **202,160 / 202,160 / 0 / 11,406 / 964 / 535**. | `grp1` = `1`<br>`pk` = `[port_id] + "|" + STR([date])`<br>`null_b` = `IIF(ISNULL([brent_usd]), 1, 0)`<br>`n_lc` = `IIF([low_confidence], 1, 0)`<br>`n_out` = `IIF([outlier_flag], 1, 0)`<br>`n_zr` = `IIF([zero_run], 1, 0)` | 1 | `merge_X04_check_master.png` |
| X5 | `check incidents over distinct dates` | Aggregate ×2 (check branch off P5) | Aggregate 1: group by `date`; AVG of `incidents_day` (all 70 rows of a date carry the same value) → 2,888 rows. Then a Clean step with `grp1` = 1 and Aggregate 2: group by `grp1`; SUM of the AVG field. Expect **213**. (A plain SUM over the master would give 14,910 = 70 × 213.) | `grp1` = `1` | 2,888, then 1 | `merge_X05_check_incidents_distinct.png` |
| X6 | `check phase rows` | Aggregate (check branch off P5) | Group by `crisis_phase`; COUNT `date`. Expect Pre-war 183,050 · Shock 3,080 · Blockade 4,620 · MoU window 1,890 · Renewed conflict 9,520 (days × 70). | none | 5 | `merge_X06_check_phase_rows.png` |
| X7 | `check calls per port-year vs raw` | Input + Aggregate ×2 + Join + Clean (check branch) | (a) Input `data\raw\portwatch\ports_daily_raw.csv` (read-only); keep `portid`, `year`, `portcalls`. Aggregate: group `portid`, `year`; SUM `portcalls` → 560. (b) From P5: Aggregate group `port_id`, `year`; SUM `portcalls` → 560. (c) Join (a) and (b): **Inner**; clauses `portid = port_id` AND `year = year` → 560, 0 excluded. (d) Create `calls_diff`; Filter > Calculation `[calls_diff] <> 0` → **0 rows**. Totals: 1,528,563 calls on both sides. | `calls_diff` = `[portcalls] - [portcalls-1]` | 560, then 0 | `merge_X07_check_port_year.png` |
| P6 | `Output port_day_master` | Output | From P5 (not a check branch). CSV `data\clean\port_day_master.csv` and a second Output .hyper `data\clean\port_day_master.hyper`. Run the flow. | none | 202,160 | `merge_P06_output_master.png` |

### Chokepoint branch: `chokepoint_day`

| Step # | Step name in Prep | Step type | Exact clicks | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| I7 | `Input chokepoints_clean` | Input | Connect > Text file > `data\clean\chokepoints_clean.csv`. Use all data. 19 fields; `date` Date; 2 Booleans. | none | 11,552 | `merge_I07_input_chokepoints.png` |
| K1 | `chokepoints join calendar` | Join + Clean | Drag **C7** (calendar with Brent, **without** incidents_day) onto I7 > Join. Type **Left**; clause `date = date`. Summary: 0 excluded on either side. Remove `date-1`. 29 fields. | none | 11,552 | `merge_K01_join_calendar.png` |
| K2 | `chokepoint_day field order` | Clean | Order as listed under "Inputs and outputs". | none | 11,552 | `merge_K02_field_order.png` |
| X8 | `check chokepoint_day` | Clean + Aggregate (check branch off K2) | Create the fields; Aggregate group by `grp1`: COUNT `date`, COUNTD `pk`, SUM `null_b`, SUM `n_lc`, SUM `n_out`. Expect **11,552 / 11,552 / 0 / 273 / 58**. | `grp1` = `1`<br>`pk` = `[choke_id] + "|" + STR([date])`<br>`null_b` = `IIF(ISNULL([brent_usd]), 1, 0)`<br>`n_lc` = `IIF([low_confidence], 1, 0)`<br>`n_out` = `IIF([outlier_flag], 1, 0)` | 1 | `merge_X08_check_chokepoints.png` |
| K3 | `Output chokepoint_day` | Output | From K2. CSV `data\clean\chokepoint_day.csv` + .hyper `data\clean\chokepoint_day.hyper`. | none | 11,552 | `merge_K03_output_chokepoints.png` |

### Validation branch: `validation_v12` (AIS calls summed over each official period)

| Step # | Step name in Prep | Step type | Exact clicks | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| I8 | `Input validation_periods` | Input | Connect > Text file > `data\clean\validation_periods.csv`. 15 fields; `period_start`, `period_end` Date; `days`, `calls_reported`, `source_rank_v12` numbers. | none | 19 | `merge_I08_input_validation.png` |
| V1 | `val_row` | Clean | Create the field **in the calculation editor** (ROW_NUMBER is not in the visual editor). Profile: 1 to 19, 19 distinct. The first five order fields are already unique per row (reference check K-V1), so the number is stable between runs. | `val_row` = `{ORDERBY [port_id] ASC, [period_start] ASC, [period_end] ASC, [v12_class] ASC, [calls_reported] ASC, [source_rank_v12] ASC : ROW_NUMBER()}` | 19 | `merge_V01_val_row.png` |
| V1b | `master slim` | Clean (new branch off P5) | Keep only `port_id`, `date`, `portcalls` (remove the rest in this branch only). | none | 202,160 | `merge_V01b_master_slim.png` |
| V2 | `validation x master` | Join | Drag V1b onto V1 > Join. Type **Left** (validation left); clause `port_id = port_id`. Each period meets all 2,888 days of its port; a row whose port is not in the master would stay as one row. | none | 54,872 (19 × 2,888) | `merge_V02_join_master.png` |
| V3 | `calls_in and day_in` | Clean | Create the two fields. **No filter**: a row without period dates gets NULL (kept), not removed. | `calls_in` = `IIF([date] >= [period_start] AND [date] <= [period_end], [portcalls], 0)`<br>`day_in` = `IIF([date] >= [period_start] AND [date] <= [period_end], 1, 0)` | 54,872 | `merge_V03_calls_in.png` |
| V4 | `AIS sum per period` | Aggregate | Group by `val_row`; aggregated SUM `calls_in` (rename `ais_calls`), SUM `day_in` (rename `ais_days`). | none | 19 | `merge_V04_aggregate.png` |
| V5 | `join back` | Join + Clean | Drag V4 onto V1 > Join. Type **Left** (V1 left); clause `val_row = val_row`. Remove `val_row-1`. | none | 19 | `merge_V05_join_back.png` |
| V6 | `ratio, abs_diff, match_status` | Clean | Create the three fields. Expect: `ais_days` = `days` on all 19 rows; `match_status` = "full AIS coverage" × 19; row 1 (port543, 2023-07-01 → 2024-06-30, 1,751 rank 2): `ais_calls` 1,302, ratio 0.7436. | `ratio_ais_to_official` = `IF [calls_reported] > 0 THEN [ais_calls] / [calls_reported] END`<br>`abs_diff` = `ABS([ais_calls] - [calls_reported])`<br>`match_status` = `IF ISNULL([period_start]) OR ISNULL([period_end]) THEN "no period dates" ELSEIF ISNULL([ais_days]) OR [ais_days] = 0 THEN "no AIS rows" ELSEIF [ais_days] < [days] THEN "partial AIS coverage" ELSE "full AIS coverage" END` | 19 | `merge_V06_ratio_status.png` |
| V7 | `Output validation_v12` | Output | CSV `data\clean\validation_v12.csv` + .hyper `data\clean\validation_v12.hyper`. 21 fields. | none | 19 | `merge_V07_output_validation.png` |

### Wrong-join demo (for the report; never an output)

| Step # | Step name in Prep | Step type | Exact clicks | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| W1 | `WRONG join incidents not aggregated` | Join (demo branch off P5 and I6) | Drag **I6** (the 213 incident rows, not N1) onto P5 > Join. Type **Left**; clause `date = incident_date`. Screenshot the join with its row count: every port-day on a day with *k* incidents is copied *k* times. | none | **208,530** (202,160 + 70 × (213 − 122)) | `merge_W01_wrong_join.png` |
| W2 | `WRONG join totals` | Clean + Aggregate | Create `grp1`; Aggregate group `grp1`: COUNT `date`, SUM `portcalls`. Expect **208,530 rows and 1,570,590 calls** (true total 1,528,563: +42,027 phantom calls). Put this next to X4 in the report. Delete nothing else; do not connect W1 to any Output. | `grp1` = `1` | 1 | `merge_W02_wrong_totals.png` |

### Tables that stay separate (checks only)

| Step # | Step name in Prep | Step type | Exact clicks | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| S1 | `check incidents_clean` | Aggregate (check branch off I6) | Group by `grp1` (= 1): COUNT `row_id`, COUNTD `row_id`, MIN/MAX `incident_date` (if MIN/MAX on a date is not offered, read the range in the profile pane). Expect 213 / 213 / 2026-03-01 / 2026-11-26. | `grp1` = `1` | 1 | `merge_S01_check_incidents.png` |
| S2 | `check events_typed` | Input + Clean | Input `data\clean\events_typed.csv`; Filter > Calculation `[event_date] < MAKEDATE(2019,1,1) OR [event_date] > MAKEDATE(2026,11,27)` → **0 rows**. 17 events, `event_id` 17 distinct. | none | 0 | `merge_S02_check_events.png` |

If any "Expected rows" or check value differs, **stop and send the screenshot**. Do not patch data or change a rule in Prep.

## Integrity checks (Python reference results on the stand-ins: 34 of 34 PASS)

| Check | Prep step | Reference |
|---|---|---|
| Row counts before/after every join | every step | 202,160 / 11,552 / 19 kept through every join |
| Key uniqueness (`port_id`,`date`), (`choke_id`,`date`), calendar `date`, `val_row` | X2, X4, X8, C6, V1 | 0 duplicates |
| Spine: 70 × 2,888 = 202,160 | X1 | PASS |
| Every `port_id` in dim_port, both directions | P2 summary | 0 unmatched |
| Calls per port-year raw = master (560) | X7 | 0 differences; 1,528,563 = 1,528,563 |
| No NULL `brent_usd` in the window | C8, X4, X8 | 0 |
| SUM(`incidents_day`) over distinct dates = incidents in window | N4, X5 | 213 = 213 |
| `incidents_day` NULL only before 1 Mar 2026 | N4 | 2,616 NULL days; 150 zero days; 122 incident days |
| One phase per day; days per phase | C4, C6, X6 | 2,615 / 44 / 66 / 27 / 136 |
| Flags carried unchanged | X4, X8 | 11,406 / 964 / 535; chokepoints 273 / 58 |
| AIS days = period days (validation) | V6 | 19 of 19 |
| Wrong join inflates rows | W1, W2 | 208,530 rows, +42,027 calls |

## Feasibility tag per step

| Steps | What | Tag | Note |
|---|---|---|---|
| I1–I8, S2 input | inputs, typing | **Prep** | Text-file inputs; Boolean fallback uses `LOWER`. `.hyper` input is listed on the connect page but its wording could not be fully read: Q-M-6. |
| C1–C6 | phase by date range | **Prep** | Constant-key Inner join + calculation filter (documented). Method 1 (operator join clauses) **not in the help**: optional, confirm on screen. |
| C7, C8 | Brent on date | **Prep** | Equality Left join. |
| N1–N5 | incidents aggregated first, then joined | **Prep** | Aggregate COUNT + Left join + IF/IFNULL. |
| X1, X2, P2–P6, X3–X7 | port_day_master and its checks | **Prep** | Equality joins; COUNTD documented; X7 reads the raw file read-only. |
| K1–K3, X8 | chokepoint_day | **Prep** | Equality Left join. |
| V1 | val_row | **Prep, confirm on screen** | ORDERBY with several fields is documented (with RANK); ROW_NUMBER only in the calculation editor. Fallback if refused: `val_row` = `[port_id] + "|" + STR([period_start]) + "|" + STR([period_end]) + "|" + [v12_class] + "|" + STR([calls_reported])` (a text key; 19 distinct in the reference). |
| V2–V7 | AIS sum over each period | **Prep** | Equality join on `port_id` + `IIF` + Aggregate SUM (no inequality join, no filter, so undated rows stay). |
| W1–W2 | wrong-join demo | **Prep** | Demo branch, never output. |
| — | Relationships `port_day_master` / `chokepoint_day` ↔ `incidents_clean` (date = incident_date) and ↔ `events_typed` (date = event_date); `incidents_day` aggregated as MAX/AVG per date, never SUM across ports | **Desktop** | Tableau Desktop data model (Phase 5); where it is recorded: Q-M-7. |
| — | V12 shows rank-1 official rows; rank-2 and press rows kept but not plotted (Q-D-28 A) | **Desktop** | Filter in the V12 sheet, not a Prep step. |

**Not feasible in Prep:** none found. **Confirm on screen:** Method 1 operator joins (optional), ROW_NUMBER with several ORDERBY fields (V1, has a fallback), MIN/MAX on a date in Aggregate (S1, has a fallback), Boolean typing of the Prep-written CSVs.

## Open questions (details and rows affected in CP3-plan.html)

- **Q-M-1** dim_port fields carried into the master (5 extra fields).
- **Q-M-2** `incidents_day` in `chokepoint_day` (not added, as instructed).
- **Q-M-3** `last_trading_date` in the outputs (not carried).
- **Q-M-4** `match_status`: coverage only, or an agreement band (needs a threshold chosen by people).
- **Q-M-5** the 4 undated PQA ship-call press rows (listed, not in `validation_periods`).
- **Q-M-6** CSV or `.hyper` as the merge inputs.
- **Q-M-7** where the Desktop items of this sheet are recorded (`tableau/desktop_items.md` is not Lane M's file).
