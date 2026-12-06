# Phase 2 · Part 2 checklist: build sheets → Tableau Prep build → verification

Put this file in `hormuz-ports\docs\phases\`. Tick `[ ]` → `[x]` as you go.
**Rules are approved** (61 items, type G, in `docs\05_decisions_log.md`). Part 2 turns them into a working Tableau Prep flow, with a screenshot of every step.

| Step | What | Who | Needs Prep? | When |
|---|---|---|---|---|
| 2.1 | Lane E applies the Gwadar fix; Lane A updates its pinned hashes | Agents E, A | No | Now |
| 2.2 | Saneha's 3 hand tasks (38 dates, 17 zones, 20-row spot-check) | Saneha + Lane C | No | Sat/Sun |
| 2.3 | Build sheets + mapping tables + Python reference (per lane) | 5 agents | No | Sat/Sun |
| 2.4 | **Build the flow in Tableau Prep + screenshots** | You (split by branch) | **Yes** | Mon–Tue |
| 2.5 | Verify Prep output = Python reference | Agents | No | Tue–Wed |
| CP2 | Cleaning review | All three (type G) | — | Wed 9 |

> ⚠ **Tableau Prep must work for step 2.4.** If it doesn't by Sunday night: email the instructor (course key, or OK to use the Power BI Power Query backup, D-10).

**Golden rules for Part 2:** paste each prompt into **its own lane's session only** · don't let two sessions edit the decisions log at the same time (if two finish together, answer one, then the other) · you commit, agents don't.

---

## 2.1 · Gwadar fix + pinned hashes (do in this order)

**a) Lane E** (Phase1-Lane E):
```
Apply Q-E-38 A and Q-E-39 A as approved: change Gwadar's label_note at source
(scripts/E07_write_dim_port.py) to "Context only: below 1 call/day in 2024; raw counts only
(Q-E-23)", update the pinned hashes in E00, E13 and E15, run E00_run_all.py, and confirm the
new dim_port.csv sha256 equals 74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446.
Log one row. Don't commit. Stop and tell me the new hash.
```
**b) Then Lane A** (Phase1-Lane A), only after (a) confirms:
```
Lane E has applied Q-E-39: dim_port.csv sha256 is now 74d4dea1...c446. Update the pinned
hash in scripts/A06_download_ports.py and scripts/A09_checkpoint_CP2A.py (Q-E-39), re-run the
A09 integrity check read-only, log one row. Change no data. Don't commit. Stop.
```
**c) Commit:** `git add scripts docs reports data/clean/dim_port.csv` → `git commit -m "Q-E-38/39 applied: Gwadar note, new dim_port hash; Lane A pins updated"` → `git push`

---

## 2.2 · Saneha's hand tasks (Lane C prepares, Saneha decides)

**Lane C** (Phase1-Lane C):
```
Prepare Saneha's three hand tasks as review files; apply nothing.
1) Q-C-12: data/interim/jmic_ukmto/p2/review_dates.csv with the 38 rows: row_id, vessel,
   ukmto_ref, report_date, narrative_date_candidate, narrative excerpt (the sentence with the
   date), and an empty column decision (values: report / narrative / other:YYYY-MM-DD).
2) Q-C-16: review_zones.csv with the 17 Unknown rows: row_id, location_raw, narrative excerpt,
   empty column zone (one of: Strait of Hormuz, Arabian Gulf, Gulf of Oman, Arabian Sea,
   Red Sea/Gulf of Aden, Other).
3) R-C17: pick 20 random incident rows (fixed seed, record it) and make
   reports/checkpoints/CP2-C-spotcheck.html: for each row, the PDF page image beside the
   extracted cells; plus spotcheck.csv with row_id and an empty column per checked field
   (match / mismatch + note).
