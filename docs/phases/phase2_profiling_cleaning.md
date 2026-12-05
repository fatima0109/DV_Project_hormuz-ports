# Phase 2 · Profiling & Cleaning (Sat 5 – Wed 9 Dec)

> **Updated after Phase 1 (5 Dec).** Rules now reflect what the raw data actually looks like. Items carried over from Phase 1 are listed in §0.

Two halves:
1. **Agents profile and propose rules** (parallel, by source) → **Rules approval meeting (Mon 7)**.
2. **Humans build the Tableau Prep flow** from agent-written build sheets, taking screenshots. **Agents verify** Prep output against a Python reference (Mon 7 evening – Wed 9).

Why this split: cleaning is 20% of the grade and must be documented with screenshots in the graded tool. Agents can't drive Prep, but they make sure every rule is justified by evidence and that the Prep output is correct.

> **Tableau Prep availability:** Part 1 and the rules meeting don't need Prep. Part 2 does. If Prep is still not activated by Mon 7, ask the instructor for a course key, or use the D-10 emergency backup (Power BI's Power Query, which also records cleaning steps you can screenshot), **with the instructor's OK**.

---

## 0 · Carried over from Phase 1 (must appear in the profiles and at the rules meeting)

| # | Item | Lane | Source |
|---|---|---|---|
| C1 | September 2026 zero-runs: Yanbu, Rabigh, Mina Al Ahmadi + 6 Gulf ports. Real (e.g. Kuwait exports halted) or AIS effect? | A | CP1-A2 §7 |
| C2 | D-06a: choose the distance cutoff X (show candidate X values with the ports each includes) | A | D-06a |
| C3 | Hormuz chokepoint: all 273 days from 28 Feb flagged low-confidence (Q-A-2) | A | Q-A-2 |
| C4 | Brent: missing = blank cells; keep the 2018-12-28 price until after the fill-in; cut 30 Nov and 1 Dec | B | CP1-B |
| C5 | Incidents: K3 de-dup; manual-review pairs 097/098, 113/116; 5 flagged rows (Q-C-10); 080's 6 extra rows; split rows; NSTR/NIL rows; 094/095 mismatches | C | CP1-C3 |
| C6 | Pakistan: Q-D-8 (+70 rows), Q-D-10 (−36), Q-D-14 (−218); 6 failed checks; KPT FY 2023-24 1,751 vs 1,767; "tons" vs "tonnes" | D | CP1-D2 |
| C7 | `dim_port.csv`: Gwadar's note still says "needs Munazza's OK" (approved, Q-E-23); update it and record the new sha256 | E | Lane E |
| C8 | Events and crisis phases are in `data/raw/events/`; they move to `data/clean/` in Phase 3 | E | CP1-E2 |

---

## Part 1 · Profiling (agents, parallel lanes A, B, C, D, E)

Each lane produces `reports/checkpoints/CP2-<lane>-profile.html` containing everything in protocol §3 "Profiling", **plus a proposed rules table**:

| Rule ID | Column(s) | Problem found (with count) | Proposed fix | Options | Rows affected | Before/after examples | Status |
|---|---|---|---|---|---|---|---|

**Read only from `data/raw/` and `data/interim/`. No rule is applied in Part 1.** STOP after the HTML.

### Rules to investigate (starting list; agents add what they find)

**PortWatch ports (R-A…)**, from `ports_daily_raw.csv` (202,160 rows)
| ID | Check | Likely fix (to approve) |
|---|---|---|
| R-A1 | `date` format (use the CP1-A1 answer) | parse to a date type (UTC) |
| R-A2 | numbers stored as text (raw kept as text) | cast counts → integer, tonnes → float |
| R-A3 | `portname` vs `dim_port` | use the `dim_port` name via join on `port_id` (never by name) |
| R-A4 | `portcalls` = sum of types (✅ at CP1) | confirm; flag if any violation |
| R-A5 | negative/impossible values | flag; show each |
| R-A6 | duplicate (`port_id`, `date`) (none at CP1) | confirm |
| R-A7 | outliers, robust z > 4 per port-year (D-06b) | flag, keep; list the top 20 for justification in report §d |
| R-A8 | AIS low-confidence (D-06a, two parts) | **show the distance table + each port's post-28-Feb drop; propose X values (e.g. 250/300/400 km) with the ports each includes.** Day rule: `portcalls = 0` while the trailing 30-day mean ≥ 2. Flagged rows stay in calculations |
| R-A9 | NULL import/export while calls > 0 | keep NULL |
| R-A10 | dates outside [2019-01-01, 2026-11-27] | filter (expect 0 for ports) |
| R-A11 | **zero-runs** (C1): runs of ≥ 14 consecutive zero days at ports that were active before | profile each run (port, start, length, before/after averages); propose options (flag only / low-confidence / exclude from % change), **don't decide** |
| R-A12 | context-only ports (Bandar Abbas, Gwadar) | carry `context_only` from `dim_port`; excluded from % change and rankings |

