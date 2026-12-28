# Task 3 · Problem formulation: data abstraction, task abstraction, stakeholders, complexity

Draft written 8 Dec 2026 (Lane S) for the report. Design v2: *Global maritime chokepoint shocks and Pakistan port spillovers* (`docs/06_design_v2_chokepoint_shocks.md`). All counts were read from our files on 8 Dec 2026 (Python, read-only); they describe the downloaded data, frozen at **27 Nov 2026** for daily series. Framework: Munzner, *Visualization Analysis and Design* (what–why–how). Status: draft for the group to edit; open points are in `reports/pending_decisions_S.md`.

## 1. Problem statement (for the report's opening)

From 28 February 2026 attacks on shipping closed the Strait of Hormuz to most traffic. Daily transits through the strait fell from a 2025 average of 85.5 to 6.0 after the shock (−93%, PortWatch, our computation). Pakistan imports most of its fuel by sea and handles almost all of its sea trade at two ports, Karachi and Port Qasim. Our dashboard asks: **how did the shock move traffic between the world's main chokepoints, how did it pass into oil prices, and how exposed are Pakistan's ports, both to this shock and to recurring disruptions and climate hazards?** The users are Pakistani trade planners and marine underwriters.

## 2. Data abstraction (What)

Munzner dataset types: **table** (items × attributes), **geometry/spatial** (positions), **network**, **field**. All our data are tables; several carry spatial positions (lat/lon), so the map uses them as a spatial field of points. Attribute types: **C** categorical (nominal), **O** ordered/ordinal, **Q** quantitative (ratio or interval), **T** temporal (ordered, quantitative interval), **S** spatial (geographic position), **K** key (identifier).

