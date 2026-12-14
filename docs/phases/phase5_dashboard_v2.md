# Phase 5 v2 · Tableau Desktop build spec: Chokepoint Shocks and Pakistan Port Spillovers

Written 8 Dec 2026 (Lane S). Implements design v2 (`docs/06_design_v2_chokepoint_shocks.md`, source `docs/design_v2_source.md`). Replaces the V1–V12 spec in `phase5_dashboard.md` for the dashboard build; that file and `tableau/desktop_items.md` (D1–D9) stay valid where cited here.
**Status:** proposal. Group confirmation of D-13 and member assignment (D-13b) are still pending; open questions are in `reports/pending_decisions_S.md`.
**Tool:** Tableau Desktop 2026.2. **Canvas:** three dashboards, fixed 1600 × 900, tiled layout.

Every field name below was read from the file header on 8 Dec 2026 (Python, read-only). Numbers marked *(Py 8 Dec)* were computed from our files on 8 Dec and are the expected values for the CP5 check; they are not to be copied into the report without re-checking on screen.

---

## 0. Data sources, files and verified field names

| Key | Table in Tableau | File to connect (today) | Clean name once the Prep flow runs | Rows × cols | Fields used (exact) |
|---|---|---|---|---|---|
| T1 | `chokepoint_day` | `data/interim/M/p3_reference/chokepoint_day_ref.csv` (reference) | `chokepoint_day.hyper` (merge, D6–D9) | 11,552 × 31 | `date`, `choke_id`, `choke_name`, `n_tanker`, `n_container`, `n_dry_bulk`, `n_general_cargo`, `n_roro`, `n_cargo`, `n_total`, `capacity_tanker`, `capacity_cargo`, `capacity`, `low_confidence`, `outlier_flag`, `year`, `crisis_phase`, `brent_usd`, `brent_imputed`, `last_trading_date`, `incidents_day` |
| T2 | `chokepoints_db` | `data/raw/portwatch/chokepoints_db_page_1.json` (JSON connector, schema level `features.attributes`) | not cleaned (28 rows; no cleaning needed) | 28 × 23 | `portid` (= `chokepoint1` …), `portname`, `lat`, `lon`, `vessel_count_total`, `vessel_count_tanker` |
| T3 | `events_typed` | `data/clean/events_typed.csv` | same (.hyper) | 17 × 17 | `event_id`, `event_date`, `label`, `type`, `crisis_phase`, `confidence`, `source_url_1` |
| T4 | `incidents_clean` | `data/interim/jmic_ukmto/p2_reference/incidents_typed.csv` (reference) | `incidents_clean.hyper` | 213 × 32 | `row_id`, `incident_date`, `event_type_cat`, `vessel_type_cat`, `incident_zone`, `vessel_name`, `narrative_says_hit`, `lat`, `lon`, `coord_precision` |
| T5 | `oil_sl` | `data/raw/straits_live/oil.csv` | `oil_daily` (R-F11: one row per UTC day) | 3,687 × 5 | `timestamp_iso`, `brent_usd`, `wti_usd`, `brent_symbol`, `wti_symbol` |
| T6 | `ports_static` | `data/interim/ports_db.csv` | `ports_static` (R-F10) | 2,071 × 23 | `portid`, `portname`, `country`, `ISO3`, `continent`, `lat`, `lon`, `vessel_count_total`, `vessel_count_container`, `vessel_count_dry_bulk`, `vessel_count_general_cargo`, `vessel_count_RoRo`, `vessel_count_tanker`, `industry_top1`, `industry_top2`, `industry_top3`, `share_country_maritime_import`, `share_country_maritime_export` |
| T7 | `dim_port_typed` | `data/clean/dim_port_typed.csv` | same | 70 × 13 | `port_id`, `port_name_std`, `zone`, `inside_hormuz`, `control_group`, `context_only`, `dist_hormuz_km` |
| T8 | `climate` | `data/raw/portwatch/climate_scenarios_raw.csv` | `climate_ports` (R-F7–R-F9) | 41,025 × 12 | `portid`, `portname`, `ISO3`, `scenario`, `measure`, `unit`, `value`, `hazard` |
| T9 | `port_day_master` | `data/interim/M/p3_reference/port_day_master_ref.csv` (reference) | `port_day_master.hyper` | 202,160 × 50 | `port_id`, `date`, `portcalls`, `portcalls_tanker`, `portcalls_container`, `portcalls_dry_bulk`, `portcalls_general_cargo`, `portcalls_roro`, `context_only`, `low_confidence`, `zero_run`, `year`, `crisis_phase` |
| T10 | `disruptions` | `data/raw/portwatch/disruptions_raw.csv` | `disruptions_clean` (R-F1–R-F6) | 132 × 21 | `eventid`, `eventtype`, `eventname`, `htmlname`, `alertlevel`, `country`, `fromdate`, `todate`, `year`, `severitytext`, `lat`, `long`, `affectedports`, `n_affectedports`, `affectedpopulation` |
| T11 | `disruption_ports` | `data/raw/portwatch/disruption_ports_raw.csv` | same | 490 × 11 | `eventid`, `portid`, `portname`, `country`, `distance_km` |
| T12 | `headlines` (optional, 3.4 inset only) | `data/raw/straits_live/events.csv` | `headline_incidents` (R-F12) | 52 × 9 | `occurred_at_iso`, `type`, `severity`, `title`, `source_name`, `source_url` (`lat`, `lng` are empty in all 52 rows) |

Field-name traps found while checking (use exactly these):
- The disruptions file uses **`long`**, not `lon`; ports, climate and chokepoints use `lon`; headlines use `lng`.
- `fromdate` and `todate` are **epoch milliseconds** (integers); `todate` is empty for 2 events.
- `affectedpopulation` is **text** (`"2.7 million  in Category 1 or higher"`, `"120 thousand (Source: GDACS)"`), filled for 70 events, **all of them tropical cyclones**.
- `vessel_count_RoRo` has a capital R in `ports_db`; daily port calls use `portcalls_roro`; chokepoints use `n_roro`.
- Port id is `portid` in PortWatch files and `port_id` in our cleaned tables.
- Climate spells Port Qasim **"Muhamamad Bin Qasim"** (`port775`); `ports_db` spells it "Muhammad Bin Qasim". Always join on `portid` and show `ports_db.portname`.
- `share_country_maritime_import` / `_export` are **a port's share (%) of its own country's maritime trade**: they sum to 100 per country (checked for all 180 countries). They are not a country's dependence on sea trade (see 2.1).
- There is no `transits_provisional` and no `brent_basis` field (C-6, C-9): both are derived below.

---

## 1. Data model (relationships, not joins)

Three Tableau data sources, because the visuals sit at three grains (chokepoint-day, port, event). Inside each, tables are **related** (the "noodle"), not physically joined (one exception: a 1:1 left join of `dim_port_typed` into `ports_static`, which cannot add rows), so no table is repeated at another table's grain (the wrong-join demo in D6 showed 202,160 → 208,530 rows).

```
DS-A  "Chokepoints & oil"
  chokepoint_day (anchor, 11,552)
   ├─ chokepoints_db    choke_id = portid
   ├─ events_typed      date = event_date
   ├─ incidents_clean   date = incident_date
   └─ oil_sl            date = [SL Day] (relationship calculation)

DS-B  "Ports & Pakistan"
  ports_static (anchor, 2,071)  [physical LEFT JOIN dim_port_typed on portid = port_id, 1:1, stays 2,071]
   ├─ climate           portid = portid
   └─ port_day_master   portid = port_id

DS-C  "Disruptions"
  disruptions (anchor, 132)
   └─ disruption_ports  eventid = eventid   (one row per event × port, 490)
```

