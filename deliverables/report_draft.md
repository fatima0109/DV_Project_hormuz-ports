# When Hormuz Closed: Which Ports Lost, Which Gained?
CS 366 Data Visualization · NUST SEECS · Saneha Akhtar, Fatima Malik, Munazza · December 2026

> Draft for the group to rewrite in their own words (originality rule). Numbers are from the frozen data (27 Nov 2026) and the Tableau workbook `tableau/hormuz_ports_FINAL.twbx`. Add screenshots where marked [FIG].

## Abstract (≈150 words)
After 28 February 2026 traffic through the Strait of Hormuz fell from about 85 transits a day in 2025 to about 5, and stayed low until our data freeze on 27 November 2026. Using IMF PortWatch ship-tracking data for 70 ports and four chokepoints, Brent prices, maritime incident reports and Pakistani official port statistics, we asked which ports lost and which gained ship calls. Ports inside the Gulf lost most (median −65%). Gains appeared on the Red Sea, the Indian west coast and in Pakistan. Karachi gained under every baseline we tested, but the size of the gain ranges from +6% to +82% depending on the comparison year, so any figure must be quoted with its baseline. Port Qasim's gain depends on the baseline. Ship-tracking counts cover about two-thirds of official calls. The results describe changes; they do not establish causes.

## 1. Introduction and problem
- Context: the strait carries a large share of seaborne oil [cite]. Events of 2026 summarised from our events table (17 events, 5 phases: Pre-war, Shock, Blockade, MoU window, Renewed conflict).
- Why Pakistan: Karachi and Port Qasim are reached without passing the strait, and Pakistan imports most of its fuel by sea [cite].
- Core question: which ports lost and which gained ship calls after the strait closed, and did Pakistan's ports really gain once the choice of baseline is tested?

## 2. Data abstraction (requirement a)
| Dataset | Source | Grain | Period | Rows | Type |
|---|---|---|---|---|---|
| Daily port calls | IMF PortWatch (Daily_Ports_Data) | port × day, 5 ship types | 2019 – 27 Nov 2026 | 202,160 (70 ports × 2,888 days) | table + spatial points |
| Chokepoint transits | IMF PortWatch | chokepoint × day | 2019 – 27 Nov 2026 | 11,552 (4 × 2,888) | table |
| Brent price | FRED (daily, monthly) | trading day / month | 2019 – 2026 | daily + monthly | table, time series |
| Maritime incidents | JMIC / UKMTO advisory PDFs | incident | 2026 | 213 (after de-duplication) | event list, approximate geometry |
| Pakistan official statistics | PBS, KPT, PQA, press | month / period | 2022 – 2026 | 1,589 raw rows | table |
| Port metadata and events | our own tables | port; event | — | 70 ports; 17 events | tables |

Attribute types (Munzner): categorical — port, zone, ship type, event type, crisis phase; ordinal — baseline choice, period; quantitative — calls, transits, Brent, % change, ratio; temporal — date, month, week; spatial — port and incident lat/lon.
Complexity inventory: six sources at three grains (day, month, period); PDF tables; mixed date formats (day-first vs month-first); missing port-days; forward-filled weekend Brent prices; approximate incident locations; official totals that disagree between sources.

## 3. Task abstraction (requirement b)
| # | Question | Action → target | Visual |
|---|---|---|---|
| T1 | How fast did Hormuz traffic fall, and has it recovered? | discover → trend | V1, V2 |
| T2 | Did oil prices move with traffic? | identify → correlation | V3 |
| T3 | Which ports lost and which gained? | locate / compare → extremes | V5, V6, V7, V8 |
| T4 | Did Pakistan really gain, and how much depends on the baseline? | compare → sensitivity | V9, V10, V11 |
| T5 | Can ship-tracking counts be trusted against official records? | compare → agreement | V12 |

## 4. Stakeholders (requirement c)
| Stakeholder | Decision | Needs | Dashboard |
|---|---|---|---|
| Port planners (KPT, PQA) | berth and capacity planning | calls by ship type vs baseline | D3 |
| Importers / oil marketing companies | routing and supply planning | which alternative ports kept moving | D2 |
| Marine insurers | pricing war-risk cover | where incidents happen, how fast traffic reacts | D1 |
| Analysts / media | reporting the impact on Pakistan | robust numbers with their baseline | D0, D3 |