| # | Dataset (file) | Source · URL | Size on disk | Rows × cols | Grain (one row =) | Key attributes and Munzner types | Dataset type |
|---|---|---|---|---|---|---|---|
| 1 | Daily chokepoint transits (`data/raw/portwatch/chokepoints_daily_raw.csv` → `data/clean/chokepoints_clean.csv`) | IMF PortWatch, Daily_Chokepoints_Data · `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query` | 1.40 MB raw | 11,560 × 21 raw → 11,552 × 19 clean | chokepoint × day (4 × 2,888 days, 1 Jan 2019 – 27 Nov 2026) | K: `choke_id`; C: `choke_name`; T: `date`; Q: `n_total`, `n_tanker`, `n_cargo`, `n_container`, `n_dry_bulk`, `n_general_cargo`, `n_roro`, `capacity*` (7); C (boolean flags): `low_confidence`, `outlier_flag` | Table (time series, multi-key) |
| 2 | Chokepoints database (`data/raw/portwatch/chokepoints_db_page_1.json`) | IMF PortWatch, PortWatch_chokepoints_database · `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/PortWatch_chokepoints_database/FeatureServer/0/query` | 22.9 KB | 28 × 23 | chokepoint | K: `portid`; C: `portname`, `industry_top1–3`; S: `lat`, `lon`; Q: `vessel_count_*` (6) | Table with spatial points |
| 3 | Daily port calls (`data/raw/portwatch/ports_daily_raw.csv`) → merged `port_day_master` | IMF PortWatch, Daily_Ports_Data · `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Ports_Data/FeatureServer/0/query` | 25.6 MB | 202,160 × 30 (raw) → 202,160 × 50 (merged) | port × day (70 × 2,888) | K: `portid`; C: `portname`, `country`, `ISO3`, `zone` (O by distance), `control_group`, `context_only`; T: `date`; Q: `portcalls`, `portcalls_*` (6), `import*`, `export*` (14, metric tonnes); C flags: `low_confidence`, `zero_run`, `outlier_flag` | Table (time series, multi-key) |
| 4 | Ports database, static (`data/interim/ports_db.csv`) | IMF PortWatch, PortWatch_ports_database · `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/PortWatch_ports_database/FeatureServer/0/query` | 461.7 KB | 2,071 × 23 | port | K: `portid`; C: `portname`, `country`, `ISO3`, `continent` (5), `industry_top1/2/3` (11–13 HS groups; O by rank 1–3); S: `lat`, `lon`; Q: `vessel_count_total` + 5 classes, `share_country_maritime_import`, `share_country_maritime_export` (%, sum to 100 per country) | Table with spatial points |
| 5 | Our port selection (`data/clean/dim_port_typed.csv`) | Built by us from #4 (Phase 1, reproducible script) | 7.2 KB | 70 × 13 | study port | K: `port_id`; C: `zone` (Z1–Z6, O), `country`; C flags: `inside_hormuz`, `control_group` (13), `context_only` (2); Q: `dist_hormuz_km`; S: `lat`, `lon` | Table (dimension) |
| 6 | Disruptions (`data/raw/portwatch/disruptions_raw.csv`) | IMF PortWatch, portwatch_disruptions_database (GDACS alerts + other events) · `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/portwatch_disruptions_database/FeatureServer/0/query` | 49.4 KB | 132 × 21 | disruption event (2018–2026) | K: `eventid`; C: `eventtype` (7: TC 72, EQ 32, FL 14, OT 5, DR 4, WF 3, VO 2), `alertlevel` (O: RED 131, ORANGE 1), `country`, `eventname`; T: `fromdate`, `todate` (epoch ms), `year`; Q: `n_affectedports` (0–37); Q stored as text: `affectedpopulation`; C (multi-valued list): `affectedports`; S: `lat`, `long` | Table (events) with spatial points; source also holds polygon geometry (`Shape__Area`, `Shape__Length`), not used |
| 7 | Disruptions with ports (`data/raw/portwatch/disruption_ports_raw.csv`) | IMF PortWatch, disruptions_with_ports · `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/disruptions_with_ports/FeatureServer/0/query` | 59.2 KB | 490 × 11 | event × affected port | K: `eventid` + `portid`; C: `portname`, `country`; Q: `distance_km`; T: `fromdate`, `todate`; S: `lat`, `long` | Table (link table: an event–port bipartite **network** stored as an edge list) |
| 8 | Climate scenarios (`data/raw/portwatch/climate_scenarios_raw.csv`) | IMF PortWatch, climate_scenarios_climate_risk · `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/climate_scenarios_climate_risk/FeatureServer/0/query` | 5.75 MB | 41,025 × 12 | port × scenario × measure × hazard (long) | K: `portid`; C: `hazard` (7), `measure` (2), `unit` (2); O: `scenario` (Present < RCP2.6 < RCP4.5 < RCP8.5); Q: `value` (USD per year **or** days per year, depending on `unit`); S: `lat`, `lon` | Table (long / multidimensional) |
| 9 | Brent spot price (`data/raw/fred/DCOILBRENTEU.csv`) | FRED, series DCOILBRENTEU · `https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU` | 170.7 KB | 10,315 × 2 (2,888 days used after calendar fill) | trading day | T: `observation_date`; Q: `DCOILBRENTEU` (USD/bbl; 1,173 empty rows = non-trading days over 1987–2026) | Table (time series) |
| 10 | straits.live oil prices (`data/raw/straits_live/oil.csv`) | straits.live · `https://straits.live/data/oil.csv` | 183.0 KB | 3,687 × 5 | price snapshot (up to 24/day, 5 May – 8 Dec 2026, 193 days) | T: `timestamp_iso`; Q: `brent_usd`, `wti_usd`; C: `brent_symbol` (6 contracts, 1,539 empty), `wti_symbol` (5) | Table (time series) |
| 11 | straits.live headlines (`data/raw/straits_live/events.csv`) | straits.live · `https://straits.live/data/events.csv` | 22.9 KB | 52 × 9 | news headline (7–8 Dec 2026) | T: `occurred_at_iso`; C: `type` (4), `source_name`; O: `severity` (low/medium/high); text: `title`, `description`; S: `lat`, `lng` (empty in all 52) | Table (text events) |
| 12 | Shipping incidents (`data/interim/jmic_ukmto/p2_reference/incidents_typed.csv` → `incidents_clean`) | JMIC Advisory Notes via UKMTO (PDF tables, extracted by us; index of 102 updates from ukmto.org and mscio.eu) | 118.6 KB | 213 × 32 | incident at sea (1 Mar – 26 Nov 2026) | K: `row_id`; T: `incident_date`; C: `event_type_cat` (6), `vessel_type_cat` (7), `incident_zone` (7), `vessel_name`; O: `coord_precision` (position > zone > none); S: `lat`, `lon`; text: `narrative_text` | Table (events) |
| 13 | Crisis events (`data/clean/events_typed.csv`) | Built by us; every row has two sources (`source_url_1`, `source_url_2`) | 8.2 KB | 17 × 17 | dated political/military/shipping event | K: `event_id`; T: `event_date`; C: `type` (4), `crisis_phase` (O, 4 phases used); O: `confidence` | Table (events) |
| 14 | Crisis phases (`data/clean/crisis_phase_typed.csv`) | Built by us from #13 | 0.3 KB | 5 × 6 | phase | O: `phase` (Pre-war → Shock → Blockade → MoU window → Renewed conflict); T: `start_date`, `end_date`; Q: `days` | Table (interval list) |
| 15 | Pakistan official port statistics (`data/clean/official_clean.csv`) | PBS (644 rows), PQA (479), KPT (416), MoMA (56) + press (28) | 912.1 KB | 1,623 × 29 | reported figure (port or country × metric × period) | K: `row_key`; C: `entity`, `metric` (212), `source_class`; O: `period_type`, `source_rank`; T: `period_start`, `period_end`; Q: `value_std` | Table (optional in v2: validation and tooltips) |
| 16 | Calendar (`data/clean/dim_date.csv`) | Built by us | 147.3 KB | 2,888 × 8 | day | T: `date`; O: `year`, `month`, `year_month`, `weekday_name`; C: `is_weekend` | Table (dimension) |

