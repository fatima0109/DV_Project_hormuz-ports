# Phase 6 v2 · Insight template mapped to the 12 visuals (design v2)

Written 8 Dec 2026 (Lane S). Replaces the hypothesis list of `phase6_insights.md` (V1–V12) for design v2; the card format and rules there still apply (each insight names one visual and its exact interaction state; a hypothesis that fails is still a valid insight). Visual specs: `docs/phases/phase5_dashboard_v2.md`.

Rubric target: 8–12 insights (aim for 12, one per visual, then keep the best 10–12). Numbers in the "Python check" column were computed from our files on 8 Dec 2026; **they are hypotheses to confirm on the dashboard, not findings**. Write the final number from the screen.

## 1. Card template

```
### I-<visual> · <one-sentence finding with a number>
Visual and state: <1.1 … 3.4>, <parameter values, filters, selection>
Finding:      <what the chart shows, one or two sentences>
Evidence:     <numbers read from the dashboard, with units and period>
Cause:        <1–2 possible causes, phrased as possibilities; cite a source if external>
Implication:  <for which stakeholder, and what they should do or watch>
Caveat:       <what could make this wrong; footnote id (D2–D9, C-1…C-10, R-F…)>
Checked:      <who compared the screen value with the Python check, date>
```

## 2. Insight slots for the 12 visuals

