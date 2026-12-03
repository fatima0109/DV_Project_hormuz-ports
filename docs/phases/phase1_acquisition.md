# Phase 1 · Data Acquisition (Wed 2 – Sat 5 Dec): 5 parallel lanes

All five lanes start on **Wed 2 Dec** at the same time. Each lane is one agent session + one human reviewer.
Every agent first reads `docs/04_agent_protocol.md` (the rules) and `docs/02_data_sources.md` (the source facts).

| Lane | Source | Reviewer | Writes only to | Checkpoints |
|---|---|---|---|---|
| **A** | PortWatch ports + chokepoints | S2 (ports), S1 (chokepoints) | `data/raw/portwatch/`, `scripts/A*`, `reports/checkpoints/CP1-A*` | CP1-A1, CP1-A2 |
| **B** | FRED Brent | S1 | `data/raw/fred/`, `scripts/B*`, `CP1-B` | CP1-B |
| **C** | JMIC/UKMTO PDFs | S1 | `data/raw/jmic_ukmto/`, `data/interim/jmic_ukmto/`, `scripts/C*`, `CP1-C*` | CP1-C1, CP1-C2, CP1-C3 |
| **D** | Pakistan official | S3 | `data/raw/pakistan_official/`, `scripts/D*`, `CP1-D*` | CP1-D1, CP1-D2 |
| **E** | Port metadata, zones, events | S2 (ports), S1 (events) | `data/raw/portwatch/ports_db*`, `data/raw/events/`, `data/interim/dim_port_draft.csv`, `scripts/E*`, `CP1-E*` | CP1-E1, CP1-E2 |

Dependency: **Lane A's full port download waits for CP1-E1** (approved port list). Lane A may test 3 ports first (Karachi, Jebel Ali, Singapore).

---

## Lane E · Port metadata, zones, events (start first; it unblocks A)

### E1 · Download the PortWatch ports database
1. Request `PortWatch_ports_database/FeatureServer/0/query?where=1=1&outFields=*&f=json` with paging (`resultOffset`, `resultRecordCount=1000`).
   - If the service name returns an error: **STOP**. Open the portal's dataset page, find the "API" link, report the exact URL in the checkpoint.
2. Save raw JSON pages to `data/raw/portwatch/ports_db_page_<n>.json` + `.meta.json`.
3. Flatten to `data/interim/ports_db.csv` (all fields, no cleaning).

### E2 · Build the candidate port list (proposal only, not decided)
1. Get the Hormuz chokepoint lat/lon from `PortWatch_chokepoints_database` (find the row whose name contains "Hormuz"; **show it**).
2. For every port compute `dist_hormuz_km` (haversine).
3. For each candidate name in `03_…md` §3, find matching rows in `ports_db.csv` by *case-insensitive contains*. Output **all** matches, including ambiguous ones (e.g. two "Khalifa" ports).
4. Apply the D-02 rule (e.g. ≥1 call/day in 2024: this requires a quick 2024 count per candidate port from Lane A's test, **or** use the ports DB's activity field if it exists; **ask** which).
5. Produce `data/interim/dim_port_draft.csv`: `port_id, portname_raw, country, ISO3, lat, lon, dist_hormuz_km, proposed_zone, match_confidence (exact/partial/ambiguous), note`.

6. **Port-count check (D-02):** count how many Z1–Z5 ports pass the cutoff at 1, 1.5 and 2 calls/day (2024 average). Don't pick one.
7. **Control-port spillover check (D-02):** for every Z6 candidate (priority: Rotterdam, Antwerp, Busan, Santos, Los Angeles; *to check*: Singapore, Port Klang, Durban; Colombo is excluded), plot monthly calls 2024 → freeze indexed to 2024 = 100. Mark 28 Feb 2026. List any port with a visible break as a question.
8. **Distance table for D-06a:** sort all Z1–Z5 candidates by `dist_hormuz_km`, with lat/lon shown. This table is reused at CP2.

