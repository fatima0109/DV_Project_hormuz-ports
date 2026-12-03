# Phase 4 · Exploratory Data Analysis (Fri 11 – Mon 14 Dec): 3 parallel lanes

All lanes read the **frozen** `data/clean/` files. Nobody writes to `data/clean/`.
Each lane = one student + one agent. The agent explores fast in Python and produces an HTML; the student re-creates the **chosen** EDA charts in Tableau (an "EDA" workbook, separate from the final dashboard) for the report screenshots.

> Each EDA chart in the HTML has 4 lines under it: **Observation** · **Possible explanation** · **What could make this wrong** · **Keep for dashboard? (agent suggests, human decides)**.

## Rubric coverage map (make sure every box is ticked across the three lanes)

| EDA requirement | S1 | S2 | S3 |
|---|---|---|---|
| Distribution of numeric variables | E1.3 | E2.4 | E3.6 |
| Relationships | E1.4, E1.5 | E2.3 | E3.5 |
| Category comparisons | E1.2 | E2.1, E2.5 | E3.3 |
| Time-series patterns | E1.1, E1.6 | E2.6 | E3.1, E3.2 |
| Geographic patterns | E1.7 | E2.2 | — |

---

## Lane S1 · The Hormuz shock (`reports/eda/EDA_S1.html`)
| ID | Analysis | Chart | Notes |
|---|---|---|---|
| E1.1 | Daily Hormuz transits 2019→freeze, 7-day mean, events marked | line | How fast did it fall? Days from 28 Feb to < 20% of the 2025 mean? |
| E1.2 | Transits by vessel type, pre vs each crisis phase | grouped bar (mean/day) | Which types collapsed most? Did tankers recover first (as news in late Aug suggests)? |
| E1.3 | Distribution of daily transits: 2025 vs Mar–May 2026 vs Jun–Jul vs later | histogram / box | Is "recovery" a shift or just a few busy days? |
| E1.4 | Weekly transits vs Brent | scatter, coloured by phase; connected path | Describe, don't claim cause |
| E1.5 | Incidents per week vs transits the following week | scatter + lag table (lags 0–3 weeks) | Descriptive only; small n |
| E1.6 | Re-routing check: Bab el-Mandeb, Suez, Cape transits | indexed lines (2025 = 100) | Did other chokepoints change at the same time? |
| E1.7 | Incident locations by zone and event type | map / bar | Coordinates may be approximate (precision column) |
| E1.8 | Seasonality: Hormuz monthly transits by year (2019–2025) | line per year (cycle plot) | Is Feb→Mar normally flat? (Rules out seasonality as the cause of the drop) |

## Lane S2 · Winners & losers (`reports/eda/EDA_S2.html`)
| ID | Analysis | Chart | Notes |
|---|---|---|---|
| E2.1 | % change per port vs baseline (default mean 2022–24), comparison window | sorted diverging bar | Repeat with baseline 2025. Does the ranking change? |
| E2.2 | Same values on a map | symbol map, diverging colour | Spatial pattern: inside Gulf vs just outside vs far |
| E2.3 | Distance to Hormuz vs % change | scatter + LOWESS/linear fit, Pearson & Spearman r | Report r with caveats (n≈60) |
| E2.4 | Distribution of daily calls by zone, pre vs post | box/violin small multiples | Skew, zeros, low-confidence days |
| E2.5 | Ship-type shift by zone (share of tanker / container / bulk) | 100% stacked bars, 2025 vs 2026 | Did tankers move from Z1 ports to Z2/Z3? |
| E2.6 | Zone-level indexed time series (2022–24 = 100) | multi-line | When did each zone diverge? |
| E2.7 | Control-group spread | dot plot of control ports' % change | Defines "normal" variation for the excess-change measure |
| E2.8 | Outlier review | table of the top 20 flagged port-days + charts around them | Feeds report §d |

## Lane S3 · Pakistan (`reports/eda/EDA_S3.html`), the core question
| ID | Analysis | Chart | Notes |
|---|---|---|---|
| E3.1 | Karachi, Port Qasim, Gwadar daily calls 2019→freeze, 7-day mean | line + band (min–max of 2019, 2022–24 for the same day of year) | Is 2026 outside the historical band? |
| E3.2 | **Was 2025 a weak year?** Compare Jan–Feb and May–Oct of each year 2019–2025 | small table + slope chart | If 2025 was low *before* the war too, the +75% is inflated |
| E3.3 | **Baseline sensitivity:** % change for each baseline (2019, 2022, 2023, 2024, 2025, mean 22–24) | dot plot (rows = baseline, dots = ports + control median) | **This is our headline chart.** Proposal said +75% (vs 2025) and ~+20% (vs 2022); verify both |
| E3.4 | Excess change = Karachi % change − control median | bar per baseline | The fairest single number |
| E3.5 | Validation: AIS monthly calls vs official monthly calls | scatter with 45° line + two-line time chart | Ratio stable? If the ratio changes after Feb 2026, the AIS rise may be partly measurement |
| E3.6 | Ship-type mix at Karachi/Qasim: tanker share before vs after | 100% bars + distribution of daily tanker calls | Is the rise driven by tankers (fuel) or containers (transshipment)? |
| E3.7 | Official cargo tonnes / TEU vs ship calls | indexed lines | Proposal's PQA finding: tonnes up while vessel calls down = bigger ships? |
| E3.8 | Pakistan petroleum imports (PBS) vs Brent | dual line (separate axes clearly labelled) or two stacked panels | Context, not a causal test |

## CP4 · EDA review (Mon 14 Dec, 60 min)
1. Each student presents their HTML (10 min each).
2. Together pick the **12 dashboard visuals** (use `phase5_dashboard.md` as the starting spec; swap any that EDA showed are weak).
3. Write a list of **candidate insights** (aim for 15; P6 picks 10–12).
4. Log the choices in `05_decisions_log.md`.
