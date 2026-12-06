# Build sheet · branch `chokepoints` (Lane A)

Phase 2, Part 2, step 2.3. **Only approved rules:** R-K1, R-K2, R-K4, R-K5, R-K6, R-K7 (2026 split per Q-A-11 B), R-K8 (decided earlier in Q-A-2), R-K10 (freeze cut, D-09).
Python reference: `scripts/P2_reference_A.py` → `data/interim/A/p2_reference/chokepoints_clean_ref.csv` (11,552 rows × 19 fields) and `P2_expected_counts_A.json`.

**Prep version and limits:** same as `build_sheet_ports.md` (help pages `prep_calculations.htm`, `prep_function_reference.htm`, `prep_filter.htm`, read 6 Dec 2026). Only FIXED LOD; an aggregation only inside `{FIXED … : …}`; each LOD is one calculated field on its own. In the Input step, **Data Sample tab: use all data**.

## Inputs and output

| | |
|---|---|
| Input | `data\raw\portwatch\chokepoints_daily_raw.csv`: **11,560 rows**, 21 fields (4 chokepoints × 2,890 days, to 2026-11-29). **Read-only.** |
| Output | `data\clean\chokepoints_clean.csv` and `.hyper`: **11,552 rows × 19 fields** (names: Q-A-12 in `build_sheet_ports.md`). Order: `date, choke_id, choke_name, n_container, n_dry_bulk, n_general_cargo, n_roro, n_tanker, n_cargo, n_total, capacity_container, capacity_dry_bulk, capacity_general_cargo, capacity_roro, capacity_tanker, capacity_cargo, capacity, low_confidence, outlier_flag` |

## Steps

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| 1 | `Input chokepoints_daily_raw` | Input | Connect > Text file > `data\raw\portwatch\chokepoints_daily_raw.csv`. Separator comma, first row = header. Data Sample tab: use all data. 21 fields; `portid` shows 4 values (chokepoint1, 4, 6, 7). | none | 11,560 | `choke_01_input_raw.png` |
| 2 | `R-K1 date` | Clean | Click the data-type icon above `date`, choose **Date**. 0 null dates. If it stays String, use the fallback. | Fallback only: `DATE([date])` | 11,560 | `choke_02_R-K1_date.png` |
| 3 | `R-K2 types` | Clean | Set **Whole number** on `n_container`, `n_dry_bulk`, `n_general_cargo`, `n_roro`, `n_tanker`, `n_cargo`, `n_total`, `capacity_container`, `capacity_dry_bulk`, `capacity_general_cargo`, `capacity_roro`, `capacity_tanker`, `capacity_cargo`, `capacity` (R-K2 A: integer; the source delivers whole numbers, 0 non-integer cells). | none | 11,560 | `choke_03_R-K2_types.png` |
| 4 | `R-K10 cut after freeze` | Clean | Filter > Calculation, enter the calculation, Save. Removes the 8 rows dated 2026-11-28 and later (2 days × 4 chokepoints). The lower bound is a guard (0 rows). Profile: `date` max = 2026-11-27. | `[date] >= MAKEDATE(2019,1,1) AND [date] <= MAKEDATE(2026,11,27)` | **11,552** | `choke_04_R-K10_cut.png` |
| 5 | `R-K6 check duplicates` | Aggregate (check branch off step 4, not in the output) | Add > Aggregate. Group by `portid`, `date`; aggregate `n_total` as COUNT. Every count is 1. | none | 11,552 groups (max 1) | `choke_05_R-K6_dup_check.png` |
| 6 | `R-K4 check totals` | Clean (check branch off step 4) | Add the calculated fields. Profile: `n_bad` **True = 0**. `cap_diff` **True = 11,112**: the capacity total differs from the sum of its types by rounding, **kept as reported (Q-A-3)**, shown for information only. | `n_sum` = `[n_container]+[n_dry_bulk]+[n_general_cargo]+[n_roro]+[n_tanker]`; `n_bad` = `[n_sum] <> [n_total]`; `cap_sum` = `[capacity_container]+[capacity_dry_bulk]+[capacity_general_cargo]+[capacity_roro]+[capacity_tanker]`; `cap_diff` = `[cap_sum] <> [capacity]` | 11,552 | `choke_06_R-K4_checks.png` |
| 7 | `R-K5 check negatives` | Clean (check branch off step 4) | One calculated field. Profile: **True = 0**. | `bad_value` = `[n_total] < 0 OR [capacity] < 0 OR [n_tanker] < 0 OR [capacity_tanker] < 0` (any numeric field may be added) | 11,552 | `choke_07_R-K5_negatives.png` |
| 8 | `R-K8 Hormuz low_confidence` | Clean (main line, step 4) | Add calculated field. Profile: **True = 273** (all Hormuz days 2026-02-28 to 2026-11-27); the other three chokepoints are False (Q-A-2: Hormuz only). | `low_confidence` = `[portid] = "chokepoint6" AND [date] >= MAKEDATE(2026,2,28)` | 11,552 | `choke_08_R-K8_low_confidence.png` |
| 9 | `Q-A-11 year group` | Clean | Add calculated field. Profile: 9 values (2019 … 2025, `2026`, `2026b`). Groups = 4 × 9 = **36**. | `yr_grp` = `IF YEAR([date]) = 2026 AND [date] >= MAKEDATE(2026,2,28) THEN "2026b" ELSE STR(YEAR([date])) END` | 11,552 | `choke_09_Q-A-11_yr_grp.png` |
| 10 | `R-K7 median` | Clean | New Clean step; add calculated field. | `med_n` = `{FIXED [portid], [yr_grp] : MEDIAN([n_total])}` | 11,552 | `choke_10_R-K7_median.png` |
| 11 | `R-K7 deviation` | Clean | New Clean step; add calculated field. | `dev_n` = `ABS([n_total] - [med_n])` | 11,552 | `choke_11_R-K7_dev.png` |
| 12 | `R-K7 MAD` | Clean | New Clean step; add calculated field. No group has MAD = 0 (checked), so the Q-A-10 B fallback is not needed here; the flag count is the same with or without it. | `mad_n` = `{FIXED [portid], [yr_grp] : MEDIAN([dev_n])}` | 11,552 | `choke_12_R-K7_mad.png` |
| 13 | `R-K7 robust z` | Clean | New Clean step; add calculated field. | `z_n` = `IF [mad_n] > 0 THEN ([n_total] - [med_n]) / (1.4826 * [mad_n]) END` | 11,552 | `choke_13_R-K7_z.png` |
| 14 | `R-K7 outlier_flag` | Clean | Add calculated field. Profile: **True = 58** (31 in 2019–2025; 1 in 2026 before 28 Feb; 26 from 28 Feb 2026). Values kept. | `outlier_flag` = `IFNULL(ABS([z_n]) > 4, FALSE)` | 11,552 | `choke_14_R-K7_outlier_flag.png` |
| 15 | `Output fields` | Clean | Rename `portid` to `choke_id` and `portname` to `choke_name`. Remove `year`, `month`, `day`, `ObjectId`, `yr_grp`, `med_n`, `dev_n`, `mad_n`, `z_n`. Check the field list equals the 19 fields above, in that order. | none | 11,552 | `choke_15_output_fields.png` |
| 16 | `Output chokepoints_clean` | Output | Add Output from step 15. Save to file > CSV: `data\clean\chokepoints_clean.csv`. Add a second Output: .hyper `data\clean\chokepoints_clean.hyper`. Run the flow. | none | 11,552 | `choke_16_output.png` |

