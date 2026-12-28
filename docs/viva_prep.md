# Viva preparation, from zero

> **Read first:** most of this file describes the earlier v2 design (three dashboards). The version being presented is the one in the slides: dashboards D0, D1 and D3 in `tableau/hormuz_ports_FINAL.twbx`, and D2 (Winners and losers) in `tableau/hormuz_D2_improved.twbx`. The baseline there is the **2022-24 average**, not 2025. Use Parts 4 and 5 (data and cleaning) as background only.

Read in this order. Parts 1 to 3 are the story. Parts 4 to 7 are how it was built. Part 8 is practice.

## 1. The project in one minute (learn this by heart)

"In 2026 a war around Iran almost closed the Strait of Hormuz. We asked where the ships went, how fast traffic settled, and how exposed Pakistan's ports are. We cleaned open data in Tableau Prep, joined it, and built three dashboards in Tableau Desktop. Hormuz traffic fell from about 85 ships a day to 6, a 93 percent fall. The other routes did not pick it up. Karachi and Port Qasim carry almost all of Pakistan's sea imports, so the country is very exposed."

## 2. Words you must know

| Word | Simple meaning |
|---|---|
| Strait of Hormuz | Narrow water between Iran and Oman. The only sea exit from the Gulf |
| Chokepoint | A narrow route that many ships must use: Hormuz, Suez, Bab el-Mandeb, Cape of Good Hope |
| Transit | One ship passing a chokepoint |
| Port call | One ship visiting a port |
| AIS | The radio signal ships send with their position. Our ship counts come from it |
| Low confidence | A day where AIS is unreliable (jamming, ships switching off). We flag it, we do not delete it |
| Brent | The main world oil price, in US dollars per barrel |
| Baseline | The normal period we compare against. Dashboard default: the year 2025 |
| Shock date | 28 February 2026, the start of the war |
| Data freeze | 27 November 2026. No data after this |

Crisis phases in order: Pre-war, Shock, Blockade, MoU window (talks), Renewed conflict.

## 3. How the data flows

Raw files → **Tableau Prep** (cleaning) → **Prep merge** (joining) → `.hyper` files → **Tableau Desktop** (dashboards).
Python was used only to **check** that Prep's answers were right, never to make the final data.

Where things are:
- `data/raw` original downloads, never edited
- `data/clean` cleaned outputs
- `prep/*.tfl` the Prep flows
- `tableau/hormuz_ports_FINAL.twbx` and `tableau/hormuz_D2_improved.twbx` **the dashboards to show** (`hormuz_v2.twbx` is the earlier design)
- `docs/05_decisions_log.md` every decision and who approved it

## 4. The data

| Table | One row is | Rows |
|---|---|---|
| Ports daily (PortWatch) | one port on one day, 70 ports | 202,160 |
| Chokepoints daily | one route on one day, 4 routes | 11,552 |
| Ports database | one port (size, trade share, ship mix) | one per port |
| Brent (FRED) | one day | 2,888 |
| Incidents (JMIC, UKMTO) | one attack or event at sea | 213 |
| Crisis events | one key date with a source | 17 |
| Disruptions | one storm, flood, quake or strike | 132 |
| Climate risk | one port, hazard and scenario | 41,025 |
| Official port figures | one published number | 1,623 |

**Grain** means what one row stands for. Always be able to say the grain of a table.

## 5. Cleaning: what and why

| Problem | What we did | Why |
|---|---|---|
| Dates stored as text | Changed to real dates | So time charts and joins work |
| Brent had "." on some days and no weekends | Turned into numbers, filled gaps with last trading price, added `brent_imputed` flag | Every day needs a price, but we must know which are copied |
| Gulf AIS unreliable after the war | `low_confidence` flag. For ports: in zone Z1 or within 300 km of Hormuz from 28 Feb 2026, or a suspicious zero day, or a long zero run | A zero can mean "not seen", not "no ship" |
| Very unusual values | `outlier_flag` when a robust z score is above 4. Values kept | Outliers in a crisis are real information |
| 14 or more zero days in a row at an active port | `zero_run` flag | Looks like a data gap |
| Official figures repeated by many news sites | Kept once, with `n_sources` | Do not count one fact twice |
| Gwadar is tiny (below 1 call a day) | "Context only": raw counts, no percent change | A percent of a tiny number misleads |

