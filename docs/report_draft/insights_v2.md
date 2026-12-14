# Phase 4 (CP4) and Phase 6 · Final visuals and insights (design v2)

Drafted 8 Dec 2026 from `docs/phases/phase6_insights_v2.md`, `reports/eda/eda_findings.csv` and the frozen Phase 3 outputs. View 1 and 3.1/3.4 numbers were recomputed from `data/clean/chokepoint_day.hyper` and `incidents_clean.hyper` (`scripts/X02_insight_numbers.py`). View 2 and 3.2/3.3 numbers are the 8 Dec checks on Phase 2 clean files, which the merge did not change.

**Screen check (8 Dec 2026):** each dashboard was opened in Tableau Desktop in its default state. Every headline number shown on screen (titles, subtitles, labels, KPI tiles) matches its card. Two cards were corrected to the screen's state (I-1.1 baseline 2025; I-2.2 study countries). Values that appear only in tooltips (for example Sohar 34.9 days, r = −0.71) were not opened one by one; they come from the same files.

## 1. CP4 · the 12 dashboard visuals

| View | Visual | Chart | Data source |
|---|---|---|---|
| 1 Chokepoint Rerouting Monitor | 1.1 | map of the 4 corridors, change after the shock | DS-A `chokepoint_day` |
| | 1.2 | daily transits, 7-day moving average, event lines | DS-A |
| | 1.3 | vessel-type mix, baseline vs after | DS-A |
| | 1.4 | box plot of daily Hormuz transits, 2025 vs after | DS-A |
| 2 Port Exposure | 2.1 | scatter of import vs export share per port | DS-B `ports_static` |
| | 2.2 | treemap of top industries | DS-B |
| | 2.3 | bars of fleet seen per port | DS-B |
| | 2.4 | climate damage vs downtime, by scenario | DS-B `climate` |
| 3 Disruption Mechanics | 3.1 | Hormuz transits vs Brent, phase bands | DS-A (`brent_usd` from the merge) |
| | 3.2 | box plot of disruption duration by type | DS-C `disruptions` |
| | 3.3 | ports touched vs duration per event | DS-C |
| | 3.4 | weekly incidents by zone | DS-A `incidents_clean` |

These are the 12 visuals of `phase5_dashboard_v2.md`. EDA showed none to be weak enough to swap. One hypothesis is corrected rather than dropped (I-1.4).

**Candidate insights (15):** the 12 cards below, plus cross-view insights X-1, X-2 and X-3 (section 3). The final set is the 12 cards; the X-insights go in the presentation.

## 2. Insight cards (one per visual)