| Relationship | Cardinality (Performance options) | Referential integrity | Why a relationship |
|---|---|---|---|
| chokepoint_day – chokepoints_db on `choke_id = portid` | many-to-one | some records match (24 of 28 chokepoints unused) | adds `lat`/`lon` for 1.1 without repeating day rows |
| chokepoint_day – events_typed on `date = event_date` | many-to-many | some match | 17 events, 15 distinct dates; annotations only |
| chokepoint_day – incidents_clean on `date = incident_date` | many-to-many | some match | counting `incidents_clean` rows gives 213, never 852 (D7) |
| chokepoint_day – oil_sl on `date = [SL Day]` | many-to-many | some match | oil starts 5 May 2026; relationship calc on the oil side: `DATE(DATEPARSE("yyyy-MM-dd'T'HH:mm:ss", LEFT([timestamp_iso], 19)))` |
| ports_static ⟂ dim_port_typed on `portid = port_id` (**left join inside the ports_static logical table**, the one exception) | one-to-one | 70 of 2,071 match | a 1:1 left join cannot fan out (row count stays 2,071; check it on the Data Source page). It lets row-level calcs such as `[Port Group]` use `ISO3` and `zone` together, which a relationship would not allow in one row-level formula |
| ports_static – climate on `portid = portid` | one-to-many | some match (1,332 ports in climate; 63 of our 70) | climate stays long; measures pivoted by calc |
| ports_static – port_day_master on `portid = port_id` | one-to-many | some match (70) | daily calls for 2.3 only |
| disruptions – disruption_ports on `eventid = eventid` | one-to-many | some match (88 of 132 events have ports) | 44 events with no port keep their row (R-F3) |

Blending: none needed. Cross-data-source links are made with **parameters** (shared by all sources), which is why each view has at least one parameter.

Freeze date used everywhere: **2026-11-27** (last day in `chokepoint_day` and `port_day_master`).

---

## 2. Parameters (create once; right-click in the Data pane → Create Parameter)

| Parameter | Type · allowed values | Default | Used by | View |
|---|---|---|---|---|
| `p_shock_date` | Date | 2026-02-28 | 1.1, 1.3, 1.4, 3.1 | shared |
| `p_baseline_year` | Integer list: 2023, 2024, 2025 | 2025 | 1.1, 1.3, 1.4 | 1 |
| `p_ma_days` | Integer list: 7, 14, 28 | 7 | 1.2 | 1 |
| `p_unit` | String list: `Vessels`, `Capacity (t)` | Vessels | 1.1, 1.2, 1.3 | 1 |
| `p_choke` | String list: Strait of Hormuz, Bab el-Mandeb Strait, Suez Canal, Cape of Good Hope | Strait of Hormuz | 3.1 (set from 1.1 by a parameter action) | cross 1 → 3 |
| `p_focus_date` | Date | 2026-02-28 | reference line on 1.2, 3.4; highlighted week on 3.1 (set by clicking 3.4) | shared |
| `p_scope` | String list: `Study ports (70)`, `Study countries (27)`, `All ports (2,071)` | Study countries (27) | 2.1, 2.2 | 2 |
| `p_industry_rank` | String list: `Top 1`, `Top 2`, `Top 3`, `Any of top 3` | Top 1 | 2.2 | 2 |
| `p_profile_source` | String list: `Fleet seen (ports DB)`, `Calls · baseline year`, `Calls · after shock` | Fleet seen (ports DB) | 2.3 | 2 |
| `p_scenario` | String list: Present, RCP2.6, RCP4.5, RCP8.5 | Present | 2.4 | 2 |
| `p_hazard` | String list: the 7 `hazard` values | All hazards total | 2.4 | 2 |
| `p_oil_series` | String list: `Brent spot (FRED)`, `Brent futures (straits.live)`, `WTI futures (straits.live)` | Brent spot (FRED) | 3.1 | 3 |
| `p_include_ongoing` | String list: Yes, No | No | 3.2, 3.3 | 3 |
| `p_size_by` | String list: `Affected population`, `Equal size` | Equal size | 3.3 | 3 |

---

## 3. Calculated fields (Tableau syntax; Analysis → Create Calculated Field)

### 3.1 DS-A Chokepoints & oil
```
// [Transits Shown]  vessels or capacity, chosen by p_unit
IF [p_unit] = "Vessels" THEN [n_total] ELSE [capacity] END

// [Tanker Shown] / [Cargo Shown]   n_cargo = container + dry bulk + general cargo + RoRo (checked)
IF [p_unit] = "Vessels" THEN [n_tanker] ELSE [capacity_tanker] END
IF [p_unit] = "Vessels" THEN [n_cargo]  ELSE [capacity_cargo]  END

// [Regime]  NULL rows are filtered out on 1.3 and 1.4
IF [date] >= [p_shock_date] THEN "After shock (2026)"
ELSEIF YEAR([date]) = [p_baseline_year] THEN STR([p_baseline_year]) + " baseline"
END

// [Base Avg]  and  [Post Avg]   pooled daily means per chokepoint (FIXED ignores sheet filters)
{FIXED [choke_id] : AVG(IF YEAR([date]) = [p_baseline_year] THEN [Transits Shown] END)}
{FIXED [choke_id] : AVG(IF [date] >= [p_shock_date] THEN [Transits Shown] END)}

// [Transit Delta]      [Transit Delta Abs]      [Transit Delta %]
[Post Avg] - [Base Avg]
ABS([Post Avg] - [Base Avg])
([Post Avg] - [Base Avg]) / [Base Avg]

// [Delta Sign]
IF [Transit Delta] < 0 THEN "Lost traffic" ELSE "Gained traffic" END

// [MA Transits]  table calc, compute using Table (across) = date; partition by choke_name
WINDOW_AVG(SUM([Transits Shown]), -([p_ma_days] - 1), 0)

// [Share of 4 Corridors]  table calc, compute using choke_name   (tooltip on 1.2)
SUM([Transits Shown]) / TOTAL(SUM([Transits Shown]))

// [Tanker Share]
SUM([Tanker Shown]) / (SUM([Tanker Shown]) + SUM([Cargo Shown]))

// [Jitter]  deterministic horizontal spread for the dot layer of 1.4 (no RANDOM())
(DATEDIFF('day', #2019-01-01#, [date]) % 17) / 17 - 0.5

// [Is Hormuz Low Confidence]  (D4: footnote, never fade the line)
[choke_id] = "chokepoint6" AND [low_confidence]

// [Provisional]  replaces the missing transits_provisional field (C-9)
[date] > DATEADD('day', -7, #2026-11-27#)

// [Choke Match]  for 3.1
[choke_name] = [p_choke]

// [Is Focus Week]  3.1 colour/marker for the week chosen on 3.4 (A9)
DATETRUNC('week', [date]) = DATETRUNC('week', [p_focus_date])

// [Brent Trading Day]  (D5, D-08: trading days only)
IF NOT [brent_imputed] THEN [brent_usd] END

// [SL Timestamp]  straits.live snapshot time (UTC)
DATEPARSE("yyyy-MM-dd'T'HH:mm:ss", LEFT([timestamp_iso], 19))

// [SL Day]  used in the relationship and on axes
DATE([SL Timestamp])

// [SL Last Snap]  last snapshot of each UTC day (R-F11)
{FIXED [SL Day] : MAX([SL Timestamp])}

// [SL Brent Close] / [SL WTI Close]
IF [SL Timestamp] = [SL Last Snap] THEN [brent_usd] END
IF [SL Timestamp] = [SL Last Snap] THEN [wti_usd]   END

// [Brent Basis]  (C-6: never mix bases without the label)
IF ISNULL([brent_symbol]) THEN "unlabelled"
ELSE "futures " + SPLIT([brent_symbol], ".", 1) END

// [Oil Shown]  aggregate; one oil series at a time
CASE [p_oil_series]
WHEN "Brent spot (FRED)"            THEN AVG([Brent Trading Day])
WHEN "Brent futures (straits.live)" THEN AVG([SL Brent Close])
WHEN "WTI futures (straits.live)"   THEN AVG([SL WTI Close])
END

// [Incidents Once Per Date]  (D7: never SUM incidents_day across chokepoints)
{FIXED [date] : MAX([incidents_day])}

// [Incident Week]   [Incidents Count]   (on 3.4, built from incidents_clean)
DATETRUNC('week', [incident_date])
COUNT([row_id])

// [Event Type Group 3.4]  (≤5 colours)
IF [event_type_cat] IN ("Attack", "Attempted attack") THEN "Attack / attempt"
ELSEIF [event_type_cat] = "Seizure/Hijack" THEN "Seizure / hijack"
ELSEIF [event_type_cat] = "Harassment/Suspicious" THEN "Harassment / suspicious"
ELSE "Advisory / other" END
```