Numbers to remember: 11,406 low confidence port days, 964 port outliers, 535 zero run days.

## 6. The merge (joining)

Three outputs:
- `port_day_master`: 202,160 × 50 (port + date + calendar + phase + Brent + incidents)
- `chokepoint_day`: 11,552 × 31
- `validation_v12`: 21 × 21 (official ship counts next to AIS counts)

Say these ideas clearly:
1. **Join types.** Left join keeps every row of the main table. We used left joins so no port day is lost.
2. **Count first, then join.** Some days have several incidents. Joining the raw list repeats port rows: 208,530 rows instead of 202,160 and 42,027 fake port calls. So we counted incidents per day first.
3. **Union** stacks rows (used to add two undated figures to validation). **Join** adds columns.
4. **Checks.** Row counts stayed the same, port calls total 1,528,563 equals the raw file, 39 of 39 reference checks passed.

## 7. Tableau ideas used in our workbook

**Dimension vs measure.** Dimension = a label you group by (port, route). Measure = a number you add or average.

**Relationships vs joins.** Relationships keep tables separate and link them only when a chart needs both, so rows are not duplicated.

**Calculated field.** A formula you write. Example: `Transits Shown = IF [p_unit] = "Vessels" THEN [n_total] ELSE [capacity] END`.

**Parameter.** A value the user picks, used inside formulas. Ours include baseline year, shock date, unit, moving average days.

**LOD expression (FIXED).** Calculates at a level you choose, whatever the chart shows.
`Base Avg = {FIXED [choke_id] : AVG(IF YEAR([date]) = [p_baseline_year] THEN [Transits Shown] END)}`
means "for each route, the average day in the baseline year". `Post Avg` is the same after the shock date.
`Transit Delta % = (Post − Base) / Base` gives the −93%.
`Incidents Once Per Date = {FIXED [date] : MAX([incidents_day])}` stops the same day being counted once per port.

**Table calculation.** Works on the numbers already in the view.
`MA Transits = WINDOW_AVG(SUM([Transits Shown]), -([p_ma_days]-1), 0)` is the 7 day moving average: today and the 6 days before. It smooths weekly noise.

**FIXED vs table calculation** (very common question): FIXED is computed from the data before the chart is drawn. A table calculation is computed after, on the marks shown.

**Order of operations (simple form):** extract filters → data source filters → context filters → FIXED → dimension filters → measure filters → table calculations.

**Actions.** A click on one chart filters or highlights others (A1, A3, A4, A5, A7).

**Extract (`.hyper`).** A fast saved copy of the data. `.twb` is only the design. `.twbx` packs design plus data.

## 8. The twelve visuals

For each, say: the question, the chart, why that chart, the answer.

### Dashboard 1: Where did Gulf shipping go?
| # | Chart | Why this chart | Answer |
|---|---|---|---|
| 1.1 | Map with sized circles | Routes are places. Size shows how big the change is, colour shows loss or gain | Hormuz −93% (85.5 to 6.0). Others barely changed |
| 1.2 | Small multiple lines, 7 day average | Trend over time, one panel per route on the same scale | Traffic fell and stayed low. Brief rise in the MoU window |
| 1.3 | Stacked bars (tanker vs cargo share) | Part of a whole | Hormuz tanker share 56% to 39% |
| 1.4 | Box plot with every day as a dot | Shows spread, not only the average | Median 85 to 4. Boxes do not overlap, though the extremes do |