**Derived attributes** (built in Prep or Desktop, see `docs/phases/phase5_dashboard_v2.md` §3): transit delta and % change vs a baseline year (Q), moving average (Q), regime (O), tanker share (Q, ratio), duration in days from epoch dates (Q), affected population parsed from text (Q), type group (C, 5), damage in USD million and downtime days pivoted from the long climate table (Q), daily oil close and price basis (Q, C), weekly incident counts (Q).

## 3. Task abstraction (Why): objectives as action + target

| # | Objective (action → target) | Concrete question | Visuals |
|---|---|---|---|
| O1 | **Discover → trends and change points** | When did traffic through each chokepoint fall, and when did it settle at a new level? | 1.2, 1.4, 3.4 |
| O2 | **Compare → distributions and part-to-whole across corridors** | How much traffic, and which ship types, did each corridor lose or gain against the baseline year? | 1.1, 1.3, 1.4 |
| O3 | **Identify → correlation (with time lag)** | Did oil prices rise as transits through the selected chokepoint collapsed, and for how long? | 3.1 |
| O4 | **Locate and identify → extremes (exposure)** | Which Pakistani ports, cargo industries and trade shares are most exposed, and how does their climate risk compare with other ports? | 2.1, 2.2, 2.3, 2.4 |
| O5 | **Summarise → distribution (and identify outliers)** | How long does a disruption of each type usually last, and do events that touch many ports also last longer? | 3.2, 3.3 |

## 4. Stakeholders

