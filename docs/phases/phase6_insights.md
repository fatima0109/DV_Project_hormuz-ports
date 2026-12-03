# Phase 6 · Insight Extraction & Interpretation (Sat 19 – Mon 21 Dec)

**Target:** 10–12 insights (the rubric asks for 8–12; aim for 12 and cut to the best 10–12). Four per student, so this runs in **3 parallel lanes**.
Each insight **must** point to a specific visual (V1–V12) and the exact interaction state (e.g. "V11, baseline = Mean 2022–24, window = May–Oct").

## 1. Insight card template (`deliverables/insights.md`)

```
### I-<n> · <one-sentence headline with a number>
Type: Pattern | Anomaly | Relationship | Trend      Visual: V<k> (settings: …)
Evidence: <the numbers, from the dashboard, not from memory>
Possible causes: <1–2, phrased as possibilities, with a source if external>
Implication for <stakeholder>: <what they should watch or do>
Caveat: <what could make this wrong: AIS gaps, baseline choice, small n…>
Checked by: <agent check ID> on <date>
```

## 2. Candidate insights to TEST (hypotheses, not conclusions)
Each of these may turn out true, false or "it depends on the baseline". Writing up a hypothesis that **failed** is still a valid insight.

| # | Hypothesis | Visual | Type |
|---|---|---|---|
| H1 | Hormuz transits fell by >90% within N days of 28 Feb and never returned to the 2019–25 range by the freeze date | V1 | Trend |
| H2 | The MoU window (from 18 Jun) produced a visible but short-lived rebound | V1 | Anomaly |
| H3 | Containers vanished first and returned last; tankers/gas carriers led any recovery | V2 | Pattern |
| H4 | Brent and transits move in opposite directions during the shock, but the relationship weakens after April | V3 | Relationship |
| H5 | Attacks clustered in the Strait/Gulf of Oman, not inside the Gulf | V4 | Pattern |
| H6 | Inside-Gulf ports lost most; Gulf-of-Oman ports (Fujairah, Sohar, Khor Fakkan) gained as bypass ports | V5, V6 | Pattern |
| H7 | % change rises with distance from Hormuz up to a point, then flattens (no effect far away) | V7 | Relationship |
| H8 | Some "winners" are winners only because of a few extreme days (distribution shows a long tail, not a shift) | V8 | Anomaly |
| H9 | Karachi's gain shrinks substantially when the baseline changes from 2025 to Mean 2022–24 | V11 | Anomaly/Trend |
| H10 | After subtracting the control median (excess change), Pakistan's gain is still positive / is near zero | V11 | Relationship |
| H11 | Pakistan's rise is tanker/fuel-driven rather than container-driven (or the reverse) | V10 | Pattern |
| H12 | AIS calls track official calls closely before Feb 2026 but diverge after (measurement vs reality) | V12 | Anomaly |
| H13 | Port Qasim cargo tonnes rose while vessel calls didn't: bigger ships, not more ships | V12 + E3.7 | Relationship |

## 3. Agent role in P6 (the "insight checker")
For each draft insight the agent:
1. Recomputes every number in the card from `data/clean/` with Python.
2. Re-runs it under the **other baseline options** and reports whether the headline still holds (robustness line).
3. Flags wording that implies causation ("caused", "because of", "due to") → suggests neutral wording ("coincided with", "after").
4. Writes `reports/checkpoints/CP6-insights.html` with a pass/fail per card. → **STOP.** Humans edit.

## 4. Recommendations (needed for the presentation)
From the final insights derive 3–4 recommendations, one per stakeholder group:
- Port planners (KPT/PQA): e.g. capacity for tanker calls vs containers.
- Importers / OMCs: e.g. which alternative ports kept moving.
- Insurers: e.g. where incidents concentrated over time.
- Analysts: always test against multiple baselines + a control group.
