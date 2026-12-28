# Pending decisions · Lane F1 (disruptions, ports static)

Written 8 Dec 2026 by the Lane F1 session. **Not in `docs/05_decisions_log.md`** (that file is edited only by the main session). Evidence: `reports/checkpoints/CP2-F1-buildsheet.html`; numbers from `data/interim/F/p2_reference/expected_counts.json` (`scripts/F10_reference_disruptions.py`). Reviewer: Saneha (Lane E events / F). Q-F1-7 and Q-F1-9 change Member 2's visuals, so they go to the next group sync.

## Proposed log rows (to copy into the decisions log once answered)

| ID | Date | Topic | Decision | Approver | Type |
|---|---|---|---|---|---|
| R-F1…R-F6, R-F10 | — | Disruptions and ports-static cleaning rules as built in `prep/build_sheet_disruptions.md` / `build_sheet_ports_static.md` | WAITING (rules approval meeting) | — | G |
| Q-F1-1 … Q-F1-9 | — | see below | WAITING | Saneha (Q-F1-7, Q-F1-9: group) | R / G |

## Open questions

### Q-F1-1: The split of `affectedports` does NOT equal the 490-row disruptions-with-ports table (R-F3 says it must). Which one is the event × port table?
Facts: split = 472 event × id pairs (+ 44 events with none = 516 rows). The 490-row table = 474 distinct pairs + 16 repeated rows (8 exact repeats; 8 spelling variants of one `portid`, e.g. port541 *Kao Hsiung* / *Kaohsiung*). Only in the split: 2 (HORMUZ-26 → chokepoint6; GAEMI-24 → port541). Only in the table: 4 pairs of event **1548473** (a second "Earthquake in Venezuela", 40 s before 1548377, **not in the 132-event table**). The table also fills `todate` for the open events (49 rows, 7 events differ in dates).
- **Option A** (as built): `disruption_ports_clean` = the split (516 rows); the 490 table is a check only. Consequence: chokepoint6 stays linked to HORMUZ-26; 1548473 is absent; no `distance_km`.
- **Option B**: use the 490 table, de-duplicated to 474 pairs. Consequence: adds `distance_km` and port names, but includes the orphan event 1548473 (4 rows that join to no event) and loses HORMUZ-26's only link.
- **Option C**: A, plus a left join of `distance_km` from the de-duplicated table (470 of 472 pairs get a distance).
- *Agent's suggestion (not applied):* A (or C if a visual needs distance). Report the mismatch in §d of the report.
- Status: WAITING

### Q-F1-2: 3 events list chokepoint ids, not ports, in `affectedports` (5 rows: RED SEA → chokepoint4, 1, 7; PANAMA → chokepoint2; HORMUZ-26 → chokepoint6). `n_affectedports` counts them as ports.
- **Option A** (as built): keep the rows, label them `id_kind = "chokepoint"`; 3.3 uses `n_affectedports` as published.
- **Option B**: 3.3's x-axis counts ports only (`id_kind = "port"`); the 3 OT events get 0.
- **Option C**: leave the 5 OT events out of 3.3 (they have no population or severity anyway).
- *Agent's suggestion (not applied):* A in the data, C in 3.3 (all 5 OT events have `affectedpopulation` NULL, so they cannot be placed on 3.3's y-axis anyway).
- Status: WAITING

### Q-F1-3: Ongoing events (R-F2): duration measured to which instant?
- **Option A** (as built): to 2026-11-27 00:00 → RED SEA TENSIONS 1,077.0 days, HORMUZ-26 271.0.
- **Option B**: to the end of the freeze day (2026-11-28 00:00) → 1,078.0 / 272.0.
- **Option C**: A, and for HORMUZ-26 use our own start 28 Feb 2026 (C-1) → 272.0.
- *Agent's suggestion (not applied):* A, with a footnote "open events measured to the freeze date".
- Status: WAITING

### Q-F1-4: R-F6 outlier flag: which events form the median / MAD?
- **Option A** (as built): all 132 events (ongoing at their freeze duration): median 5.5, MAD 4.5 → **13 flagged** (4 DR, 4 FL, FREDDY-23, 4 OT).
- **Option B**: closed events only (130) → 11 flagged among them; the 2 ongoing events not scored.
- **Option C**: per `type_group` (as R-A7 is per port-year) → 7 flagged (EQ has MAD 0 at duration 0; the fallback applies).
- *Agent's suggestion (not applied):* A; 3.2 is a distribution by type, so the flag is only a label for the long tail.
- Status: WAITING

### Q-F1-5: `affectedpopulation` is text with two different measures. How does 3.3 use it?
Facts: 49 rows "N million/thousand in Category 1 or higher" (cyclone wind exposure), 21 rows "N million (Source: GDACS)" (all other types), 62 NULL. D4 parses the number into `affectedpopulation_n` and keeps `population_basis`.
- **Option A** (as built): plot `affectedpopulation_n` for both, shape or colour by `population_basis`, note the difference.
- **Option B**: 3.3 shows cyclones only (49 points).
- **Option C**: no numeric parse; 3.3 shows reported / not reported only.
- *Agent's suggestion (not applied):* A.
- Status: WAITING

### Q-F1-6: Raw `year` is wrong for HORMUZ-26 (2019; `fromdate` is 1 Mar 2026). 
- **Option A** (as built): keep `year` as published; visuals use `from_year` (derived from `fromdate`). 1 row differs.
- **Option B**: A, and drop `year` from the output.
- *Agent's suggestion (not applied):* B.
- Status: WAITING

### Q-F1-7: Visual 2.1 ("each country's dependence on maritime imports and exports") cannot be built from the share fields as described.
Facts: `share_country_maritime_import/_export` are each **port's % of its country's** maritime imports/exports; per country they add up to 100 (180 countries, 99.96–100.05). Pakistan: Karachi 46.01 / 71.78, Muhammad Bin Qasim 53.57 / 28.14, Gwadar 0.42 / 0.08.
- **Option A**: redefine 2.1 as a port-level scatter (import share vs export share) for Pakistan and the region's ports: "how concentrated is each country's sea trade in one port".
- **Option B**: keep the country-level idea and find a country-level source (not in our data; needs a new download).
- **Option C**: drop 2.1 and give the slot to another visual.
- *Agent's suggestion (not applied):* A (data in hand, Pakistan story: two ports carry 99.6 % of imports).
- Status: WAITING (group: Member 2's visual)

### Q-F1-8: Which raw columns are dropped from the outputs? (As built: none dropped.)
- **Option A** (as built): keep all raw columns (39 / 18 / 29 fields).
- **Option B**: drop `htmlname`, `htmldescription`, `pageid`, `ObjectId`, `Shape__Area`, `Shape__Length`, `editdate`, `year` from disruptions; `pageid`, `countrynoaccents`, `ObjectId` from ports static.
- *Agent's suggestion (not applied):* B (none is used by a visual; `htmldescription` is the only place with the full country list, kept in the raw file).
- Status: WAITING

### Q-F1-9: Treemap 2.2: count ports by top-1 industry only, or by all three ranks?
- **Option A**: `industry_top1_label` only: 12 boxes, Mineral Products 1,126 of 2,071 (54 %), Not reported 698.
- **Option B**: all three ranks (a Pivot of the 3 label fields → 6,213 rows; a port counts once per rank).
- **Option C**: A, sized by `vessel_count_total` instead of a count of ports.
- *Agent's suggestion (not applied):* A or C; B needs a second output table.
- Status: WAITING (group: Member 2's visual)