Make one simple page reports/checkpoints/CP2-C-review.html that explains how to fill the
three CSVs (they open in Excel). Don't commit. Stop.
```
**Saneha:** open the three CSVs in **Excel**, fill the empty column, **save as CSV** (same name). ~1–1.5 h.
Then tell Lane C: `Review files filled (dates, zones, spotcheck). Read them, report the results (rows moved, zones assigned, spot-check error rate), log them, apply nothing yet. Stop.`

---

## 2.3 · Build sheets + mapping tables + Python reference (5 lanes, in parallel)

Paste **each block into its own lane session**. Each lane writes:
- `prep/build_sheet_<branch>.md`: one row per Prep step, for **approved rules only** (format below)
- `prep/mappings/*.csv`: lookup tables Prep joins to (e.g. vessel-type map), instead of long IF chains
- `scripts/P2_reference_<lane>.py`: the same rules in Python, output in `data/interim/<lane>/p2_reference/` (for verification later)
- `reports/checkpoints/CP2-<lane>-buildsheet.html`, then STOP

**Build sheet format (all lanes):**
| Step # | Step name in Prep (rule ID first) | Step type (Input / Clean / Join / Aggregate / Union / Pivot / Output) | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |

**Feasibility tag (all lanes):** for every rule, mark **Prep** (doable in Tableau Prep) / **Desktop** (better as a Tableau Desktop calculation) / **Not feasible in Prep**. **Check the actual Prep functions on Tableau's help site** (e.g. aggregate options, LOD/FIXED, analytic functions) instead of guessing, and note the Prep version assumed. Anything not feasible in Prep is a **question for us, not a switch to Python**. Python for cleaning isn't approved (D-11 covers downloading/extraction only).

### Lane A · branches `ports`, `chokepoints`, `dim_date`
```
PHASE 2, Part 2 (build sheets). Read: docs/phases/phase2_part2_checklist.md §2.3,
docs/phases/phase2_profiling_cleaning.md, and all approved rows in docs/05_decisions_log.md
(rules meeting block, Q-A-10 check row).
Write prep/build_sheet_ports.md, prep/build_sheet_chokepoints.md and
prep/build_sheet_dim_date.md (2019-01-01 → 2026-11-27, one row per day) for the APPROVED
Lane A rules only, in the checklist format, with a feasibility tag per rule. Pay special
attention to how these can be done in Prep: the D-06a day rule (trailing 30-day mean,
excluding the tested day), zero-runs >= 14 days (Q-A-8/Q-A-9), and robust z per port-year
with the 2026 split and the MAD = 0 fallback (Q-A-10/11). For each, give a Prep method if
one exists (e.g. aggregate + join, bounded self-join as for Brent) with expected row counts,
or mark it Desktop / not feasible and list it as a question. Write
scripts/P2_reference_A.py producing the expected outputs into data/interim/A/p2_reference/.
Build reports/checkpoints/CP2-A-buildsheet.html (steps, expected counts, feasibility table,
open questions). Apply nothing to data/clean. Run Python as .venv\Scripts\python.exe.
Don't commit. Stop.
```

### Lane B · branch `brent`
```
PHASE 2, Part 2 (build sheets). Read: docs/phases/phase2_part2_checklist.md §2.3,
docs/phases/phase2_profiling_cleaning.md (Brent bounded join table), and the approved Lane B
rows in docs/05_decisions_log.md (Q-B-3 A, Q-B-4 A, Q-B-5 B).
Write prep/build_sheet_brent.md in the checklist format, following the 10-step bounded-join
recipe (blank = missing, K = 7, window filter AFTER the fill-in, keep last_trading_date), plus
a monthly-Brent output (trading days only). Feasibility tag per rule. Write
scripts/P2_reference_B.py with outputs in data/interim/B/p2_reference/ (daily 2,888 rows,
4 columns; monthly 95 rows). Build reports/checkpoints/CP2-B-buildsheet.html. Apply nothing
to data/clean. Run Python as .venv\Scripts\python.exe. Don't commit. Stop.
```

### Lane C · branch `incidents`
```
PHASE 2, Part 2 (build sheets). Read: docs/phases/phase2_part2_checklist.md §2.3,
docs/phases/phase2_profiling_cleaning.md, and the approved Lane C rows in
docs/05_decisions_log.md.
Write prep/build_sheet_incidents.md for the APPROVED Lane C rules, in the checklist format,
with a feasibility tag per rule. Use lookup tables in prep/mappings/ wherever possible:
vessel_type_map.csv, event_type_map.csv, location_zone_map.csv (one row per distinct raw
location value), and portwatch_type_map.csv defined as: Tanker → Tanker; Gas carrier → Tanker;
Bulk carrier → Dry bulk; Container → Container; General cargo → General cargo;
Other → Other; Unknown → Other.
Where Saneha's review files (review_dates.csv, review_zones.csv) give decisions, the build
sheet joins them as lookup tables (if they're not filled yet, write the step and mark it
"waiting for review").
Q-C-18: propose a zone_points.csv with one representative point per incident_zone and a
documented source for each: use PortWatch chokepoint coordinates where a zone has one
(Strait of Hormuz = chokepoint6; Red Sea/Gulf of Aden = chokepoint4, Bab el-Mandeb), and an
official sea-area reference (e.g. the IHO sea areas via Marine Regions) for the others.
Mark it "proposal, needs Saneha's approval".
Write scripts/P2_reference_C.py with outputs in data/interim/jmic_ukmto/p2_reference/.
Build reports/checkpoints/CP2-C-buildsheet.html. Apply nothing to data/clean.
Run Python as .venv\Scripts\python.exe. Don't commit. Stop.
```

### Lane D · branch `official`
```
PHASE 2, Part 2 (build sheets). Read: docs/phases/phase2_part2_checklist.md §2.3,
docs/phases/phase2_profiling_cleaning.md, and the approved Lane D rows in
docs/05_decisions_log.md.
Write prep/build_sheet_official.md for the APPROVED Lane D rules, in the checklist format,
with a feasibility tag per rule. Use lookup tables in prep/mappings/: unit_map.csv (every unit
as written → unit_std + multiplier), period_map.csv (every period label → period_start,
period_end, period_type), entity_map.csv (→ port543 / port775 / Pakistan), source_rank.csv
(Q-D-23/24). Include the validation_periods output for V12 (Q-D-28 A). Write
scripts/P2_reference_D.py with outputs in data/interim/D/p2_reference/.
Build reports/checkpoints/CP2-D-buildsheet.html. Apply nothing to data/clean.
Run Python as .venv\Scripts\python.exe. Don't commit. Stop.
```

### Lane E · branches `dim_port`, `events`
```
PHASE 2, Part 2 (build sheets). Read: docs/phases/phase2_part2_checklist.md §2.3 and the
approved Lane E rows in docs/05_decisions_log.md.
Write prep/build_sheet_dim_port.md (input dim_port.csv → typed output) and
prep/build_sheet_events.md (events_final.csv + crisis_phase.csv with Pre-war start
2019-01-01 per Q-E-40 A → typed outputs), checklist format, feasibility tag per rule. Write
scripts/P2_reference_E.py with outputs in data/interim/E/p2_reference/. Build
reports/checkpoints/CP2-E-buildsheet.html. Apply nothing to data/clean.
Run Python as .venv\Scripts\python.exe. Don't commit. Stop.
```

**When each lane stops:** send me its summary, especially any **"not feasible in Prep"** questions. Those are the ones we have to settle before you build. Then commit:
```
git add prep scripts reports docs
git commit -m "CP2 build sheets: <lanes>"
git push
```

---

## 2.4 · Build the flow in Tableau Prep (Mon–Tue), suggested split

| Person | Branches | Build sheets |
|---|---|---|
| Fatima | ports, chokepoints, dim_date, dim_port | `build_sheet_ports.md`, `…_chokepoints.md`, `…_dim_date.md`, `…_dim_port.md` |
| Saneha | brent, incidents, events | `build_sheet_brent.md`, `…_incidents.md`, `…_events.md` |
| Munazza | official | `build_sheet_official.md` |

**Working method (each person):**
1. Open Tableau Prep → **New flow**. Each person builds their branches in **their own flow file** first (`prep/flow_<name>.tfl`); the merge into one master flow happens in Phase 3.
2. Follow the build sheet **row by row**. Name each step exactly as the sheet says (rule ID first).
3. **After every step:** take a screenshot (Windows key + Shift + S) showing the **profile pane** for the affected column, plus the **Changes** pane when there is one → save as the file name given in the sheet, into `prep\screens\`. Add a one-line caption to `prep\screens\captions.md`: *step · what · why · rows affected*.
4. Check the **row count** after each step against the sheet's "Expected rows after". If it differs, **stop** and send the screenshot to Claude in the main chat.
5. At the end, add **Output** steps: one CSV **and** one `.hyper` per table, into `data\clean\`, named as the sheet says.
6. Save the flow, then commit: `git add prep` → `git commit -m "Prep flow: <branches> (<name>)"` → `git push`. The `.hyper` files aren't committed (excluded on purpose); the CSVs in `data\clean\` are.

---

## 2.5 · Verify (Tue–Wed)

When a person's outputs are in `data\clean\`, paste into that lane's session:
```
Prep outputs for <branch> are in data/clean/. Run the comparison against your
p2_reference outputs: row counts, column names/types, per-column sum/min/max/null counts, and
a full-key diff (rows only in one side, values that differ). Build
reports/checkpoints/CP2-<lane>-verify.html (green/red per check, 10 example rows per
mismatch). Change nothing. Don't commit. Stop.
```
**Any red:** send me the page. Usually a Prep step was missed or ordered differently; you fix it in Prep, never by changing the rule.

---

## CP2 · Cleaning review (Wed 9, all three, type G)
- [ ] Gwadar fix applied; new hash pinned everywhere
- [ ] Saneha's review files done; results logged
- [ ] Build sheets for all branches; every "not feasible in Prep" question settled
- [ ] Prep flows built; CSV + `.hyper` in `data\clean\`
- [ ] Screenshot + caption for every step
- [ ] All verify pages green (or every difference explained and logged)
- [ ] Commits pushed
