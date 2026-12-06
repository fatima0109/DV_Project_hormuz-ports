# Build sheet · branch `brent` (Lane B)

Phase 2, Part 2, step 2.3. Rules covered (all approved at the rules meeting, type G, 5 Dec 2026): **Q-B-3 A** (R-B1, R-B1b, R-B2, R-B3 with K = 7, R-B4, R-B5), **Q-B-4 A** (R-B6: monthly Brent from trading days only), **Q-B-5 B** (the daily output keeps `last_trading_date`). Nothing else is approved for this branch.
Python reference: `scripts/P2_reference_B.py` → `data/interim/B/p2_reference/` (`brent_filled.csv` 2,888 rows × 4 columns, `brent_monthly.csv` 95 rows × 3 columns, `B_expected_counts.json` with the expected row count of every step).

**Prep version assumed:** the current Tableau Prep Builder. Tableau's Prep help (read 6 Dec 2026) is marked "version: current" and mentions features up to 2026.3; the analytic and FIXED calculations used in Method 2 need at least 2020.1.3. Each person should check **Help > About** and tell Claude if the version is older than 2025.1.
**Help pages used:** `prep_function_reference.htm` (FLOAT, DATE, DATEADD, DATEDIFF, MAKEDATE, ISNULL, IFNULL, IIF, AVG, MIN, MAX, COUNT, RUNNING_SUM with `{ORDERBY [x] ASC : RUNNING_SUM([y])}`), `prep_calculations.htm` (FIXED level of detail; "combining an LOD expression with another expression isn't supported", so every FIXED and analytic calculation below is its own calculated field), `prep_filter.htm` (the Calculation filter is listed for Number and Date fields; for a Boolean field not checked, so M1 offers a second route), `prep_combine.htm` (join types Left, Inner, Right, leftOnly, rightOnly, notInner, Full; aggregate), `prep_clean.htm` (a calculated field made from one table's field is applied before the join).
**Decision Q-B-6 A (Saneha, type R, 6 Dec 2026):** **Method 1** (B5) tries Prep join clauses with `<=` and `>=` first, as in the approved recipe. **Method 2** (steps N1 to N10) replaces the earlier 26-million-row cross-join fallback; it uses a full join, a running group number and FIXED calculations.
**What the help does NOT say** (so it is marked "confirm on screen" below):
1. whether a Join step accepts inequality clauses (`<=`, `>=`): the join section names no comparison operators (Method 1 depends on it; Method 2 does not);
2. whether the Aggregate step offers MAX on a Date field (B6 has a fallback with a number);
3. what FLOAT does with a blank text cell (the null count after step B1 proves it);
4. for Method 2: whether a calculated whole number can be a FIXED grouping field, whether MIN/MAX inside FIXED ignore NULL rows, and whether RUNNING_SUM without a PARTITION runs over the whole table. The function reference's own RUNNING_SUM example has no PARTITION; the other two are only stated for other functions. MIN of a Date inside FIXED is in the help's own example, so Method 2 uses MIN (not MAX) for `last_trading_date`; each group holds exactly one non-NULL date, so MIN = MAX.

## Inputs and outputs

| | |
|---|---|
| Inputs | `data\raw\fred\DCOILBRENTEU.csv` (10,315 rows, fields `observation_date`, `DCOILBRENTEU`; 1,173 blank cells, no `"."`). Lane A's `dim_date` output `data\clean\dim_date.csv` (2,888 rows × 8 fields, 2019-01-01 → 2026-11-27, one row per day; only `date` is used; it is written when Lane A's flow is run, and was not in `data\clean` when this sheet was written). For the cross-check only: `data\raw\fred\MCOILBRENTEU.csv` (475 rows). Raw files: **open read-only, never overwrite.** |
| Outputs | `data\clean\brent_filled.csv/.hyper`: 2,888 rows, fields `date, brent_usd, brent_imputed, last_trading_date`. `data\clean\brent_monthly.csv/.hyper`: 95 rows, fields `month_start, brent_usd_avg, n_trading_days` (`n_trading_days` kept: Q-B-7 A, Saneha, 6 Dec 2026, for the partial-November footnote). Output names follow the Q-E-41 outcome (no file of these names exists in `data\clean` now). |

