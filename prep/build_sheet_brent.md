# Build sheet · branch `brent` (Lane B)

Phase 2, Part 2, step 2.3. Rules covered (all approved at the rules meeting, type G, 5 Dec 2026): **Q-B-3 A** (R-B1, R-B1b, R-B2, R-B3 with K = 7, R-B4, R-B5), **Q-B-4 A** (R-B6: monthly Brent from trading days only), **Q-B-5 B** (the daily output keeps `last_trading_date`). Nothing else is approved for this branch.
Python reference: `scripts/P2_reference_B.py` → `data/interim/B/p2_reference/` (`brent_filled.csv` 2,888 rows × 4 columns, `brent_monthly.csv` 95 rows × 3 columns, `B_expected_counts.json` with the expected row count of every step).

**Prep version assumed:** the current Tableau Prep Builder. Tableau's Prep help (read 6 Dec 2026) is marked "version: current" and mentions features up to 2026.3. Each person should check **Help > About** and tell Claude if the version is older than 2025.1.
**Help pages used:** `prep_function_reference.htm` (FLOAT, DATE, DATEADD, DATEDIFF, MAKEDATE, DATETRUNC, ISNULL, IIF, AVG, MIN, MAX, COUNT), `prep_filter.htm` (the Calculation filter is listed for Number and Date fields; for a Boolean field not checked, so M1 offers a second route), `prep_combine.htm` (join types, aggregate), `prep_clean.htm` (a calculated field made from one table's field is applied before the join).
**What the help does NOT say** (so it is marked "confirm on screen" below, with a fallback that uses only documented functions):
1. whether a Join step accepts inequality clauses (`<=`, `>=`). The join section names no comparison operators. The approved recipe (phase doc 2.1, step 5) needs them.
2. whether the Aggregate step offers MAX on a Date field.
3. what FLOAT does with a blank text cell (the null count after step B1 proves it; see below).

## Inputs and outputs

| | |
|---|---|
| Inputs | `data\raw\fred\DCOILBRENTEU.csv` (10,315 rows, fields `observation_date`, `DCOILBRENTEU`; 1,173 blank cells, no `"."`). Lane A's `dim_date` output (2,888 rows, 2019-01-01 → 2026-11-27, one row per day, column `date`; **file name as in `build_sheet_dim_date.md`, which is not written yet**). For the cross-check only: `data\raw\fred\MCOILBRENTEU.csv` (475 rows). Raw files: **open read-only, never overwrite.** |
| Outputs | `data\clean\brent_filled.csv/.hyper`: 2,888 rows, fields `date, brent_usd, brent_imputed, last_trading_date`. `data\clean\brent_monthly.csv/.hyper`: 95 rows, fields `month_start, brent_usd_avg, n_trading_days` (the third field is open: Q-B-7). Output names follow the Q-E-41 outcome (no file of these names exists in `data\clean` now). |

## Steps · daily output (`brent_filled`), the bounded-join recipe

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| B0a | `Input DCOILBRENTEU` | Input | Connect > Text file > `data\raw\fred\DCOILBRENTEU.csv`. Header row, comma. Look at the field type icons: `observation_date` may show as Date and `DCOILBRENTEU` as a number. **If `DCOILBRENTEU` shows as String, stop and send the screenshot** (a `"."` or other text would cause that). | none | 10,315 | `brent_B00a_input_brent.png` |
| B0b | `Input dim_date` | Input | Connect > Text file > Lane A's dim_date output. Check 2,888 rows, 2019-01-01 → 2026-11-27, field `date` typed Date. | none | 2,888 | `brent_B00b_input_dim_date.png` |
| B1 | `R-B1 to number` | Clean | After B0a: Create Calculated Field. In the profile pane the Null count of `brent_usd` must read **1,173** (the blank cells) and no row may have been turned into NULL by a `"."`: the raw file has 0 `"."`, so 1,173 NULL = 1,173 blank. | `brent_usd` = `FLOAT([DCOILBRENTEU])` (blank → NULL). If B0a already shows a number, the calculation is harmless. | 10,315 | `brent_B01_R-B1_to_number.png` |
| B2 | `R-B1b drop null prices` | Clean | Filter > Calculation. **Before the join.** Alternative that gives the same result: on `brent_usd` choose Filter > Null Values > exclude nulls. Record: 1,173 removed. | `NOT ISNULL([brent_usd])` | 9,142 | `brent_B02_R-B1b_drop_nulls.png` |
| B3 | `R-B2 date` | Clean | Create the two calculated fields; remove `observation_date` and `DCOILBRENTEU`. Keep `brent_date`, `brent_usd`, `one`. **Do not filter to 2019 here** (R-B4). Check the range: 1987-05-20 → 2026-12-01. | `brent_date` = `DATE([observation_date])`<br>`one` = `1` | 9,142 | `brent_B03_R-B2_date.png` |
| B4 | `R-B3 helper lower bound` | Clean | After B0b: create the two calculated fields. First row: `date` 2019-01-01, `date_lb` 2018-12-25. (7 = K, confirmed in B-K.) | `date_lb` = `DATEADD('day', -7, [date])`<br>`one` = `1` | 2,888 | `brent_B04_R-B3_date_lb.png` |
| B5a | `R-B3 join (all pairs)` | Join | Drag B4 onto B3 > Join. Join type **Inner**; one clause `one = one`. Heavy step: every day is paired with every price. **Alternative (try first, see Q-B-6):** if the join box offers `<=` and `>=`, use two clauses `brent_date <= date` and `brent_date >= date_lb` as in the approved recipe and skip B5b. | none | 26,402,096 (2,888 × 9,142) | `brent_B05a_R-B3_cross_join.png` |
| B5b | `R-B3 bounded filter` | Clean | Filter > Calculation. Keeps, for each day, only prices dated from 7 days before up to that day. | `[brent_date] <= [date] AND [brent_date] >= [date_lb]` | 16,030 | `brent_B05b_R-B3_bounded_filter.png` |
| B6 | `R-B3 last trading day` | Aggregate | Group by `date`; aggregated field: **MAX** of `brent_date`, renamed `last_trading_date`. **Fallback if MAX is not offered for dates:** first add the calculation `age`, then aggregate **MIN** of `age` (a number), then a Clean step computes `last_trading_date`. Only `date` and `last_trading_date` survive the aggregate. | Fallback: `age` = `DATEDIFF('day', [brent_date], [date])`; after the aggregate: `last_trading_date` = `DATEADD('day', -[age], [date])` | 2,888 | `brent_B06_R-B3_last_trading_day.png` |
| B7 | `R-B3 get price` | Join | New branch from B3 (it still holds `brent_date`, `brent_usd`). Join B6 (left) with B3 (right): type **Left**; clause `last_trading_date = brent_date`. Result: one row per day, `brent_usd` never NULL. Remove the extra `brent_date` and `one`. First row: 2019-01-01, 2018-12-28, 50.57. | none | 2,888 | `brent_B07_R-B3_get_price.png` |
| B8 | `R-B3 flag + Q-B-5 columns` | Clean | Create the calculated field. Keep exactly four fields, in this order: `date`, `brent_usd`, `brent_imputed`, `last_trading_date`. Expect `brent_imputed` true on 882 rows, false on 2,006. | `brent_imputed` = `[date] <> [last_trading_date]` | 2,888 | `brent_B08_R-B3_flag.png` |
| B9 | `R-B4 window` | Clean | Filter > Calculation. This is a **guard**: `dim_date` already is the window, so it removes 0 rows. The pre-2019 price (2018-12-28) was kept through the join, so 2019-01-01 has a price. The 30 Nov and 1 Dec prices never match (no day after 27 Nov exists), which is the approved cut (B-CUT). | `[date] >= #2019-01-01# AND [date] <= #2026-11-27#` | 2,888 | `brent_B09_R-B4_window.png` |
| B10 | `R-B3 check` | Aggregate (check branch, not in any output) | New Clean step after B9 with the three calculated fields, then Aggregate: group by `grp`; aggregated: COUNT of `date` (`n_days`), SUM of `null_price`, SUM of `imp`. Expect one row: **2,888 / 0 / 882**. Any NULL price means K was too small: report it, do not patch it. | `grp` = `1`<br>`null_price` = `IIF(ISNULL([brent_usd]), 1, 0)`<br>`imp` = `IIF([brent_imputed], 1, 0)` | 1 | `brent_B10_R-B3_check.png` |
| B11 | `Output brent_filled` | Output | Output from B9 (not the check branch): CSV `data\clean\brent_filled.csv` and Hyper `data\clean\brent_filled.hyper`. Check that the CSV shows the Boolean as text (likely `true` / `false`; confirm). | none | 2,888 | `brent_B11_output_filled.png` |

## Steps · monthly output (`brent_monthly`), R-B6 / Q-B-4 A

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| M1 | `R-B6 trading days only` | Clean | New branch from B9 (the cut series). Filter > Calculation. The 882 carried-forward days are left out (D-08: Friday's price must not count three times). | `NOT [brent_imputed]` (alternative: Filter > Selected Values on `brent_imputed` = false) | 2,006 | `brent_M01_R-B6_trading_days.png` |
| M2 | `R-B6 month key` | Clean | Create the calculated field. First value 2019-01-01, last 2026-11-01. | `month_start` = `MAKEDATE(YEAR([date]), MONTH([date]), 1)` (alternative: `DATE(DATETRUNC('month', [date]))`) | 2,006 | `brent_M02_R-B6_month_key.png` |
| M3 | `R-B6 monthly average` | Aggregate | Group by `month_start`; aggregated: AVG of `brent_usd` (rename `brent_usd_avg`), COUNT of `date` (rename `n_trading_days`). Expect 95 rows; Jan 2019 = 59.4095 (22 days); Oct 2026 = 123.927; Nov 2026 has 20 trading days (1 to 27 Nov only). | none | 95 | `brent_M03_R-B6_monthly_avg.png` |
| M4 | `Output brent_monthly` | Output | CSV `data\clean\brent_monthly.csv` and Hyper `data\clean\brent_monthly.hyper`. Fields: `month_start`, `brent_usd_avg`, `n_trading_days` (third field: Q-B-7). | none | 95 | `brent_M04_output_monthly.png` |

## Steps · cross-check against MCOILBRENTEU (check branch, not in any output)

`MCOILBRENTEU` is a cross-check only (B-Q4, R-B6).

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| X1 | `R-B6 input MCOILBRENTEU` | Input | Connect > Text file > `data\raw\fred\MCOILBRENTEU.csv`. | none | 475 | `brent_X01_input_monthly.png` |
| X2 | `R-B6 monthly types` | Clean | Create the two calculated fields; keep those two only. | `month_start` = `DATE([observation_date])`<br>`mc` = `FLOAT([MCOILBRENTEU])` | 475 | `brent_X02_types.png` |
| X3 | `R-B6 join to monthly` | Join | Join M3 (left) with X2: type **Inner**; clause `month_start = month_start`. | none | 95 | `brent_X03_join.png` |
| X4 | `R-B6 within rounding` | Clean | Create the calculated field. FRED prints the monthly value to 2 decimals, so a half-cent difference is rounding; February 2023 differs by exactly 0.005. The tolerance 0.00501 is the one used in the CP2-B profile. | `within` = `([brent_usd_avg] - [mc]) <= 0.00501 AND ([mc] - [brent_usd_avg]) <= 0.00501` | 95 | `brent_X04_within.png` |
| X5 | `R-B6 verdict` | Aggregate | Group by `within`; aggregated: COUNT of `month_start`. Expect **true 93, false 2**. The two: December 2019 (67.217 against 67.31, cause not known) and November 2026 (95.489 against 95.66; the freeze cuts the month, FRED's value covers all of it). | none | 2 | `brent_X05_verdict.png` |

If any count differs, **stop and send the screenshot**: do not change the rule in Prep.

## Feasibility tag per rule

| Rule | What | Tag | Note |
|---|---|---|---|
| R-B1 | blank = NULL, `brent_usd` as number, count NULLs | **Prep** | `FLOAT` is in the function reference. The help does not say what it does with a blank text cell: the check is the NULL count of 1,173 (profile pane) and the type icon in B0a. |
| R-B1b | drop NULL prices before the join | **Prep** | Calculation filter (documented for numbers) or the Null Values filter. |
| R-B2 | date parse | **Prep** | `DATE` is documented. |
| R-B3 | bounded fill-in join, K = 7, `brent_imputed` | **Prep, confirm on screen** | Documented pieces: join types (Inner, Left), calculation filter, `DATEADD`, `<>`. Not documented: inequality join clauses (B5) and MAX on a date in Aggregate (B6). Both have a fallback from documented functions (B5a + B5b; B6 `age` route). Cost of the fallback: 26.4 million rows in one step (Q-B-6). |
| Q-B-5 B | keep `last_trading_date` | **Prep** | Step B8: it is simply not removed. |
| R-B4 | keep the pre-2019 price until after the fill-in; window after the join | **Prep** | Step B9 is a guard (0 rows). The real effect comes from step order (B3 has no date filter). |
| R-B5 | the 2026 spike is real: keep all values, annotate | **Desktop** | No data step. Nothing is changed; the annotation is a Tableau Desktop reference line or annotation in the dashboard. |
| R-B6 | monthly mean from trading days only | **Prep** | `MAKEDATE`, `YEAR`, `MONTH`, AVG and COUNT are documented. |
| (D-08, later) | 7-day trailing mean; weekly Brent for V3 | **Desktop** | `WINDOW_AVG` in Desktop; weekly values filter `brent_imputed = false`. Not part of this branch. |

**Not feasible in Prep:** none found. **To confirm on screen:** (1) inequality join clauses; (2) MAX on a Date in Aggregate; (3) the NULL count after B1 is 1,173; (4) the Boolean text in the CSV; (5) whether the 26.4-million-row step (B5a) runs in acceptable time.

## Open questions (for the group; nothing applied)

- **Q-B-6 · How is the bounded join built in Prep?** Option A: constant-key join (B5a) + calculation filter (B5b); 26,402,096 rows in one step, no new file. Option B: two inequality join clauses, if the join box offers them (the approved recipe wording); no big intermediate. Option C: a new 8-row lookup file with the offsets 0 to 7 (`prep/mappings/brent_offsets.csv`), joined to `dim_date` to make `date − offset` and then an equality join to Brent; 23,104 rows, but a new file. All three give the same 16,030 pairs and the same result. Suggestion (not applied): try B on screen first, fall back to A, use C only if A is too slow. Who: Fatima (she builds the flow); no data changes under any option.
- **Q-B-7 · Does the monthly output keep `n_trading_days`?** Option A: three fields `month_start, brent_usd_avg, n_trading_days`. Option B: only the first two. Both give 95 rows. Suggestion (not applied): A, because the partial month November 2026 (20 days) can then be footnoted from the data. No rule among the 61 approved items asks for this field, so the group should confirm.

## Notes for later phases (not part of this branch)

- The Python reference writes `brent_imputed` as `true` / `false`; `P2_compare.py` must compare Booleans case-insensitively.
- `brent_usd_avg` is not rounded; compare with a tolerance (1e-9).
- The reference builds its own calendar for 2019-01-01 → 2026-11-27 in place of Lane A's `dim_date`; the comparison is valid only if Lane A's `dim_date` has the same 2,888 days.
