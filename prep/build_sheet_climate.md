# Build sheet · branch `climate` (Lane F2)

Design v2 visual **2.4** (Port and Pakistan Exposure: climate risk of our ports). Rules covered: **R-F7, R-F8, R-F9** of `docs/06_design_v2_chokepoint_shocks.md` §4, adopted with the design on 8 Dec 2026 as *proposed* rules. Nothing in this sheet is logged as approved yet: the reviewer (Saneha, type R) confirms the rules and answers Q-F2-1 to Q-F2-3 (`reports/pending_decisions_F2.md`) before the flow is run.
Python reference: `scripts/F20_reference_climate_straits.py` → `data/interim/F/p2_reference_2/` (`climate_ports_ref.csv` 1,352 rows × 10 fields, `climate_all_ports_ref.csv` 26,954 rows × 11 fields, `expected_counts.json`).
Generated flow: `prep/flow_climate.tfl` (`scripts/F21_write_flows_F2.py`). Checkpoint: `reports/checkpoints/CP2-F2-buildsheet.html`.

**Prep version assumed:** Tableau Prep Builder 2026.3 (installed on this laptop).
**Feasibility tags** (per rule): **[confirmed]** = the same step type and syntax already ran in one of our flows; **[Prep feature, not yet run]** = the step type exists in the installed Prep (read from its document library) but none of our flows has run it; **[confirm on screen]** = the help or the file format leaves a point open, written next to the step.

| Rule | What | Feasibility |
|---|---|---|
| R-F7 filter | Inner join to `dim_port_typed` on `portid = port_id` | **[confirmed]** inner join `==` (flow_events) |
| R-F7 pivot | Rows to columns: `measure` → `damage_usd_m`, `downtime_days` | **[Prep feature, not yet run]** done as Clean (IF) + Aggregate MAX, which uses only the Aggregate step (confirmed with COUNT, SUM) plus `IF … THEN … END`. Alternative P-alt below uses Prep's own **Pivot (Rows to Columns)** step. Aggregate MAX of a number: **[confirm on screen]** that MAX ignores NULL (check step C5 proves it). |
| R-F8 units | One column per unit, damage ÷ 1,000,000 | **[confirmed]** calculated fields; `IF/THEN/END`, `/` are new syntax (P00 lists them) |
| R-F9 missing hazard | Missing = NULL, never 0 | **[confirmed]** follows from the pivot: no fill step exists; check C5 counts NULLs |

## Inputs and outputs

| | |
|---|---|
| Inputs | `D:\DV_Project_hormuz-ports-main\data\raw\portwatch\climate_scenarios_raw.csv` (41,025 rows × 12 fields: `portid, portname, country, ISO3, lat, lon, scenario, unit, measure, value, hazard, ObjectId`; 1,332 ports; 4 scenarios `Present, RCP2.6, RCP4.5, RCP8.5`; 2 measures; 7 hazards; 0 NULL values, 0 values ≤ 0; key `portid × scenario × measure × hazard` unique). `D:\DV_Project_hormuz-ports-main\data\clean\dim_port_typed.csv` (70 rows; only `port_id` is used). Raw files: **open read-only, never overwrite.** |
| Outputs | `data\clean\climate_ports_clean.csv/.hyper`: 1,352 rows × 10 fields `portid, portname, country, ISO3, lat, lon, scenario, hazard, damage_usd_m, downtime_days`. **Pending Q-F2-1:** `data\clean\climate_all_ports_clean.csv/.hyper`: 26,954 rows × 11 fields (same + `in_study`). Names to be confirmed (Q-F2-3). |

