# 02 · Data Sources: what, where, how, and what we actually found

> **Updated after Phase 1 (CP1 complete, Sat 5 Dec 2026).** Each source's "Phase 1 result" row states what was really downloaded. Where the original plan was wrong, the correction is marked **⚠ Corrected**.

Six sources: PortWatch ports, PortWatch chokepoints, the PortWatch ports database, FRED Brent, JMIC incident reports (replacing "IMO"), Pakistan official statistics, plus an events table we built.

> **Rules:** every raw file has a sidecar `<file>.meta.json` (`source, url, download_utc, http_status, rows, sha256, notes`). **`data/raw/` has been read-only since CP1 (5 Dec).** **Freeze date = 2026-11-27 for all sources** (D-09, group-confirmed): later rows are kept in raw and cut in Phase 2.

---

## S-A · IMF PortWatch: Daily Port Activity (core dataset)

| Item | Detail |
|---|---|
| What | Daily port calls per port by vessel type, plus estimated import/export volumes (metric tonnes), from satellite AIS |
| Portal | https://portwatch.imf.org → Datasets → "Daily Port Activity Data and Trade Estimates" |
| API | **⚠ Corrected:** the service is **`Daily_Ports_Data`** (the old name `Daily_Trade_Data` returns error 499). `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Ports_Data/FeatureServer/0/query` |
| Query pattern | `?where=portid='port543'&outFields=*&orderByFields=date&resultOffset=0&resultRecordCount=1000&f=json`, paging with `resultOffset` |
| Fields (verified CP1-A1) | 30 fields: `date, year, month, day, portid, portname, country, ISO3, portcalls_container, portcalls_dry_bulk, portcalls_general_cargo, portcalls_roro, portcalls_tanker, portcalls_cargo, portcalls, import_container … import, export_container … export, ObjectId` |
| Coverage | **⚠ Corrected:** 2,071 ports (not ~1,650); 2019-01-01 → 2026-11-27 = 2,888 days |
| **Phase 1 result** | **70 ports × 2,888 days = 202,160 rows** in `data/raw/portwatch/ports_daily_raw.csv`. No missing days, no duplicate keys, no failures |
| Grain | one row = one port × one day; **every port has a row for every day** |
| Known issues (found) | (1) **Zeros are explicit rows**, never NULL: there are no missing rows, so "missing row = ?" (D-07) became "**zero = 0 calls**" (Q-A-1), with the D-06a day rule flagging suspicious zeros. (2) `portcalls` = sum of the 5 type columns ✅. (3) Import/export totals differ from their type sums by up to 4 units (rounding; kept as reported, Q-A-3). (4) **September 2026 zero-runs**: Yanbu (89% of days zero), Rabigh (97%), Mina Al Ahmadi (100%) and 6 other Gulf ports. Real or AIS effect? → CP2. (5) AIS spoofing/jamming in the Gulf in 2026 → possible undercounts (D-06a) |
| Owner | S2 Fatima / Lane A |

## S-A2 · IMF PortWatch: Daily Chokepoint Transits

| Item | Detail |
|---|---|
| API | `…/Daily_Chokepoints_Data/FeatureServer/0/query` (name verified CP1-A1) |
| Fields | 21: `date, year, month, day, portid, portname, n_container, n_dry_bulk, n_general_cargo, n_roro, n_tanker, n_cargo, n_total, capacity_* (6), capacity, ObjectId` |
| IDs (verified) | **chokepoint6** Strait of Hormuz (26.2969 N, 56.8598 E) · **chokepoint4** Bab el-Mandeb · **chokepoint1** Suez Canal · **chokepoint7** Cape of Good Hope |
| **Phase 1 result** | 4 × 2,890 = 11,560 raw rows; 8 rows after 27 Nov to be cut → **11,552** |
| Known issues | Hormuz zeros on 15 days; `n_total` = sum of types ✅; capacity totals differ by up to 4 units (kept). **All Hormuz days from 28 Feb 2026 (273 days) get `low_confidence = true`** (Q-A-2); in the dashboard this is shown as a footnote on V1, not by fading the line |
| Owner | S1 Saneha / Lane A |

## S-A3 · IMF PortWatch: Ports database (metadata)

| Item | Detail |
|---|---|
| API | `…/PortWatch_ports_database/FeatureServer/0/query` (verified) |
| **Phase 1 result** | 2,071 ports, 28 chokepoints → `data/interim/ports_db.csv`; selection → **`data/clean/dim_port.csv`, 70 rows** (sha256 `2d69a302…`), reproducible with `scripts/E00_run_all.py` |
| Owner | S2 Fatima / Lane E |