| Slot | Visual · default state | Hypothesis to test (finding) | Python check (8 Dec) | Likely cause to discuss | Implication (stakeholder) | Caveat |
|---|---|---|---|---|---|---|
| I-1.1 | 1.1 map · baseline 2025, shock 28 Feb, Vessels | Hormuz lost about nine-tenths of its daily transits; the other three corridors changed little, so the lost Hormuz traffic was **not** rerouted through them | Hormuz 85.5 → 6.0 /day (−93%); Cape 89.2 → 89.4, Suez 38.8 → 41.5, Bab el-Mandeb 33.7 → 31.9 (vs 1 Jan 2025 – 27 Feb 2026) | Gulf exports have no sea bypass; volume was lost or moved by pipeline (e.g. to Red Sea or Gulf of Oman terminals), not by a longer sea route | Planners: do not count on other corridors replacing Gulf supply; underwriters: Hormuz exposure is a stop, not a detour | D4 low-confidence Hormuz counts (AIS jamming, dark ships); averages, not totals |
| I-1.2 | 1.2 lines · MA 7 days, 2025–2026 | Hormuz traffic did not return to its pre-war level after any event (ceasefire 8 Apr, MoU 18 Jun); the moving average settled at a low level from Q2 2026 | Quarterly Hormuz means: Q1-26 45.6, Q2 8.0, Q3 6.2, Q4 (to 27 Nov) 3.3 | Blockade phases and continued attacks; insurers' war-risk exclusions | Planners: "stabilised at near zero" from about April; plan for months, not weeks | D4; last 7 days provisional (C-9) |
| I-1.3 | 1.3 bars · baseline 2025 | The ships still crossing Hormuz after the shock are mostly cargo, not tankers: the tanker share fell | Tanker share 56.3% (2025) → 39.1% (after 28 Feb) | Tankers are the main target and need war-risk cover; some cargo traffic serves local Gulf trade | OMCs: crude/product supply through Hormuz fell more than total traffic | Shares of a very small number (about 6 ships/day); AIS gaps may hit tankers more |
| I-1.4 | 1.4 box plot · 2025 vs after | The after-shock regime is a different distribution, not a lower mean: the median dropped from 85 to 4 ships/day and the whole 2026 range lies below the 2025 range (first version; see note below) | 2025: median 85, IQR 68–103; after: median 4, IQR 2–7, max 57 | Closure with short openings | Planners: use the 2026 IQR (2–7/day) as the working range | All 273 days low-confidence (D4); dots are days, not ships |
| I-2.1 | 2.1 scatter · Study countries | Pakistan depends on two ports: Karachi and Port Qasim handle about 99.6% of its maritime imports; Karachi alone 72% of exports | Karachi 46.01 / 71.78; Port Qasim 53.57 / 28.14; Gwadar 0.42 / 0.08 | Gwadar is not yet used at scale | Planners: no domestic port can absorb a disruption at Karachi or Qasim; contingency needs the other of the two | Shares are a port's share of its country's trade (definition footnote), Nov 2026 snapshot |
| I-2.2 | 2.2 treemap · Study countries, Top 1 | Mineral products (fuels and ores) dominate the ports in the affected zones, including Karachi and Port Qasim | All ports: Mineral Products top industry at 1,126 of 1,373 ports with data | Gulf and Arabian Sea ports are energy ports | Planners/OMCs: the exposed cargo is fuel first | 698 ports "not reported" (R-F10); top-3 rank, not volume share |
| I-2.3 | 2.3 bars · Fleet seen (ports DB) | Karachi is a container-led port and Port Qasim has a larger dry-bulk and tanker share; Gwadar's traffic is too small to compare | Karachi 1,359 vessels (container 681, tanker 313); Qasim 990 (container 393, dry bulk 317, tanker 250); Gwadar 9 | Port specialisation (Qasim: energy and bulk terminals) | Planners: diverted tankers fit Qasim; containers fit Karachi | Gwadar context only, raw counts (C-5, D1); ports DB counts are vessels seen, not calls |
| I-2.4 | 2.4 scatter · RCP8.5, All hazards | Pakistan's two ports have low downtime today but expected damage rises sharply under warming scenarios; the extreme downtime outliers are elsewhere in the region (Sohar) | Karachi Present 2.94 USD m / 0.80 days → RCP8.5 35.14 / 3.05; Qasim 12.67 / 0.59 → 28.59 / 0.75; Sohar RCP8.5 downtime 34.9 days | Coastal and pluvial flooding; cyclones | Planners/insurers: climate risk is a second, chronic exposure for Karachi | Model output, not observed losses; hazards not modelled are blank (R-F9); Gwadar not in the data |
| I-3.1 | 3.1 panes · Hormuz, Brent spot (FRED) | In 2026, weeks with fewer Hormuz transits had higher Brent prices; the price peak came about five weeks after the shock and prices eased while transits stayed low | Weekly r = −0.71 (48 weeks of 2026); Brent max 138.21 USD on 7 Apr 2026 | Supply fear, then emergency stock release (event E04, 11 Mar) and demand response | OMCs: hedge for the first 1–2 months after a closure; the price effect fades faster than the traffic effect | Correlation, not cause; weekly means of trading days only (D5, D-08); straits.live series are futures (C-6) |
| I-3.2 | 3.2 box plot · ongoing = No | Most natural disruptions are short (cyclones and floods: median about a week), while geopolitical events last months | Medians: TC 6.0 days (n 72), FL 6.5 (14), EQ 0 (32, single-day records), DR 190.5 (4), OT 271 (5, incl. ongoing when switched on) | Natural events end physically; political ones end by negotiation | Underwriters/planners: use different recovery-time assumptions for war risk and weather | n is small for OT and DR; EQ duration is a recording convention (C-3) |
| I-3.3 | 3.3 scatter · Equal size | Events that touched more ports were not clearly longer: wide events are mostly cyclones that pass in days | 44 events touched 0 ports; max 37 ports. Events with ≥ 5 ports: 31 (TC 26, FL 4, OT 1), median duration 6 days. Spearman ρ (ports vs duration, closed events) = 0.24, weak. US ports strike: 17 ports, 1 day | Cyclones cross coasts quickly; strikes are wide but short | Underwriters: accumulation across many ports is usually short-lived; long events are local | Ports listed by PortWatch within a radius, not confirmed closures; no Pakistani port in any event (C-4) |
| I-3.4 | 3.4 weekly bars · all zones | Incidents were concentrated in the Strait of Hormuz, and most involved tankers; test whether weekly counts rise after phase-starting events (E01, E08, E20) | 213 incidents; Strait of Hormuz 94, Arabian Gulf 38, Red Sea/Gulf of Aden 29, Gulf of Oman 26; Attack 141; tankers 129 | Targeting of energy shipping; phase changes after the blockade decisions | Underwriters: premiums should follow phase changes, not a single date | Reports start 1 Mar 2026 (D7: "not covered" before); zone-level positions for 186 of 213 |

Note on I-1.4: the stated hypothesis already fails one check (the ranges overlap). Keep it as an example of a hypothesis tested and corrected; the finding becomes "the 2026 box sits entirely below the 2025 box (IQR 2–7 vs 68–103)".

## 3. Cross-view insights (optional, strongest for the presentation)
- **X-1 (1.1 + 3.1):** the traffic loss was permanent while the price shock was temporary. Select Hormuz on 1.1, go to D3, read 3.1.
- **X-2 (1.3 + 2.3):** the remaining Hormuz traffic is cargo-heavy, and Pakistan's Karachi is container-led; Port Qasim is the tanker-capable port.
- **X-3 (2.4 + 3.2):** chronic climate downtime at Karachi (days/year) vs acute disruptions (days/event): compare scales honestly; they are different measures.

## 4. Rules
- One visual and one interaction state per card; read numbers from the screen.
- Possible causes are possibilities, with a source if external (events table URLs are the first choice).
- Every card has a caveat taken from the footnotes of that visual.
- Assign 4 slots per member by the view they build (View 1: I-1.x, View 2: I-2.x, View 3: I-3.x).
