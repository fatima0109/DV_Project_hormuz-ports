# Insights (Phase 6) — When Hormuz Closed: Which Ports Lost, Which Gained?

All numbers recomputed from `data/clean/` (freeze 27 Nov 2026) by `scripts/Q_insights_cp6.py` on 12 Dec 2026. Default settings unless stated: baseline = pooled mean 2022–24, window = 1 Mar–27 Nov, ship type = All. Wording is descriptive; none of the cards claims a cause.

### I-1 · Hormuz traffic fell to about 6% of its 2025 level within a week and has not come back
Type: Trend      Visual: V1 (D1)
Evidence: 2025 mean 85.5 transits/day; 7-day mean below 20% of that on 6 Mar 2026 (6 days after 28 Feb). Phase means: Shock 5.1, Blockade 5.2, MoU window 20.4, Renewed conflict 3.9. Last 30 days 2.9/day; 15 of 273 days had zero transits.
Possible causes: the conflict and the related risk to shipping (see events table, E-sources).
Implication for importers: plan supply on the assumption that the strait stays largely closed; the data show no return to normal by the freeze date.
Caveat: AIS transit counts can miss vessels that switch off transponders; the drop is too large to be explained by that alone.
Checked by: Q_insights_cp6.py on 12 Dec 2026 — robust (no baseline involved).

### I-2 · The MoU window brought a visible but short rebound (20 transits/day, then 4)
Type: Anomaly      Visual: V1 (D1, colour = phase)
Evidence: mean 20.4/day in the MoU window vs 5.2 in the Blockade before and 3.9 in the Renewed conflict after; still under a quarter of 2025.
Possible causes: the temporary agreement; its end coincided with the drop.
Implication for insurers: short political windows change traffic quickly; cover terms should be reviewable at short notice.
Caveat: phase dates come from our own events table (D-07); a different cut-off would shift the means slightly.
Checked by: Q_insights_cp6.py — robust.

### I-3 · All ship types collapsed at the same time; tankers led the partial recovery
Type: Pattern      Visual: V2 (D1)
Evidence: every type's 7-day mean fell below 20% of its 2025 level between 5 and 7 Mar 2026. In the MoU window tankers recovered to 10.0/day (from 2.0); containers only to 2.1 (from 0.5).
Possible causes: energy cargo has the strongest pull to move when risk eases.
Implication for port planners: the first ships to return after any easing are likely to be tankers.
Caveat: hypothesis H3 ("containers vanished first") is not supported — the timing is the same within two days.
Checked by: Q_insights_cp6.py — robust.

### I-4 · Brent moved opposite to Hormuz traffic, more strongly in March–April than later
Type: Relationship      Visual: V3 (D1)
Evidence: weekly correlation −0.72 for Mar–Apr 2026 and −0.55 for May–Nov 2026; Brent peaked at 138.21 USD on 7 Apr 2026 (71.32 on 27 Feb).
Possible causes: supply expectations; many other drivers of oil prices exist.
Implication for importers: price risk was highest in the first six weeks.
Caveat: correlation on ~40 weeks, no causal claim; Brent uses trading days only (D-08).
Checked by: Q_insights_cp6.py — supports H4.

### I-5 · Most recorded incidents were in the Strait itself, not inside the Gulf
Type: Pattern      Visual: V4 (D1)
Evidence: of 213 incidents, 94 in the Strait of Hormuz, 38 Arabian Gulf, 29 Red Sea/Gulf of Aden, 26 Gulf of Oman.
Possible causes: the strait is the narrowest point that all traffic must pass.
Implication for insurers: risk is concentrated at the chokepoint.
Caveat: 186 incidents only have a zone point (not an exact position) and 20 none; the chart shows sea areas, not exact locations.
Checked by: Q_insights_cp6.py — partly supports H5 (Strait yes; the Gulf of Oman had fewer than the Gulf).

### I-6 · Ports inside the Gulf lost most: median −65%, every baseline
Type: Pattern      Visual: V5, V6 (D2)
Evidence: Zone 1 median between −61% and −68% across the six baselines; Jebel Ali −82.8%, Mina Al Ahmadi −92.6%. 21 of 68 ports fell by more than half.
Possible causes: these ports can only be reached through the strait.
Implication for shippers: inside-Gulf capacity was largely unavailable.
Caveat: port calls count visits, not cargo.
Checked by: Q_insights_cp6.py — robust across baselines.