| Stakeholder | Decision the dashboard supports | Main visuals |
|---|---|---|
| Pakistani trade planners (port authorities' planning units, maritime and commerce ministries) | Whether to plan around a long Hormuz closure; which port can take diverted tanker or container traffic; how concentrated national sea trade is | 1.2, 1.4, 2.1, 2.3 |
| Marine underwriters (war-risk, hull, cargo) | Which corridors and zones carry more risk now; what recovery time to assume after a disruption; whether wide events also last long (accumulation) | 1.1, 3.2, 3.3, 3.4 |
| Oil marketing companies and fuel importers | Hedging horizon: how long prices stay high after transits collapse; whether the remaining Hormuz traffic is still tankers | 3.1, 1.3 |
| Shipping lines and freight forwarders | Which corridors absorbed traffic; which regional hub has the right vessel mix | 1.1, 1.2, 2.3 |
| Policy and climate-risk analysts | Whether Pakistan's ports carry chronic climate downtime on top of the shock | 2.4, 2.2 |

## 5. Complexity inventory (real counts from the files)

| Dimension | Count / fact | Why it makes the problem non-trivial |
|---|---|---|
| Sources | 5 external publishers (IMF PortWatch 7 layers, FRED, straits.live 2 files, JMIC/UKMTO PDFs, Pakistan official bodies) + 4 tables we built | different formats (ArcGIS JSON pages, CSV, PDF tables), update cycles and definitions |
| Volume | 16 tables; 276,336 rows and about 7.0 million cells across the files listed in §2 (largest: daily port calls, 202,160 × 30, 25.6 MB) | too many rows for manual checking; needs Prep flows and a Python reference |
| Time span | 2,888 days (1 Jan 2019 – 27 Nov 2026) for daily series; disruptions from 2018; oil snapshots 5 May – 8 Dec 2026 | different coverage windows must be lined up and labelled |
| Grains | 5: chokepoint-day, port-day, port (static), port × scenario × measure × hazard, event (and event × port) | joining across grains duplicates rows; we use relationships (the wrong-join demo turned 202,160 rows into 208,530) |
| Keys | `portid` vs `port_id`; `choke_id` vs `portid`; `eventid`; dates as text, ISO strings and epoch milliseconds | key harmonisation before any link |
| Multi-valued field | `affectedports`: 88 events list 1–37 port ids in one field; 44 list none → 490 event-port rows | needs split + pivot and a count check (must equal 490) |
| Long format, mixed units | climate: 4 scenarios × 2 measures × 7 hazards; `value` mixes USD per year (22,318 rows) and days per year (18,707 rows) | summing without splitting by unit would be wrong |
| Missing values | `industry_top1` empty for 698 ports; `affectedpopulation` empty for 62 events (present only for cyclones); `severitytext` 21; disruption `country` 4; `todate` 2 (ongoing events); oil `brent_symbol` 1,539; headline `lat`/`lng` 52 of 52; Brent 1,173 empty rows (non-trading days, filled forward and flagged `brent_imputed`) | each needs an explicit rule (keep NULL, label "not reported", never impute) |
| Numbers stored as text | `affectedpopulation` ("2.7 million in Category 1 or higher", 57 "million", 13 "thousand") | parsing to a number |
| Duplicates / repeated records | straits.live: one row per headline, same incident repeated; oil: up to 24 snapshots per day; incidents: duplicates folded during PDF extraction | de-duplicate to the right unit (incident, daily close) |
| Measurement quality | AIS: all 273 Hormuz days from 28 Feb 2026 are low-confidence; 11,406 low-confidence port-days; 15 zero-runs (535 days, 12 ports) | caveats and footnotes instead of deleting data |
| Mixed bases | Brent spot (FRED) vs futures snapshots across 6 contracts (straits.live) | never joined into one line without a label |
| Coverage gaps | no disruption lists a Pakistani port (0 of 490); Gwadar absent from climate data and only 9 vessels in the ports DB; 63 of our 70 ports have climate data | the Pakistan link has to come from other tables; we say so |
| Analytical scope | 12 visuals in 3 linked dashboards, 14 parameters, 11 dashboard actions and shared controls, about 60 calculated fields | many coordinated views, not a single chart |

## 6. Short version for the slides
- **What:** 16 tables, 5 grains, 276k rows; temporal, spatial, categorical and quantitative attributes; one event-port network.
- **Why:** discover trends (O1), compare corridors (O2), identify the transit–price link (O3), locate Pakistan's exposure (O4), summarise disruption durations (O5).
- **Who:** Pakistani trade planners and marine underwriters (plus fuel importers, shipping lines, analysts).
