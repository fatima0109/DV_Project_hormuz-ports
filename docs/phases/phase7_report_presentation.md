# Phase 7 · Report & Slides (Sun 20 – Thu 24 Dec) · Phase 8 · Rehearse & Submit (Fri 25 – Sat 26)

## 1. Report: outline mapped 1-to-1 to the required sections (a–f)

Target 18–25 pages + appendix. Written as a **Doc**, exported to PDF. Owners in brackets; agents draft from the docs/logs, and humans rewrite in their own words (originality!).

| Required | Section | Contents | Source material | Owner |
|---|---|---|---|---|
| — | Cover + abstract | Title, group, 150-word summary with the headline answer | insights | Lead |
| — | 1. Introduction & problem | Hormuz context (cited), why Pakistan, the core question | proposal, review | S1 |
| **a** | 2. Data abstraction | Table per dataset: source, URL, size, grain, period; attribute table with Munzner types (categorical / ordinal / quantitative / temporal / spatial); dataset types (tables, geometry, event list); **complexity inventory** | `02_…md`, profiles | S1 |
| **b** | 3. Task abstraction | 4–5 questions in action–target form + which visual answers each | `00_…md` §3, V-spec | S2 |
| **c** | 4. Stakeholders | Table: stakeholder · decision they make · what they need · which dashboard | `00_…md` | S2 |
| **d** | 5. Data preparation & cleaning | Per branch: rule ID → problem (count) → fix → **screenshot** → rows affected. Merge design + the "wrong join" demo screenshot. Integrity checks table. Decisions log summary | `prep/screens/`, CP2/CP3 HTML, decisions log | S3 |
| **e** | 6. EDA summary | ~10 charts (from the Tableau EDA workbook) with observations, grouped by distribution / relationship / comparison / time / geography | EDA HTMLs | each student their theme |
| **f** | 7. Dashboard & insights | Screenshot of each dashboard; what–why–how table; each insight card with its screenshot in the right state | P5, P6 | each student |
| — | 8. Limitations & reflection | AIS gaps, estimates, baseline choice, no causal claim, data freeze; how we handled complexity | review | Lead |
| — | 9. Conclusion & recommendations | Answer the core question honestly | P6 | Lead |
| — | Appendix | Full decisions log, rule list, data dictionary, originality log, references | docs | Lead |

Writing rules: neutral wording on the conflict; every external fact cited; no sentence copied from any source; captions under every figure ("Figure 7 – V11, baseline Mean 2022–24").

## 2. Slides: 10-minute talk (~12 slides)

| # | Slide | Speaker | Time |
|---|---|---|---|
| 1 | Title + the question in one line | S1 | 0:20 |
| 2 | Why it matters (Hormuz, Pakistan fuel, 85 → ~6 ships/day) | S1 | 0:40 |
| 3 | Data: 6 sources, grains, ~172k rows; complexity inventory | S1 | 0:50 |
| 4 | Cleaning: 3 hardest problems with before/after screenshots (FRED ".", PDF tables, missing port-days) | S3 | 1:00 |
| 5 | Merge design + "wrong join" demo | S2 | 0:40 |
| 6 | Task abstraction + stakeholders (one table) | S2 | 0:30 |
| 7–9 | **Live dashboard demo**: D1 (S1, 1:00) → D2 (S2, 1:00) → D3 (S3, 1:30) | all | 3:30 |
| 10 | Key insights (top 5) + the baseline test result | S3 | 1:00 |
| 11 | Recommendations per stakeholder | S2 | 0:30 |
| 12 | Reflection: how we handled complexity; limitations | S1 | 0:30 |
| | **Total** | | ≈ 9:40 |

Backup: screenshots of each dashboard state in hidden slides in case the live demo fails.

## 3. Parallel lanes in P7
- Lane R1 (S1 + agent): report §1, §2, §8 + slides 1–3, 12
- Lane R2 (S2 + agent): report §3, §4, §7(D2) + slides 5, 6, 11
- Lane R3 (S3 + agent): report §5, §6(S3), §7(D3) + slides 4, 10
- Agent "proofing" pass (Thu 24): consistency of numbers between report, slides and dashboard; every figure numbered and referenced; every insight cites a visual → `CP7-proof.html` → **STOP**.

## 4. Phase 8: Rehearse & submit
| When | What |
|---|---|
| Fri 25 | Rehearsal 1, timed; list fixes |
| Sat 26 AM | Fixes; rehearsal 2 (must be ≤ 10:00) |
| Sat 26 PM | Submit: `.twbx` (packaged), slides (PDF + PPTX/export), report PDF. Check that every file opens on another laptop |
| Sun 27 | Buffer / official deadline |

Final checklist:
- [ ] `.twbx` opens offline on another machine
- [ ] Report has sections a–f, with cleaning screenshots
- [ ] 10–12 insights, each tied to a visual
- [ ] Slides ≤ 10 min, demo practised, backup screenshots ready
- [ ] Originality log complete
