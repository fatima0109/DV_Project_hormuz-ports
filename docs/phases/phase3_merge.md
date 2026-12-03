# Phase 3 · Merge (Wed 9 – Fri 11 Dec): single lane, 4 checkpoints

**Why one lane:** merges are where invisible errors happen. One agent ("Lane M") + one human approver (S2, merge owner) + the other two review each checkpoint HTML.
**Read first:** `03_data_model_and_merge_plan.md` (the design). This file is the *procedure*.

The **humans** do the merge in Tableau Prep (graded, with screenshots); **Lane M** does the same merge in Python, produces the evidence HTML and compares.

---

## Step 3a · Port-day spine (Wed 9)
**Prep:**
1. Input `dim_port` (clean) and `dim_date` (clean; generate in Python if Prep can't: one column `date` from 2019-01-01 to freeze, saved as CSV in `data/clean/dim_date.csv`. *Generation is not cleaning, so a Python-made calendar is fine, but say so in the report*).
2. Add a calculated field `k = 1` to both → **Join on `k = k`** (inner) → this is the cross join (spine).
3. **Left join** spine → cleaned ports on `port_id` and `date`.
4. Calculated field `row_was_missing = ISNULL([portcalls])`.

**Lane M evidence (CP3a HTML):**
- rows: spine = n_ports × n_days? (show the arithmetic)
- uniqueness of (`port_id`,`date`)
- **% missing per port** (bar chart, sorted) and a **port × month heatmap of missing rows**
- D-07 evidence: does PortWatch ever return explicit zero rows for these ports? (count). For 5 ports, show a strip of 60 days around a missing day.
- Options for D-07 with "rows affected" for each → **STOP.**

## Step 3b · Brent on date (Wed 9 – Thu 10)
**Prep:** left join spine → `brent_filled` (from P2 branch) on `date`.
**CP3b HTML:** row count before = after; `brent_usd` null count (should be 0 after the first trading day); chart of Brent vs date with imputed points marked in a different colour; 10 sample rows. → **STOP.**

## Step 3c · Incidents (Thu 10)
**Prep:**
1. From `incidents_clean`: **Aggregate** step, group by `date`, `COUNT(incident_id)` → `incidents_day`. (Optional second aggregate by `date, incident_zone`, pivoted to columns.)
2. Left join master → incidents_day on `date`.
3. Calc: `IF [date] >= #2026-03-01# THEN IFNULL([incidents_day],0) ELSE NULL END`.

**CP3c HTML:** row count before = after; sum of incidents over distinct dates = rows in `incidents_clean`; weekly bar chart of incidents with Hormuz transits overlaid; a **deliberate wrong-join demo** (join incidents *without* aggregating, show inflated row count). This is a great screenshot for the report, because it shows *why* we aggregate. → **STOP.**

## Step 3d · Pakistan monthly validation + derived fields + freeze (Thu 10 – Fri 11)
**Prep:**
1. Filter master to Karachi + Port Qasim → Aggregate by `port_id`, `month = DATETRUNC('month',[date])`: `SUM(portcalls)`, `SUM(portcalls_tanker)`, `SUM(import)`, `SUM(export)`.
2. **Full outer join** with official monthly (vessel calls metric) on `port_id`, `month`.
3. Calcs: `ratio_ais_to_official`, `abs_diff`, `match_status` (both / AIS only / official only).
4. On master: add `crisis_phase` (dates from events decision), `low_confidence` (D-06a), `outlier_flag` (D-06b), `year`, `month`, `doy`.
5. Outputs → `data/clean/`: `port_day_master.hyper/.csv`, `chokepoint_day`, `incidents_clean`, `monthly_validation`, `dim_port`, `events`.

**CP3d HTML:** for every output table: rows, columns, schema; all 8 integrity checks from `03_…md` §6 (green/red); monthly validation chart (AIS calls vs official calls, two lines per port) and a scatter with a 45° line; reconcile total calls per port-year (raw vs master). → **STOP.**

## FREEZE (Fri 11 Dec)
- All three approve CP3d → write `FREEZE: <date>, sha256 of each clean file` into `05_decisions_log.md`.
- From now on nobody changes `data/clean/`. If a bug is found later: log it, fix it in Prep, re-run, and re-run the `P2_compare` + integrity checks. Lead approves.
