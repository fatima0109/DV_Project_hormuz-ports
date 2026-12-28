# Build sheet · branch `straits` (Lane F2): straits.live oil prices and headlines

Design v2 visuals **3.1** (oil prices against the crisis; straits.live gives WTI and a recent Brent check, FRED stays the main Brent line, C-7) and **3.4** (disruption mechanics; straits.live headlines are the de-duplication demo, C-8). Rules covered: **R-F11, R-F12** of `docs/06_design_v2_chokepoint_shocks.md` §4 and decision note **C-6** (`brent_basis`). Rules adopted with the design on 8 Dec 2026 as *proposed*; the reviewer (Saneha, type R) confirms them and answers Q-F2-4 to Q-F2-7 (`reports/pending_decisions_F2.md`) before the run.
Python reference: `scripts/F20_reference_climate_straits.py` → `data/interim/F/p2_reference_2/` (`oil_daily_ref.csv` 193 × 11, `oil_vs_fred.csv`, `straits_events_grouped_ref.csv` 52 × 12, `straits_incident_groups_ref.csv` 11 × 8, `expected_counts.json`).
Generated flow: `prep/flow_straits.tfl` (`scripts/F21_write_flows_F2.py`). Checkpoint: `reports/checkpoints/CP2-F2-buildsheet.html`.

**Prep version assumed:** Tableau Prep Builder 2026.3. Feasibility tags as in `build_sheet_climate.md`.

| Rule | What | Feasibility |
|---|---|---|
| R-F11 UTC day | `DATE(LEFT([timestamp_iso], 10))` on the **text** timestamp | **[confirmed]** `DATE`; `LEFT` new. **[confirm on screen]** that Prep reads `timestamp_iso` as String (see O0). |
| R-F11 daily close | Last snapshot per UTC day: `{FIXED [day_utc] : MAX([timestamp_iso])}` then filter | **[confirmed]** FIXED with MAX (flow_dim_date); MAX of a String inside FIXED **[confirm on screen]** (fallback O2-alt) |
| R-F11 / C-6 `brent_basis` | Symbol present → `futures (contract)`, empty → `unlabelled` | **[confirmed]** `IIF`; `IFNULL` used in flow_chokepoints (not yet run) |
| R-F11 contract rolls | Previous day's symbol with `{ORDERBY [day_utc] ASC : LOOKUP([brent_symbol], -1)}` | **[Prep feature, not yet run]** LOOKUP with ORDERBY is in `template_lod.tfl` (saved by Prep) |
| R-F11 FRED gap | Join to FRED spot on the day, AVG / MAX of the gap | **[confirmed]** inner join; `FLOAT`, `ABS`, AVG new |
| R-F12 `incident_group` | `LOWER`, `CONTAINS`, `IF/ELSEIF/ELSE/END`, string `+` | **[Prep feature, not yet run]** functions in Prep's function list; CONTAINS/ELSEIF also in flow_official (not yet run) |

## Inputs and outputs

| | |
|---|---|
| Inputs | `data\raw\straits_live\oil.csv` (3,687 rows × 5: `timestamp_iso, brent_usd, wti_usd, brent_symbol, wti_symbol`; 5 May → 8 Dec 2026; 1,539 rows with both symbols empty, all before 30 Jul 14:59 UTC; timestamps all 24 characters ending `Z`, all unique). `data\raw\straits_live\events.csv` (52 rows × 9; 7 Dec 15:46 → 8 Dec 08:30 UTC; `lat`, `lng` empty in all 52; `description` empty in 43). `data\raw\fred\DCOILBRENTEU.csv` (check branch only). **Read-only.** |
| Outputs | `data\clean\oil_daily_clean.csv/.hyper`: 193 rows × 11 `day_utc, close_ts_utc, brent_usd, brent_symbol, wti_usd, wti_symbol, brent_basis, wti_basis, brent_roll, wti_roll, after_freeze` (Prep decides the column order; compare by name). `data\clean\straits_headlines_grouped.csv/.hyper`: 52 rows × 12 (9 raw + `day_utc, incident_class, incident_group`). `data\clean\straits_incident_groups.csv/.hyper`: 11 rows × 8 `incident_group, day_utc, incident_class, n_headlines, first_seen, last_seen, n_sources, n_high`. Names to be confirmed (Q-F2-3). |

