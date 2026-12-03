# Phase 2 · Profiling & Cleaning (Sat 5 – Wed 9 Dec)

Two halves:
1. **Agents profile and propose rules** (parallel, by source) → **Rules approval meeting (Mon 7)**.
2. **Humans build the Tableau Prep flow** following agent-written build sheets, taking screenshots. **Agents verify** Prep output against a Python reference (Tue 8 – Wed 9).

Why this split: cleaning is 20% of the grade and must be *documented with screenshots in the graded tool*. Agents can't drive Prep, but they can make sure every rule is justified by evidence and that the Prep output is correct.

---

## Part 1 · Profiling (agents, parallel lanes A, B, C, D, E; Sat 5 – Sun 6)

Each lane produces `reports/checkpoints/CP2-<lane>-profile.html` containing everything in protocol §3 "Profiling", **plus a proposed rules table**:

| Rule ID | Column(s) | Problem found (with count) | Proposed fix | Options | Rows affected | Before/after examples | Status |
|---|---|---|---|---|---|---|---|

**No rule is applied in Part 1.** STOP after the HTML.

### Rules to investigate (starting list; agents add what they find)

**PortWatch ports (R-A…)**
| ID | Check | Likely fix (to approve) |
|---|---|---|
| R-A1 | `date` type (epoch ms?) | `DATE(DATEADD('second', INT([date]/1000), #1970-01-01#))` (UTC) |
| R-A2 | numeric columns stored as text/float | cast counts → integer, tonnes → float |
| R-A3 | `portname` variants vs `dim_port` | replace with `port_name_std` via join on `port_id` (never by name) |
| R-A4 | `portcalls ≠ sum(type calls)` | count violations; if any, keep the original + add `calls_sum_check` flag |
| R-A5 | negative or impossible values | flag; show each one |
| R-A6 | duplicate (`port_id`,`date`) rows | show them; keep one only if exact duplicates |
| R-A7 | outliers (robust z > 4) | flag, don't delete (D-06b) |
| R-A8 | AIS low-confidence | D-06a two-part rule → `low_confidence`. **CP2-A must show** the distance table (from CP1-E1) + each port's post-28-Feb AIS drop vs baseline, and propose candidate X values (e.g. 250 / 300 / 400 km) with the ports each one includes. Humans pick X. Don't assume Chabahar (~420–430 km) or Muscat (~380 km) is inside any given cutoff |
| R-A9 | NULL import/export while calls > 0 | keep NULL; tooltip note |
| R-A10 | dates outside [2019-01-01, freeze] | filter (show count) |

**Chokepoints (R-K…)**: same as R-A1, A2, A5, A6, A7, plus `n_total ≠ sum(types)`.

**Brent (R-B…)**
| ID | Check | Likely fix |
|---|---|---|
| R-B1 | `"."` values | `IF [DCOILBRENTEU] = "." THEN NULL ELSE FLOAT([DCOILBRENTEU]) END` |
| R-B2 | date column parse | `DATE([observation_date])` |
| R-B3 | weekends/holidays | forward-fill with the bounded join (see "Brent forward-fill in Prep" below); `.` rows removed first; K from the CP1-B max gap (D-08) |
| R-B4 | 2026 spike | real value, so keep; annotate |

**JMIC incidents (R-C…)**
| ID | Check | Likely fix |
|---|---|---|
| R-C1 | multi-line cells split into several rows | merge rows where `date_raw` is empty into the row above (same pdf/page/table) |
| R-C2 | mixed date text ("02 August 2026, UKMTO 103-26") | split → `date`, `ukmto_ref` (regex `UKMTO\s*(\d+)-(\d+)`) |
| R-C3 | vessel type variants ("Tankers", "M/T", "Crude oil tanker", "Bulk Carrier") | map to {Tanker, Bulk carrier, Container, General cargo, Gas carrier, Other, Unknown}; mapping table reviewed by S1 |
| R-C4 | event type variants | map to {Attack, Attempted attack, Seizure/Hijack, Harassment/Suspicious, Advisory, Other} |
| R-C5 | free-text location | keyword → `incident_zone` {Strait of Hormuz, Arabian Gulf, Gulf of Oman, Arabian Sea, Other}; unmatched → "Unknown", listed |
| R-C6 | duplicates across updates | dedup key from CP1-C3 |
| R-C7 | approximate coordinates | only if the location names a port/cape + distance; else zone centroid + `coord_precision = zone` |

