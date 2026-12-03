# 00 · Critical Review: Is the idea good, and does it meet the requirements?

## 1. Verdict in one paragraph

**The idea is strong and worth keeping.** It is real, current, local to Pakistan and decision-relevant. It also already contains the most valuable thing a student project can have: a built-in skeptical question ("did Pakistan really gain, or was 2025 just a weak year?"). Most groups will show trends. We will be *testing* a trend, which is exactly what the CCP framing in the task sheet asks for.

The proposal is still **thin in five places the rubric grades directly**:

- the what–why–how framework is never mentioned,
- outliers are not addressed,
- derived variables are not named,
- the merge plan ignores that our sources have different granularities,
- one data source (IMO attacks) is not available in the form the proposal assumes.

All of these are fixable in Phase 0–1. The table in §3 lists every gap.

---

## 2. What is good (keep these, say them out loud in the presentation)

| Strength | Why it scores |
|---|---|
| A real, dated shock (28 Feb 2026) with a natural before/after design | Gives clean time-series, comparison and anomaly content for EDA and insights |
| The baseline-year question (2025 vs 2022) | Shows analytical reasoning, not just tool use. That is an explicit expectation in the task sheet |
| A "will not claim causation" statement | Mature, honest, and examiners notice it |
| Pakistan angle (Karachi, Port Qasim) | Original. Public trackers (e.g. GMN, Kpler-based news) cover Hormuz itself, but not "did Karachi really gain?" This is our originality defence against the copying rule |
| Named stakeholders | Covers Task 3. Needs expanding (see gaps) |
| Parameter to switch the comparison year | Strong interactivity. It directly supports the core question |
| ~173k rows, 2019–2026 | 60 ports × ~2,870 days ≈ 172k. The arithmetic checks out |

### Facts verified while reviewing (Dec 2026)
- The 28 Feb 2026 start and the traffic collapse are well documented. Statista, using PortWatch data, reports about 6 ships/day through Hormuz from 1 March to 24 May. GMN's PortWatch-based tracker puts the 2025 average at about 85.5/day. Our proposal's "85 → 6" is therefore defensible. **Cite PortWatch, not the news.**
- Traffic was **not flat after the collapse**. There was a US–Iran MoU on 18 June with a partial rebound, a breakdown in July, and attacks continuing into Oct–Nov. *This is good for us*: the "has it recovered?" question has a non-trivial answer. We need an **events table** to annotate it.
- Official Pakistani numbers do **not** obviously agree with a +71% to +75% rise. Port Qasim's vessel calls for Jul–Mar FY26 were reported **down 1.3%** while cargo tonnes rose 8.2%. Karachi's ship movements for Oct–Mar were reported **up 5.1%**. KPT, however, set a monthly container record in April 2026. → Our "is the rise real?" question is genuinely open. **That makes the project better, not worse.** We must compare like with like (same months, same measure: ship calls vs. tonnes vs. TEU).

---

## 3. Requirement-by-requirement check

Legend: ✅ met · 🟡 partly met / must be made explicit · ❌ missing

### Task 2 – Dataset selection
| Requirement | Status | Comment / fix |
|---|---|---|
| 8–10 meaningful attributes | ✅ | PortWatch port data alone has ~20 (5 ship-type call counts + import/export tonnes by type + IDs + date). **Fix:** list the attributes with their types in the report (see `03_…md`). |
| Noise, missing values, inconsistencies | 🟡 | PortWatch is fairly clean, which is a risk: examiners may see "API → Tableau" as low complexity. **Fix:** the complexity comes from (a) FRED's `"."` missing values and weekend gaps, (b) **unstructured PDF incident tables** (JMIC/UKMTO), (c) **PDF/press-release official port statistics** with inconsistent units (tonnes vs TEU vs ship calls, fiscal vs calendar year), (d) AIS spoofing/jamming in the Gulf (documented by JMIC/MSCIO) that makes some port counts unreliable, (e) port-name mismatches across sources. We must *show* these, with screenshots. |
| Multi-dimensional insights | ✅ | Time × port × ship type × geography × price × incidents. |
| Must combine multiple datasets | 🟡 | Four sources are named, but the proposal says "joined by date and port". **That is wrong for 3 of 4 sources.** Brent is date-only. Incidents are events that must be aggregated first. Official stats are *monthly* and per-port or national. **Fix:** see the merge plan in `03_…md`. |