**CP1-E1 HTML must show:** a map (scatter of lon/lat) of the candidate ports coloured by proposed zone, with the Hormuz point marked; the full candidate table; a list of ambiguous matches with options; count per zone; **the port-count-by-cutoff table**; **the control-port index chart** (small multiples); **the distance table**. → **STOP.** The human approves the final list → write `data/clean/dim_port.csv` only after approval.

### E3 · Events table
1. For each candidate event in `02_data_sources.md` (S-E), search for **two independent sources** (official or major outlet) confirming the date.
2. Write `data/raw/events/events_candidates.csv`: `event_date, label, type, source_url_1, source_url_2, quote_under_15_words, confidence`.
3. Flag any event where sources disagree on the date.

**CP1-E2 HTML:** the events on a timeline strip (matplotlib), the table, disagreements highlighted. → **STOP.** Humans choose the final 10–20 events and the `crisis_phase` boundary dates.

---

## Lane A · PortWatch daily ports + chokepoints

### A1 · Probe (before CP1-E1 is done)
1. Query `Daily_Trade_Data/FeatureServer/0/query` with `where=1=1&resultRecordCount=1&outFields=*&f=json`. Save it. **List every field name and its type.**
2. Compare the field names with `02_data_sources.md`. Differences → open question.
3. Download 3 test ports in full (Karachi, Jebel Ali, Singapore; **look up their port IDs in `ports_db.csv`, don't guess**), with paging.
4. Determine: (a) the date format (epoch ms or string?); (b) **are there explicit rows with `portcalls = 0`?** (key evidence for D-07); (c) first and last date available; (d) does `portcalls == sum of type columns` hold?
5. Same probe for `Daily_Chokepoints_Data`: list chokepoint IDs/names; download Hormuz in full.

**CP1-A1 HTML:** field list table; for the 3 ports, a daily line chart 2019→now; a histogram of daily calls; a count of zero-rows vs missing dates (calendar heatmap of missing days); the Hormuz `n_total` daily chart with 28 Feb 2026 marked; answers to (a)–(d). → **STOP.**

### A2 · Full download (after CP1-E1 approval)
1. For each `port_id` in `data/clean/dim_port.csv`: page through all rows from 2019-01-01. Save one raw JSON per port per page, plus a combined `data/raw/portwatch/ports_daily_raw.csv` (no type conversion except keeping everything as text).
2. Chokepoints: Hormuz, Bab el-Mandeb, Suez, Cape of Good Hope (**IDs from the chokepoints DB, shown in CP1-A1**) → `chokepoints_daily_raw.csv`.
3. Make it resume-safe (skip files that exist), with a 0.5 s pause between requests, and retry ×2 on failure, then log and continue to the next port.
4. Record the **freeze date** = max date downloaded (D-09).

**CP1-A2 HTML:** table per port: rows, first date, last date, missing days, sum of calls 2024; bar chart of rows per port; list of failed ports; total rows (expect ≈ n_ports × days). → **STOP.**

---

## Lane B · FRED Brent (short lane)

1. Download `https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU` → `data/raw/fred/DCOILBRENTEU.csv` + meta. Also `MCOILBRENTEU` (monthly).
2. Do **not** convert `"."` yet. Count them.
3. Profile: date range, number of rows, number of `"."`, days of week present, max/min with dates.
4. **Max-gap check (needed for the Prep fill-in join):** after removing `"."` rows, compute the gap in calendar days between consecutive valid observations. Report the **largest gap** and the 10 largest gaps with their dates (expect Christmas/Easter + any `"."` to create the longest ones).

**CP1-B HTML:** line chart 2019→now with 28 Feb 2026 marked; table of the 10 largest daily % moves; count of `"."` values and where they fall (bar by year); weekday distribution; **the gap table and the max gap**. → **STOP.** (Approves raw; cleaning rules come in P2.)

---

## Lane C · JMIC / UKMTO incident PDFs (the hardest lane, give it time)

### C1 · Build the index (no downloads yet except the listing pages)
1. Find the list of "Update NNN to JMIC Advisory Note" PDFs from **ukmto.org** products; also check `mscio.eu/media/documents/` and other mirrors only if UKMTO's listing is incomplete.
2. Produce `data/raw/jmic_ukmto/index.csv`: `update_no, date_in_title, url, mirror_url, found_on`.
3. Note gaps in numbering (e.g. 001 → 111: which are missing?).

**CP1-C1 HTML:** index table, a "coverage" chart (update number vs date), the missing numbers. → **STOP.** Humans decide: all updates, or a subset (e.g. every update that contains the cumulative incident list, which may only need a few recent ones; **the agent should check whether later updates contain the full list since 28 Feb**, as Update 040 on 3 May appears to).

### C2 · Download + extract
1. Download the approved PDFs → `data/raw/jmic_ukmto/pdf/`.
2. For each PDF, find pages with a table whose header contains "Date" and "Vessel" and "Event". Extract with `pdfplumber` (`page.extract_tables()`); if that fails, try `extract_words` + column x-positions.
3. Output `data/interim/jmic_ukmto/incidents_extracted_raw.csv`: `update_no, source_pdf, page, row_in_table, date_raw, vessel_raw, vessel_type_raw, event_type_raw, location_raw, narrative_raw` (exact text, no fixing).
4. Also extract the "Operational Indicators" lines (e.g. "Confirmed maritime attacks… since 1 March: 29") → `indicators_raw.csv` (`update_no, date, indicator_text, value`).

**CP1-C2 HTML:** for 3 random PDFs, the page image beside the extracted rows; extraction success rate per PDF; rows per update; examples of broken rows (multi-line cells split). → **STOP.**

### C3 · De-duplication proposal (no de-dup applied)
1. Propose a key for "same incident": e.g. (`date`, `vessel_type`, `UKMTO ref` if present, normalised location). Show how many groups it creates.
2. Show 10 examples of groups the key merges, and 10 near-misses.
3. Compare the count of unique incidents with IMO's published totals (cite the date of each IMO figure).

**CP1-C3 HTML** → **STOP.** The rule is decided in P2.

---

## Lane D · Pakistan official statistics

### D1 · Find sources (links only)
1. Search kpt.gov.pk, pqa.gov.pk, pbs.gov.pk, the Ministry of Maritime Affairs, plus press articles that quote KPT/PQA official numbers.
2. For each candidate, record `entity, metric (vessel calls / cargo tonnes / TEU / petroleum imports), period covered, granularity, format (PDF/HTML/XLS), url, notes`.
3. **Download nothing big yet.**

**CP1-D1 HTML:** the candidate table grouped by metric, a coverage chart (entity × month grid, coloured where data exists), and a recommendation per metric. → **STOP.** S3 picks the sources (D-04).

### D2 · Collect & transcribe (approved sources only)
1. Download the approved files to `data/raw/pakistan_official/`.
2. Transcribe to `official_monthly_raw.csv` (columns in `02_data_sources.md`), **exactly as written** (keep "Jul–Mar FY26", "36.548 million tonnes").
3. For press-sourced figures: one row per number, with URL and a quote under 15 words.
4. (Optional D2b, only if approved) PQA daily statement sample: download 1 per week; parse "TOTAL SHIPS" lines; show 3 PDFs beside the parsed values first, **STOP**, then do the rest.

**CP1-D2 HTML:** the full raw table; coverage grid; flagged rows (cumulative periods, unit oddities). → **STOP.**

---

## CP1 · Full acquisition review (Sat 5 Dec, all three, 40 min)
- Open each lane's last HTML. Approve or send back.
- Record in `05_decisions_log.md`: freeze date, port list, events list, source choices.
- From now on `data/raw/` is **read-only**.