### I-1.1 · Hormuz lost 93% of its daily transits, and the other corridors did not take them over
Visual and state: 1.1, baseline year 2025, shock 28 Feb 2026, measure Vessels (dashboard default)
Finding: Hormuz traffic fell to a fraction of its pre-war level, while the other three corridors changed by a few ships a day, so the lost traffic was not rerouted by sea.
Evidence: Hormuz 85.5 → 6.0 ships/day (−93.0%). Cape of Good Hope 89.5 → 89.4, Suez 38.5 → 41.5, Bab el-Mandeb 33.5 → 31.9 (2025 vs 28 Feb – 27 Nov 2026).
Cause: Gulf exports have no sea route around Hormuz; volume was lost or moved by pipeline to Red Sea or Gulf of Oman terminals.
Implication: Planners should not count on other corridors replacing Gulf supply. For underwriters, Hormuz exposure is a stop, not a detour.
Caveat: Hormuz days after 28 Feb are low-confidence AIS counts (jamming, dark ships; D4). These are averages, not totals. With a 1 Jan 2025 – 27 Feb 2026 baseline instead, Hormuz is 83.1 → 6.0 (−92.8%).
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-1.2 · Hormuz never returned to its pre-war level; only the MoU window brought a partial rebound
Visual and state: 1.2, 7-day moving average, 2025–2026, event lines on
Finding: After the shock, the moving average stayed low through every event. It rose only in the MoU window, then fell again.
Evidence: 2026 quarterly means: Q1 45.6, Q2 8.0, Q3 6.2, Q4 (to 27 Nov) 3.3 ships/day. By phase: Shock 5.1, Blockade 5.2, MoU window 20.4, Renewed conflict 3.9.
Cause: Blockade phases, continued attacks and insurers' war-risk exclusions.
Implication: Planners should plan for months, not weeks: the corridor has stayed near zero since April.
Caveat: D4. The last 7 days are provisional (C-9).
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-1.3 · The ships still crossing Hormuz are less often tankers
Visual and state: 1.3, baseline 2025 vs after 28 Feb 2026, Hormuz selected
Finding: The tanker share of Hormuz transits fell sharply after the shock.
Evidence: Tanker share 56.3% (2025) → 39.1% (28 Feb – 27 Nov 2026).
Cause: Tankers are the main target and need war-risk cover; some cargo ships serve local Gulf trade.
Implication: For oil marketing companies, crude and product flows through Hormuz fell more than total traffic.
Caveat: This is a share of about 6 ships a day. AIS gaps may affect tankers more (D4).
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-1.4 · The 2026 traffic range lies entirely below the 2025 range (hypothesis corrected)
Visual and state: 1.4, Hormuz, 2025 vs after 28 Feb 2026
Finding: The stated hypothesis was that every 2026 day lies below every 2025 day. It fails: the ranges overlap (2026 max 57, 2025 min 31). The boxes do not overlap, so this is a different regime, not just a lower mean.
Evidence: 2025: median 85, IQR 68–103, range 31–133. After: median 4, IQR 2–7, range 0–57.
Cause: Closure with short openings.
Implication: Planners should use the 2026 IQR (2–7 ships/day) as the working range.
Caveat: All 273 days after the shock are low-confidence (D4). The dots are days, not ships.
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-2.1 · Pakistan's sea trade runs through two ports
Visual and state: 2.1, Study countries, Pakistan highlighted
Finding: Karachi and Port Qasim carry almost all of Pakistan's maritime trade; Gwadar barely registers.
Evidence: Import share: Karachi 46.01%, Port Qasim 53.57%, Gwadar 0.42%. Export share: Karachi 71.78%, Port Qasim 28.14%, Gwadar 0.08%.
Cause: Gwadar is not yet used at scale.
Implication: Planners have no domestic port that can absorb a disruption at Karachi or Qasim; a contingency plan has to rely on the other of the two.
Caveat: These are shares of the country's trade (see the definition footnote), from a Nov 2026 snapshot.
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-2.2 · Mineral products (fuels and ores) are the top industry at most ports
Visual and state: 2.2, Study countries (27), Top 1
Finding: The exposed ports, including Karachi and Port Qasim, are energy ports first.
Evidence: Mineral Products is the top industry at 291 of the 342 study-country ports that report one (all ports: 1,126 of 1,373).
Cause: Gulf and Arabian Sea ports are built around energy trade.
Implication: For planners and oil marketing companies, the exposed cargo is fuel first.
Caveat: 698 ports report no industry (R-F10). This is a top-3 rank, not a share of volume.
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-2.3 · Karachi is container-led; Port Qasim takes more dry bulk and tankers
Visual and state: 2.3, Fleet seen (ports DB)
Finding: The two ports specialise, and Gwadar's traffic is too small to compare.
Evidence: Karachi 1,359 vessels (container 681, tanker 313). Port Qasim 990 (container 393, dry bulk 317, tanker 250). Gwadar 9.
Cause: Port Qasim has the energy and bulk terminals.
Implication: For planners, diverted tankers fit Port Qasim and containers fit Karachi.
Caveat: Gwadar is context only, with raw counts (C-5, D1). The ports DB counts vessels seen, not port calls.
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-2.4 · Climate risk is a second, chronic exposure for Karachi
Visual and state: 2.4, RCP8.5, All hazards
Finding: Pakistan's ports lose little time to weather today, but expected damage rises sharply under warming scenarios. The extreme downtime in the region is at Sohar.
Evidence: Karachi: Present 2.94 USD m / 0.80 days → RCP8.5 35.14 USD m / 3.05 days. Port Qasim: 12.67 / 0.59 → 28.59 / 0.75. Sohar RCP8.5 downtime 34.9 days.
Cause: Coastal and pluvial flooding; cyclones.
Implication: For planners and insurers, Karachi's climate damage grows about twelvefold under RCP8.5.
Caveat: These are model outputs, not observed losses. Hazards that were not modelled are blank (R-F9). Gwadar is not in the data.
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-3.1 · Weeks with fewer Hormuz transits had higher Brent, but the price shock faded while traffic stayed low
Visual and state: 3.1, Hormuz, Brent spot (FRED), phase bands on
Finding: Transits and price moved in opposite directions in 2026. The price peaked about five weeks after the shock, then eased while transits stayed near zero.
Evidence: Weekly r = −0.71 (48 weeks of 2026, Brent on trading days only). Brent max 138.21 USD on 7 Apr 2026.
Cause: Supply fear first, then the emergency stock release (event E04, 11 Mar) and the demand response.
Implication: Oil marketing companies should hedge for the first one to two months after a closure; the price effect fades faster than the traffic effect.
Caveat: Correlation, not cause. Weekly means use trading days only (D5, D-08).
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-3.2 · Natural disruptions are short; geopolitical ones last months
Visual and state: 3.2, ongoing = No
Finding: Cyclones and floods typically last about a week; political events last months.
Evidence: Median duration: tropical cyclones 6.0 days (n 72), floods 6.5 (n 14), earthquakes 0 (n 32), droughts 190.5 (n 4), other 271 (n 5).
Cause: Natural events end physically; political events end by negotiation.
Implication: Underwriters and planners should use different recovery-time assumptions for war risk and for weather.
Caveat: n is small for droughts and other events. Earthquake duration is a recording convention (C-3).
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-3.3 · Events that touched more ports were not clearly longer
Visual and state: 3.3, Equal size
Finding: The widest events are mostly cyclones that pass within days, so the number of ports touched says little about duration.
Evidence: Spearman ρ = 0.24 (closed events), weak. Events touching 5 or more ports: 31 (26 cyclones), median 6 days. The US ports strike touched 17 ports for 1 day.
Cause: Cyclones cross coasts quickly; strikes are wide but short.
Implication: For underwriters, accumulation across many ports is usually short-lived; long events are local.
Caveat: Ports are listed by PortWatch within a radius, not confirmed closures. No Pakistani port is in any event (C-4).
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

