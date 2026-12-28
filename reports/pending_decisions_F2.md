# Pending decisions · Lane F2 (climate, straits.live)

Not written to `docs/05_decisions_log.md` (another session owns it). Evidence: `reports/checkpoints/CP2-F2-buildsheet.html`. Reviewer: Saneha (type R). Rows below are **proposed log rows**, to be copied into the decisions log once answered.

## Open questions (all WAITING)

| ID | Question | Options (consequence) | Agent's suggestion (not applied) |
|---|---|---|---|
| Q-F2-1 | Climate scope for 2.4 | A: our 63 ports only (1,352 rows; delete C6–C7f + 2 outputs) · B: also all 1,332 ports with `in_study` (26,954 rows) for a regional/world comparison · C: all ports only | B |
| Q-F2-2 | Port names in climate output | A: keep PortWatch `portname` (`Bamdar-E Shahid Reajie`, `Muhamamad Bin Qasim`) · B: bring `port_name_std` (+ `zone`) from `dim_port_typed` (63 ports) | B |
| Q-F2-3 | Output names in data/clean | A: `climate_ports_clean`, `climate_all_ports_clean`, `oil_daily_clean`, `straits_headlines_grouped`, `straits_incident_groups` · B: other names | A |
| Q-F2-4 | Oil after the 27 Nov freeze (9 closes, 29 Nov–8 Dec) | A: keep 193 days with `after_freeze` flag · B: cut at 27 Nov (184 days) like D-09 · C: cut oil and headlines (headline file empty) | A (B if one rule for all) |
| Q-F2-5 | Roll flicker in the daily close (26 Nov closes on one BZG27 snapshot 91.67 vs ~96 BZF27; 27 Aug on one early BZX26) | A: keep last snapshot, annotate · B: last snapshot of the day's most frequent symbol (changes 4 closes: 26 Nov, 27 Aug, 28 Aug, 30 Nov) · C: drop the 2 flicker days | A |
| Q-F2-6 | Headline grouping key | A: UTC date + keyword class (11 groups; mine and LNG stories split at midnight UTC) · B: class only (7 groups) · C: A + reviewer pass on the 8 multi-match titles | A as worded in R-F12; B reads better in 3.4 |
| Q-F2-7 | Empty event fields (`lat`, `lng` empty in 52/52; `description` empty in 43) | A: keep all · B: remove `lat`, `lng` | B |

## Proposed rule confirmations (log rows once approved)

| ID | Date | Decision (proposed) | Approver | Type |
|---|---|---|---|---|
| R-F7 | (pending) | Climate filtered to our ports by inner join `portid = port_id` (63 of 70 present; 7 absent incl. Gwadar, Khalifa Port, Hamad Port, Shuaiba, Das Island, Basrah Oil Terminal, Hazira); measure pivoted to `damage_usd_m`, `downtime_days` via Aggregate MAX | Saneha | R |
| R-F8 | (pending) | Each unit in its own column (measure ↔ unit 1:1 checked: 22,318 / 18,707); damage ÷ 1,000,000 → USD million per year | Saneha | R |
| R-F9 | (pending) | Missing hazard = NULL (damage NULL 200, downtime NULL 492 of 1,352); `All hazards total` used for 2.4 (equals sum of hazards in 252/252 cases) | Saneha | R |
| R-F11 | (pending) | Daily close = last snapshot per UTC day from the ISO text (193 days); `brent_basis`/`wti_basis` from symbol (116 futures, 77 unlabelled); `brent_roll` (7) / `wti_roll` (4) flags; gap to FRED reported, not used to adjust (142 days to freeze: mean −5.23 USD, mean abs 6.16, corr 0.927) | Saneha | R |
| R-F12 | (pending) | Headlines classed by ordered keyword rule on the title; `incident_group` = UTC date + class (11 groups) | Saneha | R |

## Operational note (not a data decision)

The two flows use a **synthetic skeleton** (no Prep-saved skeleton exists for these files). If Prep shows 0 fields or refuses an Input, save `prep/skeleton_climate.tfl` / `prep/skeleton_straits.tfl` in Prep (Inputs + Outputs only, `timestamp_iso` and `occurred_at_iso` as String, Use all data, output paths as in the build sheets) and re-run `scripts/F21_write_flows_F2.py`; it picks up a saved skeleton automatically.