## Steps · daily output (`brent_filled`), Method 1: bounded join with `<=` and `>=` (the approved recipe)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| B0a | `Input DCOILBRENTEU` | Input | Connect > Text file > `data\raw\fred\DCOILBRENTEU.csv`. Header row, comma. Look at the field type icons: `observation_date` may show as Date and `DCOILBRENTEU` as a number. **If `DCOILBRENTEU` shows as String, stop and send the screenshot** (a `"."` or other text would cause that). | none | 10,315 | `brent_B00a_input_brent.png` |
| B0b | `Input dim_date` | Input | Connect > Text file > `data\clean\dim_date.csv` (Lane A's output). Check 2,888 rows, 2019-01-01 → 2026-11-27, field `date` typed Date. | none | 2,888 | `brent_B00b_input_dim_date.png` |
| B1 | `R-B1 to number` | Clean | After B0a: Create Calculated Field. In the profile pane the Null count of `brent_usd` must read **1,173** (the blank cells) and no row may have been turned into NULL by a `"."`: the raw file has 0 `"."`, so 1,173 NULL = 1,173 blank. | `brent_usd` = `FLOAT([DCOILBRENTEU])` (blank → NULL). If B0a already shows a number, the calculation is harmless. | 10,315 | `brent_B01_R-B1_to_number.png` |
| B2 | `R-B1b drop null prices` | Clean | Filter > Calculation. **Before the join.** Alternative that gives the same result: on `brent_usd` choose Filter > Null Values > exclude nulls. Record: 1,173 removed. | `NOT ISNULL([brent_usd])` | 9,142 | `brent_B02_R-B1b_drop_nulls.png` |
| B3 | `R-B2 date` | Clean | Create the two calculated fields; remove `observation_date` and `DCOILBRENTEU`. Keep `brent_date`, `brent_usd`. **Do not filter to 2019 here** (R-B4). Check the range: 1987-05-20 → 2026-12-01. | `brent_date` = `DATE([observation_date])` | 9,142 | `brent_B03_R-B2_date.png` |
| B4 | `R-B3 helper lower bound` | Clean | After B0b: create the calculated field. First row: `date` 2019-01-01, `date_lb` 2018-12-25. (7 = K, confirmed in B-K.) | `date_lb` = `DATEADD('day', -7, [date])` | 2,888 | `brent_B04_R-B3_date_lb.png` |
| B5 | `R-B3 bounded join` | Join | Drag B3 onto B4 > Join. Join type **Left** (`dim_date` on the left). Add two clauses and change the operator of each from `=` to `<=` / `>=`: `brent_date <= date` and `brent_date >= date_lb`. **If the join box offers no operators, stop and use Method 2 (steps N1 to N10 below) instead of this step through B8.** Expect all 2,888 days present, each with 1 to 6 prices; no day without a price (one would mean K was too small). | none | 16,030 | `brent_B05_R-B3_bounded_join.png` |
| B6 | `R-B3 last trading day` | Aggregate | Group by `date`; aggregated field: **MAX** of `brent_date`, renamed `last_trading_date`. **Fallback if MAX is not offered for dates:** first add the calculation `age`, then aggregate **MIN** of `age` (a number), then a Clean step computes `last_trading_date`. Only `date` and `last_trading_date` survive the aggregate. | Fallback: `age` = `DATEDIFF('day', [brent_date], [date])`; after the aggregate: `last_trading_date` = `DATEADD('day', -[age], [date])` | 2,888 | `brent_B06_R-B3_last_trading_day.png` |
| B7 | `R-B3 get price` | Join | New branch from B3 (it still holds `brent_date`, `brent_usd`). Join B6 (left) with B3 (right): type **Left**; clause `last_trading_date = brent_date`. Result: one row per day, `brent_usd` never NULL. Remove the extra `brent_date`. First row: 2019-01-01, 2018-12-28, 50.57. | none | 2,888 | `brent_B07_R-B3_get_price.png` |
| B8 | `R-B3 flag + Q-B-5 columns` | Clean | Create the calculated field. Keep exactly four fields, in this order: `date`, `brent_usd`, `brent_imputed`, `last_trading_date`. Expect `brent_imputed` true on 882 rows, false on 2,006. | `brent_imputed` = `[date] <> [last_trading_date]` | 2,888 | `brent_B08_R-B3_flag.png` |
| B9 | `R-B4 window` | Clean | Filter > Calculation. This is a **guard**: `dim_date` already is the window, so it removes 0 rows. The pre-2019 price (2018-12-28) was kept through the join, so 2019-01-01 has a price. The 30 Nov and 1 Dec prices never match (no day after 27 Nov exists), which is the approved cut (B-CUT). | `[date] >= #2019-01-01# AND [date] <= #2026-11-27#` | 2,888 | `brent_B09_R-B4_window.png` |
| B10 | `R-B3 check` | Aggregate (check branch, not in any output) | New Clean step after B9 with the three calculated fields, then Aggregate: group by `grp1`; aggregated: COUNT of `date` (`n_days`), SUM of `null_price`, SUM of `imp`. Expect one row: **2,888 / 0 / 882**. Any NULL price means K was too small: report it, do not patch it. | `grp1` = `1`<br>`null_price` = `IIF(ISNULL([brent_usd]), 1, 0)`<br>`imp` = `IIF([brent_imputed], 1, 0)` | 1 | `brent_B10_R-B3_check.png` |
| B11 | `Output brent_filled` | Output | Output from B9 (not the check branch): CSV `data\clean\brent_filled.csv` and Hyper `data\clean\brent_filled.hyper`. Check that the CSV shows the Boolean as text (likely `true` / `false`; confirm). | none | 2,888 | `brent_B11_output_filled.png` |

## Steps · daily output (`brent_filled`), Method 2: lighter fallback (full join, running group number, FIXED)

Use this if Method 1's join box has no `<=` / `>=` operators. It replaces steps B4 to B8 (B0a to B3 are shared; B9 to B11 apply to its result). Idea: put the Brent prices into the calendar, number each price row with a running count, so that every day up to the next price shares the number of the last price, then copy that price and date to the whole group. **In the Input steps open the Data Sample tab and use all data** (the running sum is only right on the full table).

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| N1 | `R-B3 M2 full join` | Join | Drag B3 onto B0b > Join. Join type **Full**; one clause `date = brent_date`. A plain Left join would drop the prices before 2019, so 2019-01-01 would get no price (the reference shows 1 NULL day). Rows: 2,888 days + 7,136 Brent-only rows (prices before 2019-01-01 and the 2 after the freeze). | none | 10,024 | `brent_N01_R-B3_full_join.png` |
| N2 | `R-B3 M2 spine date` | Clean | Create the calculated field. It is the day for calendar rows and the price date for Brent-only rows; all rows now have a date. | `d` = `IFNULL([date], [brent_date])` | 10,024 | `brent_N02_R-B3_spine_date.png` |
| N3 | `R-B3 M2 has price` | Clean | Create the calculated field (alone). 9,142 rows get 1 (every price row), 882 get 0. | `has_price` = `IIF(ISNULL([brent_usd]), 0, 1)` | 10,024 | `brent_N03_R-B3_has_price.png` |
| N4 | `R-B3 M2 group number` | Clean | New Clean step. Create the calculated field **in the calculation editor, alone**. It counts the price rows seen so far in date order, so each price row and the days after it up to the next price share one number. Profile: `grp` has 9,142 distinct values, 1 to 9,142. | `grp` = `{ORDERBY [d] ASC : RUNNING_SUM([has_price])}` | 10,024 | `brent_N04_R-B3_grp.png` |
| N5 | `R-B3 M2 carried price` | Clean | New Clean step; create the calculated field (alone). Each group has exactly one price. | `price_fill` = `{FIXED [grp] : MAX([brent_usd])}` | 10,024 | `brent_N05_R-B3_price_fill.png` |
| N6 | `R-B3 M2 last trading day` | Clean | New Clean step; create the calculated field (alone). Each group has exactly one non-NULL `brent_date`, so MIN gives the same date as MAX (the help shows MIN on a date). | `last_trading_date` = `{FIXED [grp] : MIN([brent_date])}` | 10,024 | `brent_N06_R-B3_last_trading_day.png` |
| N7 | `R-B3 M2 flag and age` | Clean | New Clean step; create the two calculated fields. | `brent_imputed` = `[d] <> [last_trading_date]`<br>`age_days` = `DATEDIFF('day', [last_trading_date], [d])` | 10,024 | `brent_N07_R-B3_flag_age.png` |
| N8 | `R-B4 M2 window` | Clean | Filter > Calculation. Removes the 7,136 Brent-only rows (the pre-2019 prices, used for 2019-01-01 before this point, and 30 Nov and 1 Dec: the approved cut). | `[d] >= MAKEDATE(2019,1,1) AND [d] <= MAKEDATE(2026,11,27)` | 2,888 | `brent_N08_R-B4_window.png` |
| N9 | `Q-B-5 M2 four fields` | Clean | Remove `date`, `brent_usd`, `brent_date`, `has_price`, `grp`; rename `d` to `date` and `price_fill` to `brent_usd`. Keep `age_days` for the check only. Order: `date`, `brent_usd`, `brent_imputed`, `last_trading_date`. Then continue as B9 (guard, now 0 rows) and B11. | none | 2,888 | `brent_N09_Q-B-5_four_fields.png` |
| N10 | `R-B3 M2 check` | Aggregate (check branch, not in any output) | From N9 (with `age_days` still present): create the three calculated fields, then Aggregate: group by `grp1`; aggregated: COUNT of `date` (`n_days`), SUM of `null_price`, SUM of `too_old`, MAX of `age_days`, SUM of `imp`. Expect one row: **2,888 / 0 / 0 / 4 / 882**. Method 2 has no 7-day bound inside the join: **K = 7 is enforced here**, and `too_old` must be 0. Any other value: report it, do not patch it. | `grp1` = `1`<br>`null_price` = `IIF(ISNULL([brent_usd]), 1, 0)`<br>`too_old` = `IIF([age_days] > 7, 1, 0)`<br>`imp` = `IIF([brent_imputed], 1, 0)` | 1 | `brent_N10_R-B3_check.png` |

Method 2 gives exactly the same 2,888 rows as Method 1 in the Python reference (all four columns equal, no tolerance). Difference in meaning: Method 1 looks back at most 7 days when it joins; Method 2 carries the last price without limit and then checks that no carry is longer than 7 days. On this data the longest carry is 4 days, so the two cannot differ.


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
| R-B3 | bounded fill-in join, K = 7, `brent_imputed` | **Prep, confirm on screen** | Method 1 needs inequality join clauses, which the help does not describe (B5); MAX on a date in Aggregate (B6) is not described either (fallback with a number). **Method 2** uses only features in the help (Full join, `IFNULL`, `IIF`, `RUNNING_SUM` with ORDERBY, `{FIXED}` with MAX on a number and MIN on a date) plus three points to confirm on screen (see above). Method 2 carries without a bound and checks K = 7 in N10. |
| Q-B-5 B | keep `last_trading_date` | **Prep** | Step B8: it is simply not removed. |
| R-B4 | keep the pre-2019 price until after the fill-in; window after the join | **Prep** | Step B9 is a guard (0 rows). The real effect comes from step order (B3 has no date filter). |
| R-B5 | the 2026 spike is real: keep all values, annotate | **Desktop** | No data step. Nothing is changed; the annotation is a Tableau Desktop reference line or annotation in the dashboard. |
| R-B6 | monthly mean from trading days only | **Prep** | `MAKEDATE`, `YEAR`, `MONTH`, AVG and COUNT are documented. |
| (D-08, later) | 7-day trailing mean; weekly Brent for V3 | **Desktop** | `WINDOW_AVG` in Desktop; weekly values filter `brent_imputed = false`. Not part of this branch. |

**Not feasible in Prep:** none found. **To confirm on screen:** (1) inequality join clauses (Method 1); (2) MAX on a Date in Aggregate (B6, has a fallback); (3) the NULL count after B1 is 1,173; (4) the Boolean text in the CSV; (5) Method 2: FIXED on a calculated number, NULL rows ignored by MIN/MAX inside FIXED, RUNNING_SUM without PARTITION over the whole table, and `grp` showing 9,142 distinct values.

## Decisions recorded (6 Dec 2026, Saneha, type R)

- **Q-B-6 A:** try Prep join clauses with operators first (Method 1, step B5). The cross-join fallback (26,402,096 rows) is removed; Method 2 (N1 to N10) is the fallback.
- **Q-B-7 A:** `brent_monthly` keeps `n_trading_days` (needed for the partial-November footnote; November 2026 has 20 trading days).
- `dim_date` input: Lane A's output `data\clean\dim_date.csv` (2,888 rows).

## Open questions

None.

## Notes for later phases (not part of this branch)

- The Python reference writes `brent_imputed` as `true` / `false`; `P2_compare.py` must compare Booleans case-insensitively.
- `brent_usd_avg` is not rounded; compare with a tolerance (1e-9).
- The reference builds a 2,888-day calendar for 2019-01-01 → 2026-11-27 and checks it equals Lane A's reference calendar (`data/interim/A/p2_reference/dim_date_ref.csv`: equal). The comparison against Prep's output is valid only if Lane A's `dim_date` flow has produced the same 2,888 days.