### I-3.4 · Incidents concentrated in the Strait of Hormuz, and most targeted tankers
Visual and state: 3.4, all zones, weekly bars
Finding: Close to half the incidents happened in the Strait itself, two-thirds were attacks, and tankers were the most frequent target.
Evidence: 213 incidents (1 Mar – 26 Nov 2026). Strait of Hormuz 94, Arabian Gulf 38, Red Sea/Gulf of Aden 29, Gulf of Oman 26. Attacks 141. Tankers 129.
Cause: Energy shipping was targeted deliberately.
Implication: Underwriters should move premiums with phase changes, not with a single date.
Caveat: Reports start 1 Mar 2026 (D7: "not covered" before that). Positions are zone-level for 186 of 213 incidents.
Checked: screen vs data, Claude (Tableau Desktop, hormuz_v2.twb default state), 8 Dec 2026. Headline value matches; tooltip values not opened.

## 3. Cross-view insights (for the presentation)
- **X-1 (1.1 + 3.1):** the traffic loss lasted while the price shock passed: transits fell 93% and stayed there, while Brent peaked on 7 Apr and then eased.
- **X-2 (1.3 + 2.3):** the remaining Hormuz traffic is cargo-heavy, Karachi is container-led, and Port Qasim is the port that can take tankers.
- **X-3 (2.4 + 3.2):** chronic climate downtime at Karachi (days per year) differs from acute disruptions (days per event). These are different measures; compare them only as scales.