**Chokepoints (R-K…)**: same as R-A1, A2, A5, A6, A7, plus `n_total` = sum of types, and **cut the 8 rows after 27 Nov**. R-K8: Hormuz `low_confidence` from 28 Feb (Q-A-2, decided).

**Brent (R-B…)**
| ID | Check | Likely fix |
|---|---|---|
| R-B1 | **blank cells = missing** (58 in window); confirm no `"."` | `brent_usd = FLOAT([DCOILBRENTEU])` (blank → NULL); count NULLs |
| R-B1b | drop NULL prices **before** the fill-in join | filter `NOT ISNULL([brent_usd])`; record rows removed |
| R-B2 | date parse | `DATE([observation_date])` |
| R-B3 | weekends/holidays | bounded fill-in join (below), **K = 7** (max gap 5) |
| R-B4 | keep pre-2019 prices until after the fill-in | apply the window filter (2019-01-01 → 2026-11-27) **after** step 8 below, so 2019-01-01 gets the 2018-12-28 price |
| R-B5 | 2026 spike | real; keep; annotate |
| R-B6 | monthly Brent | compute from the cut daily series; `MCOILBRENTEU` cross-check only |

**JMIC incidents (R-C…)**, from `incidents_extracted_raw.csv` (215 rows)
| ID | Check | Likely fix |
|---|---|---|
| R-C1 | text split across pages (3 fragments) | merge each fragment into its parent row (same pdf/table) |
| R-C2 | "NSTR"/"NIL" rows (nothing to report) | remove from incidents, **count them**; keep for running-total checks |
| R-C3 | mixed date text ("02 August 2026, UKMTO 103-26") | split → `date`, `ukmto_ref` |
| R-C4 | vessel type variants | map to {Tanker, Bulk carrier, Container, General cargo, Gas carrier, Other, Unknown}; mapping table reviewed by Saneha |
| R-C5 | event type variants | map to {Attack, Attempted attack, Seizure/Hijack, Harassment/Suspicious, Advisory, Other} |
| R-C6 | free-text location | keyword → `incident_zone` {Strait of Hormuz, Arabian Gulf, Gulf of Oman, Arabian Sea, Red Sea/Gulf of Aden, Other}; unmatched → "Unknown", listed |
| R-C7 | duplicates | **K3** (UKMTO ref + vessel name); show the AZINI merge; manual-review list 097/098, 113/116 |
| R-C8 | rows JMIC's total seems not to count (5) | keep + `jmic_uncounted` flag (Q-C-10, decided) |
| R-C9 | after-freeze incidents | remove incidents dated > 2026-11-27 (expect 1) |
| R-C10 | approximate coordinates | only if the location names a place + distance; else zone centroid + `coord_precision = zone` |
| R-C11 | reconciliation | table: our count vs JMIC running totals vs IMO 121 (27 Oct), with reasons for each gap |