### Task 3 – Understanding & problem formulation
| Requirement | Status | Comment / fix |
|---|---|---|
| Data abstraction (source, size, variable types) | 🟡 | Sizes are given. Variable types are not. **Fix:** a table with Munzner types: categorical / ordered / quantitative / temporal / spatial (lat-lon), plus dataset types: tables + geometry (port points) + event list. |
| 3–5 task-abstraction objectives | 🟡 | Four questions exist, but in plain English only. **Fix:** restate each in what–why–how terms (action + target). Example: *"Discover → trend"* for Q1, *"Compare → extremes/outliers"* for Q2, *"Derive + compare → baseline sensitivity"* for Q3, *"Compare → distribution of a categorical breakdown"* for Q4. Consider a 5th: *"Identify → correlation between Hormuz transits, attacks and Brent"*. |
| Stakeholders | 🟡 | Named but not described. **Fix:** one row per stakeholder with *decision they make* + *which visual helps*. Add **Pakistan Ministry of Maritime Affairs / KPT / PQA planners** and **OMCs / fuel importers (e.g. PSO)**. |
| Explain complexity | 🟡 | One sentence about AIS. **Fix:** a "complexity inventory" slide/section (see list above). |

### Task 4 – Cleaning (20% of the grade, the biggest single block after the dashboard)
| Requirement | Status | Comment / fix |
|---|---|---|
| Missing values | ✅ | Mentioned. **Make it concrete:** FRED `"."`, missing port-days, zero-call days. |
| Outliers | ❌ | **Not mentioned.** Must add a rule: flag (not delete) via a robust z-score / IQR per port, then decide per case with evidence. |
| Standardise formats | ✅ | Dates, names, units. Add: epoch-ms → date, fiscal-year → calendar month, tonnes vs '000 tonnes. |
| Derived variables | ❌ | **Not named.** See list in `03_…md` §5 (rolling mean, baseline mean, % change vs baseline, index = 100, ship-type share, zone, crisis phase, distance from Hormuz, uncertainty flag, excess change vs control group). |
| Merging | 🟡 | See Task 2. |
| Integrity & consistency | ❌ | Not mentioned. **Fix:** automated checks (row counts before/after each join, no duplicate (port, date) keys, `portcalls = sum(type calls)`, totals reconcile). |
| Documented with screenshots | 🟡 | Plan says Tableau Prep, which is good. **Must capture every Prep step as a screenshot as you go.** |

### Task 5 – EDA
| Requirement | Status | Comment |
|---|---|---|
| Distributions | ✅ (planned) | Add: histogram/box of daily calls per zone, before vs after. |
| Relationships | ✅ | Transits vs Brent, incidents vs transits, distance-from-Hormuz vs % change. |
| Category comparisons | ✅ | Ship types, zones, ports. |
| Time series | ✅ | Core of the project. Add seasonality (same-month comparisons) explicitly. |
| Geography | ✅ | Port map + incident map. |

### Task 6 – Dashboard
| Requirement | Status | Comment |
|---|---|---|
| 9–12 connected visuals, 4/student | ✅ | 12 planned. **"Connected"** means dashboard actions (filter/highlight) across sheets, not just filters on each. |
| Filters, parameters, tooltips, drill-downs | ✅ | Baseline-year parameter is excellent. Add a **drill-down** (Zone → Country → Port) and **viz-in-tooltip** sparklines. |
| Different chart types | ✅ (needs spec) | See `phases/phase5_dashboard.md` for a concrete 12-chart list covering trend / comparison / distribution / relationship / geo. |

