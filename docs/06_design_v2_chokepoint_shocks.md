# 06 · Design v2: Global Maritime Chokepoint Shocks and Pakistan Port Spillovers

Written 8 Dec 2026 (Lane F). This file adopts the design doc `chokepoint-shocks-pakistan-ports.md` (kept as given, in §6 below by reference) as the project's dashboard design, and records **what the data actually supports**, checked on the downloaded files. Where this file and the design doc disagree, this file shows the evidence. Status: **adopted by Saneha in chat; group confirmation (type G) pending** (decisions log row D-13).

## 1. What changes and what stays

| Area | Before (V1–V12, `phases/phase5_dashboard.md`) | Design v2 |
|---|---|---|
| Title / question | When Hormuz closed: which ports lost, which gained? | Global chokepoint shocks and Pakistan port spillovers |
| Member 1 | V1–V4 Hormuz shock | **Chokepoint Rerouting Monitor** (1.1–1.4) |
| Member 2 | V5–V8 winning and losing ports | **Port and Pakistan Exposure** (2.1–2.4) |
| Member 3 | V9–V12 Pakistan validation | **Commodity and Disruption Mechanics** (3.1–3.4) |
| Stakeholders | Port planners, OMCs, analysts | **Pakistani trade planners and marine underwriters** (plus the earlier list) |
| Cleaning already done (Phase 2) | — | **Kept.** chokepoints_clean, dim_date, dim_port, events, crisis phases, Brent, ports and Pakistan official all still feed v2 |

Member names are not yet assigned to the three v2 views (decision D-13b).

## 2. Datasets: v2 needs → what we have (checked 8 Dec 2026)

| # | Dataset | File | Rows | Used by | Status |
|---|---|---|---|---|---|
| 1 | PortWatch daily chokepoint transits (Hormuz, Bab el-Mandeb, Suez, Cape of Good Hope) | `data/raw/portwatch/chokepoints_daily_raw.csv` → `data/clean/chokepoints_clean.csv` | 11,552 clean | 1.1–1.4, 3.1 | ✅ already cleaned in Prep |
| 2 | PortWatch chokepoints database (28 chokepoints, locations) | `data/raw/portwatch/chokepoints_db_page_1.json` | 28 | 1.1 map | ✅ downloaded, not cleaned |
| 3 | PortWatch daily port calls (70 ports) | `data/raw/portwatch/ports_daily_raw.csv` | 202,160 | 2.3 | ✅ downloaded; Prep flow not built |
| 4 | PortWatch ports database (static) | `data/interim/ports_db.csv` | 2,071 | 2.1, 2.2, 2.3 | ✅ downloaded |
| 5 | PortWatch disruptions | `data/raw/portwatch/disruptions_raw.csv` | 132 | 3.2, 3.3 | ✅ **new, 8 Dec** |
| 6 | PortWatch disruptions-with-ports (one row per event × port) | `data/raw/portwatch/disruption_ports_raw.csv` | 490 | 3.2, 3.3 check | ✅ **new, 8 Dec** |
| 7 | PortWatch climate scenarios | `data/raw/portwatch/climate_scenarios_raw.csv` | 41,025 | 2.4 | ✅ **new, 8 Dec** |
| 8 | straits.live oil prices | `data/raw/straits_live/oil.csv` | 3,687 | 3.1 (WTI, recent only) | ✅ **new, 8 Dec** (snapshot) |
| 9 | straits.live headlines | `data/raw/straits_live/events.csv` | 52 | 3.4 (weak) | ✅ **new, 8 Dec** (snapshot) |
| 10 | FRED Brent daily | `data/raw/fred/` | 2,888 days after fill | 3.1 | ✅ downloaded; Prep flow built, not run |
| 11 | Our events table + crisis phases | `data/clean/events_typed.csv`, `crisis_phase_typed.csv` | 17 / 5 | 1.2, 3.1, 3.4 | ✅ cleaned |
| 12 | JMIC/UKMTO incidents (PDF) | `data/interim/jmic_ukmto/` | 213 | 3.4 (option) | ✅ extracted; Prep flow not built |
| 13 | Pakistan official (PBS, KPT, PQA) | `data/clean/official_clean.csv` | 1,623 | 2.3 tooltip / validation (optional in v2) | ✅ cleaned |

Downloads: `scripts/F01_download_new_sources.py` (resume-safe, `.meta.json` sidecar per file, refuses to run in the PortWatch Tuesday 16:00–19:00 PKT window). Profile: `scripts/F02_quick_profile.py` (read-only).

## 3. Corrections to the design doc (evidence from the files)