### 3.2 DS-B Ports & Pakistan
```
// [In Study Set]   TRUE for the 70 ports of dim_port_typed (left-joined, so NULL elsewhere)
NOT ISNULL([port_id])

// [Study Countries]  ISO3 of the 27 study countries, as a set: right-click ISO3 → Create → Set,
// "Use all" + Condition by formula:  MAX(IF [In Study Set] THEN 1 ELSE 0 END) = 1
// [In Scope]
CASE [p_scope]
WHEN "Study ports (70)"     THEN [In Study Set]
WHEN "Study countries (27)" THEN [Study Countries]
ELSE TRUE END

// [Port Group]  one colour system for View 2
IF [ISO3] = "PAK" THEN "Pakistan"
ELSEIF [zone] = "Z1" THEN "Inside the Gulf (Z1)"
ELSEIF [zone] = "Z2" THEN "Gulf of Oman (Z2)"
ELSEIF [zone] IN ("Z4", "Z5") THEN "India W. coast / Red Sea (Z4–Z5)"
ELSEIF [zone] = "Z6" THEN "Global control (Z6)"
ELSE "Other ports" END

// [Industry Shown]  (R-F10: empty = "not reported", 698 ports)
IFNULL(
  CASE [p_industry_rank]
  WHEN "Top 1" THEN [industry_top1]
  WHEN "Top 2" THEN [industry_top2]
  WHEN "Top 3" THEN [industry_top3]
  ELSE [industry_top1] END,
"Not reported")
// "Any of top 3" needs the Prep pivot (one row per port × rank); until then it falls back to Top 1.

// Profile measures for 2.3 (one per class; same pattern for the other four)
// [Prof Tanker]
CASE [p_profile_source]
WHEN "Fleet seen (ports DB)" THEN SUM([vessel_count_tanker])
WHEN "Calls · baseline year" THEN SUM(IF YEAR([date]) = [p_baseline_year] THEN [portcalls_tanker] END)
ELSE SUM(IF [date] >= [p_shock_date] THEN [portcalls_tanker] END) END
// [Prof Container]  vessel_count_container  / portcalls_container
// [Prof Dry Bulk]   vessel_count_dry_bulk   / portcalls_dry_bulk
// [Prof General]    vessel_count_general_cargo / portcalls_general_cargo
// [Prof RoRo]       vessel_count_RoRo       / portcalls_roro
// [Prof Total]  = [Prof Tanker] + [Prof Container] + [Prof Dry Bulk] + [Prof General] + [Prof RoRo]
// [Tanker % of Profile] = [Prof Tanker] / [Prof Total]   (and one % per class)

// [Low n Label]  Gwadar rule (C-5, D1): show raw counts only
IF ATTR([context_only]) THEN "Context only: " + STR(SUM([vessel_count_total])) + " vessels, raw counts" END

// Climate (R-F7, R-F8: never sum USD and days together)
// [Damage USD m]
SUM(IF [measure] = "Physical asset damages" AND [scenario] = [p_scenario] AND [hazard] = [p_hazard]
    THEN [value] END) / 1000000
// [Downtime Days]
SUM(IF [measure] = "Port downtime" AND [scenario] = [p_scenario] AND [hazard] = [p_hazard]
    THEN [value] END)
// [Has Both Measures]  (R-F9: missing = not modelled, not 0)
NOT ISNULL([Damage USD m]) AND NOT ISNULL([Downtime Days])
// [Damage Change vs Present]  tooltip
[Damage USD m] /
  (SUM(IF [measure] = "Physical asset damages" AND [scenario] = "Present" AND [hazard] = [p_hazard]
       THEN [value] END) / 1000000) - 1
```

### 3.3 DS-C Disruptions
```
// [From Date]   [To Date]   (R-F1)
DATEADD('second', INT([fromdate] / 1000), #1970-01-01 00:00:00#)
IF NOT ISNULL([todate]) THEN DATEADD('second', INT([todate] / 1000), #1970-01-01 00:00:00#) END

// [Ongoing]  (R-F2: Red Sea 2023 and HORMUZ-26)
ISNULL([todate])

// [Duration Days]  open events run to the freeze date
DATEDIFF('hour', [From Date], IFNULL([To Date], #2026-11-27#)) / 24

// [Duration Shown]  p_include_ongoing
IF [Ongoing] AND [p_include_ongoing] = "No" THEN NULL ELSE [Duration Days] END

// [Duration +1 (log)]  log axis needs > 0; all 32 earthquakes have fromdate = todate
[Duration Shown] + 1

// [Type Group]  (R-F5, C-3)
CASE [eventtype]
WHEN "TC" THEN "Tropical cyclone"
WHEN "EQ" THEN "Earthquake"
WHEN "FL" THEN "Flood"
WHEN "OT" THEN "Geopolitical / other"
ELSE "Other natural (DR, WF, VO)" END

// [Affected Pop]  text → number; only tropical cyclones have it (70 of 72 TC)
IF NOT ISNULL([affectedpopulation]) THEN
  FLOAT(SPLIT([affectedpopulation], " ", 1)) *
  (IF CONTAINS([affectedpopulation], "million") THEN 1000000
   ELSEIF CONTAINS([affectedpopulation], "thousand") THEN 1000 ELSE 1 END)
END

// [Size Shown]
IF [p_size_by] = "Affected population" THEN [Affected Pop] ELSE 1 END

// [Wind kmh]  for the alternative 3.3 (TC only)
FLOAT(REGEXP_EXTRACT([severitytext], "(\d+) km/h"))

// [Severity Shown]  (R-F4)
IFNULL([severitytext], "not reported")

// [Is Hormuz Event]
[eventid] = 10000004

// [Duration Outlier]  robust z, as R-A7 (prefer the Prep flag R-F6 when it exists)
ABS(0.6745 * ([Duration Days] - {FIXED : MEDIAN([Duration Days])})
    / {FIXED : MEDIAN(ABS([Duration Days] - {FIXED : MEDIAN([Duration Days])}))}) > 3.5
```