### Task 7 – Insights (8–12)
| Status | Comment |
|---|---|
| ❌ | Not in the proposal. Plan 10–12, each with: finding → evidence (visual #) → possible cause → implication → caveat. Template in `phases/phase6_insights.md`. |

### Task 8 & deliverables
| Item | Status |
|---|---|
| 10-minute presentation | ❌ not planned yet → `phases/phase7_report_presentation.md` |
| Report sections a–f | ❌ not planned yet → same file, with an outline mapped 1-to-1 to a–f |
| Packaged workbook | Plan to export `.twbx` (packaged) so data travels with it |

### The cross-cutting gap: what–why–how
The task sheet says design decisions must be "grounded in the what–why–how vis analysis framework". **The proposal never mentions it.** Fix: for every one of the 12 visuals, record
- **What** – data/attribute types,
- **Why** – action + target (e.g. *compare → trends*),
- **How** – marks + channels + interaction idiom + why this encoding is effective (e.g. position on common scale for the key comparison, diverging colour for ± change).

The spec table in `phase5_dashboard.md` already has these columns.

---

## 4. Specific problems in the proposal (fix before anything else)

1. **"IMO: confirmed ship attacks: date, ship, place"** – IMO publishes *counts* of confirmed attacks in press briefings (e.g. 21 confirmed attacks early in the war; 121 by 27 Oct per Seatrade), but **IMO's GISIS database covers piracy and armed robbery, not state/military strikes**. There is no clean IMO table per incident for this war. **Replacement:** the **JMIC Advisory Notes distributed by UKMTO** contain a *"Confirmed Maritime Security Incidents List"* table (Date, Vessel, Vessel Type, Event Type, Location, Narrative). These are PDFs, which means extraction is unstructured, and that is *good* complexity for us. IMO's running totals then become a **validation check** for our extracted count. → **Decision D-03.**
2. **"Pakistan Bureau of Statistics, Karachi Port Trust: official trade and cargo figures"** – these exist but are scattered: PBS monthly trade releases, KPT/PQA monthly or fiscal-year press figures, PQA *daily* shipping-statement PDFs. Units and periods differ (fiscal year Jul–Jun, tonnes vs TEU vs vessel calls). Plan for a **small, hand-verified monthly table** with a `source_url` per row, not a large dataset. → **Decision D-04.**
3. **"60 ports"** – the selection rule is not stated. Examiners will ask "why these 60?" → Define it: e.g. all PortWatch ports inside the Gulf + Gulf of Oman + Arabian Sea / Red Sea / West India coast + a **control group** of large ports far from the region. → **Decision D-02.**
4. **"Compared with 2022, Karachi is up only ~20%"** – a single alternate year is still cherry-picking. Use a **multi-year baseline** (e.g. mean of 2022–2024 for the same months; 2020 excluded for COVID) **and** let the parameter switch between 2019 / 2022 / 2023 / 2024 / 2025 / multi-year mean. Then show the full spread. → **Decision D-05.**
5. **No control group.** "Karachi rose" means little if *all* ports in the Indian Ocean rose. Add the derived measure **excess change = port change − control-group change**. This is a simple, honest difference-in-differences that is *descriptive*, not causal.
6. **AIS reliability.** JMIC/MSCIO repeatedly report GNSS jamming, AIS spoofing and "dark" transits in the Gulf in 2026. Gulf-port counts after 28 Feb may be **under-counts**. The proposal's "mark low counts as uncertain" is the right instinct; it needs a concrete rule. → **Decision D-06.**
7. **Data recency.** PortWatch updates weekly with a lag of about 10 days. Freeze the data on a fixed date (proposal: **download on 3 Dec, freeze**), state the cut-off in the report, and do not re-download after P3 unless all three agree.

---

## 5. Risks and mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| PortWatch API pagination / rate limits | Medium | Page with `resultOffset`; one port per request; cache raw JSON; resume-safe script |
| JMIC PDF tables extract badly | High | Show the extraction side-by-side with the PDF page image at checkpoint; fall back to manual entry for the few rows that fail |
| Official Pakistani data unavailable for some months | High | Keep validation to the months we can source; say so in the report |
| Tableau Prep can't parse PDFs | Certain | Python does *extraction only* (PDF → raw CSV, no cleaning). All *cleaning* happens in Prep, with screenshots |
| Group member copies a chart design from a public tracker | Low/High impact | Originality log: every visual records who designed it and from which question. Never copy GMN/PortWatch dashboards |
| Too little time | Medium | One day of buffer; scope cuts pre-agreed (see master plan §6) |
| Sensitive geopolitical topic | Low | Neutral language; describe, don't blame; cite sources |