| # | Design doc says | The data shows | What we do |
|---|---|---|---|
| C-1 | Hormuz event id `eventc10000004`, began 28 Feb 2026 | Disruptions table: `eventid = 10000004`, name `HORMUZ-26`, `fromdate` **2026-03-01**, `todate` empty (ongoing), 1 affected port | Use `10000004`. Keep our own 28 Feb start (events table, two sources) and note that PortWatch dates the event 1 Mar |
| C-2 | "132 GDACS red-alert natural disasters plus geopolitical events" | 132 rows: TC 72, EQ 32, FL 14, **OT 5**, DR 4, WF 3, VO 2; alert RED 131, **ORANGE 1** | Say "131 red + 1 orange". The 5 OT rows are the geopolitical/other events (Red Sea, Panama, Baltimore bridge, US strike, Hormuz) |
| C-3 | Visual 3.2 by type EQ, TC, FL, OT | DR, WF, VO also exist (9 rows); **2 events have no `todate`** (Red Sea 2023, Hormuz 2026) | 3.2 groups DR/WF/VO as "Other natural"; open-ended events get a duration up to the freeze date and a flag `ongoing = TRUE` |
| C-4 | Disruptions link to Karachi and Gwadar | **No disruption lists a Pakistani port** (0 of 490 event × port rows) | Pakistan link comes from climate (2.4), ports static (2.1–2.3) and daily calls, not from disruptions. Say so in the report |
| C-5 | Gwadar in 2.3 and climate | Gwadar has **9 vessels in total** in the ports database and is **absent from the climate data** (Karachi and Muhammad Bin Qasim are there) | 2.3 keeps Gwadar as context (raw counts only, as decided in Q-E-23); 2.4 uses Karachi + Port Qasim |
| C-6 | `brent_basis` column in straits.live | There is **no `brent_basis` column**. There is `brent_symbol`: 6 futures contracts (BZU26 … BZG27, contract rolls) and **1,539 rows with no symbol** | Derive `brent_basis` ourselves: symbol present → "futures (contract)"; empty → "unlabelled". Never mix bases in one line without the label. FRED (spot, daily since 2019) stays the main Brent series |
| C-7 | `oil.csv` = historical prices | Starts **5 May 2026**; up to 24 snapshots a day (193 days) | Aggregate to a daily close; it covers only May–Dec 2026, so 3.1 uses FRED Brent for the full line and straits.live for WTI / recent check |
| C-8 | `events.csv` = war and diplomacy headlines | Only **52 headlines from 7–8 Dec 2026** (a rolling feed); no lat/lon | Too thin alone for 3.4. 3.4 uses our 17-event table (and optionally the 213 JMIC incidents); the straits.live file is the de-duplication demo (several headlines → one incident) |
| C-9 | `transits_provisional` field | **Not in** the daily chokepoint file we downloaded (fields: date, counts, capacities only) | Use our freeze date (27 Nov) and the rule "last 7 days before freeze = provisional" if we want the flag; do not cite a field that does not exist |
| C-10 | October averages from "an independent maritime tracker" | — | Recompute every number from our own PortWatch file before using it (copying rule) |

## 4. Cleaning (Task 4) for the new datasets: proposed rules, nothing applied

| Rule | Dataset | Problem (count) | Proposed treatment in Prep |
|---|---|---|---|
| R-F1 | disruptions | Dates in epoch ms (`fromdate`, `todate`) | Convert to date; keep time |
| R-F2 | disruptions | `todate` missing (2) | `ongoing = TRUE`; duration to freeze date 2026-11-27 |
| R-F3 | disruptions | `affectedports` holds several ids separated by `; ` (88 events, 1–37 ports each); 44 events have none | Split to one row per port (Prep Split + Pivot) → must equal 490-row `disruptions_with_ports`; events with no port kept with port = NULL |
| R-F4 | disruptions | `severitytext` empty (21), `affectedpopulation` empty (62), `country` empty (4) | Keep NULL, show "not reported" in 3.3; no imputation |
| R-F5 | disruptions | Event types DR/WF/VO (9) not in the design's 4 groups | Group to "Other natural"; OT = "Geopolitical / other" |
| R-F6 | disruptions | Duration outliers (max 520 days, median 5) | Flag `duration_outlier` (robust z, as R-A7); keep |
| R-F7 | climate | Long format: 4 scenarios × 2 measures × 7 hazards | Filter to our ports, pivot measure → columns (`damage_usd`, `downtime_days`) |
| R-F8 | climate | Mixed units (USD per year, Days per year) in one `value` column | Split by `unit` before any sum; damage to USD million |
| R-F9 | climate | Hazards missing for some ports (6–52 rows per port) | Missing hazard = not modelled (NULL), not 0; "All hazards total" used for 2.4 |
| R-F10 | ports static | `industry_top1/2/3` empty for 698 ports | Keep; treemap counts "not reported" separately |
| R-F11 | straits.live oil | Up to 24 snapshots/day; 1,539 rows without symbol; contract rolls | Daily close = last snapshot per UTC day; derive `brent_basis` (C-6) |
| R-F12 | straits.live events | One headline per row; same incident repeated (for example 5 headlines on the 7 Dec tanker fire) | Cluster by date + keywords into `incident_group`; plot groups, not headlines |

## 5. Next steps (fast plan)
1. Group confirms D-13 (adopt v2) and assigns members to the three views.
2. Build sheets + Prep flows for disruptions, climate, ports static, straits.live (agents write flows, humans run and screenshot).
3. Finish the already-planned flows (ports, Brent, incidents) and the merge.
4. EDA and dashboard build start on the Python references in parallel.

## 6. Source
The design doc as received on 8 Dec 2026, copied unchanged to `docs/design_v2_source.md`.