Facts the sheet relies on (all from the reference):
- `measure` and `unit` are one to one: *Physical asset damages* ↔ *USD per year* (22,318 rows), *Port downtime* ↔ *Days per year* (18,707 rows). So a column built from one measure never holds the other unit.
- 63 of our 70 ports are in the file. **Absent (7):** Khalifa Port (port2025), Hamad Port (port2026), Shuaiba (port2067), Das Island (port2237), Basrah Oil Terminal (port2479), Gwadar (port431, as C-5 says), Hazira (port2039). Five of the seven are Gulf (Z1) ports.
- Hazards modelled differ by port: for our ports, damage is never modelled for *Exceedance of operational thresholds*; downtime is modelled for coastal flooding at 11 ports only. Every hazard series has all 4 scenarios.
- *All hazards total* equals the sum of the single hazards for every port × scenario × measure of ours (252 of 252 within 1 %). 2.4 can use the total row directly; nothing needs to be summed in Tableau.
- `portname` is PortWatch's spelling (e.g. *Bamdar-E Shahid Reajie*, *Muhamamad Bin Qasim*). Using `port_name_std` from `dim_port` instead is Q-F2-2.

## Steps

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| C0a | `climate_scenarios_raw` | Input | Connect > Text file > `data\raw\portwatch\climate_scenarios_raw.csv`. Data Sample > **Use all data**. Check the type icons: `lat, lon, value` number (decimal), `ObjectId` whole number, the rest String. | none | 41,025 | `climate_C00a_input.png` |
| C0b | `dim_port_typed` | Input | Connect > Text file > `data\clean\dim_port_typed.csv`. 70 rows. | none | 70 | `climate_C00b_input_dim_port.png` |
| C1 | `R-F8 check measure-unit pairs` | Aggregate (check branch) | From C0a: + > Aggregate. Group by `measure`, `unit`; aggregated: COUNT of `ObjectId` (rename `n_rows`). **Expect exactly 2 rows: 22,318 and 18,707.** A third row would mean one measure has two units: stop and report. | none | 2 | `climate_C01_R-F8_pairs.png` |
| C2 | `R-F8 split by unit` | Clean | From C0a: + > Clean Step. Create the two calculated fields. Profile: `damage_usd_m` not NULL 22,318, `downtime_days` not NULL 18,707; no row has both. | `damage_usd_m` = `IF [measure] = "Physical asset damages" AND [unit] = "USD per year" THEN [value] / 1000000 END`<br>`downtime_days` = `IF [measure] = "Port downtime" AND [unit] = "Days per year" THEN [value] END` | 41,025 | `climate_C02_R-F8_split.png` |
| D1 | `R-F7 port key only` | Clean | From C0b: Clean step; select every field except `port_id` > Remove. (Without this, the join would bring a second `country`, `ISO3`, `lat`, `lon`.) | none | 70 | `climate_D01_port_key.png` |
| C3 | `R-F7 our ports` | Join | Drag D1 onto C2 > Join. Type **Inner**; clause `portid = port_id`. Join summary: 63 of 70 `port_id` matched (the 7 absent ports above are the unmatched right values). | none | 2,012 | `climate_C03_R-F7_join.png` |
| C3f | `R-F7 our ports (fields)` | Clean | Remove `port_id`. | none | 2,012 | `climate_C03f_fields.png` |
| C4 | `R-F7 pivot measure to columns` | Aggregate | + > Aggregate. Group by `portid, portname, country, ISO3, lat, lon, scenario, hazard`. Aggregated: **MAX** of `damage_usd_m`, **MAX** of `downtime_days` (names unchanged). Each key has at most one value per column, so MAX is the value (SUM would turn a missing hazard into 0 in some tools; MAX keeps NULL). `measure, unit, value, ObjectId` drop out. | none | 1,352 | `climate_C04_R-F7_pivot.png` |
| C5c | `R-F9 check (calc)` | Clean (check branch) | From C4: create the four fields. | `grp1` = `1`<br>`dmg_nn` = `IIF(ISNULL([damage_usd_m]), 0, 1)`<br>`dwn_nn` = `IIF(ISNULL([downtime_days]), 0, 1)`<br>`both_null` = `IIF(ISNULL([damage_usd_m]) AND ISNULL([downtime_days]), 1, 0)` | 1,352 | `climate_C05c_check_calc.png` |
| C5 | `R-F9 check` | Aggregate (check branch) | Group by `grp1`; COUNT `portid` (`n_rows`), COUNTD `portid` (`n_ports`), SUM `dmg_nn`, SUM `dwn_nn`, SUM `both_null`. **Expect one row: 1,352 / 63 / 1,152 / 860 / 0.** If `dmg_nn` reads 1,352 MAX has turned NULL into a number: stop. | none | 1 | `climate_C05_R-F9_check.png` |
| C6 | `Q-F2-1 pivot all ports` | Aggregate | **Only if Q-F2-1 = B.** From C2: same aggregate as C4 for all ports. | none | 26,954 | `climate_C06_all_pivot.png` |
| C7 | `Q-F2-1 in_study join` | Join | **Only if Q-F2-1 = B.** C6 (left) with D1 (right): type **Left**; `portid = port_id`. | none | 26,954 | `climate_C07_all_join.png` |
| C7f | `Q-F2-1 in_study flag` | Clean | **Only if Q-F2-1 = B.** Create `in_study`, remove `port_id`. Profile: True 1,352, False 25,602. | `in_study` = `NOT ISNULL([port_id])` | 26,954 | `climate_C07f_in_study.png` |
| C8 | `Output climate_ports_clean` | Output | From C4: CSV `data\clean\climate_ports_clean.csv` and Hyper `data\clean\climate_ports_clean.hyper`. Empty cells in the CSV are the not-modelled hazards. | none | 1,352 | `climate_C08_output.png` |
| C9 | `Output climate_all_ports_clean` | Output | **Only if Q-F2-1 = B.** From C7f: CSV + Hyper `data\clean\climate_all_ports_clean.*`. | none | 26,954 | `climate_C09_output_all.png` |

