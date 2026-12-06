# Build sheet · branch `events` (Lane E)

Phase 2, Part 2, step 2.3. Rules covered: **R-E3** (event and phase dates parse; phases cover every day 2019-01-01 → 2026-11-27 with no gap or overlap) and **Q-E-40 A** (Pre-war start 2019-01-01, days 2615, in the Phase 3 clean copy). Nothing else is approved for this branch.
Python reference: `scripts/P2_reference_E.py` → `data/interim/E/p2_reference/` (`events_typed.csv`, `crisis_phase_typed.csv`, `phase_by_date.csv`, `E_expected_counts.json`).

**Prep version assumed:** the current Tableau Prep Builder (Tableau's Prep help, read 6 Dec 2026, describes features up to 2026.3.1; check **Help > About**).
**Help pages used:** `prep_function_reference.htm` (DATE, DATEDIFF, IIF, ISNULL, COUNT), `prep_filter.htm` (calculation filter), `prep_combine.htm` (join types, aggregate).
**Design choice:** the help pages read do not describe inequality join clauses, so no step here depends on one. Date ranges are handled by a join on a constant key (`one = 1`, a cross join) followed by a **calculation filter**.

## Inputs and outputs

| | |
|---|---|
| Inputs | `data\raw\events\events_final.csv` (17 rows, 17 fields) and `data\raw\events\crisis_phase.csv` (5 rows, 6 fields). Raw files: **open read-only, never overwrite.** For the coverage check also Lane A's `dim_date` output (2,888 rows; file name as in `build_sheet_dim_date.md`). |
| Outputs | `data\clean\events_typed.csv/.hyper` (17 rows) and `data\clean\crisis_phase_typed.csv/.hyper` (5 rows). Names decided: Q-E-41 A (`_typed`; see `build_sheet_dim_port.md`). |

## Steps · phases (`crisis_phase`)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| P1 | `Input crisis_phase` | Input | Connect > Text file > `crisis_phase.csv`. 6 fields. Note the blank `start_date` and `days` in the **Pre-war** row. | none | 5 | `events_P01_input_phase.png` |
| P2 | `R-E3 date types` | Clean | Set `start_date` and `end_date` to **Date**. The Pre-war `start_date` stays NULL for now. | Fallback if a field stays String: `DATE([end_date])` (same for `start_date`; DATE of a blank gives NULL) | 5 | `events_P02_date_types.png` |
| P3 | `Q-E-40 Pre-war start` | Clean | Create the calculated field, remove the old `start_date`, rename `start_date_filled` to `start_date`. Expect Pre-war = 2019-01-01 and the other four unchanged. | `start_date_filled` = `IIF(ISNULL([start_date]) AND [phase] = "Pre-war", #2019-01-01#, [start_date])` | 5 | `events_P03_prewar_start.png` |
| P4 | `R-E3 days` | Clean | Create the calculated field, remove the old `days`, rename `days_calc` to `days`. Expect 2615 / 44 / 66 / 27 / 136. | `days_calc` = `DATEDIFF('day', [start_date], [end_date]) + 1` | 5 | `events_P04_days.png` |
| P5 | `Output crisis_phase` | Output | Output from step P4: CSV `data\clean\crisis_phase_typed.csv` and Hyper `data\clean\crisis_phase_typed.hyper`. | none | 5 | `events_P05_output_phase.png` |

## Steps · coverage check (check branch, not in any output)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| K1 | `R-E3 key phases` | Clean | New Clean step after P4: add the key. | `one` = `1` | 5 | `events_K01_key_phases.png` |
| K2 | `R-E3 input dim_date` | Input + Clean | Add Lane A's `dim_date` output as a second input; Clean step with the key. Check 2,888 rows, 2019-01-01 → 2026-11-27. | `one` = `1` | 2,888 | `events_K02_dim_date.png` |
| K3 | `R-E3 cross join` | Join | Drag K2 onto K1 > Join. Join type **Inner**; one clause: `one = one`. | none | 14,440 (2,888 × 5) | `events_K03_cross_join.png` |
| K4 | `R-E3 date in phase` | Clean | Filter > Calculation: `[date] >= [start_date] AND [date] <= [end_date]`. | none | 2,888 | `events_K04_filter.png` |
| K5 | `R-E3 phases per day` | Aggregate | Group by `date`; aggregated: COUNT of `phase` (rename `n_phases`). **Every row must show 1.** | none | 2,888 | `events_K05_per_day.png` |
| K6 | `R-E3 verdict` | Aggregate | Group by `n_phases`; aggregated: COUNT of `date`. Expect one row: `n_phases` = 1, 2,888. An overlap would show as a row with `n_phases` = 2; a gap shows as fewer than 2,888 rows in K5 (a day with no phase is dropped by the filter). | none | 1 | `events_K06_verdict.png` |
| K7 | `R-E3 days per phase` | Aggregate | From K4: group by `phase`; aggregated: COUNT of `date`. Expect Pre-war 2615, Shock 44, Blockade 66, MoU window 27, Renewed conflict 136. | none | 5 | `events_K07_days_per_phase.png` |

## Steps · events (`events_final`)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| V1 | `Input events_final` | Input | Connect > Text file > `events_final.csv`. Text qualifier `"` (cells with commas are quoted). 17 fields. | none | 17 | `events_V01_input.png` |
| V2 | `R-E3 event_date` | Clean | Set `event_date` to **Date**; all other fields stay String (including `date_alternative`, which is free text, not a date). Expect no NULL. | Fallback: `DATE([event_date])` | 17 | `events_V02_event_date.png` |
| V3 | `R-E3 check date range` | Clean (check branch) | Filter > Calculation: `[event_date] < #2019-01-01# OR [event_date] > #2026-11-27#`. **Expect 0 rows.** | none | 0 | `events_V03_range_check.png` |
| V4 | `Output events` | Output | Output from step V2 (not the check branch): CSV `data\clean\events_typed.csv` and Hyper `data\clean\events_typed.hyper`. | none | 17 | `events_V04_output.png` |

## Steps · events fall in their phase (check branch)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| W1 | `R-E3 key events` | Clean | New Clean step after V2 with the key. | `one` = `1` | 17 | `events_W01_key_events.png` |
| W2 | `R-E3 events x phases` | Join | Join W1 with K1 (the 5 phases with key). Inner; clause `one = one`. | none | 85 (17 × 5) | `events_W02_cross_join.png` |
| W3 | `R-E3 event in phase` | Clean | Filter > Calculation: `[event_date] >= [start_date] AND [event_date] <= [end_date]`. | none | 17 | `events_W03_filter.png` |
| W4 | `R-E3 phase agrees` | Aggregate | Create `phase_ok`, then Aggregate: group by `phase_ok`, COUNT of `event_id`. Expect one row: true, 17. | `phase_ok` = `[crisis_phase] = [phase]` | 1 | `events_W04_agrees.png` |

If any count differs, **stop and send the screenshot**: do not change the rule in Prep.

## Feasibility tag per rule

| Rule | What | Tag | Note |
|---|---|---|---|
| R-E3 | event and phase dates parse | **Prep** | Steps P2, V2, V3. Date typing of a text file is a normal Input/Clean action; fallback `DATE()` is in the function reference. |
| Q-E-40 A | Pre-war start 2019-01-01, days 2615 | **Prep** | Steps P3 and P4; `IIF`, `ISNULL`, `DATEDIFF` and the date literal `#2019-01-01#` appear in the function reference. The raw file is not touched. |
| R-E3 | no gap or overlap over 2,888 days | **Prep** (check branch) | Steps K1–K7: constant-key join plus calculation filter. Needs Lane A's `dim_date` as a second input. |
| R-E3 | events fall in their phase | **Prep** (check branch) | Steps W1–W4. |

**Not feasible in Prep:** none. **Desktop-only:** none. **To confirm on screen:** that the Join step accepts `one = one` on two calculated fields from different branches (the help says a calculated field made from one table's field is applied before the join, so it should); and whether the filter dialog offers Calculation for Date fields as it does for String and Number.

## Notes for Phase 3 (not part of this branch)

- The per-date phase to use in Phase 3 is the same as `phase_by_date.csv` in the reference folder (2,888 rows).
- `events_final` has 17 columns; Prep keeps all of them. `single_source` is "no" on all rows.