**Pakistan official (R-D…)**
| ID | Check | Likely fix |
|---|---|---|
| R-D1 | fiscal/cumulative periods ("Jul–Mar FY26") | map to calendar months; derive monthly only by differencing consecutive cumulatives from the same source; else keep as period total with `period_type = cumulative` |
| R-D2 | units (t, '000 t, million t, TEU) | convert to tonnes / TEU; `unit_std` column |
| R-D3 | entity names (KPT, Karachi Port, PQA, Port Qasim) | map to `port_id` |
| R-D4 | conflicting figures for the same month | keep both, `source_rank` decided by S3 |

---

## Rules approval meeting (Mon 7 Dec, 45 min, all three)
- Walk through each lane's rules table. Mark each rule ✅ approve / ✏️ change / ❌ reject.
- The agent writes the outcomes into `05_decisions_log.md` (one row per rule ID).
- Decide D-06 and D-08 here, using the profile evidence.

---

## Part 2 · Tableau Prep build (humans) + verification (agents), Mon 7 – Wed 9

### 2.1 Agents write the "Prep build sheet" (per branch)
File: `prep/build_sheet_<branch>.md`. For every approved rule, one row:

| Step # | Step name in Prep (use rule ID!) | Step type | Exact action in Prep UI | Calculated field (Tableau syntax) | Expected rows after |
|---|---|---|---|---|---|
| 1 | `IN ports_daily_raw.csv` | Input | Text file → data/raw/portwatch/ports_daily_raw.csv | — | 172,xxx |
| 2 | `R-A1 parse date` | Clean | Create calculated field `date_d` | `DATE(DATEADD('second', INT([date]/1000), #1970-01-01#))` | same |
| … | | | | | |

Branches: `ports`, `chokepoints`, `brent`, `incidents`, `official`, `dim_port`, `dim_date`.

#### Brent forward-fill in Prep (D-08): bounded join, step by step
An unbounded `brent.date <= dim_date.date` join would create ~2.9 million intermediate rows and can freeze a laptop. The bounded version below creates ~20k rows. The Prep join box compares **column to column**, so create helper columns first; don't type arithmetic inside the join box.

| Step | Step name in Prep | Type | Action |
|---|---|---|---|
| 1 | `R-B1 dot to null` | Clean (Brent branch) | `brent_usd = IF [DCOILBRENTEU] = "." THEN NULL ELSE FLOAT([DCOILBRENTEU]) END` |
| 2 | `R-B1b drop null prices` | Clean (Brent branch) | Filter: `NOT ISNULL([brent_usd])`. **Must come before the join**, otherwise `MAX(brent.date)` can land on a `"."` day and return a NULL price. Record the rows removed |
| 3 | `R-B2 date` | Clean (Brent branch) | `brent_date = DATE([observation_date])`; keep only `brent_date`, `brent_usd` |
| 4 | `D-08 helper lower bound` | Clean (dim_date branch) | `date_lb = DATEADD('day', -K, [date])` with **K = 7**, or the max gap from CP1-B if that is larger |
| 5 | `D-08 bounded join` | Join | `dim_date` ⟕ Brent with two conditions: `brent_date <= date` **and** `brent_date >= date_lb` (left join) |
| 6 | `D-08 last trading day` | Aggregate | Group by `date`; `MAX(brent_date)` → `last_trading_date` |
| 7 | `D-08 get price` | Join | Join back to the Brent branch on `last_trading_date = brent_date` → `brent_usd` |
| 8 | `D-08 flag` | Clean | `brent_imputed = [date] <> [last_trading_date]` |
| 9 | `D-08 check` | — | Expected: rows = rows of `dim_date`; `brent_usd` NULL only for dates before the first observation. **Any other NULL means K was too small**: report it, don't patch it |

Rolling means are done later in Tableau Desktop (`WINDOW_AVG`), not in Prep. Weekly Brent for V3 averages **only rows with `brent_imputed = false`**.

### 2.2 Humans build in Tableau Prep
- One flow file: `prep/hormuz_master.tfl`. Name every step with its rule ID.
- **Screenshot protocol** (these go straight into report §d):
  - After each step: the **profile pane** showing the affected column *before* and *after* (Prep shows the change in the Changes pane, so screenshot that too).
  - Save as `prep/screens/<branch>_<step#>_<ruleID>.png`.
  - Write a one-line caption in `prep/screens/captions.md`: what, why, rows affected.
- Outputs: CSV (for agent verification) **and** `.hyper` (for Tableau Desktop) into `data/clean/`.

### 2.3 Agents build the Python reference & compare
1. `scripts/P2_reference_clean.py` applies the *same approved rules* to the raw data.
2. `scripts/P2_compare.py` compares Prep output vs reference: row counts, column sets, per-column sums/min/max/null counts, and a full-key diff (rows only in one side).
3. **CP2-verify HTML:** a green/red table per output; for every mismatch, 10 example rows side by side. → **STOP.**
4. Mismatches are resolved by a human (usually a Prep step that was missed), never by the agent changing the rule.

## CP2 · Cleaning review (Wed 9 Dec)
Exit criteria:
- [ ] Every rule has a status in the decisions log
- [ ] Prep flow runs end-to-end; outputs in `data/clean/`
- [ ] Python reference = Prep output (or every difference explained)
- [ ] Screenshots for every step, with captions