---

## S-B · FRED: Brent crude, daily spot price

| Item | Detail |
|---|---|
| Series | `DCOILBRENTEU` (daily, USD/barrel, source EIA); `MCOILBRENTEU` (monthly) as a cross-check only |
| Download | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU` |
| **Phase 1 result** | Daily: 10,315 rows (1987-05-20 → 2026-12-01). Monthly: 475 rows. In our window (2019-01-01 → 2026-11-27): 2,064 weekday rows = 2,006 prices + 58 missing. Max 138.21 (2026-04-07), min 9.12 (2020-04-21) |
| Known issues (found) | **⚠ Corrected: missing values are blank cells, not `"."`** (58 in the window, 1,173 in the full file; no `"."` anywhere). **Max gap = 5 calendar days → K = 7** for the fill-in join. **2019-01-01 is blank**, so keep the 2018-12-28 price until *after* the fill-in join. 2 rows after the freeze (30 Nov, 1 Dec) to be cut. The 2026 spike is real (keep). Monthly Brent is computed from the daily series cut at the freeze |
| Owner | S1 Saneha / Lane B |

---

## S-C · JMIC Advisory Notes (via UKMTO): confirmed incidents *(replaces "IMO")*

| Item | Detail |
|---|---|
| What | "Update NNN to JMIC Advisory Note 001-26" PDFs with incident tables (Date, Vessel, Vessel Type, Event Type, Location, Narrative) plus running totals ("Operational Indicators") |
| **⚠ Corrected: how to get them** | **ukmto.org and londonpandi.com block scripts (HTTP 403, Cloudflare); mscio.eu partly.** PDFs were **downloaded by a person in a normal browser** into Downloads, then copied into `data/raw/jmic_ukmto/` by the agent. Index: 102 updates (1–118), from mscio.eu + search results + the saved UKMTO listing |
| **⚠ Corrected: which documents** | **Update 080** contains the **full list 28 Feb → 3 Aug** (86 rows). From 9 Aug the full list moved to "JMIC Monthly Statistics", which **has no locations**, so it's usable for count cross-checks only. Incident rows after 3 Aug come from the **"since last report" tables in Updates 081–118** (118 only for incidents ≤ 27 Nov) |
| **Phase 1 result** | 37 of 39 PDFs (084 and 088 missing; running totals show **0 incidents lost** there) → **215 incident rows, 214 up to the freeze** → `data/interim/jmic_ukmto/incidents_extracted_raw.csv` + `indicators_raw.csv`. 20 monthly-statistics PDFs (Oct 2024 – Apr 2026) kept for cross-checks |
| De-dup | Proposed key **K3 = UKMTO reference + vessel name** → 213 groups; catches the AZINI repeat; doesn't wrongly merge SAFESEA VISHNU/ZEFYROS (K1 did). Possible duplicates for manual review: 097/098, 113/116 |
| Validation | IMO: **121 attacks up to 27 Oct** (Strait, Gulf, Gulf of Oman; includes US blockade enforcement), confirmed from the saved Seatrade article. Ours at 27 Oct: 136 incidents in that area, 97 of them Attack/Hijack; JMIC's own total 156. **The gap is reported, not forced** (definitions differ) |
| Known issues (found) | Our rows exceed JMIC's total by 12 (6 explained; Update 080's list has 6 more rows than its stated total); 5 rows JMIC appears not to count (kept + flagged, Q-C-10); split rows across pages; "NSTR"/"NIL" rows; 094 (3 rows vs "NIL") and 095 (8 vs 7) mismatches; free-text locations; colour-coded types in monthly reports |
| Owner | S1 Saneha / Lane C |

---

## S-D · Pakistan official statistics (validation set)

| Item | Detail |
|---|---|
| **⚠ Corrected: key finding** | **No official monthly vessel-call series exists** for Karachi or Port Qasim. **V12 therefore compares AIS calls with official *period totals*** (fiscal years, Jul–Mar, Oct–Mar, the occasional month quoted in press), summed over the same dates |
| **Phase 1 result** | `data/raw/pakistan_official/official_monthly_raw.csv`: **1,589 rows exactly as written**: 574 PBS petroleum rows (41 monthly files; Aug–Nov 2024 and May 2025 missing), KPT/PQA official figures, 28 press rows. **KPT monthly cargo + TEU for 9 months** from official newsletters (the online query tool never worked) |
| Notable figures | KPT FY 2025-26: 2,115 calls (5 ship types); KPT 2,182 vessels Mar 2025 – Mar 2026; KPT ship movements 1,045 (Oct 2025 – Mar 2026) vs 994 (INP-WealthPk citing KPT); PQA 1,161 vessels Jul–Mar FY26 vs 1,176; PQA cargo 36.548 m tonnes Jul–Mar FY26. April 2026 record 111,300 TEU: **press only, not an event** |
| Known issues (found) | 6 failed checks: missing PBS months, 2 PBS revisions, PQA ship-count inconsistency, KPT Dec 2025 dry cargo, KPT FY 2023-24 ship types (1,751 vs 1,767). Units "tons" (press) vs "tonnes". Pending for Phase 2: Q-D-8 (+70 rows), Q-D-10 (−36), Q-D-14 (−218), processed layer only |
| Owner | S3 Munazza / Lane D |

---

## S-E · Events table and port classification (we built these)

| Item | Detail |
|---|---|
| Events | **17 events** (10 high, 7 medium confidence) in `data/raw/events/events_final.csv`, dated in **Gulf Standard Time (UTC+4)**. Two independent sources each; Wikipedia only to find sources |
| Crisis phases | `crisis_phase.csv`: **Pre-war** (< 28 Feb) · **Shock** 28 Feb–12 Apr (44 days) · **Blockade** 13 Apr–17 Jun (66) · **MoU window** 18 Jun–14 Jul (27) · **Renewed conflict** 15 Jul–27 Nov (136). Every boundary is a high-confidence event (E01, E08, E16, E20) |
| Port classification | Zones by **geography (lat/lon boxes)**, not country (see `03_…md` §3). Cutoff: ≥ 1 call/day in 2024, **computed with D-06b outlier days excluded** (removed port105). 55 ports pass + **2 context-only** (Bandar Abbas, Gwadar: raw counts only, no % change or ranking) + **13 controls** chosen on prior reasons only |
| Owner | S2 Fatima (ports), S1 Saneha (events) / Lane E |

---

## S-F · Design v2 additions (downloaded 8 Dec 2026, Lane F)

Added for the design in `06_design_v2_chokepoint_shocks.md`. Script `scripts/F01_download_new_sources.py`; profile `scripts/F02_quick_profile.py`. Corrections to the design doc and proposed cleaning rules R-F1…R-F12 are in `06_…md` §3–§4.

| Item | Detail |
|---|---|
| PortWatch disruptions | `portwatch_disruptions_database` → `data/raw/portwatch/disruptions_raw.csv`, **132 events** (TC 72, EQ 32, FL 14, OT 5, DR 4, WF 3, VO 2; 131 RED, 1 ORANGE), 2018-10-21 → 2026-08-14. `affectedports` holds 1–37 ids separated by `; `. Hormuz = `10000004` "HORMUZ-26", from 2026-03-01, no end date. No Pakistani port is listed |
| PortWatch disruptions with ports | `disruptions_with_ports` → `disruption_ports_raw.csv`, **490 rows** (88 events × 284 ports), with `distance_km` |
| PortWatch climate scenarios | `climate_scenarios_climate_risk` → `climate_scenarios_raw.csv`, **41,025 rows**, 1,332 ports, long format: scenario (Present, RCP2.6, RCP4.5, RCP8.5) × measure (asset damage, USD/yr; downtime, days/yr) × 7 hazards. Karachi and Port Qasim present; **Gwadar absent** |
| straits.live oil | `data/raw/straits_live/oil.csv`, 3,687 snapshots (up to 24/day), **5 May → 8 Dec 2026**, Brent + WTI; `brent_symbol` = futures contract or empty (1,539). No `brent_basis` column |
| straits.live events | `data/raw/straits_live/events.csv`, **52 headlines, 7–8 Dec 2026 only** (rolling feed), no coordinates |
| Ports database (static) | Already downloaded by Lane E: `data/interim/ports_db.csv`, 2,071 ports with `industry_top1/2/3` (698 empty) and `share_country_maritime_import/export` |
| Owner | Lane F (agent); human owners per D-13b |

---

## Attribute count (Task 2: "8–10 meaningful attributes")
The merged daily table alone has date, port, country, zone, lat, lon, 5 ship-type call counts, total calls, import tonnes, export tonnes, Brent price, daily incident count, distance to Hormuz, crisis phase, plus derived fields: **20+ meaningful attributes**.