### I-7 · Only one of three "bypass" ports gained: Khor Fakkan up, Fujairah and Sohar down
Type: Pattern (hypothesis partly failed)      Visual: V6 (D2)
Evidence: Khor Fakkan +25.4% (+18% to +32% across 2022–25 baselines); Port of Sohar −29.3%; Fujairah −45.7%.
Possible causes: Fujairah is mainly a bunkering and tanker port tied to Gulf flows; reasons need further sources.
Implication for importers: being outside the strait did not guarantee more traffic.
Caveat: Khor Fakkan vs 2019 is +664% because 2019 coverage was low there; we do not use that figure.
Checked by: Q_insights_cp6.py — H6 not supported in general.

### I-8 · The further from Hormuz, the smaller the loss — a rank pattern more than a straight line
Type: Relationship      Visual: V7 (D2)
Evidence: Spearman 0.53, Pearson 0.32 (n=68); losses are concentrated within roughly 1,000 km, ports far away scatter around zero.
Implication for planners: exposure is local; distance alone does not explain who gained.
Caveat: one trend line hides zone differences.
Checked by: Q_insights_cp6.py — supports H7.

### I-9 · Karachi gained under every baseline, but the size ranges from +6% to +82%
Type: Anomaly/Trend      Visual: V11 (D3)
Evidence (Mar–Nov): vs 2019 +82.2%, 2022 +5.8%, 2023 +52.7%, 2024 +35.0%, 2025 +55.7%, pooled 2022–24 +28.2%. May–Oct window: +20% (2022) to +99% (2019). The proposal's +75% (vs 2025) reproduces only for May–Oct.
Implication for the report: always state the baseline and window with any Pakistan number.
Caveat: 2025 was Karachi's weakest year of 2022–25, which inflates "vs 2025".
Checked by: Q_insights_cp6.py — supports H9.

### I-10 · After removing the shared trend, Karachi's gain is still positive; Port Qasim's depends on the baseline
Type: Relationship      Visual: V11 (D3), V6 with metric = Excess change
Evidence: control-port median −1% to −8% across baselines. Karachi excess +12 to +83 pp. Port Qasim +12.1% (default), but −4.8% vs 2022.
Implication for KPT/PQA: Karachi's rise is robust; Qasim's should be presented with its baseline.
Caveat: 13 control ports chosen by reasoning, not matching.
Checked by: Q_insights_cp6.py — supports H10 for Karachi only.

### I-11 · Karachi's extra calls are mostly container ships, while the tanker share also rose
Type: Pattern      Visual: V10 (D3)
Evidence: largest absolute increase per day is containers (+0.85 calls/day, Mar–Nov 2026 vs 2025); tanker share 18.7% → 24.3%; container share 54.4% → 52.1%.
Implication for port planners: both container berths and tanker capacity were under extra demand.
Caveat: a call counts once regardless of ship size; cargo volume is not measured here.
Checked by: Q_insights_cp6.py — H11 answered "both".

### I-12 · Ship-tracking counts cover about two-thirds of official calls, and less after February 2026
Type: Anomaly      Visual: V12 (D3)
Evidence: AIS ÷ official 0.46–0.74 over 19 comparable periods; mean 0.66 for periods ending before Mar 2026, 0.52 after (7 periods).
Implication for analysts: use AIS calls as an index of change, not as exact counts.
Caveat: few periods, long and overlapping; official figures differ between sources.
Checked by: Q_insights_cp6.py — supports H12. (H13, tonnes vs calls, not tested: monthly cargo data too sparse.)

## Recommendations (one per stakeholder)
1. **Port planners (KPT, PQA):** prepare for continued above-baseline calls at Karachi, with container berths and tanker capacity both under pressure (I-9, I-11).
2. **Importers / oil marketing companies:** do not assume ports just outside the strait are open alternatives; Khor Fakkan gained but Fujairah and Sohar fell (I-6, I-7).
3. **Insurers:** risk sits at the chokepoint itself and traffic reacts within days to political windows; review terms at short notice (I-2, I-5).
4. **Analysts and media:** quote Pakistan gains with the baseline and window; the same data give +6% or +82% (I-9, I-12).