## 5. Data preparation and cleaning (requirement d)
Cleaning was done in Tableau Prep (one flow per branch); Python was used only for downloading, PDF extraction and verification (decision D-11). Per branch: rule → problem (count) → fix → [FIG Prep screenshot] → rows affected. Summarise from `prep/build_sheet_*.md` and the CP2 reports:
- Ports: types fixed, port names standardised, low-confidence and outlier days flagged (964 outlier port-days kept and flagged), context-only ports (Bandar Abbas, Gwadar) excluded from % change.
- Chokepoints: cut to the freeze date; flags carried.
- Brent: FRED "." values set to null; weekends forward-filled with an `imputed` flag; monthly average from trading days only (D-08).
- Incidents: 215 rows from PDFs → 213 after de-duplication; zone assigned by keyword; coordinate precision recorded (position 7, zone 186, none 20).
- Pakistan official: 1,589 raw rows transcribed; units standardised; missing PBS months filled from the next year's same-month column (Q-D-8).
Merge: `port_day_master` = ports × dim_date × dim_port × Brent × incidents per day (202,160 rows, 50 fields); `chokepoint_day`; `validation_v12` (AIS vs official). [FIG wrong-join demo: joining Brent on datetime instead of date dropped all rows.]
Integrity checks: every output matched an independent Python reference value by value (CP2 26/26, CP3 8/8). Decisions log D-01 … D-14 in the appendix.

## 6. EDA summary (requirement e)
About ten charts from `reports/eda/EDA_S1–S3.html`, recreated in Tableau for the report [FIG each]:
- Time: Hormuz transits and events (E1.1); seasonality check — March never differed from February by more than +31% in 2019–25 (E1.8).
- Distribution: daily transits by period (E1.3); daily calls by zone before/after (E2.4).
- Comparison: % change per port under two baselines (E2.1); ship-type mix by zone (E2.5).
- Relationship: weekly transits vs Brent (E1.4); distance vs % change (E2.3).
- Geography: map of % change (E2.2).
- Pakistan: Karachi vs its own history (E3.1); baseline sensitivity (E3.3); AIS vs official (E3.5).

## 7. Dashboard and insights (requirement f)
Dashboards: D0 Overview (Figure: deliverables/figures/D0_Overview.png), D1 The Hormuz shock, V1–V4 with 5 KPI cards, ship type box and phase box (D1_Hormuz_shock.png), D2 Winners and losers, V5–V8, map acts as a filter, baseline and metric parameters (D2_Winners_losers.png), D3 Pakistan, V9–V12 (D3_Pakistan.png). All exported from tableau/hormuz_ports_FINAL.twbx with default settings.
What–why–how per visual: from `docs/phases/phase5_dashboard.md` §1 (V1 line, V2 multi-line on a common scale, V3 Brent price line on the same dates as V1, V4 stacked bars by sea area, V5 diverging-colour map, V6 sorted bars, V7 scatter with trend, V8 box plots, V9 index line with reference at 100, V10 100% bars, V11 dot plot with zero line, V12 ratio over time).
Insights: the 12 cards in `deliverables/insights.md`, each with a screenshot of the visual in the stated state.

## 8. Limitations and reflection
AIS counts miss some ships (about two-thirds coverage against official totals); baselines are a choice, so we show all six; port calls are visits, not cargo; incident locations are mostly zone points; the data stop at 27 Nov 2026; no causal claims. Complexity was handled by one lane per source, a decisions log, an early data freeze and independent verification of every cleaned table.

## 9. Conclusion and recommendations
Gulf ports lost most of their traffic; some ports outside the strait gained, but not all. Karachi's gain is real under every baseline, but its size depends on the comparison year; Port Qasim's depends on the baseline. Recommendations: see the four stakeholder recommendations in `deliverables/insights.md`.

## Appendix
Decisions log (`docs/05_decisions_log.md`), cleaning rule list, data dictionary, references, source terms of use.