---

## 4. The 12 visuals

Conventions for every sheet: title is a question; a one-line takeaway subtitle; source footnote; tooltips use plain words and units, never raw field names; colour only for category or sign.

### View 1 · Chokepoint Rerouting Monitor (Member 1, DS-A)
**Stakeholder decision:** when to stop assuming Hormuz will reopen and plan around the other corridors; how much traffic each corridor took on.

#### 1.1 Where did corridor traffic fall or rise after the shock?
| Item | Spec |
|---|---|
| Question | Which of the four corridors lost or gained daily transits after 28 Feb 2026, compared with the baseline year? |
| Decision | Planners and underwriters see at a glance which corridor's exposure grew (routing, war-risk premiums). |
| Data | T1 `chokepoint_day` + T2 `chokepoints_db` (`lat`, `lon`) |
| What | spatial: `lat`, `lon` (geographic position); categorical: `choke_name`; quantitative: `[Transit Delta]`, `[Transit Delta %]`, `[Base Avg]`, `[Post Avg]` (ratio, derived) |
| Why | **Locate** → spatial distribution; **compare** → extremes (largest loss vs gain) |
| How | Symbol map. Mark: circle. Position = geography; **size = `[Transit Delta Abs]`** (area, magnitude); **colour = `[Delta Sign]`**, diverging orange (loss) / blue (gain), colour-blind safe; label = `[Transit Delta %]`. Effective because the question is "where" first, and the sign is a separate, binary channel. Route lines are not drawn: we have no route geometry (say so; do not invent paths). |
| Filters / parameters | `p_baseline_year`, `p_shock_date`, `p_unit` |
| Actions | **A1** filter → 1.2, 1.3 on `choke_id`; **X1** parameter action → `p_choke` (source field `choke_name`) drives 3.1 on dashboard 3 |
| Tooltip | `<choke_name>`: <Base Avg> transits/day in <p_baseline_year> → <Post Avg> after <p_shock_date> (<Transit Delta %>). Tanker share before/after. "Click to compare with oil prices (View 3)". |
| Footnote | D4 Hormuz low-confidence text; "Average daily transits; PortWatch (IMF) Daily Chokepoints Data, to 27 Nov 2026." |
| Check *(Py 8 Dec)* | Hormuz 2025 mean 85.5 → 6.0 after 28 Feb (−93%). Means 1–25 Oct 2026: Hormuz 3.6, Cape 86.7, Suez 43.2, Bab el-Mandeb 28.1 (the design doc's 3.5 for Hormuz is 3.6 in our file; C-10). |

#### 1.2 When did each corridor's traffic settle?
| Item | Spec |
|---|---|
| Question | Day by day, how did transits move in each corridor, and when did the moving average stop changing? |
| Decision | Timing: "rerouting has stabilised" once the moving average stays flat for several weeks. |
| Data | T1 + T3 `events_typed` (annotations) |
| What | temporal: `date` (ordinal/interval); quantitative: `[Transits Shown]`, `[MA Transits]`; categorical: `choke_name`, `crisis_phase`, event `label` |
| Why | **Discover → trend**; **identify → anomalies / change points** |
| How | Line chart, four small multiples (rows = `choke_name`) with **independent y-axes off** (common scale), so a corridor's size difference is visible; thin grey daily line + bold `[MA Transits]`. Crisis phases as background bands (`crisis_phase` on colour of a reference band, one sequential set). Events as reference lines from `events_typed.event_date`. Position on a common scale is the most accurate channel for trend comparison. |
| Filters / parameters | `p_ma_days`, `p_unit`, date range slider on `date` (default 2025-01-01 → 2026-11-27), `crisis_phase` filter (applies to all DS-A sheets) |
| Actions | target of A1; **A3** highlight on `choke_name` (hover) → 1.1, 1.3; reference line at `p_focus_date` |
| Tooltip | Date, corridor, transits that day, <p_ma_days>-day average, share of the four corridors `[Share of 4 Corridors]`, phase, Brent that day (`brent_usd`, "price of <last_trading_date>", D9) |
| Footnote | D4; `[Provisional]`: "Last 7 days before the 27 Nov freeze may be revised by PortWatch." |
| Check *(Py 8 Dec)* | Quarterly Hormuz means: Q1-2026 45.6, Q2 8.0, Q3 6.2, Q4 (to 27 Nov) 3.3. Cape Q2-2026 94.2, Q3 89.4. |

#### 1.3 Did the ship mix change, tankers vs cargo?
| Item | Spec |
|---|---|
| Question | In each corridor, what share of transits were tankers vs cargo ships before vs after the shock? |
| Decision | Underwriters and OMCs: is the remaining Hormuz traffic oil (tankers) or general trade? |
| Data | T1 |
| What | categorical: `choke_name`, `[Regime]` (ordinal: baseline → after), vessel group (tanker / cargo); quantitative: `[Tanker Shown]`, `[Cargo Shown]`, `[Tanker Share]` |
| Why | **Compare → part-to-whole change** |
| How | 100% stacked horizontal bars: rows = `choke_name` × `[Regime]`; Measure Values `[Tanker Shown]`, `[Cargo Shown]` with Quick Table Calc "Percent of Total" (compute using Measure Names). Two hues only (tanker dark, cargo light). Alternative if bars look busy: dumbbell of `[Tanker Share]` (baseline dot → after dot), position on a common scale. |
| Filters / parameters | `p_baseline_year`, `p_shock_date`, `p_unit`; filter `[Regime]` not null |
| Actions | target of A1 and A3 |
| Tooltip | Corridor, period, tanker share %, mean tankers/day and cargo ships/day, number of days |
| Footnote | "Cargo = container + dry bulk + general cargo + RoRo (PortWatch classes)." D4 for Hormuz. |
| Check *(Py 8 Dec)* | Hormuz tanker share 56.3% (2025) → 39.1% (after 28 Feb). |

#### 1.4 Is the 2026 Hormuz regime a different distribution, not just a lower mean?
| Item | Spec |
|---|---|
| Question | How do daily Hormuz transits in the baseline year compare with the days after the shock, in spread and outliers? |
| Decision | Gives the "new normal" range planners should use (median and interquartile range), not a single average. |
| Data | T1, filter `choke_id = "chokepoint6"` |
| What | quantitative: `n_total` per day; ordinal: `[Regime]`; boolean: `outlier_flag`, `low_confidence` |
| Why | **Compare → distributions**; **identify → outliers** |
| How | Box plot + jittered dots: columns = `[Regime]`, `[Jitter]` (continuous, hidden axis); rows = `AVG(n_total)`; `date` (exact day) on Detail; Analytics → Box Plot. Dot shape = `outlier_flag`. Box plot shows median/IQR; dots show every day (n = 365 vs 273), so the reader sees the gap is not a few days. |
| Filters / parameters | `p_baseline_year`, `p_shock_date` |
| Actions | none outbound; it reacts to the parameters |
| Tooltip | Date, transits, phase, "flagged outlier" if `outlier_flag`, "low-confidence (2026 Gulf tracking)" if `low_confidence` |
| Footnote | D4 (all 273 post-shock days are low-confidence); "Each dot is one day." |
| Check *(Py 8 Dec)* | 2025: median 85, IQR 68–103, max 133 (9 Jun 2025). After shock: median 4, IQR 2–7, max 57. |

### View 2 · Port and Pakistan Exposure (Member 2, DS-B)
**Stakeholder decision:** which Pakistani ports and cargo groups carry the risk, and how concentrated that risk is.

#### 2.1 How concentrated is each country's sea trade in a few ports? (reframed)
| Item | Spec |
|---|---|
| Question | For each port, what share of its country's maritime imports and exports does it handle? Which countries depend on one or two ports? |
| Decision | A planner sees that Pakistan's sea trade runs through two ports (Karachi + Port Qasim ≈ 99.6% of imports), so a shock to either has no domestic substitute except a minor port. |
| Data | T6 `ports_static` + T7 (zone, study flag) |
| What | quantitative: `share_country_maritime_import`, `share_country_maritime_export` (ratio, %), `vessel_count_total`; categorical: `[Port Group]`, `country`, `portname` |
| Why | **Identify → correlation / clusters**; **compare → extremes** (single-port countries sit top-right) |
| How | Scatter. x = import share, y = export share, both 0–100 on a common scale; size = `vessel_count_total`; colour = `[Port Group]` (Pakistan in a strong hue, the rest muted); label Pakistani ports. Reference lines at 50% on both axes. Position on two common scales is the right channel for a two-variable relationship. |
| Filters / parameters | `p_scope`; `country` filter; filter action from 2.2 (industry) |
| Actions | **A5** highlight on `portid` → 2.3, 2.4; **A6** set action: selected ports → set `[Compared Ports]` used by 2.3 |
| Tooltip | Port, country, import share %, export share %, vessels seen, top industry |
| Footnote | "Share = the port's share of its country's seaborne trade (PortWatch ports database, Nov 2026). Not the country's dependence on sea trade, which PortWatch does not publish." |
| Check *(Py 8 Dec)* | Karachi 46.01 / 71.78; Port Qasim 53.57 / 28.14; Gwadar 0.42 / 0.08. |

#### 2.2 Which cargo industries dominate the ports in the affected corridors?
| Item | Spec |
|---|---|
| Question | Which HS industry groups are the main trade of ports in each zone? |
| Decision | Planners see which cargo (mineral fuels, food, chemicals) is exposed if a corridor closes. |
| Data | T6 + T7 |
| What | categorical: `[Industry Shown]` (13 groups + "Not reported"), `zone` (hierarchy zone → country → port); quantitative: `vessel_count_total` or count of ports |
| Why | **Summarise → part-to-whole**; **browse** (drill down) |
| How | Treemap. Size = `SUM(vessel_count_total)`; colour = `[Industry Shown]` (≤ 8 hues; the rest grouped "Other industries" via a group); hierarchy zone ▸ country ▸ portname to drill down with the + on the header. Treemap is acceptable here because the task is part-to-whole with many small parts, not precise comparison; the tooltip gives exact numbers. |
| Filters / parameters | `p_scope`, `p_industry_rank` |
| Actions | **A4** filter → 2.1 and 2.4 on `[Industry Shown]` (click an industry tile) |
| Tooltip | Industry, zone/country/port, number of ports, vessels, share of the zone |
| Footnote | R-F10: "698 ports have no industry listed; shown as 'Not reported'." |
| Check *(Py 8 Dec)* | `industry_top1` across all ports: Mineral Products 1,126 of 1,373 filled. Karachi and Port Qasim: Mineral Products top 1; Gwadar: Vegetable Products. |

#### 2.3 What kind of ships do Pakistani ports handle compared with regional hubs?
| Item | Spec |
|---|---|
| Question | What is the vessel-class mix at Karachi, Port Qasim and Gwadar compared with Jebel Ali, Khor Fakkan, Salalah, Sohar and Mundra, and did it change after the shock? |
| Decision | Which Pakistani port could take tanker or container traffic diverted from Gulf hubs. |
| Data | T6 `vessel_count_*` + T9 `port_day_master` `portcalls_*` (switch by `p_profile_source`) |
| What | categorical: `portname`, vessel class (5); quantitative: `[Prof …]`, `[… % of Profile]` |
| Why | **Compare → part-to-whole across items** |
| How | 100% stacked horizontal bars, one bar per port (rows sorted: Pakistan first, then hubs), five class colours used consistently (same as 1.3 tanker colour). Default port set: `port543`, `port775`, `port431`, `port744`, `port561`, `port746`, `port988`, `port777`; ports added by A6 appear too. A side text column shows the raw total, so Gwadar's small n is visible. |
| Filters / parameters | `p_profile_source`, `p_baseline_year`, `p_shock_date` (shared) |
| Actions | target of A5 (highlight) and A6 (set) |
| Tooltip | Port, class, count, share of the port's total, `[Low n Label]` for Gwadar |
| Footnote | C-5 and D1: "Gwadar: 9 vessels in the ports database; raw counts only, no ranking." D2/D3 when the source is daily calls (zero-runs and low-confidence days are included). |
| Check *(Py 8 Dec)* | Ports DB: Karachi 1,359 vessels (tanker 313, container 681); Port Qasim 990 (tanker 250, container 393); Gwadar 9 (container 4, dry bulk 5). |

#### 2.4 Which ports face the most climate damage and downtime?
| Item | Spec |
|---|---|
| Question | How do expected annual asset damage and downtime days compare across ports, now and under warming scenarios? |
| Decision | Long-run planning and insurance: whether Pakistan's two ports carry chronic climate risk on top of the chokepoint shock. |
| Data | T8 `climate` (long) related to T6 and T7 |
| What | quantitative: `[Damage USD m]` (USD million / year), `[Downtime Days]` (days / year); categorical: `[Port Group]`, `scenario` (ordinal: Present < RCP2.6 < 4.5 < 8.5), `hazard` |
| Why | **Identify → correlation, outliers**; **compare** scenarios |
| How | Scatter; x = `[Damage USD m]` (**log scale**, values span 0.02 to 165), y = `[Downtime Days]`; colour = `[Port Group]`; label Karachi, Port Qasim and the top 3 outliers. Filter `[Has Both Measures]`. Scope = study ports (63 of 70 are in the climate data) with an option to show all 1,332. |
| Filters / parameters | `p_scenario`, `p_hazard`, `p_scope` |
| Actions | target of A4 and A5 |
| Tooltip | Port, scenario, hazard, damage USD m/yr, downtime days/yr, change vs Present `[Damage Change vs Present]` |
| Footnote | R-F8/R-F9: "Damage and downtime are separate measures; hazards not modelled for a port are blank, not zero. Gwadar is not in the climate data (C-5)." |
| Check *(Py 8 Dec)* | All hazards: Karachi Present 2.94 USD m, 0.80 days; RCP8.5 35.14 USD m, 3.05 days. Port Qasim Present 12.67 / 0.59; RCP8.5 28.59 / 0.75. RCP8.5 downtime top: Sohar 34.9 days. |

### View 3 · Commodity and Disruption Mechanics (Member 3, DS-A for 3.1 and 3.4, DS-C for 3.2 and 3.3)
**Stakeholder decision (draft, to confirm):** how a transit collapse passes into oil prices, and what recovery time to assume after a disruption (pricing, hedging, contract clauses).

#### 3.1 Did oil prices move when transits through the chokepoint collapsed?
| Item | Spec |
|---|---|
| Question | Week by week, how did transits through the selected chokepoint move against Brent (and WTI)? |
| Decision | Hedging horizon: how long after the transit fall prices stayed high. |
| Data | T1 (+ T5 for straits.live series) |
| What | temporal: week of `date`; quantitative: `AVG([Transits Shown])` per week (mean daily transits), `[Oil Shown]` (USD/bbl, weekly mean of trading days); ordinal: `crisis_phase` |
| Why | **Compare → trends**; **identify → correlation (lagged)** |
| How | **Two stacked line panes sharing one time axis** (rows: `AVG([Transits Shown])`, `[Oil Shown]`), not a dual axis: each measure keeps its own labelled y-scale and no false crossing points appear. Phase bands behind both. Annotation of the Brent peak (D5). Optional third mini-pane: `[Brent Basis]` as a colour strip when a straits.live series is chosen. |
| Filters / parameters | `p_choke` (filter `[Choke Match]` = TRUE), `p_oil_series`, date range 2025-01-01 → 2026-11-27, `crisis_phase` |
| Actions | reacts to X1 (from 1.1); `[Is Focus Week]` on Shape/Size marks the week chosen on 3.4 (A9) |
| Tooltip | Week, transits/day, oil price and basis ("FRED spot" or "futures BZX26 …"), phase, events that week |
| Footnote | D5 text; C-6/C-7: "straits.live prices start 5 May 2026 and are futures snapshots (daily close = last snapshot of the UTC day); FRED Brent is the spot series. Bases are never joined into one line." D4 if Hormuz. |
| Check *(Py 8 Dec)* | Brent max 138.21 USD on 2026-04-07. Weekly Hormuz transits vs weekly trading-day Brent in 2026: Pearson r = −0.71 (48 weeks). straits.live: 193 days, 1,539 snapshots without a symbol. |

#### 3.2 How long do disruptions last, by type?
| Item | Spec |
|---|---|
| Question | What is the distribution of disruption duration for each disaster type? |
| Decision | Recovery-time assumptions in contracts and business-continuity plans (e.g. "a cyclone closes a port for about a week"). |
| Data | T10 `disruptions` |
| What | quantitative: `[Duration Shown]` (days); categorical: `[Type Group]` (5); boolean: `[Ongoing]`, `[Duration Outlier]` |
| Why | **Compare → distributions**; **identify → outliers** |
| How | Box plot + jittered dots per `[Type Group]` (rows), x = `[Duration +1 (log)]` on a log axis (durations run 0–1,077 days); dots coloured grey, HORMUZ-26 and Red Sea highlighted when `p_include_ongoing` = Yes. Sort groups by median. Earthquakes show as a single column at 0 days (all 32 have `fromdate = todate`): label that, do not hide it. |
| Filters / parameters | `p_include_ongoing`, `year` range, `alertlevel` |
| Actions | **A7** filter → 3.3 on `[Type Group]` |
| Tooltip | Event name (`htmlname`), country, from/to dates, duration, "ongoing at freeze" if `[Ongoing]`, affected ports |
| Footnote | C-2/C-3: "132 PortWatch disruptions (131 red, 1 orange GDACS alert). Earthquakes are recorded as single-day events. Two events have no end date and run to 27 Nov 2026 when included." |
| Check *(Py 8 Dec)* | Median days: TC 6.0 (n 72), FL 6.5 (14), EQ 0 (32), OT 271 (5, incl. ongoing), DR 190.5 (4). |

#### 3.3 Do disruptions that hit more ports also last longer? (recommended reframe)
| Item | Spec |
|---|---|
| Question | Is the number of ports an event touched related to how long it lasted (and, for cyclones, to how many people were exposed)? |
| Decision | Underwriters: whether wide events are also long ones (accumulation risk across a portfolio of ports). |
| Data | T10 (+ T11 for the port list in the tooltip) |
| What | quantitative: `n_affectedports` (0–37), `[Duration Days]`, `[Affected Pop]`; categorical: `[Type Group]` |
| Why | **Identify → correlation**; **locate → outliers** |
| How | Scatter; x = `n_affectedports`, y = `[Duration +1 (log)]`; colour = `[Type Group]` (same 5 hues as 3.2); size = `[Size Shown]` (population, cyclones only). Why the change: the design asked for colour = GDACS alert, but 131 of 132 events are RED, so that channel carries no information; and `affectedpopulation` exists only for cyclones. Alternative kept in pending decisions: cyclones only, x = ports, y = population, colour = `[Wind kmh]` band. |
| Filters / parameters | `p_include_ongoing`, `p_size_by` |
| Actions | target of A7 |
| Tooltip | Event, type, ports affected (count and names: `disruption_ports.portname` via `ATTR`/viz-in-tooltip list), duration, population "not reported" when empty |
| Footnote | C-4: "No disruption in this table lists a Pakistani port (0 of 490 event-port rows)." R-F4. |
| Check *(Py 8 Dec)* | 44 events have 0 ports; max 37 ports; affected population present for 70 of 132 (all TC). |

#### 3.4 How did incidents at sea build up through the crisis? (swap: incidents, not headlines)
| Item | Spec |
|---|---|
| Question | Week by week, how many confirmed shipping incidents happened in the region, of which kind, against the political events? |
| Decision | When war-risk conditions eased or worsened (premiums, sailing advice). |
| Data | T4 `incidents_clean` (213, 1 Mar – 26 Nov 2026) + T3 `events_typed` (17) via DS-A relationships |
| What | temporal: `[Incident Week]`; quantitative: `[Incidents Count]`; categorical: `[Event Type Group 3.4]`, `incident_zone`, `vessel_type_cat`; events: `label`, `type` |
| Why | **Discover → trend**; **identify → change points** linked to events |
| How | Stacked weekly bar chart (x = week, y = count, colour = event group, ≤4 hues), with event reference lines and short labels from `events_typed`; phase bands. Bars are right for counts per period. A small optional inset shows the straits.live de-duplication (52 headlines → incident groups), only if R-F12 is built. |
| Filters / parameters | `incident_zone` (multi-select), `vessel_type_cat`, `crisis_phase` |
| Actions | **A9** parameter action → `p_focus_date` (click a week's bar → that week is marked on 3.1 and a reference line appears on 1.2 and 3.4). A filter action 3.4 → 3.1 is not used: week values on 3.4 would not match day values on 3.1. |
| Tooltip | Week, incidents by type, top zone, vessel types, events that week |
| Footnote | D7 (incident totals are 213, not 852); "JMIC/UKMTO advisory notes, extracted from PDFs; coverage starts 1 Mar 2026; 'not covered' before." C-8 for the headlines inset. |
| Check *(Py 8 Dec)* | 213 incidents: Attack 141, Harassment/Suspicious 36, Advisory 19, Other 9, Seizure/Hijack 5, Attempted attack 3; zones: Strait of Hormuz 94, Arabian Gulf 38, Red Sea/Gulf of Aden 29, Gulf of Oman 26. Tankers 129. |

---

## 5. Chart-type coverage and proposed swaps

| Task type | Visuals | Enough? |
|---|---|---|
| Comparison | 1.1, 1.3, 2.3 | yes |
| Trend | 1.2, 3.1, 3.4 | yes |
| Distribution | 1.4, 3.2 | yes |
| Relationship | 2.1, 2.4, 3.3 | yes |
| Geography | 1.1 only | **thin**: only 4 points. Option: make 2.1 dual-mode (map / scatter, swapped with a parameter and dynamic zone visibility) so View 2 has a port map of shares; or a small incident map inset on 3.4 (but 186 of 213 incidents have zone-level coordinates only). |
| Part-to-whole | 1.3, 2.2, 2.3 | yes |

Mark/idiom variety: symbol map, line small multiples, 100% bars, box plot + dots (×2), scatter (×3), treemap, stacked lines, stacked weekly bars.

| Weak point | Evidence | Swap proposed (in this spec) |
|---|---|---|
| 3.4 from straits.live headlines | 52 headlines over 2 days (7–8 Dec), no coordinates | weekly JMIC/UKMTO incidents (213) + event lines; headlines only as a Task 4 de-duplication inset |
| 3.3 colour by alert | 131/132 RED; population only for TC | x = ports, y = duration, colour = type; population as optional size |
| 2.1 "country dependence" | fields are port shares within a country | reframed to port concentration (same fields, honest question) |
| 3.2 earthquakes | all 32 at 0 days | keep, label "single-day events", log(+1) axis |
| 1.1 "traffic absorbed" | Cape 89.2 → 89.4; Suez 38.8 → 41.5; Bab el-Mandeb 33.7 → 31.9 (Py 8 Dec, daily means 1 Jan 2025 – 27 Feb 2026 vs 28 Feb – 27 Nov 2026) | keep the map but the takeaway must not claim Hormuz traffic moved to Cape: Gulf exports have no sea bypass. Absorption is tested, not assumed (insight template I-1.1). |

---

## 6. Dashboard layouts (1600 × 900, tiled)

Common to all three: top bar 60 px (title as a question · navigation buttons D1 / D2 / D3 · shared parameter controls), bottom bar 40 px (sources and caveat footnotes). Colour legend inside the sheet's zone, not floating.

```
D1  Chokepoint Rerouting Monitor
┌───────────────────────────────────────────────────────────────────────────────┐
│ Title · nav buttons · p_shock_date · p_baseline_year · p_unit · phase filter    │ 60
├──────────────────────────────────┬────────────────────────────────────────────┤
│ 1.1 Map (size = Δ, colour = sign)│ 1.2 Four small-multiple lines + MA          │
│ 640 × 400                        │ 960 × 400  (p_ma_days, date slider)         │
├──────────────────────────────────┼──────────────────────┬─────────────────────┤
│ 1.3 Tanker vs cargo 100% bars    │ 1.4 Hormuz box plot   │ KPI text: Hormuz Δ%, │
│ 640 × 400                        │ 600 × 400             │ Oct avg, median 2026 │
├──────────────────────────────────┴──────────────────────┴─────────────────────┤
│ Footnotes: D4 Hormuz low-confidence · provisional last 7 days · source         │ 40
└───────────────────────────────────────────────────────────────────────────────┘

D2  Port and Pakistan Exposure
┌───────────────────────────────────────────────────────────────────────────────┐
│ Title · nav · p_scope · p_scenario · p_hazard · p_profile_source               │ 60
├─────────────────────────────────────┬─────────────────────────────────────────┤
│ 2.1 Port concentration scatter      │ 2.2 Industry treemap (drill zone▸port)   │
│ 800 × 400                           │ 800 × 400                               │
├─────────────────────────────────────┼─────────────────────────────────────────┤
│ 2.3 Vessel-class profile bars       │ 2.4 Climate damage vs downtime (log x)   │
│ 800 × 400                           │ 800 × 400                               │
├─────────────────────────────────────┴─────────────────────────────────────────┤
│ Footnotes: share definition · Gwadar context-only · climate blanks · R-F10     │ 40
└───────────────────────────────────────────────────────────────────────────────┘

D3  Commodity and Disruption Mechanics
┌───────────────────────────────────────────────────────────────────────────────┐
│ Title · nav · p_choke · p_oil_series · p_include_ongoing · phase filter        │ 60
├───────────────────────────────────────────────────────────────────────────────┤
│ 3.1 Transits (top pane) and oil price (bottom pane), shared weekly axis        │
│ 1600 × 330                                                                     │
├───────────────────────────────────────────────────────────────────────────────┤
│ 3.4 Weekly incidents by type + event lines   1600 × 200                        │
├──────────────────────────────────────┬────────────────────────────────────────┤
│ 3.2 Duration box plot by type        │ 3.3 Ports affected vs duration scatter  │
│ 800 × 270                            │ 800 × 270                              │
├──────────────────────────────────────┴────────────────────────────────────────┤
│ Footnotes: D5 Brent peak · C-6/C-7 oil bases · D7 incidents · C-4 no PAK port  │ 40
└───────────────────────────────────────────────────────────────────────────────┘
```
3.1 and 3.4 are stacked with the same x range so a week lines up vertically across both (the "connected" reading of View 3).

---

## 7. Actions that connect the visuals (Dashboard → Actions → Add Action)

| ID | Type | Source → target | Run on | Fields | Clearing |
|---|---|---|---|---|---|
| A1 | Filter | 1.1 → 1.2, 1.3 | Select | `choke_id` | Show all values |
| A3 | Highlight | 1.2 → 1.1, 1.3 | Hover | `choke_name` | — |
| X1 | Change Parameter | 1.1 → `p_choke` (used by 3.1 on D3) | Select | `choke_name` | Keep current value |
| X1b | Go to Sheet / nav button | D1 "Compare with oil →" button → D3 | Select (button) | — | — |
| A4 | Filter | 2.2 → 2.1, 2.4 | Select | `[Industry Shown]` | Show all values |
| A5 | Highlight | 2.1 → 2.3, 2.4 | Select | `portid` | — |
| A6 | Change Set Values | 2.1 → set `[Compared Ports]` (2.3 rows: default set ∪ selected) | Select | `portid` | Add values to set; keep on clear |
| A7 | Filter | 3.2 → 3.3 | Select | `[Type Group]` | Show all values |
| A9 | Change Parameter | 3.4 → `p_focus_date` (read by 3.1 `[Is Focus Week]`, 1.2 and 3.4 reference lines) | Select | `[Incident Week]` (aggregation: none) | Keep current value |
| X2 | Shared parameters | `p_shock_date`, `p_baseline_year` on D1, D2 (2.3), D3; `p_focus_date` on D1 and D3 | — | — | — |
| X3 | Filter applied to all DS-A sheets | `crisis_phase` quick filter → "Apply to worksheets → All using this data source" | — | — | — |

---

## 8. Click-by-click build order (Tableau Desktop 2026.2)

Pre-flight (all members, 10 min): open `tableau/` workbook copy; File → Workbook Locale English (Pakistan or UK) so dates parse as yyyy-mm-dd.

**Step 0 · Data sources (one person, then shares the .twb)**
1. Connect → To a File → Text file → `chokepoint_day_ref.csv` (or `chokepoint_day.hyper` → More… → Tableau extract once the merge has run). It becomes the anchor of DS-A.
2. Connect → To a File → JSON file → `chokepoints_db_page_1.json`; in "Select Schema Levels" tick `features` → `attributes`. Drag the table onto the canvas next to `chokepoint_day`; in the relationship dialog choose `choke_id` = `portid`.
3. Drag `events_typed.csv` → relate `date` = `event_date`. Drag `incidents_typed.csv` → `date` = `incident_date`.
4. Drag `oil.csv` → in the relationship click the right-hand field ▸ Create Relationship Calculation → `DATE(DATEPARSE("yyyy-MM-dd'T'HH:mm:ss", LEFT([timestamp_iso], 19)))`; left side `date`.
5. Click each relationship ▸ Performance Options: set cardinality and "Some records match" as in §1. Rename the source "DS-A Chokepoints & oil".
6. Data → New Data Source → `ports_db.csv` (anchor). **Double-click** the `ports_db` box to open its physical layer, drag `dim_port_typed.csv` in, choose **Left** join on `portid` = `port_id`, close; confirm 2,071 rows. Back on the logical layer relate `climate_scenarios_raw.csv` (`portid` = `portid`) and `port_day_master_ref.csv` (`portid` = `port_id`). Rename "DS-B Ports & Pakistan".
7. Data → New Data Source → `disruptions_raw.csv`; relate `disruption_ports_raw.csv` on `eventid`. Rename "DS-C Disruptions". Set `eventid` type to String (it is an id).
8. Check field types in the Data pane: `date`, `event_date`, `incident_date` = Date; `lat`/`lon`/`long` → Geographic Role Latitude/Longitude; `choke_id`, `portid`, `port_id` = String dimension.
9. Create all parameters (§2) and calculated fields (§3). Then Extract each data source (Data → Extract Data) and save as `.twb` + share.
   **Agent check:** test sheet with `[Base Avg]`, `[Post Avg]` by `choke_name` = Py values in 1.1.

**Member 1 · View 1 (DS-A)**
1. *1.1:* new sheet; double-click `lat` and `lon` (from chokepoints_db) → map; Marks = Circle; `choke_name` → Detail; `[Transit Delta Abs]` (AVG) → Size; `[Delta Sign]` → Colour (edit: orange = Lost, blue = Gained); `[Transit Delta %]` → Label (format percent 0 dp). Map → Background Maps → Light. Show parameters `p_baseline_year`, `p_unit`, `p_shock_date`. Tooltip per §4.
2. *1.2:* `date` (continuous, exact day) → Columns; `choke_name` → Rows; `[Transits Shown]` (SUM) → Rows, then drag `[MA Transits]` onto the same axis (this creates Measure Values: one shared y-scale, not a dual axis). Measure Names → Colour (daily = light grey, MA = dark). MA: Edit Table Calculation → Specific Dimensions: `date` only. Axis: keep one range for all rows (no "Independent axis ranges"). Analytics → Reference Line → Entire table, on `date`, value = `p_focus_date`. Events: add reference lines at constant dates for the key events (E01 28 Feb, E02 2 Mar, E07 8 Apr, E08 13 Apr, E15 18 Jun, E20 15 Jul) with the event label in the line label; the full list of 17 is in the tooltip sheet. Date filter: Show Filter → Range of dates.
3. *1.3:* `choke_name` and `[Regime]` → Rows; Measure Values (`[Tanker Shown]`, `[Cargo Shown]`) → Columns; Measure Names → Colour; Quick Table Calc → Percent of Total; Compute Using → Measure Names. Filter `[Regime]` non-null. Horizontal bars, label percent.
4. *1.4:* filter `choke_id` = chokepoint6; `[Regime]` → Columns; `[Jitter]` → Columns (continuous, hide header); `n_total` → Rows as AVG; `date` → Detail (exact date); Marks Circle 50% opacity; Analytics → Box Plot onto the cells; `outlier_flag` → Shape.
5. Dashboard D1: Size Fixed 1600 × 900; tiled layout per §6; add Actions A1, A3, X1 and the navigation buttons (Objects → Navigation). Add footnote Text objects (D4 text).

**Member 2 · View 2 (DS-B)**
1. Create set `[Study Countries]` and set `[Compared Ports]` (right-click `portid` ▸ Create ▸ Set; tick the 8 default ports).
2. *2.1:* `share_country_maritime_import` → Columns, `share_country_maritime_export` → Rows (both as Dimension so each port is one mark, or AVG with `portid` on Detail); `vessel_count_total` → Size; `[Port Group]` → Colour; `portname` → Label (mark label "Highlighted only" + always label Pakistan via an IF calc). Filter `[In Scope]` = TRUE. Reference lines at 50.
3. *2.2:* Marks → Square; `[Industry Shown]` → Colour; `SUM(vessel_count_total)` → Size; create hierarchy zone ▸ country ▸ portname (drag `country` onto `zone`) and put it on Detail; label industry and %. Filter `[In Scope]`.
4. *2.3:* `portname` → Rows, filtered by `[Compared Ports]` IN; Measure Values of `[Tanker % of Profile]` … (five) → Columns; Measure Names → Colour (same tanker colour as 1.3); stacked bars; add `[Prof Total]` as a text column (second sheet in a horizontal container, or `MIN(0)` dual axis with label).
5. *2.4:* `[Damage USD m]` → Columns (Edit Axis → Logarithmic), `[Downtime Days]` → Rows; `portid` → Detail; `[Port Group]` → Colour; `portname` (ports_db) → Label for Pakistan; filter `[Has Both Measures]` TRUE and `[In Scope]`. Show `p_scenario`, `p_hazard`.
6. Dashboard D2 per §6; Actions A4, A5, A6; footnotes; nav buttons.

**Member 3 · View 3 (DS-A for 3.1/3.4, DS-C for 3.2/3.3)**
1. *3.1:* filter `[Choke Match]` = TRUE; `date` → Columns as continuous Week (right-click ▸ the second "Week" in the list); `AVG([Transits Shown])` and `[Oil Shown]` → Rows (two separate panes, **not** dual axis); `[Is Focus Week]` → Shape on the transit pane; add phase band: Analytics → Reference Band using `crisis_phase` start/end is not available on a continuous date from another table, so use Annotate → Area for the 4 phase spans (dates from `crisis_phase_typed.csv`) or a third pane with `crisis_phase` on Colour as a Gantt strip. Annotate the Brent peak (D5).
2. *3.4:* `[Incident Week]` → Columns (continuous), `[Incidents Count]` → Rows, `[Event Type Group 3.4]` → Colour, bars; filter `incident_zone`; reference line `p_focus_date`. (This sheet uses only `incidents_clean` and `events_typed` fields, so it counts 213 incidents, not 852.) Align the x range to 3.1: both fixed 2026-01-01 → 2026-11-27 (Edit Axis → Fixed).
3. *3.2:* (DS-C) `[Type Group]` → Rows; `[Duration +1 (log)]` → Columns (log axis); `eventid` → Detail; Circle; Analytics → Box Plot; `[Ongoing]` → Shape; sort `[Type Group]` by median of duration.
4. *3.3:* `n_affectedports` → Columns (dimension → continuous), `[Duration +1 (log)]` → Rows (log); `eventid` → Detail; `[Type Group]` → Colour; `[Size Shown]` → Size; tooltip lists ports with a viz-in-tooltip sheet on `disruption_ports`.
5. Dashboard D3 per §6; Actions A7, A9; check X1 from D1 changes 3.1; footnotes; nav buttons.

**All members · QA before CP5:** every parameter value changes the sheets it should; every action clears; tooltips have no raw names; footnotes present; Py checks in §4 match on screen (± rounding); file → Export Packaged Workbook (`.twbx`) opens on another laptop.