### Dashboard 2: How exposed is Pakistan?
| # | Chart | Why | Answer |
|---|---|---|---|
| 2.1 | Scatter (import share vs export share) | Two numbers per port | Karachi and Qasim carry about 99.6% of Pakistan's sea imports |
| 2.2 | Treemap | Many categories by size | Mineral products (fuel, ores) top at 291 of 342 study ports |
| 2.3 | Stacked bars of ship mix | Compare composition between ports | Karachi container led (1,359 ships). Qasim more bulk and tanker (990). Gwadar 9 |
| 2.4 | Scatter with log axis | Damage values span huge ranges | Karachi damage USD 2.9m to 35m under RCP8.5 (model) |

### Dashboard 3: What moved with the collapse?
| # | Chart | Why | Answer |
|---|---|---|---|
| 3.1 | Two lines on one time axis | Compare two measures with different units without a dual axis | Weekly r = −0.71. Brent peak USD 138.21 on 7 April |
| 3.2 | Box plot by disruption type | Compare distributions | Cyclone median 6 days, flood 6.5, political events months |
| 3.3 | Scatter | Test a relationship | Wider events are not clearly longer (ρ = 0.24) |
| 3.4 | Weekly stacked bars | Counts over time by type | 213 incidents, 94 in the Strait, 141 attacks, 129 on tankers |

## 9. Design theory (Munzner: What, Why, How)

- **What** is the data: tables, spatial points, event lists. Attributes: categorical (port), ordered (crisis phase), quantitative (calls), temporal (date).
- **Why** is the task: compare, find trend, locate, correlate, summarise.
- **How** is the design: marks (point, line, bar, area) and channels (position, length, colour, size).
- **Most accurate channel** is position on a common scale, then length. Area and colour are weaker. That is why bars and lines carry the key numbers.
- **Colour** has one meaning per chart, for example orange for lost and blue for gained.
- **Overview first, then filter and zoom, then details on demand** (Shneiderman). Our map is the overview, filters narrow, tooltips give details.

## 10. Likely questions and short answers

1. **Why Tableau Prep and not Python?** The course requires it, and the flow shows every step visually. Python only verified.
2. **How do you know the cleaning is right?** We wrote the same rules in Python and compared outputs value by value.
3. **Is your data complete?** No. AIS is weak in the war zone. We flag it and say low counts are not proof of zero.
4. **Did Hormuz traffic move to the Cape?** No evidence. The Cape rose in 2024 because of the Red Sea crisis, and it stayed about 89 a day in 2026.
5. **Does the war cause the oil price rise?** We show correlation (r = −0.71), not cause. Reserve releases and demand also matter.
6. **Why 2025 as baseline?** The last full year before the war. With Jan 2025 to Feb 2026 the fall is 92.8%, so the answer holds.
7. **Why a box plot?** An average hides spread. The box shows the middle half of days.
8. **Why a log scale in 2.4?** A few ports have damage thousands of times larger. A normal axis would squash the rest.
9. **Why no percentages for Gwadar?** Too few calls. One ship would change the percent hugely.
10. **What was hardest?** Unreliable AIS, facts inside PDFs, and avoiding duplicated rows in joins.
11. **What would you improve?** Compare AIS with more official figures, add newer data, and test cause with a model.
12. **What does the validation table show?** AIS counts were about 46% to 74% of official ship calls, so AIS undercounts. Use it for change over time, not exact totals.

## 11. Be careful in the viva

- Show **`tableau/hormuz_ports_FINAL.twbx`** (D0, D1, D3) and **`tableau/hormuz_D2_improved.twbx`** (D2). The demo notes below this line were written for the earlier v2 design.
- The climate figures are model results. Never call them real losses.
- Say "we found a link", not "this caused".
- Examiners ask each person about their own work. Describe what **you** did, and agree with Munazza and Fatima beforehand who explains which part.

## 12. Five day study plan

| Day | Do |
|---|---|
| 1 | Parts 1 to 3. Say the one minute story aloud five times |
| 2 | Open `prep/flow_merge.tfl`, click each step, explain part 6 |
| 3 | Open the workbook, open each calculated field in part 7 (right click > Edit) |
| 4 | For each of the 12 visuals say question, chart, why, answer |
| 5 | Part 10 with a friend asking. Then a 10 minute mock talk with the slides |