**Pakistan official (R-D…)**, from `official_monthly_raw.csv` (1,589 rows)
| ID | Check | Likely fix |
|---|---|---|
| R-D1 | fiscal/cumulative periods | keep as period totals with `period_start`, `period_end`, `period_type`; derive monthly only by differencing consecutive cumulatives from the same source |
| R-D2 | units (t, '000 t, million t, "tons", TEU) | `value_std` + `unit_std` (tonnes / TEU); "tons" in press = metric tonnes unless stated otherwise (to confirm) |
| R-D3 | entity names | map to `port_id` (Karachi = port543, Port Qasim = port775) |
| R-D4 | conflicting figures (e.g. KPT FY 2023-24 1,751 vs 1,767) | keep both; `source_rank` decided by Munazza |
| R-D5 | Q-D-8 / Q-D-10 / Q-D-14 | present each with rows affected; decide at the meeting |
| R-D6 | V12 table | build `validation_periods`: every official vessel-call period total + matching AIS sum over the same dates (calculated later in Phase 3) |

**Port metadata & events (R-E…)**
| ID | Check | Likely fix |
|---|---|---|
| R-E1 | Gwadar note (C7) | update `label_note`; record the new sha256; re-run `E00_run_all.py` |
| R-E2 | `dim_port` columns complete (zone, control_group, context_only, label_note, dist_hormuz_km, lat, lon) | confirm |
| R-E3 | events/crisis phase dates parse; phases cover every day 2019-01-01 → 2026-11-27 with no gaps/overlaps | confirm |

---

## Rules approval meeting (Mon 7 Dec, ~60 min, all three, type G)
See `phase2_checklist.md` §4 for the agenda. Mark each rule ✅ approve / ✏️ change / ❌ reject; one agent writes the outcomes into `05_decisions_log.md`.

---

## Part 2 · Tableau Prep build (humans) + verification (agents), Mon 7 – Wed 9

### 2.1 Agents write the "Prep build sheet" (per branch)
File: `prep/build_sheet_<branch>.md`. For every **approved** rule, one row:

| Step # | Step name in Prep (use rule ID!) | Step type | Exact action in Prep UI | Calculated field (Tableau syntax) | Expected rows after |
|---|---|---|---|---|---|

Branches: `ports`, `chokepoints`, `brent`, `incidents`, `official`, `dim_port`, `dim_date`.

#### Brent forward-fill in Prep (D-08): bounded join, step by step
The Prep join box compares column to column, so create helper columns first.

| Step | Step name in Prep | Type | Action |
|---|---|---|---|
| 1 | `R-B1 to number` | Clean (Brent) | `brent_usd = FLOAT([DCOILBRENTEU])` (blank → NULL) |
| 2 | `R-B1b drop null prices` | Clean (Brent) | Filter `NOT ISNULL([brent_usd])`. **Before the join** |
| 3 | `R-B2 date` | Clean (Brent) | `brent_date = DATE([observation_date])`; keep `brent_date`, `brent_usd`. **Do not filter to 2019 yet** |
| 4 | `D-08 helper lower bound` | Clean (dim_date) | `date_lb = DATEADD('day', -7, [date])` |
| 5 | `D-08 bounded join` | Join | `dim_date` ⟕ Brent: `brent_date <= date` **and** `brent_date >= date_lb` |
| 6 | `D-08 last trading day` | Aggregate | group by `date`; `MAX(brent_date)` → `last_trading_date` |
| 7 | `D-08 get price` | Join | join back on `last_trading_date = brent_date` |
| 8 | `D-08 flag` | Clean | `brent_imputed = [date] <> [last_trading_date]` |
| 9 | `R-B4 window` | Clean | keep 2019-01-01 → 2026-11-27 |
| 10 | `D-08 check` | — | rows = `dim_date` rows; **no NULL `brent_usd`**. Any NULL means K was too small: report it, don't patch it |

Rolling means are done later in Tableau Desktop (`WINDOW_AVG`). Weekly Brent for V3 uses only `brent_imputed = false`.

### 2.2 Humans build in Tableau Prep
- One flow: `prep/hormuz_master.tfl`; name every step with its rule ID.
- **Screenshots** (for report §d): after each step, the profile pane before/after + the Changes pane → `prep/screens/<branch>_<step#>_<ruleID>.png`; one-line caption in `prep/screens/captions.md` (what, why, rows affected).
- Outputs: CSV (for verification) **and** `.hyper` (for Desktop) into `data/clean/`.

### 2.3 Agents build the Python reference & compare
1. `scripts/P2_reference_clean.py` applies the same approved rules to the raw data.
2. `scripts/P2_compare.py`: row counts, column sets, per-column sums/min/max/null counts, full-key diff.
3. **CP2-verify HTML** per output, green/red, with 10 example rows per mismatch → STOP.
4. Mismatches are resolved by a human (usually a missed Prep step), never by the agent changing a rule.

## CP2 · Cleaning review (Wed 9 Dec, type G)
- [ ] Every rule has a status in the decisions log
- [ ] Prep flow runs end-to-end; outputs in `data/clean/`
- [ ] Python reference = Prep output (or every difference explained)
- [ ] Screenshots for every step, with captions