### P-alt · the same pivot with Prep's own Pivot step (optional, for the report screenshot)

Prep has **Pivot > Rows to Columns**. The generated flow does not use it, because its saved form could not be fully read from the installed Prep (the node type is `.v2018_3_3.SuperPivot` / `.v2018_3_3.Pivot` with `pivotColumnName`, `aggregateColumnName`, `defaultAggregation`, `newPivotColumns`, `pivotGroupingColumns`, but the shape of the list entries is not known). If you want the Pivot step in the screenshots, replace C2 and C4 by hand:
1. After C3f add a Clean step `R-F8 value in display unit`: `value_u` = `IF [unit] = "USD per year" THEN [value] / 1000000 ELSE [value] END`; remove `value`, `unit`, `ObjectId` (otherwise each row stays separate).
2. + > **Pivot**; choose **Rows to Columns**. Drag `measure` to *Field that will pivot rows to columns*, `value_u` to *Field to aggregate*; choose **MAX** (or AVG: one value per cell).
3. Rename `Physical asset damages` → `damage_usd_m`, `Port downtime` → `downtime_days`.
4. Same expected result: 1,352 rows; C5 check unchanged. **[confirm on screen]** that Pivot leaves a missing cell NULL (the C5 check proves it: `dmg_nn` 1,152, `dwn_nn` 860).

Step 1 uses one column for two units only for the moment between Clean and Pivot; the unit is decided by `measure` and the pivot puts each unit in its own column. If the reviewer prefers that no field ever mixes units (R-F8 wording), keep the generated C2 + C4 route.

## Checks against the Python reference (after the run)

| Check | Expected |
|---|---|
| Rows in `climate_ports_clean.csv` | 1,352; 63 distinct `portid` |
| Karachi (`port543`), `All hazards total`, Present / RCP8.5 | damage 2.9352 / 35.1407 USD m per year; downtime 0.7990 / 3.0546 days per year |
| Muhammad Bin Qasim (`port775`, raw spelling *Muhamamad Bin Qasim*), `All hazards total`, Present / RCP8.5 | damage 12.6736 / 28.5922; downtime 0.5939 / 0.7520 |
| NULL counts | `damage_usd_m` 200, `downtime_days` 492, both 0 |
| Values equal | every row equal to `climate_ports_ref.csv` within 1e-9 (CSV compare by key `portid, scenario, hazard`) |