## Steps · oil daily close (R-F11)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| O0 | `oil` | Input | Connect > Text file > `data\raw\straits_live\oil.csv`. Use all data. **`timestamp_iso` must be String** (Abc icon). If Prep shows it as Date & Time, click the icon and choose String: a date-time would be converted to this laptop's time zone (UTC+5) and move every snapshot after 19:00 UTC into the next day. | none | 3,687 | `straits_O00_input_oil.png` |
| O1 | `R-F11 UTC day` | Clean | Create the field. Profile: 193 distinct values, 2026-05-05 → 2026-12-08. 25 calendar days in that span have no snapshot (stay absent: nothing is filled). | `day_utc` = `DATE(LEFT([timestamp_iso], 10))` | 3,687 | `straits_O01_R-F11_day.png` |
| O2 | `R-F11 last snapshot time` | Clean | New Clean step; create the field **alone**. ISO text of one length sorts in time order, so MAX of the text is the latest time. | `last_ts` = `{FIXED [day_utc] : MAX([timestamp_iso])}` | 3,687 | `straits_O02_R-F11_last_ts.png` |
| O3 | `R-F11 daily close` | Clean | Filter > Calculation; then remove `last_ts`. Removes 3,494 rows. **O2-alt** if MAX on a String is refused: Aggregate group by `day_utc`, MAX `timestamp_iso` (193 rows), then join back (inner, `day_utc = day_utc` and `timestamp_iso = timestamp_iso`). | filter: `[timestamp_iso] = [last_ts]` | 193 | `straits_O03_R-F11_close.png` |
| O4 | `R-F11 brent_basis` | Clean | Create the two fields. Brent: `futures (contract)` 116 days, `unlabelled` 77 days (5 May → 29 Jul). `IFNULL(…, "")` covers both an empty string and NULL, whichever Prep reads. | `brent_basis` = `IIF(IFNULL([brent_symbol], "") = "", "unlabelled", "futures (contract)")`<br>`wti_basis` = `IIF(IFNULL([wti_symbol], "") = "", "unlabelled", "futures (contract)")` | 193 | `straits_O04_R-F11_basis.png` |
| O5 | `R-F11 previous Brent contract` | Clean | New Clean step; field **alone**. **Use all data** in O0 (an analytic function on a sample is wrong). | `prev_brent_symbol` = `{ORDERBY [day_utc] ASC : LOOKUP([brent_symbol], -1)}` | 193 | `straits_O05_prev_brent.png` |
| O6 | `R-F11 previous WTI contract` | Clean | Same for WTI, alone. | `prev_wti_symbol` = `{ORDERBY [day_utc] ASC : LOOKUP([wti_symbol], -1)}` | 193 | `straits_O06_prev_wti.png` |
| O7 | `R-F11 contract rolls and freeze flag` | Clean | Create three fields; remove `prev_brent_symbol`, `prev_wti_symbol`; rename `timestamp_iso` → `close_ts_utc`. `brent_roll` True **7**, `wti_roll` True **4**, `after_freeze` True **9** (29 Nov → 8 Dec; no snapshot on 28 Nov or 5 Dec; Q-F2-4: flag only). | `brent_roll` = `IFNULL([brent_symbol], "") <> "" AND IFNULL([prev_brent_symbol], "") <> "" AND IFNULL([brent_symbol], "") <> IFNULL([prev_brent_symbol], "")`<br>`wti_roll` = same with `wti_`<br>`after_freeze` = `[day_utc] > #2026-11-27#` | 193 | `straits_O07_R-F11_rolls.png` |
| O8c / O8 | `R-F11 check (calc)` → `R-F11 check` | Clean + Aggregate (check branch) | From O7: `grp1` = `1`; `n_brent_roll` = `IIF([brent_roll], 1, 0)`; `n_wti_roll`, `n_after_freeze` the same; `n_unlabelled` = `IIF([brent_basis] = "unlabelled", 1, 0)`. Aggregate by `grp1`: COUNT and COUNTD of `day_utc`, SUM of the four. **Expect 193 / 193 / 7 / 4 / 9 / 77.** | see clicks | 1 | `straits_O08_R-F11_check.png` |
| O9 | `Output oil_daily_clean` | Output | From O7: CSV + Hyper `data\clean\oil_daily_clean.*`. | none | 193 | `straits_O09_output_oil.png` |

