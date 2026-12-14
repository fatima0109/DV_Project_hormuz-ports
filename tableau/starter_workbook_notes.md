# Starter workbook `tableau/hormuz_v2_starter.twb`

Written 8 Dec 2026 by `scripts/T01_write_starter_twb.py` from `docs/phases/phase5_dashboard_v2.md`.
**Status: opens in Tableau 2026.2 (8 Dec). Checked on screen: DS-A relationships page (11,552 rows) and a map test on 1.1. Other sources, calcs and sets not yet checked on screen.** A working copy was saved as `tableau/hormuz_v2.twb`.

## Before anyone builds on it

Regenerated 8 Dec 2026 after the Phase 3 merge: it now uses `chokepoint_day`, `port_day_master` and `validation_v12` (no stand-ins), and every calculated field's references resolve. To regenerate:

```powershell
.venv\Scripts\python.exe scripts\T01_write_starter_twb.py
```

- Re-running replaces the whole file. If Tableau has saved it since, the script stops unless you add `--force` (member work would be lost).
- Save your own copy under another name (for example `hormuz_v2.twb`) before building.
- Paths point to `D:\DV_Project_hormuz-ports-main\data\clean\`. On another laptop, re-run the script there (it uses its own folder; needs `.venv` with `tableauhyperapi`).

## What is inside

| Data source | Tables (file in `data/clean/`) | Relationships | Calcs |
|---|---|---|---|
| DS-A Chokepoints & oil | chokepoint_day, chokepoints_db (`tableau/chokepoints_db.hyper`, made by the script from the raw JSON), events_typed, incidents_clean, oil_sl (`oil_daily_clean`) | choke_id = portid (many-to-one); date = event_date; date = incident_date; date = day_utc (all many-to-many) | 30 |
| DS-B Ports & Pakistan | ports_static (`ports_static_clean`) left join dim_port_typed, climate (`climate_all_ports_clean`), port_day_master | portid = portid; portid = port_id (both one-to-many) | 20 |
| DS-C Disruptions | disruptions_clean, disruption_ports_clean | eventid = eventid (one-to-many) | 13 |
| Headlines (optional) | straits_headlines_grouped (3.4 inset only) | none | 0 |
| Validation V12 | validation_v12 (no v2 sheet uses it) | none | 0 |

Also: all 14 parameters; sets `[Study Countries]` (fixed list of the 27 ISO3 codes) and `[Compared Ports]` (the 8 default ports); 12 empty worksheets named `1.1 …` to `3.4 …`; 3 empty dashboards `D1`, `D2`, `D3` at fixed 1600 × 900.

## Where it differs from the spec

The spec names the raw files; the workbook uses the cleaned `.hyper` files, so:

| Spec | Workbook |
|---|---|
| oil `timestamp_iso` | `close_ts_utc`; `[SL Day]` = `day_utc` (one row per day), used directly in the relationship |
| climate `measure` / `value` | wide columns `damage_usd_m` (already USD million) and `downtime_days` |
| `disruption_ports.portname` | `port_name` |
| disruption_ports, 490 rows | `disruption_ports_clean`, 516 rows |
| headlines `events.csv` | `straits_headlines_grouped` |
| `[Incident Week]` = `DATETRUNC(...)` | wrapped in `DATE()` so it can set `p_focus_date` |
| `[Duration Days]` freeze `#2026-11-27#` | `#2026-11-27 00:00:00#` (same type as `[To Date]`) |

Repeated column names carry the table name, for example `brent_usd (oil_sl)`, `lat (incidents_clean)`, `port_id (port_day_master)`. Plain `[port_id]`, `[zone]`, `[context_only]` come from `dim_port_typed`. In DS-C the Prep column `ongoing` is captioned `ongoing (Prep)`; use the calc `[Ongoing]`.

## Not expressed in the file

- Charts, filters, tooltips, titles/subtitles beyond the sheet name, footnotes, annotations, reference lines.
- Dashboard layouts, navigation buttons and actions A1, A3–A7, A9, X1, X1b, X3.
- The `zone ▸ country ▸ portname` hierarchy and the "Other industries" group (member design work).
- "Any of top 3" still falls back to Top 1.

## Manual steps

### Everyone, once (one person, then share)
1. Open the workbook. On each data source's Data Source page check there are no errors and the row counts: chokepoint days 11,552; ports_static 2,071 (the join must not add rows).
2. Click each relationship and compare it with the table above and spec §1.
3. Check dates are Date type and run the spec's test sheet: `[Base Avg]`, `[Post Avg]` by `choke_name` (Hormuz 85.5 → 6.0).
4. Extract each data source if wanted, then save under a new name.

### Member 1 (View 1, DS-A): spec §8 "Member 1"
1. Build 1.1–1.4 on the empty sheets. On 1.1, exclude the `Null` value of `choke_name` (chokepoints outside our four show as one extra point).
2. 1.2: set `[MA Transits]` to compute using `date`; add the `p_focus_date` reference line and the event lines.
3. 1.3: `[Share of 4 Corridors]` computes using `choke_name`; Percent of Total using Measure Names.
4. D1: tiled layout (§6), actions A1, A3, X1, navigation buttons, `crisis_phase` filter applied to all DS-A sheets (X3), KPI text, footnotes.

### Member 2 (View 2, DS-B): spec §8 "Member 2"
1. Both sets already exist; check them (do not recreate).
2. Create the hierarchy `zone ▸ country ▸ portname` and the "Other industries" group.
3. Build 2.1–2.4. For 2.4 use `portid` and `portname` from ports_static, not the `(climate)` ones.
4. D2: layout, actions A4, A5, A6 (target set `[Compared Ports]`), navigation, footnotes.

### Member 3 (View 3, DS-A and DS-C): spec §8 "Member 3"
1. Build 3.1 and 3.4 (DS-A) and 3.2, 3.3 (DS-C).
2. 3.1 phase bands: annotate the spans (dates in `data/clean/crisis_phase_typed.hyper`) or add a `crisis_phase` strip; annotate the Brent peak.
3. 3.3 tooltip: make the viz-in-tooltip sheet listing `port_name`.
4. D3: layout, actions A7, A9, check X1 from D1, navigation, footnotes.

## If something fails on open

| Symptom | What to do |
|---|---|
| Workbook does not load (XML or "unknown element" error) | Keep the error text; the generator needs fixing. |
| A data source cannot connect | Check the `.hyper` path; Edit Connection, or re-run the script. |
| A calc has a red `!` | Open it, re-pick the field, save; report it so the script is corrected. |
| Relationships missing or "invalid" | Recreate them from the table above (a few clicks); parameters and calcs stay. |
| `[SL Timestamp]` is null | `DATEPARSE` did not apply; extract DS-A, or replace with `DATETIME([day_utc])` (data is one row per day). |