If any count differs, **stop and send the screenshot**; do not patch the data in Prep.

## Expected values (from `P2_expected_counts_A.json`)

| Check | Expected |
|---|---|
| Rows in / after the cut | 11,560 / 11,552 (8 cut) |
| Duplicate keys | 0 (11,552 groups) |
| `n_total` ≠ sum of types | 0 |
| Capacity ≠ sum of types (kept) | 11,112 |
| Negative values | 0 |
| Hormuz `low_confidence` | 273 |
| Chokepoint-year groups / MAD = 0 | 36 / 0 |
| `outlier_flag` | 58 (31 / 1 / 26) |
| Output | 11,552 rows × 19 fields |

## Feasibility tag per rule

| Rule | What | Tag | Note |
|---|---|---|---|
| R-K1 | date to Date type | **Prep** | Step 2. |
| R-K2 | counts and capacity integer | **Prep** | Step 3. |
| R-K4 | `n_total` = sum of types; capacity differences kept | **Prep** (check) | Step 6. |
| R-K5 | no negative values | **Prep** (check) | Step 7. |
| R-K6 | no duplicate keys | **Prep** (check) | Step 5. |
| R-K7 | outlier flag per chokepoint-year, 2026 split | **Prep** (FIXED + MEDIAN; confirm on screen) | Steps 9–14. The same even-count `MEDIAN` question as ports (Q-A-16): for chokepoints the reference shows **0 rows differ** under either convention. |
| R-K8 | Hormuz `low_confidence` from 28 Feb 2026 | **Prep** | Step 8. The V1 footnote is **Desktop** (Phase 5), not a Prep step. |
| R-K10 | cut rows after 2026-11-27 | **Prep** | Step 4. |

**Not feasible in Prep:** none. **Desktop only:** the V1 footnote for R-K8.

## Questions for the group

- Q-A-12 (names), Q-A-16 (MEDIAN) and Q-A-17 (Desktop items) apply here too; see `build_sheet_ports.md`.
- **Q-A-18 · Fallback in R-K7.** Not applied: no chokepoint-year has MAD = 0, so the Q-A-10 B fallback changes nothing. Option A: leave it out (suggested; as built). Option B: add the same fallback as for ports so the two flows use one formula. No row differs.