**Brent daily-close rolls (7)**, from the reference: 31 Jul BZV26 (first labelled → next contract), 27 Aug BZX26, 30 Sep BZZ26, 30 Oct BZF27, **26 Nov BZG27 then 27 Nov back to BZF27** (a single BZG27 snapshot at 23:58 UTC on 26 Nov is that day's last; its price 91.67 is 4.5 USD below the BZF27 snapshots around it), 30 Nov BZG27. 27 Aug is also a single-snapshot flicker at 23:56 UTC (the BZX26 roll then holds). See Q-F2-5. **WTI rolls (4):** 20 Aug CLV26, 22 Sep CLX26, 20 Oct CLZ26, 20 Nov CLF27. 30 Jul is the only day with unlabelled and labelled snapshots; its close is labelled (BZU26), so it counts as `futures (contract)` and as no roll.

## Steps · gap against FRED Brent spot (check branch, not in any output)

| Step # | Step name in Prep | Step type | Exact clicks in Prep | Calculated field | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| X0 | `DCOILBRENTEU` | Input | `data\raw\fred\DCOILBRENTEU.csv` (as in the Brent flow). | none | 10,315 | `straits_X00_input_fred.png` |
| X1 | `R-F11 FRED trading days` | Clean | Two fields, filter, remove `observation_date`, `DCOILBRENTEU`. | `fred_brent_usd` = `FLOAT([DCOILBRENTEU])`; `fred_date` = `DATE([observation_date])`; filter `NOT ISNULL([fred_brent_usd])` | 9,142 | `straits_X01_fred.png` |
| X2 | `R-F11 join FRED` | Join | O7 (left) with X1 (right): **Inner**, `day_utc = fred_date`. 144 days (142 up to the 27 Nov freeze, plus 30 Nov and 1 Dec). 49 straits.live days are not FRED trading days (weekends, holidays, 2–8 Dec). | none | 144 | `straits_X02_join_fred.png` |
| X3 | `R-F11 gap (calc)` | Clean | Two fields. | `gap_usd` = `[brent_usd] - [fred_brent_usd]`; `abs_gap_usd` = `ABS([brent_usd] - [fred_brent_usd])` | 144 | `straits_X03_gap.png` |
| X4 | `R-F11 gap vs FRED` | Aggregate | Group by `brent_basis`; COUNT `day_utc`, AVG `gap_usd`, AVG and MAX `abs_gap_usd`. **Expect** `futures (contract)`: 88 / −8.21 / 8.43 / 33.26; `unlabelled`: 56 / −0.58 / 2.58 / 6.39. | none | 2 | `straits_X04_gap.png` |

**What the gap means.** Up to the 27 Nov freeze (the window the report uses, `oil_vs_fred.csv`): 142 days, correlation 0.927, mean gap −5.23 USD, mean absolute gap 6.16 USD (5.5 %). The *unlabelled* months (May–July) track FRED closely (mean abs 2.58 USD, corr 0.989). The *futures* months sit far **below** FRED spot (mean −8.21 USD, worst 2 Oct: BZZ26 102.25 against FRED 135.51), which is what a steep backwardation (spot far above the next contract) looks like in a supply crisis. The two series are not the same price; R-F11 keeps them apart with `brent_basis`, and FRED stays the Brent line in 3.1 (C-7). A second, smaller cause: the UTC-day close (≈ 23:59 UTC) is about five hours after the London close that FRED records.

## Steps · headlines (R-F12)

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| E0 | `events` | Input | `data\raw\straits_live\events.csv`. `occurred_at_iso` must be **String** (as O0). `lat`, `lng` are empty in every row; they stay (Q-F2-7). | none | 52 | `straits_E00_input_events.png` |
| E1 | `R-F12 UTC day and lower-case title` | Clean | Two fields. 2 distinct days (7 Dec 35 rows, 8 Dec 17 rows). | `day_utc` = `DATE(LEFT([occurred_at_iso], 10))`<br>`title_lc` = `LOWER([title])` | 52 | `straits_E01_day.png` |
| E2 | `R-F12 incident_group` | Clean | Create the two fields (paste the first formula as one line), then remove `title_lc`. **Keyword rule, first match wins** (order matters; table below). Profile of `incident_class`: MINES 19, LNG 12, PROJECTILE 8, OTHER 5, POLICY 4, US_MIL 3, SINOKOR 1. `incident_group`: 11 values. | `incident_class` = `IF CONTAINS([title_lc], "lng") OR CONTAINS([title_lc], "qatari") THEN "LNG" ELSEIF CONTAINS([title_lc], "sinokor") OR CONTAINS([title_lc], "drone attack") THEN "SINOKOR" ELSEIF CONTAINS([title_lc], "projectile") OR CONTAINS([title_lc], "khor fakkan") OR CONTAINS([title_lc], "fujairah") OR CONTAINS([title_lc], "struck in") THEN "PROJECTILE" ELSEIF CONTAINS([title_lc], "mine") OR CONTAINS([title_lc], "fire") OR CONTAINS([title_lc], "exploded") OR CONTAINS([title_lc], "explosions") THEN "MINES" ELSEIF CONTAINS([title_lc], "drone") OR CONTAINS([title_lc], "f-16") OR CONTAINS([title_lc], "u.s. strikes") THEN "US_MIL" ELSEIF CONTAINS([title_lc], "closure") OR CONTAINS([title_lc], "oil prices") OR CONTAINS([title_lc], "blocked") OR CONTAINS([title_lc], "reopen") OR CONTAINS([title_lc], "sanctions") OR CONTAINS([title_lc], "shares") THEN "POLICY" ELSE "OTHER" END`<br>`incident_group` = `LEFT([occurred_at_iso], 10) + " " + [incident_class]` | 52 | `straits_E02_R-F12_group.png` |
| E2o | `Output straits_headlines_grouped` | Output | From E2: CSV + Hyper. | none | 52 | `straits_E02o_output_headlines.png` |
| E3c | `R-F12 group helpers` | Clean | From E2. | `is_high` = `IIF([severity] = "high", 1, 0)` | 52 | `straits_E03c_helpers.png` |
| E3 | `R-F12 incident groups` | Aggregate | Group by `incident_group`, `day_utc`, `incident_class`; COUNT `title` → `n_headlines`; MIN `occurred_at_iso` → `first_seen`; MAX `occurred_at_iso` → `last_seen`; COUNTD `source_name` → `n_sources`; SUM `is_high` → `n_high`. | none | 11 | `straits_E03_R-F12_groups.png` |
| E4 | `Output straits_incident_groups` | Output | From E3: CSV + Hyper. | none | 11 | `straits_E04_output_groups.png` |

**Keyword rule (proposed; Q-F2-6).** Case-insensitive substring of the title; the first class whose words match wins.

| Order | Class | Words | Meaning |
|---|---|---|---|
| 1 | `LNG` | lng, qatari | Qatari LNG carrier hit by a projectile and on fire (7 Dec evening → 8 Dec) |
| 2 | `SINOKOR` | sinokor, drone attack | Sinokor tanker drone attack |
| 3 | `PROJECTILE` | projectile, khor fakkan, fujairah, struck in | Tanker (23 Indian crew) hit by a projectile off Khor Fakkan / west of Hormuz |
| 4 | `MINES` | mine, fire, exploded, explosions | Iranian navy reports of tankers hitting naval mines and catching fire (the "5 headlines on the 7 Dec tanker fire" of R-F12) |
| 5 | `US_MIL` | drone, f-16, u.s. strikes | US–Iran military actions (drones, F-16, US strike on a tanker) |
| 6 | `POLICY` | closure, oil prices, blocked, reopen, sanctions, shares | Closure, market, sanctions, diplomacy (no single incident) |
| 7 | `OTHER` | none matched | Commentary and statistics |

`incident_group` = UTC date + class, so one story that runs past midnight UTC becomes two groups (MINES 7 Dec 13 + 8 Dec 6; LNG 7 Dec 4 + 8 Dec 8). Q-F2-6 option B removes the date from the key. Eight titles match more than one class; the checkpoint lists them with the class chosen.

**The 11 groups** (reference): 2026-12-07 MINES 13 headlines / 11 sources; 07 PROJECTILE 7; 07 LNG 4; 07 POLICY 4; 07 OTHER 3; 07 US_MIL 3; 07 SINOKOR 1; 2026-12-08 LNG 8; 08 MINES 6; 08 OTHER 2; 08 PROJECTILE 1. The checkpoint page shows every group with its headlines.
