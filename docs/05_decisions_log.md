# 05 · Decisions Log (single source of truth)

**How to use:** open decisions list their options and a *recommendation* (not yet applied). Humans write the answer in the **Decision** field. Agents copy every checkpoint answer here **before** continuing.

| Status key | Meaning |
|---|---|
| 🔴 OPEN | not decided; blocking work waits |
| 🟡 PARTLY DECIDED | direction agreed; a parameter is fixed later with evidence at a named checkpoint |
| 🟢 DECIDED | decided, with date and approver |

---

## Phase 0 decisions (decided Tue 1 Dec 2026)

### D-01 · Who is S1 / S2 / S3? 🟢
- **S1 · Hormuz shock:** Saneha Akhtar (V1–V4; chokepoints, Brent, JMIC incidents, events)
- **S2 · Winners & losers:** Fatima Malik (V5–V8; port list, port metadata, control group, merge owner)
- **S3 · Pakistan:** Munazza (V9–V12; Pakistan official data, validation)
- Date: 1 Dec 2026 · Approver: group

### D-02 · Port selection rule and the control group 🟢
- **Decision:** All PortWatch ports in Z1–Z5 with an average of **≥ 1 call/day in 2024**, plus **8–15 control ports (Z6)**.
- **Port-count check:** if the ≥ 1/day cutoff gives far more than ~60 ports (e.g. 90+), Lane E shows the counts at CP1-E1 for cutoffs of 1, 1.5 and 2 calls/day, and humans choose. Never applied automatically.
- **Bandar Abbas:** stays in **Z1** with a note (a 1-port zone would break zone averages and box plots).
- **Control group (Z6):** **Colombo excluded** (transshipment hub, plausible rerouting gainer). Priority goes to truly distant mega-ports: **Rotterdam, Antwerp, Busan, Santos, Los Angeles** (+ similar). **Singapore, Port Klang and Durban are NOT assumed safe.** Lane E must check them at CP1-E1 for rerouting spillover (Asian transshipment for Singapore and Port Klang, the Cape route for Durban) and show the evidence before any is included.
- Date: 1 Dec 2026 · Approver: group

### D-03 · Incident data source 🟢
- **Decision:** JMIC Advisory Note PDFs (via UKMTO). Extract the "Confirmed Maritime Security Incidents List". IMO totals are used **only as validation**.
- At CP1-C1, Lane C checks whether the latest updates contain a **cumulative list since 28 Feb**. If so, parse only those, not 100+ PDFs.
- Date: 1 Dec 2026 · Approver: group

### D-04 · Pakistan official data scope 🟢
- **Decision:** Monthly KPT + PQA vessel calls and cargo tonnes (Jan 2024 → latest) + PBS monthly petroleum imports. **D2b (weekly PQA daily-PDF sample) only if Lane D finishes early.**
- Date: 1 Dec 2026 · Approver: group

### D-05 · Baseline and comparison window 🟢
- **Decision:** Comparison windows **Mar 1 → freeze** (default) and **May–Oct** (switchable). Baseline parameter: 2019, 2022, 2023, 2024, 2025, **Mean 2022–24 (default)**. 2020–21 excluded (COVID).
- **"Mean 2022–24" definition:** pooled mean of **all valid days** in the window across 2022, 2023 and 2024 (one AVG over the pooled days), **not** the average of three yearly averages. Python and Tableau must both use this definition.
- Date: 1 Dec 2026 · Approver: group

### D-06 · AIS low-confidence flag and outlier rule
**6a · low confidence 🟡 (direction agreed; km threshold set at CP2)**
- **Decision (direction):** a two-part rule.
  1. **Region rule:** flag port-days on/after 28 Feb 2026 for ports **inside the Gulf (Z1)** plus ports **within X km of the Hormuz chokepoint point**. **X is chosen at CP2** from a table of each candidate port's straight-line distance + its post-28-Feb AIS drop. *Do not assume any port is included.* Approximate guide: Fujairah, Khor Fakkan and Sohar are ~130–240 km away; Muscat ~380 km; Chabahar ~420–430 km (so a 300 km cutoff would **not** include Chabahar or Muscat).
  2. **Day rule (any port, any date):** flag a day if `portcalls = 0` while the trailing 30-day mean ≥ 2.
- Flagged days **stay in every calculation**. The flag only lightens marks and adds a footnote.
- Pending: the value of X → CP2-A profile.

**6b · outliers 🟢**
- **Decision:** flag |robust z| > 4 (median/MAD) per port-year; keep them; review and justify the top 20 at a checkpoint and in report §d.
- Date: 1 Dec 2026 · Approver: group

### D-07 · Missing port-day rows in PortWatch 🔴 (waiting for evidence)
- Decided **with evidence** at CP1-A1 / CP3a: does the API ever return explicit `portcalls = 0` rows?
- A: missing row = 0 calls. B: missing row = NULL (no data). C: missing = 0 if the port has activity in the surrounding ±3 days, else NULL.
- Note: the Phase 5 formulas use AVG, which gives correct results under either choice.

### D-08 · Brent weekend gaps and rolling-window type 🟢
- **Decision:** forward-fill the last trading-day price onto non-trading days, with a `brent_imputed` flag. 7-day **trailing** means (no look-ahead).
- **V3 rule:** weekly average Brent for V3 (and any weekly Brent aggregate) uses **trading days only** (`brent_imputed = false`). Otherwise Friday's price would count three times.
- Implementation in Prep: the bounded join described in `phases/phase2_profiling_cleaning.md` (2.1), with `"."` rows removed first and a 7-day lower bound (or the max gap found at CP2-B, if larger).
- Date: 1 Dec 2026 · Approver: group

### D-09 · Data freeze 🟢
- **Decision:** download Wed 2 – Thu 3 Dec; freeze = last date in the download. **No re-downloads after CP3d.**
- Date: 1 Dec 2026 · Approver: group

### D-10 · Tool 🟢
- **Decision:** Tableau only (Prep Builder + Desktop). No Power BI.
- Date: 1 Dec 2026 · Approver: group

### D-11 · Python for downloading & PDF extraction only: instructor OK? 🟢
- Action: S1 emails the instructor (task T0.6). All *cleaning* stays in Tableau Prep either way.
- **Decision:** Approved by instructor

---

## Checkpoint decisions (appended by agents)

Approval type: **G** = group meeting · **R** = lane reviewer in chat (see `04_agent_protocol.md` §2a)

| ID | Date | Checkpoint | Question | Decision | Approver | Type |
|---|---|---|---|---|---|---|
| E-Q1 | 3 Dec 2026 | Lane E pre-GO | Source of 2024 call counts | Option A. Lane E queries `Daily_Trade_Data` itself for candidate ports, 2024-01-01 → freeze. Saved under `data/raw/portwatch/laneE_calls*`. These files are evidence for port selection only. | Fatima | R |
| E-Q2 | 3 Dec 2026 | Lane E pre-GO | Z1–Z5 candidate pool and zone rules | Option B, but zones are defined by **geography** (coastline / longitude), not by country. E.g. Saudi Gulf coast = Z1, Saudi Red Sea coast = Z5; UAE west coast = Z1, UAE east coast (Fujairah, Khor Fakkan) = Z2; Iran Gulf coast = Z1, Jask/Chabahar = Z2; India **west coast only** = Z4 (east coast excluded). Lane E proposes the rules, shows them on the map at CP1-E1, and lists every borderline port (e.g. Egyptian Red Sea ports, Khasab) as a question. | Fatima | R |
| E-Q3 | 3 Dec 2026 | Lane E pre-GO | Extra write locations | Accepted. Lane E may also write `data/interim/ports_db.csv`, `data/raw/portwatch/chokepoints_db*`, `data/raw/portwatch/laneE_calls*`, `docs/05_decisions_log.md`, `reports/agent_log_E.md`, and `data/clean/dim_port.csv` (only after approval). | Fatima | R |
| E-Q4 | 3 Dec 2026 | Lane E pre-GO | Control candidates | Option B: propose extra large, distant ports as well. For **every** control candidate show its tanker share and flag (a) big importers of Gulf crude (e.g. Korea, Japan, China, Rotterdam) and (b) oil exporters that may have gained (e.g. Houston, Corpus Christi). Prefer container-heavy hubs spread across regions. Busan must pass the same check. | Fatima | R |
| E-Q5 | 3 Dec 2026 | Lane E pre-GO | Control median and "visible break" | Accepted suggestion: screening median from the 5 priority ports (Rotterdam, Antwerp, Busan, Santos, Los Angeles). Beside each chart show % change Mar→freeze 2026 vs the same window in 2024 **and** in 2025, for all ships and for tankers separately. No pass/fail threshold; agent may mark "look closely" but never excludes anyone. | Fatima | R |
| E-Q6 | 3 Dec 2026 | Lane E pre-GO | Events beyond S-E | Yes. Extra events allowed, marked as extras, max ~25 candidates in total. Prefer official sources (IMO, UKMTO/JMIC, governments) and major news agencies. Single-source events stay in the table, flagged. | Saneha | R |
| Q-E-1 | 3 Dec 2026 | CP1-E1a | Documented service Daily_Trade_Data does not exist (error 499). Which source? | Option A: use https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Ports_Data/FeatureServer for Lane E candidate-port calls, 2024-01-01 → freeze (amends E-Q1). Lane A uses the same dead name and needs to be told. | Fatima | R |
| Q-E-2 | 3 Dec 2026 | CP1-E1a | Ports database has 2,071 ports vs about 1,650 in docs/02. Accept? | Option A: accept all 2,071 rows as the current database. No rows removed. | Fatima | R |
| A-Q1 | 3 Dec 2026 | Lane A pre-GO | D-09 download window ends 3 Dec but A2 waits for CP1-E1 | D-09 amended, approver: Fatima; to be confirmed by the group at CP1. Freeze date = 2026-11-27 (last date in Daily_Ports_Data) for ALL sources. Downloads may continue until Sat 5 Dec, but every dataset is cut at 2026-11-27. If later dates appear, exclude them and report how many rows were cut. | Fatima | R |
| A-Q2 | 3 Dec 2026 | Lane A pre-GO | Two "Singapore" matches in the ports database | Accepted: use port1201 (Singapore), not fso161. | Fatima | R |
| A-Q3 | 3 Dec 2026 | Lane A pre-GO | Lane A interim folder | Accepted: data/interim/A/ if needed. | Fatima | R |
| A-Q4 | 3 Dec 2026 | Lane A pre-GO | D-07 options if every port has a row for every day | Accepted: show the evidence on zeros and ask at CP1-A1. D-07 stays open. | Fatima | R |
| A-Q5 | 3 Dec 2026 | Lane A pre-GO | Approver for the Daily_Ports_Data note (Daily_Trade_Data does not exist) | Accepted: approver Fatima. Lane A uses Daily_Ports_Data instead of Daily_Trade_Data (same fix as Q-E-1). | Fatima | R |
| Q-A-1 | 3 Dec 2026 | CP1-A1 | D-07: no missing port-day rows, so how are explicit zeros treated? | Accepted suggestion, option A: keep every zero as 0 calls; suspicious zeros stay visible through the D-06a day rule (flag only). No values changed. Answers D-07. | User in chat (name not stated; assigned reviewer: Fatima) | R |
| Q-A-2 | 3 Dec 2026 | CP1-A1 | Low-confidence flag for Hormuz zero-transit days / chokepoint_day | Accepted suggestion, option C: flag every Hormuz day from 28 Feb 2026 (273 rows up to the freeze), Hormuz only; all values kept. The other 3 chokepoints would need their own ruling. Not yet applied. | User in chat (name not stated; assigned reviewer: Saneha) | R |
| Q-A-3 | 3 Dec 2026 | CP1-A1 | Tonnage and capacity totals differ from the sum of their types | Accepted suggestion, option A: keep reported totals and type columns unchanged. | User in chat (name not stated; assigned reviewers: Fatima, Saneha) | R |
| Q-A-4 | 3 Dec 2026 | CP1-A1 | Chokepoint IDs for A2 | Accepted suggestion, option A: chokepoint6 (Hormuz), chokepoint4 (Bab el-Mandeb), chokepoint1 (Suez), chokepoint7 (Cape of Good Hope). | User in chat (name not stated; assigned reviewer: Saneha) | R |
| A-Q6 | 3 Dec 2026 | CP1-A1 | Who approved Q-A-1 to Q-A-4 (approver name was not stated)? | Fatima approved all four (Q-A-1, Q-A-2, Q-A-3, Q-A-4). Q-A-2 and Q-A-4 had Saneha as assigned reviewer. | Fatima | R |
| A-Q7 | 3 Dec 2026 | after CP1-A1 | Instruction on the freeze cut for downloads | Freeze date for all sources is 2026-11-27 (amended D-09): download everything, but report the rows after 2026-11-27 that will be cut. | User in chat (name not stated) | R |
| A-Q8 | 3 Dec 2026 | A2 | Should the port download wait for the approved CP1-E1 port list? | Yes: wait for the approved CP1-E1 port list. Do NOT download all 2,071 ports. Lane A stays idle until told that CP1-E1 is approved. | User in chat (name not stated) | R |
| A-Q9 | 3 Dec 2026 | A2 | Approver for A-Q7 (freeze rule), and status of the chokepoint download | Approver for A-Q7: Fatima; to be confirmed by the group at CP1. Chokepoint download approved as done. | Fatima named as approver of A-Q7 | R |
| E-P1 | 3 Dec 2026 | CP1-E1 | Principle 1 | Inclusion follows the rule (inside a zone box AND >= 1 call/day in 2024), not the name. If several rows are in a box and pass, all are in; names only affect labels. | Fatima | R |
| Q-E-3 | 3 Dec 2026 | CP1-E1 | Khalifa (Abu Dhabi) | B: Khalifa Port and Abu Dhabi, both. | Fatima | R |
| Q-E-4 | 3 Dec 2026 | CP1-E1 | Khalifa Bin Salman (Bahrain) | By the rule: Sitrah (port1203) in; Khalifa Bin Salman (0.00) and Mina Salman (0.31) out. Note in dim_port: "Bahrain traffic captured under Sitrah". | Fatima | R |
| Q-E-5 | 3 Dec 2026 | CP1-E1 | Shuwaikh/Shuaiba | A. | Fatima | R |
| Q-E-6 | 3 Dec 2026 | CP1-E1 | Hamad (Doha) | B. | Fatima | R |
| Q-E-7 | 3 Dec 2026 | CP1-E1 | Yanbu | A (cutoff decides: King Fahd in, Yanbu city out). | Fatima | R |
| Q-E-8 | 3 Dec 2026 | CP1-E1 | JNPT and Mumbai one row | A: one row, label "Mumbai-JNPT (combined)". | Fatima | R |
| Q-E-9 | 3 Dec 2026 | CP1-E1 | Santos | A. | Fatima | R |
| Q-E-10 | 3 Dec 2026 | CP1-E1 | Singapore rows | A. | Fatima | R |
| Q-E-11 | 3 Dec 2026 | CP1-E1 | Partial name matches | A: accept all 7; label Los Angeles-Long Beach as combined. | Fatima | R |
| Q-E-12 | 3 Dec 2026 | CP1-E1 | Egyptian Red Sea ports | A. | Fatima | R |
| Q-E-13 | 3 Dec 2026 | CP1-E1 | Eilat, Sudan, Eritrea | A. | Fatima | R |
| Q-E-14 | 3 Dec 2026 | CP1-E1 | Gulf of Aden, Yemen, N Somalia | A. | Fatima | R |
| Q-E-15 | 3 Dec 2026 | CP1-E1 | Ports outside the boxes | A. | Fatima | R |
| Q-E-16 | 3 Dec 2026 | CP1-E1 | Ports at the Strait | A. | Fatima | R |
| Q-E-17 | 3 Dec 2026 | CP1-E1 | Offshore terminal rows | A. | Fatima | R |
| Q-E-18 | 3 Dec 2026 | CP1-E1 | Z1-Z5 cutoff | A: >= 1 call/day (2024 average). | Fatima | R |
| E-P2 | 3 Dec 2026 | CP1-E1 | Principle 2 (controls) | Controls are chosen on PRIOR reasons only, never on their 2026 change (to avoid circularity). Excluded a priori: ports in countries heavily dependent on Gulf crude/LNG (China, Japan, Korea, Taiwan), Singapore (refining/bunkering hub supplied largely by Middle East crude), US oil exporters (Houston, Corpus Christi). Then the busiest remaining ports (2024 calls) per region. | Fatima | R |
| Q-E-19 | 3 Dec 2026 | CP1-E1 | Control ports | C. Controls (13): Rotterdam, Antwerp, Algeciras, Barcelona, Tangier-Mediterranean, Durban, Port Klang, Hong Kong, Los Angeles-Long Beach, New York-New Jersey, Santos, Cartagena, Brisbane. Busan is excluded for the prior reason (Korea), not its numbers. | Fatima | R |
| Q-E-20 | 3 Dec 2026 | CP1-E1 | 'Look closely' ports | A: exclude Corpus Christi (prior: oil exporter). Manzanillo stays eligible, not selected (size). | Fatima | R |
| Q-E-21 | 3 Dec 2026 | CP1-E1 | Singapore, Port Klang, Durban | C: Port Klang and Durban eligible (both selected); Singapore excluded (prior reason in E-P2). | Fatima | R |
| Q-E-22 | 3 Dec 2026 | CP1-E1 | Importer flag | C, NOT blocking: during E3, find one cited source on Gulf crude/LNG dependence for China, Japan, Korea, Taiwan and Singapore, and add it to the report notes. Do not wait for it to write dim_port.csv. | Fatima | R |
| Q-E-23 | 3 Dec 2026 | CP1-E1 | Named ports below cutoff | C with a new column context_only = true for Bandar Abbas and Gwadar: kept in dim_port and shown as raw counts, but excluded from rankings, zone averages and % change. All other ports below the cutoff are out. Gwadar also needs Munazza's OK (PENDING; Munazza may veto). | Fatima | R |
| E-CP1-E1 | 3 Dec 2026 | CP1-E1 | dim_port columns and total | Add columns zone, control_group, context_only, label_note, dist_hormuz_km. Expected total 56 + 2 context-only + 13 controls = 71; if different, stop and show. Then write data/clean/dim_port.csv, log, continue to E3, stop at CP1-E2. | Fatima | R |
| Q-E-35 | 3 Dec 2026 | CP1-E2 | Wikipedia as a source | Wikipedia may be used only to FIND primary sources, never as one of the two required sources. Re-check events whose second source is Wikipedia; if no other source is found, mark them "single-source". | Saneha | R |
| Q-E-36 | 3 Dec 2026 | CP1-E2 | Gulf-dependence note | Yes, download the IEA factsheet PDF and use what it covers. For Singapore, look for one source on its refineries' crude supply; if none, write the reason as "refining and bunkering hub" and note the gap. Non-blocking. | Saneha | R |
| Q-E-37 | 3 Dec 2026 | CP1-E2 | port105 spikes / 2024 cutoff | Do not single out port105. Re-run the >= 1 call/day (2024) cutoff for ALL ports with D-06b outlier days (|robust z| > 4) excluded. Show which ports change status. Do not change dim_port.csv yet. | Fatima | R |
| E-R1 | 3 Dec 2026 | CP1-E2 | Rules for the date questions | Use the date the event took effect for shipping, in Gulf local time. Prefer primary official sources (IMO, UKMTO/JMIC, governments) over news reports. | Saneha | R |
| E-R2 | 3 Dec 2026 | CP1-E2 | Phase boundaries | Phase boundaries only at high-confidence events. | Saneha | R |
| E-CLOCK | 3 Dec 2026 | CP1-E2 | Meaning of 'Gulf local time' | "Gulf local time" = Gulf Standard Time (UAE/Oman, UTC+4) for all event dates. | Saneha | R |
| Q-E-24 | 3 Dec 2026 | CP1-E2 | Final event list | D. Final events (17): E01, E02, E04, E05, E06, E07, E08, E09, E10, E13, E15, E16, E17, E18, E19, E20, E22. Keep confidence and flags in the file. | Saneha | R |
| Q-E-25 | 3 Dec 2026 | CP1-E2 | MoU date (E15) | A (18 Jun). | Saneha | R |
| Q-E-26 | 3 Dec 2026 | CP1-E2 | Breakdown date | E19 stays an event on 8 Jul; the phase boundary uses E20. | Saneha | R |
| Q-E-27 | 3 Dec 2026 | CP1-E2 | PGSA date (E13) | A (5 May; note "officially launched 18 May"; stays medium). | Saneha | R |
| Q-E-28 | 3 Dec 2026 | CP1-E2 | Ceasefire date (E07) | A (8 Apr). | Saneha | R |
| Q-E-29 | 3 Dec 2026 | CP1-E2 | Salalah strike date (E05) | A (11 Mar). | Saneha | R |
| Q-E-30 | 3 Dec 2026 | CP1-E2 | First blacklist date (E22) | A (23 Aug). | Saneha | R |
| Q-E-31 | 3 Dec 2026 | CP1-E2 | Mine-clearance statement (E23) | C (drop E23). | Saneha | R |
| Q-E-32 | 3 Dec 2026 | CP1-E2 | Karachi record (E11) | C (E11 is not an event; Lane D's official monthly data covers it). | Saneha | R |
| Q-E-33 | 3 Dec 2026 | CP1-E2 | Blockade end (E16) | A (18 Jun). | Saneha | R |
| Q-E-34 | 3 Dec 2026 | CP1-E2 | crisis_phase boundaries | B in Gulf Standard Time: E20 = 15 Jul. Phases: Pre-war (< 28 Feb 2026), Shock 28 Feb-12 Apr, Blockade 13 Apr-17 Jun, MoU window 18 Jun-14 Jul, Renewed conflict 15 Jul-27 Nov. Expected days 44/66/27/136. | Saneha | R |
| Q-E-36 | 3 Dec 2026 | CP1-E2 | Dependence note | Accept the note. Taiwan's reason = LNG dependence (no crude figure needed). | Saneha | R |
| Q-E-37 (apply) | 3 Dec 2026 | CP1-E2 | Cutoff rule | Apply: the >= 1 call/day (2024) cutoff is computed with D-06b outlier days (\|robust z\| > 4, per port and year) excluded, for all ports. port105 drops out; dim_port.csv has 70 ports. | Fatima | R |
| E-Q37-result | 3 Dec 2026 | CP1-E2 | Re-run result (scripts/E12_cutoff_rerun.py; reports/checkpoints/CP1-E1_rerun_Q-E-37.csv) | 155 downloaded ports, 114 inside zone boxes: passing zone ports 56 -> 55. Only status change: port105 Bandar-E Pars Terminal (IRN, Z1), 2024 average 1.62 -> 0.71 (9 days excluded). No fail -> pass; 13 controls still pass; context-only ports unchanged. Where MAD = 0 (55 ports, none passing) no day is flagged. Only the 155 downloaded ports were recalculated. | Fatima (rule); result recorded by agent | R |
| C-Q1 | 3 Dec 2026 | Lane C pre-GO | Sample PDFs needed to check for a cumulative list, although C1 says index only | GO accepts option A: up to 4 sample PDFs (latest; latest on or before 27 Nov; one around Update 040; one mid-series) in data/raw/jmic_ukmto/samples/ with meta files. More only with approval. | User in chat (name not stated; assigned reviewer: Saneha) | R |
| C-Q2 | 3 Dec 2026 | Lane C pre-GO | Extra columns in index.csv | GO accepts: add after_freeze, date_source, doc_type (base note 001-26 can be listed). Date left blank if not found. | User in chat (name not stated; assigned reviewer: Saneha) | R |
| C-Q3 | 3 Dec 2026 | Lane C pre-GO | Post-freeze updates, and blocked UKMTO access | GO to the stated plan: a cumulative list found only after 27 Nov is indexed, shown and asked about at CP1-C1; no bot protection is bypassed, and after two failures the exact error is reported and the user is asked before switching to mirrors or manual browsing. | User in chat (name not stated; assigned reviewer: Saneha) | R |
| D-Q1 | 3 Dec 2026 | Lane D pre-GO | Opening sample files during D1 | GO accepts option B: up to one small sample per source family, saved with meta files in data/raw/pakistan_official/samples/; each file's name, URL and size listed. | User in chat (name not stated; assigned reviewer: Munazza) | R |
| D-Q2 | 3 Dec 2026 | Lane D pre-GO | How to mark November 2026 | GO accepts option A: three labels `within`, `straddles freeze` (November 2026, or cumulative periods ending in November), `after freeze`. | User in chat (name not stated; assigned reviewer: Munazza) | R |
| D-Q3 | 3 Dec 2026 | Lane D pre-GO | Extra items in the D1 list | GO accepts option A: list TEU, Gwadar and 2019-2023 availability as optional extras; what gets collected is decided at CP1-D1. | User in chat (name not stated; assigned reviewer: Munazza) | R |
| D-Q4 | 3 Dec 2026 | Lane D pre-GO | What counts as official for the April 2026 TEU record | GO accepts option A: only KPT or government publications, including their verified social media accounts; APP (state news agency) listed separately as semi-official. | User in chat (name not stated; assigned reviewer: Munazza) | R |
| D-Q5 | 3 Dec 2026 | Lane D pre-GO | Official site fails or blocks automated access | GO accepts option A: after two failures report the exact error and ask before using mirrors, web archives or manual browsing; no bot protection is bypassed. | User in chat (name not stated; assigned reviewer: Munazza) | R |
| D-Q6 | 3 Dec 2026 | Lane D pre-GO | Extra write locations | GO accepts option A: Lane D may also write reports/agent_log_D.md, docs/05_decisions_log.md (append only) and data/interim/D/ if needed. | User in chat (name not stated; assigned reviewer: Munazza) | R |
| Q-E-23 (Gwadar) | 3 Dec 2026 | Lane D pre-GO | Munazza's pending OK for Gwadar as context_only (Q-E-23) | "Gwadar OK": not vetoed; Gwadar stays context_only = true. | User in chat, answering the question addressed to Munazza | R |
| Q-C-1 | 3 Dec 2026 | CP1-C1a | ukmto.org blocks scripted access (HTTP 403, Cloudflare). How should the index be built? | C: build the index by script from the mirrors now (mscio.eu, londonpandi.com), then check against a UKMTO listing saved by a person to fill official URLs and confirm missing numbers. | User in chat (name not stated; assigned reviewer: Saneha) | R |
| B-GO | 3 Dec 2026 | Lane B pre-GO | Defaults for unclear points 1-6 (1: full file raw, profile 2019-01-01 → 2026-11-27 plus full-file counts; 2: include the edge gap from the last pre-2019 price, report last price → freeze separately; 3: count each missing-value form separately and raise if not "."; 5: daily % move between consecutive valid prices, ranked by absolute size, gap shown; 6: may also write reports/agent_log_B.md and docs/05_decisions_log.md) | GO. Accept defaults 1-6. | Saneha | R |
| B-Q4 | 3 Dec 2026 | Lane B pre-GO | MCOILBRENTEU and the freeze (point 4) | Keep the monthly file raw; in Phase 2 monthly Brent will be computed from the daily series cut at 2026-11-27, so MCOILBRENTEU is a cross-check only. Note this at CP1-B rather than asking. | Saneha | R |
| Q-B-1 | 3 Dec 2026 | CP1-B | Missing-value marker is a blank cell, not "." | Accepted: FRED uses blank cells, not ".". R-B1 (Phase 2) wording changes to: blank cells = missing (NULL); check that no '.' appears; count blanks. docs/phases files are edited by the humans, not the agent. | Saneha | R |
| B-K | 3 Dec 2026 | CP1-B | K for the Brent bounded join | K = 7 confirmed (max gap 5 days). | Saneha | R |
| B-CUT | 3 Dec 2026 | CP1-B | Daily rows after the freeze | Cutting 2026-11-30 and 2026-12-01 at the freeze is approved. | Saneha | R |
| Q-B-2 | 3 Dec 2026 | CP1-B | Approve the two raw files as the Brent data for the project? | Yes, approve (A): the daily (10,315 rows) and monthly (475 rows) files stay unchanged in data/raw/fred/; rows after 2026-11-27 are cut in Phase 2, not in raw. CP1-B complete. | Saneha | R |
| Q-C-2 | 3 Dec 2026 | CP1-C1 | How to get sample PDFs for the cumulative-list check | A, plus Update 073 as a fifth sample (to test whether 073 is the last cumulative list before the "since last report" format; if 073 has no link, give the nearest number that does). A person downloads 040, 053, 073, 080, 117 in a browser into data/raw/jmic_ukmto/samples/ and saves the UKMTO listing pages into data/raw/jmic_ukmto/listing/. Agent waits until told the files are saved, then checks the question and updates CP1-C1. | Saneha | R |
| Q-C-3 | 3 Dec 2026 | CP1-C1 | Keep search-only rows and third-party mirror links in index.csv? | A: keep search-only rows, clearly marked, until checked against the UKMTO listing. | Saneha | R |
| D1-A1 | 3 Dec 2026 | CP1-D1 (partial) | Open KPT's two plain-http report links (K3, T1) | Yes: open them, read-only. | Munazza | R |
| D1-A2 | 3 Dec 2026 | CP1-D1 (partial) | Download PBS monthly import files | Yes: download the PBS monthly import files (Jan 2024 - Oct 2026). | Munazza | R |
| D1-A3 | 3 Dec 2026 | CP1-D1 (partial) | Karachi April 2026 record (Q-D-5) | No official source: keep as "press-only"; it is not an event (Q-E-32). | Munazza | R |
| D1-A4 | 3 Dec 2026 | CP1-D1 (partial) | Direction for V12 | No official MONTHLY vessel-call series exists, so validation compares AIS calls with official PERIOD totals (fiscal year, Jul-Mar, Oct-Mar, any official monthly figure found in press quoting KPT/PQA), summed over the same dates. Collect every official vessel-call figure with its exact period. Monthly cargo tonnes and TEU from KPT's query are a second view; retry it later. PQA daily PDFs stay a fallback, not approved yet. | Munazza | R |
| Q-D-1 | 3 Dec 2026 | CP1-D1 | Monthly vessel calls | A then C (as approved in D1-A1, D1-A4). Also record the comparison figures (PQA 1,176 and 122) and search for a KPT Oct-Mar figure: INP-WealthPk (11 May 2026) reports KPT ship movements of 1,045 for Oct 2025-Mar 2026 vs 994 a year earlier; record it as press citing KPT, with URL. | Munazza | R |
| Q-D-2 | 3 Dec 2026 | CP1-D1 | KPT monthly cargo and TEU | A: up to 35 monthly KPT tonnage/TEU requests (Jan 2024 - Nov 2026, November labelled "straddles freeze"), with a pause between requests. Retry the April 2026 test at a different time; if it still says "data is updating" after two more tries, stop, report, and fall back to C. | Munazza | R |
| Q-D-3 | 3 Dec 2026 | CP1-D1 | PQA cargo tonnes | B: official FY table + flagged press figures. | Munazza | R |
| Q-D-4 | 3 Dec 2026 | CP1-D1 | PBS petroleum imports | A with the first-file check (stop if petroleum value/quantity is missing). For Nov 2024 and May 2025, show what the summary files contain before using them. Do not collect Nov 2026. | Munazza | R |
| Q-D-6 | 3 Dec 2026 | CP1-D1 | Optional extras | A, plus PBS monthly import files for 2023 (12 files). No Gwadar. No other pre-2024 data. | Munazza | R |
| Q-D-7 | 3 Dec 2026 | CP1-D1 | Label for windows that end after the freeze | A now; in D2 use C (skip mixed windows) if the monthly queries work. | Munazza | R |
| C-FILES | 3 Dec 2026 | CP1-C1 | Where are the browser-saved PDFs and listing page? | Files are in C:/Users/Shining star/Desktop/Data Visualization; copy them in (originals left) and continue. | User in chat (name not stated in this message; assigned reviewer: Saneha) | R |
| Q-C-4 | 3 Dec 2026 | CP1-C1 | Which documents to download in C2 to get every incident up to the freeze? | C (test first). A person saves the Monthly Statistics page and ALL monthly PDFs that exist for Aug-Nov 2026. Check August first; if it holds the incident list, use Update 080 (to 3 Aug) + the monthly reports as the C2 document set and show the plan before downloading anything else. | Saneha | R |
| Q-C-5 | 3 Dec 2026 | CP1-C1 | May Update 118 (29 Nov, after freeze) be used? | A: only for incidents dated on or before 2026-11-27. | Saneha | R |
| C-ROWS | 3 Dec 2026 | CP1-C1 | Row-count mismatches in the sample lists (040 36/37, 073 72/68, 080 85/80) | Do not resolve now; carry to CP1-C3. | Saneha | R |
| C-FILES2 | 3 Dec 2026 | CP1-C1 | Monthly statistics page, monthly PDFs and advisories page saved | Copy them from C:/Users/Shining star/Desktop/Data Visualization and continue. (Message left "[list months]" unfilled.) | User in chat (name not stated; assigned reviewer: Saneha) | R |
| Q-C-6 | 3 Dec 2026 | CP1-C1b | August monthly report not saved. How do we proceed? | C: incident rows come from Update 080 (full list to 3 Aug) plus the "since last report" tables of Updates 081-118 (118 only for incidents dated <= 2026-11-27). Monthly reports are kept for count cross-checks only. Option A skipped. Agent creates reports/checkpoints/C2_download_list.html and downloads nothing itself. | Saneha | R |
| C-C2 | 3 Dec 2026 | C2 | Downloads saved; continue | PDFs for Updates 081-118 and the JMIC Advisories page are in C:/Users/Shining star/Downloads; copy them in and continue with C2. (The "except ..." and page parts of the message were left unfilled.) | User in chat (name not stated; assigned reviewer: Saneha) | R |
| D2-NL | 5 Dec 2026 | CP1-D2 | KPT newsletter downloads | Confirmed: the KPT newsletter downloads were within D1-A4. | Munazza | R |
| Q-D-13 | 5 Dec 2026 | CP1-D2 | INP-WealthPk figures (1,045 vs 994) | Article: https://inp.net.pk/article-detail/inp-wealthpk/kpt-cargo-handling-rises-223-on-strong-dry-bulk-container-growth . Record its figures exactly as written (ship movements 1,045 Oct 2025-Mar 2026 vs 994; cargo 28.335 vs 27.717 million tonnes), flagged as press citing KPT. | Munazza | R |
| D2-COND | 5 Dec 2026 | CP1-D2 | Condition on the Q-D-8..15 acceptances | Q-D-8 A, Q-D-9 A, Q-D-10 B, Q-D-11 A, Q-D-12 A, Q-D-14 B, Q-D-15 A accepted, ON CONDITION that none of them deletes, fills, converts or corrects any value (Phase 1 is raw only). If any suggestion would do that: do not apply it, list it and wait. | Munazza | R |
| Q-D-8 | 5 Dec 2026 | CP1-D2 | PBS gap months | Accepted ON CONDITION that no value is deleted, filled, converted or corrected (Phase 1 is raw only). Option A would fill: NOT applied, waiting. | Munazza | R |
| Q-D-9 | 5 Dec 2026 | CP1-D2 | PBS revisions | Accepted ON CONDITION that no value is deleted, filled, converted or corrected (Phase 1 is raw only). Option A (first publication stays; revision note): no value changes. | Munazza | R |
| Q-D-10 | 5 Dec 2026 | CP1-D2 | KPT cargo/TEU rows beyond fallback C | Accepted ON CONDITION that no value is deleted, filled, converted or corrected (Phase 1 is raw only). Option B would delete 36 rows: NOT applied, waiting. | Munazza | R |
| Q-D-11 | 5 Dec 2026 | CP1-D2 | KPT sources that disagree | Accepted ON CONDITION that no value is deleted, filled, converted or corrected (Phase 1 is raw only). Option A is a Phase 2 selection rule; raw keeps all, no value changes. | Munazza | R |
| Q-D-12 | 5 Dec 2026 | CP1-D2 | V12 comparison set | Accepted ON CONDITION that no value is deleted, filled, converted or corrected (Phase 1 is raw only). Option A selects what V12 compares; no value changes. | Munazza | R |
| Q-D-14 | 5 Dec 2026 | CP1-D2 | Pre-2024 FY rows | Accepted ON CONDITION that no value is deleted, filled, converted or corrected (Phase 1 is raw only). Option B would delete 218 rows: NOT applied, waiting. | Munazza | R |
| Q-D-15 | 5 Dec 2026 | CP1-D2 | Flags in companion file | Accepted ON CONDITION that no value is deleted, filled, converted or corrected (Phase 1 is raw only). Option A: raw columns unchanged. | Munazza | R |
| D2-FAILS | 5 Dec 2026 | CP1-D2 | The 6 failed checks | Missing PBS months, revisions and source inconsistencies stay recorded as found; they go to the Phase 2 rules meeting. Then finish CP1-D2 and stop. | Munazza | R |
| Q-C-7 | 5 Dec 2026 | CP1-C2 | Nine updates missing, about 29 counted incidents not captured | A: download what exists from the UKMTO advisories page into C:/Users/Shining star/Downloads; agent copies in, re-runs the extraction and records remaining gaps with counts from the running totals, then does C3. | Saneha | R |
| Q-C-8 | 5 Dec 2026 | CP1-C2 | Accept the raw extraction as input for C3? | A: accept as written; split, NSTR and NIL rows and the 094/095 mismatches go to Phase 2. | Saneha | R |
| Q-D-8 | 5 Dec 2026 | CP1-D2 | PBS gap months (70 rows) | A: goes to the Phase 2 rules meeting; processed layer only, raw untouched. | Munazza | R |
| Q-D-10 | 5 Dec 2026 | CP1-D2 | KPT default view and daily reports (36 rows) | A: goes to the Phase 2 rules meeting; processed layer only, raw untouched. | Munazza | R |
| Q-D-14 | 5 Dec 2026 | CP1-D2 | FY 2021-22 / 2022-23 web-table rows (218 rows) | A: goes to the Phase 2 rules meeting; processed layer only, raw untouched. | Munazza | R |
| Q-D-16 | 5 Dec 2026 | CP1-D2 | Extra figures in the INP article | A: leave the extra INP figures unrecorded. | Munazza | R |
| CP1-D2 | 5 Dec 2026 | CP1-D2 | Checkpoint approval | CP1-D2 is approved; finish and stop. | Munazza | R |
| A-Q10 | 5 Dec 2026 | A2 | Start the full port download (A2)? | CP1-E1 and CP1-E2 are approved. data/clean/dim_port.csv has 70 ports (sha256 2d69a3029b3074509523277d67da74e7797545aff54262ea9b0288db45376be0; port105 removed by the Q-E-37 rule). Do A2 now: full download 2019-01-01 → 2026-11-27 for every port in dim_port.csv from Daily_Ports_Data (chokepoints are already done). If port105 was downloaded earlier, keep its raw file but exclude it from the combined output and CP1-A2 counts. Stop at CP1-A2. | Fatima | R |
| CP1-E2-approval | 5 Dec 2026 | CP1-E2 | Checkpoint approval | CP1-E2 approved. Make the Lane E pipeline reproducible: scripts/E00_run_all.py runs every Lane E script in the correct order (E12/E13 after E07) so a full re-run produces the 70-row dim_port.csv with sha256 2d69a302...; run once from scratch, confirm the hash, log, stop. Change no data or decisions. | Saneha | R |
| Q-E-23 (Gwadar) | 5 Dec 2026 | CP1-E2 | Gwadar as context-only (was pending) | Munazza approves Q-E-23 (Gwadar context-only). | Munazza | R |
| Q-C-9 | 5 Dec 2026 | CP1-C3 | Which de-duplication key goes to Phase 2? | A (K3, reference + vessel name). In Phase 2, show whether K3 catches the AZINI repeat; any known duplicate K3 misses goes to a manual-review list for the rules meeting. | Saneha | R |
| Q-C-10 | 5 Dec 2026 | CP1-C3 | Five rows JMIC's running total appears not to count | A: keep and flag. | Saneha | R |
| Q-C-11 | 5 Dec 2026 | CP1-C3 | Which IMO figures are validation totals? | B: IMO pages plus the Seatrade article saved by the user in C:\Users\Shining star\Downloads; copy it in and confirm the 121 figure (record exactly as written). Then finish CP1-C3 and stop; Lane C complete after this. | Saneha | R |
| Q-A-5 | 5 Dec 2026 | CP1-A2 | Approve the A2 files as the PortWatch raw data? | A: approve the downloaded files as the project's raw PortWatch data. The September zero-runs (Yanbu, Rabigh, Mina Al Ahmadi and the other Gulf ports) go to CP2 profiling as an open item; change nothing now. Lane A (Phase 1) is complete. Do not commit (the user commits). Stay idle. | Fatima | R |
| CP1-G1 | 5 Dec 2026 | CP1 group review | D-09 amended freeze date | D-09 confirmed: freeze date 2026-11-27 for all sources. | Saneha, Fatima, Munazza | G |
| CP1-G2 | 5 Dec 2026 | CP1 group review | Port list | Port list confirmed: dim_port.csv, 70 ports (sha256 2d69a302...). | Saneha, Fatima, Munazza | G |
| CP1-G3 | 5 Dec 2026 | CP1 group review | Events and crisis phases | Events and crisis phases confirmed: 17 events; Shock 28 Feb–12 Apr, Blockade 13 Apr–17 Jun, MoU window 18 Jun–14 Jul, Renewed conflict 15 Jul–27 Nov (Gulf Standard Time). | Saneha, Fatima, Munazza | G |
| CP1-G4 | 5 Dec 2026 | CP1 group review | Incident source and de-dup key | Incident source confirmed: JMIC Update 080 + "since last report" tables (214 incidents to freeze); K3 proposed as de-dup key for Phase 2. | Saneha, Fatima, Munazza | G |
| CP1-G5 | 5 Dec 2026 | CP1 group review | V12 validation basis | V12 validation uses official period totals (no official monthly vessel-call series). | Saneha, Fatima, Munazza | G |
| CP1-G6 | 5 Dec 2026 | CP1 group review | CP1 status | CP1 COMPLETE: data/raw/ is now read-only. Change no data. Don't commit. Stop. | Saneha, Fatima, Munazza | G |
| C-P2-GO | 5 Dec 2026 | Phase 2 Part 1 (Lane C) | Kickoff: profile incidents_extracted_raw.csv and indicators_raw.csv | Apply no rule. Produce CP2-C-profile.html with the profile and a proposed rules table R-C1..R-C11 (mapping tables, zone rules with unmatched values, K3 and manual-review pairs 097/098 and 113/116, NSTR/NIL counts, reconciliation to JMIC totals and IMO 121). Do not commit. Stop at CP2-C-profile. | User in chat (name not stated; assigned reviewer: Saneha) | R |
| A-Q11 | 5 Dec 2026 | CP2-A-profile | Answers to Q-A-6 to Q-A-11 | These questions go to the group rules meeting; don't apply anything. Open Phase 2 questions written to reports/checkpoints/CP2-A-questions.md. Lane A stays idle; no commit. | User in chat (name not stated) | R |
| CP2-B-defer | 5 Dec 2026 | CP2-B-profile | Handling of Q-B-3, Q-B-4, Q-B-5 | These questions go to the group rules meeting; apply nothing. Open Phase 2 questions written to reports/checkpoints/CP2-B-questions.md. Lane B stays idle. No commit. All three questions remain open. | User in chat (name not stated; assigned reviewer: Saneha) | R |
| CP2-D-defer | 5 Dec 2026 | CP2-D-profile | Handling of Q-D-8, Q-D-10, Q-D-14, Q-D-17 to Q-D-28 | These questions go to the group rules meeting; don't apply anything. Write all your open Phase 2 questions to reports/checkpoints/CP2-D-questions.md (ID, question, every option with rows affected, suggestion with reason, who should decide; plain text). Then stay idle. Don't commit. All 15 questions remain open. | User in chat (name not stated) | R |
| CP2-E-defer | 5 Dec 2026 | CP2-E-profile | Handling of Q-E-38, Q-E-39, Q-E-40 | These questions go to the group rules meeting; don't apply anything. Open Phase 2 questions written to reports/checkpoints/CP2-E-questions.md (ID, question, options with rows affected, suggestion, who decides). Stay idle. Don't commit. | User in chat (name not stated) | R |
| C-P2-Q | 5 Dec 2026 | CP2-C-profile | Answers to Q-C-12..21 | Not answered here: they go to the group rules meeting; apply nothing. Agent writes all open Phase 2 questions to reports/checkpoints/CP2-C-questions.md, then stays idle. Do not commit. | User in chat (name not stated; assigned reviewer: Saneha) | R |
| Q-E-38 | 5 Dec 2026 | CP2 rules meeting | R-E1: new Gwadar label_note text | A: "Context only: below 1 call/day in 2024; raw counts only (Q-E-23)" (port431, 1 row). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-E-39 | 5 Dec 2026 | CP2 rules meeting | R-E1: how to apply the Gwadar change | A: change the text in scripts/E07_write_dim_port.py and update the pinned hashes in E00, E13 and E15. Lane A must also update the pinned hash in A06 and A09. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-E-40 | 5 Dec 2026 | CP2 rules meeting | R-E3: blank Pre-war start date | A: fill start_date = 2019-01-01 and days = 2615 in the clean copy made in Phase 3 (item C8); raw file unchanged. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-E2 | 5 Dec 2026 | CP2 rules meeting | dim_port columns (14 of 14 checks pass) | Confirmed. 0 rows affected. | Saneha, Fatima, Munazza | G |
| Q-B-3 | 5 Dec 2026 | CP2 rules meeting | Approve the Brent fill-in dry run and rules R-B1 to R-B5 (incl. R-B1b) | A: approve all as proposed. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-B-4 | 5 Dec 2026 | CP2 rules meeting | R-B6: which days go into the monthly Brent mean | A: trading days only (brent_imputed = false). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-B-5 | 5 Dec 2026 | CP2 rules meeting | Columns of the Brent output (brent_filled) | B: date, brent_usd, brent_imputed, last_trading_date (keep last_trading_date). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-6 | 5 Dec 2026 | CP2 rules meeting | D-06a: distance X | A: X = 300 km (adds Khor Fakkan, Fujairah, Port of Sohar). Sets the open D-06a parameter. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-7 | 5 Dec 2026 | CP2 rules meeting | D-06a day rule: does the trailing 30-day mean include the tested day? | A: no, use the 30 days before the tested day (3,395 port-days). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-8 | 5 Dec 2026 | CP2 rules meeting | R-A11 / C1: what counts as previously active before a zero-run of >= 14 days | A: mean >= 1 call/day in the 90 days before (15 runs, 12 ports, 535 port-days). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-9 | 5 Dec 2026 | CP2 rules meeting | C1: treatment of qualifying zero-runs | B: flag (zero_run column) and footnote, and also set low_confidence on run days; rows stay in all calculations. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-10 | 5 Dec 2026 | CP2 rules meeting | R-A7: D-06b where MAD = 0, and which columns | B: portcalls only; where MAD = 0 use the mean-absolute-deviation fallback. CONDITION: Lane A confirms no port changes cutoff status (confirmation pending). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-11 | 5 Dec 2026 | CP2 rules meeting | D-06b: 2026 mixes two regimes | B: D-06b amended: 2026 computed separately before 28 Feb and from 28 Feb (ports and chokepoints). Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A2 | 5 Dec 2026 | CP2 rules meeting | Type for import and export tonnes | A: float. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A3 | 5 Dec 2026 | CP2 rules meeting | Port name | A: take port_name_std from dim_port, joined on port_id. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A5 | 5 Dec 2026 | CP2 rules meeting | Days with calls but zero import and export tonnes | A: no action. | Saneha, Fatima, Munazza | G |
| R-K2 | 5 Dec 2026 | CP2 rules meeting | Type for chokepoint capacity | A: integer. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A1 | 5 Dec 2026 | CP2 rules meeting | Parse date to a date type | Approved. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A4 | 5 Dec 2026 | CP2 rules meeting | Confirm portcalls = sum of the 5 types | Approved (0 violations found). | Saneha, Fatima, Munazza | G |
| R-A6 | 5 Dec 2026 | CP2 rules meeting | Confirm no duplicate (port_id, date) | Approved (0 found). | Saneha, Fatima, Munazza | G |
| R-A9 | 5 Dec 2026 | CP2 rules meeting | Keep NULL import/export if any appears | Approved (0 rows). | Saneha, Fatima, Munazza | G |
| R-A10 | 5 Dec 2026 | CP2 rules meeting | Keep the date-window filter as a guard | Approved (0 rows removed). | Saneha, Fatima, Munazza | G |
| R-A12 | 5 Dec 2026 | CP2 rules meeting | Carry context_only (Bandar Abbas, Gwadar); exclude from % change and rankings | Approved. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-K1 | 5 Dec 2026 | CP2 rules meeting | Parse chokepoint date to a date type | Approved. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-K4 | 5 Dec 2026 | CP2 rules meeting | Confirm n_total = sum of types; capacity differences kept (Q-A-3) | Approved (0 violations). | Saneha, Fatima, Munazza | G |
| R-K5 | 5 Dec 2026 | CP2 rules meeting | Confirm no negative chokepoint values | Approved (0 found). | Saneha, Fatima, Munazza | G |
| R-K6 | 5 Dec 2026 | CP2 rules meeting | Confirm no duplicate chokepoint keys | Approved (0 found). | Saneha, Fatima, Munazza | G |
| R-K7 | 5 Dec 2026 | CP2 rules meeting | Chokepoint outlier flag, keep values | Approved; method follows Q-A-11 B. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-8 | 5 Dec 2026 | CP2 rules meeting | R-D5: PBS gap months (2024-08 to 2024-11, 2025-05) | A: fill from next year's "same month" column, flagged (+70 rows, processed layer only). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-10 | 5 Dec 2026 | CP2 rules meeting | R-D5: 36 default-view and daily-report rows ending after or straddling the freeze | A: exclude them from the processed layer. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-14 | 5 Dec 2026 | CP2 rules meeting | R-D5: 386 rows ending before 2024 | B: keep all rows with the pre_2024 flag. | Saneha, Fatima, Munazza | G |
| Q-D-17 | 5 Dec 2026 | CP2 rules meeting | R-D1: periods with no named month or ambiguous labels | A: unnamed months get empty dates (type "month not named"); April record stays 2026-04; March to March rows stay as written. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-18 | 5 Dec 2026 | CP2 rules meeting | R-D1: derive monthly figures by differencing cumulative totals | A: record the rule as written (same source only). | Saneha, Fatima, Munazza | G |
| Q-D-19 | 5 Dec 2026 | CP2 rules meeting | R-D2 / C6: are "tons"/"Tons" metric tonnes | A: yes, on all 292 rows; the assumption is stated in the report. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-20 | 5 Dec 2026 | CP2 rules meeting | R-D2: scale of PQA unit "TEUS" | A: thousand TEU, with an inferred-scale flag (15 rows). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-21 | 5 Dec 2026 | CP2 rules meeting | R-D2: standard unit for ship counts and PBS money; dash values | A: "ship calls", "PKR million", "USD thousand"; no currency conversion; a dash becomes empty. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-22 | 5 Dec 2026 | CP2 rules meeting | R-D3: port ID for the 574 PBS national rows | A: no port ID; entity "Pakistan". Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-23 | 5 Dec 2026 | CP2 rules meeting | R-D4: KPT FY 2023-24 ship total, which gets source_rank 1 | A: 1,767 rank 1; 1,751 rank 2 (both kept). Not yet applied. | Saneha, Fatima, Munazza (item marked: Munazza) | G |
| Q-D-24 | 5 Dec 2026 | CP2 rules meeting | R-D4: ranking rule for the other 11 conflicting figures | A: official beats press; latest publication wins; within one publication table or chart beats headline or prose. "Latest" = latest retrieved for undated pages. Not yet applied. | Saneha, Fatima, Munazza (item marked: Munazza) | G |
| Q-D-25 | 5 Dec 2026 | CP2 rules meeting | R-D4: PBS revisions (110 values) | A: keep the first publication and add a revision note. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-26 | 5 Dec 2026 | CP2 rules meeting | R-D4: PQA terminal ship counts that do not add to the printed total | A: use the printed total and flag the three years. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-27 | 5 Dec 2026 | CP2 rules meeting | R-D4: KPT December 2025 Total Dry Cargo (3.496 vs 3.469 million) | B: use 3.469 calculated from the components, flagged "corrected" (1 value, processed layer). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-28 | 5 Dec 2026 | CP2 rules meeting | R-D6: vessel-call period totals for validation_periods | A: all 12 official rows (rank 2 kept, not plotted) plus 7 press rows as a separate class. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C1 | 5 Dec 2026 | CP2 rules meeting | Text split across pages | Approved, option A: join each fragment to its parent row. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C2 | 5 Dec 2026 | CP2 rules meeting | NSTR rows | Approved, option A: remove from incidents and count them (2 rows). Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C9 | 5 Dec 2026 | CP2 rules meeting | Incidents after the freeze | Approved, option A: remove from incidents and report it (1 row, 225-26). Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C13 | 5 Dec 2026 | CP2 rules meeting | Reference typos and reuse | Approved, option A: keep as written and add a note. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C14 | 5 Dec 2026 | CP2 rules meeting | Words split by line wrapping in PDF cells | Approved, option A: replace line breaks by spaces and repair split words from a reviewed list. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C15 | 5 Dec 2026 | CP2 rules meeting | Placeholder vessel names | Approved, option A: vessel name empty with name_withheld = true; raw kept. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C16 | 5 Dec 2026 | CP2 rules meeting | Indicators file | Approved, option A: use 166 for Update 110's total (167 kept); leave the 8 blank new-since-last-report values blank. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-12 | 5 Dec 2026 | CP2 rules meeting | R-C3: which date is the incident date | C: use the narrative date where earlier than the report date, only after a person has checked each moved row; report date kept in its own column. Saneha checks the 38 rows (pending). | Saneha, Fatima, Munazza | G |
| Q-C-13 | 5 Dec 2026 | CP2 rules meeting | R-C4: gas carriers and generic cargo vessels | A: Gas carrier is its own category; "Cargo"/"Cargo Vessel" go to Other. Plus a helper column portwatch_type. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-14 | 5 Dec 2026 | CP2 rules meeting | R-C5: category for Blockade enforcement | A: category Other; raw label kept. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-15 | 5 Dec 2026 | CP2 rules meeting | R-C5: soft labels whose narrative describes a strike or boarding | B: map the label only, plus a column narrative_says_hit. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-16 | 5 Dec 2026 | CP2 rules meeting | R-C6: zone rules and Unknown rows | B: keywords approved and a person assigns the Unknown rows: Saneha assigns the 17 (pending). The 36 place-to-zone assignments are approved. | Saneha, Fatima, Munazza | G |
| Q-C-17 | 5 Dec 2026 | CP2 rules meeting | R-C7: surviving AZINI row and possible duplicates | A: keep the Update 110 row, add the Update 111 narrative as a later note; keep pairs 097/098 and 113/116 as two incidents each. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-18 | 5 Dec 2026 | CP2 rules meeting | R-C10: approximate coordinates | A: coordinates only for written positions (7 rows), all others zone level; V4 drawn at zone level at documented representative points. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-19 | 5 Dec 2026 | CP2 rules meeting | R-C11 / C5: Update 080 list has 6 rows more than its stated total | A: keep all rows and state the difference in the reconciliation. | Saneha, Fatima, Munazza | G |
| Q-C-20 | 5 Dec 2026 | CP2 rules meeting | R-C12: ZEFYROS event type lost in extraction | A: restore "Attack (serious)" in cleaning, citing Update 080 page 13; raw not edited. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C17 | 5 Dec 2026 | CP2 rules meeting | NEW rule: spot check of extraction accuracy | Spot-check 20 random incident rows against their PDF pages and record the error rate (pending). | Saneha, Fatima, Munazza | G |
| Q-C-21 | 5 Dec 2026 | CP2 rules meeting | R-C11: which count is set against IMO's 121 at 27 Oct | C: show the whole table of definitions with no single headline. | Saneha, Fatima, Munazza | G |
| Q-E-38 | 5 Dec 2026 | CP2 rules meeting (Lane E) | R-E1: new text for Gwadar's label_note | A: 'Context only: below 1 call/day in 2024; raw counts only (Q-E-23)'. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-E-39 | 5 Dec 2026 | CP2 rules meeting (Lane E) | R-E1: how to apply the Gwadar change | A: change the text in E07 and update the pinned hashes in E00, E13 and E15. Lane A must also update the pinned hash in A06 and A09. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-E-40 | 5 Dec 2026 | CP2 rules meeting (Lane E) | R-E3: blank Pre-war start date | A: fill start_date = 2019-01-01 and days = 2615 in the Phase 3 clean copy (C8); raw file unchanged. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-E2 | 5 Dec 2026 | CP2 rules meeting (Lane E) | dim_port columns complete | Confirmed. | Saneha, Fatima, Munazza | G |
| Q-B-3 | 5 Dec 2026 | CP2 rules meeting (Lane B) | Approve the fill-in dry run and rules R-B1 to R-B5 (incl. R-B1b) | A: approve all as proposed. | Saneha, Fatima, Munazza | G |
| Q-B-4 | 5 Dec 2026 | CP2 rules meeting (Lane B) | R-B6: days in the monthly Brent mean | A: trading days only (brent_imputed = false). | Saneha, Fatima, Munazza | G |
| Q-B-5 | 5 Dec 2026 | CP2 rules meeting (Lane B) | Columns kept in brent_filled | B: date, brent_usd, brent_imputed, last_trading_date (keep last_trading_date). | Saneha, Fatima, Munazza | G |
| Q-A-6 | 5 Dec 2026 | CP2 rules meeting (Lane A) | D-06a: distance X | A: X = 300 km. Sets the open value in D-06a. | Saneha, Fatima, Munazza | G |
| Q-A-7 | 5 Dec 2026 | CP2 rules meeting (Lane A) | D-06a day rule: does the trailing 30-day mean include the tested day? | A: no, use the 30 days before the tested day. | Saneha, Fatima, Munazza | G |
| Q-A-8 | 5 Dec 2026 | CP2 rules meeting (Lane A) | R-A11: meaning of 'previously active' before a zero-run | A: mean of 1 call/day or more in the 90 days before. | Saneha, Fatima, Munazza | G |
| Q-A-9 | 5 Dec 2026 | CP2 rules meeting (Lane A) | C1: what happens to qualifying zero-runs | B: zero_run flag and footnote, and also low_confidence on run days; rows stay in all calculations. | Saneha, Fatima, Munazza | G |
| Q-A-10 | 5 Dec 2026 | CP2 rules meeting (Lane A) | R-A7: D-06b where MAD = 0, and which columns | B: portcalls only; mean-absolute-deviation fallback where MAD = 0. CONDITION: Lane A confirms no port changes cutoff status (PENDING). | Saneha, Fatima, Munazza | G |
| Q-A-11 | 5 Dec 2026 | CP2 rules meeting (Lane A) | D-06b: 2026 mixes two regimes | B: D-06b amended: 2026 is computed separately before 28 Feb and from 28 Feb. | Saneha, Fatima, Munazza | G |
| R-A2 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Type for import and export tonnes | A: float. | Saneha, Fatima, Munazza | G |
| R-A3 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Port name | A: port_name_std from dim_port, joined on port_id. | Saneha, Fatima, Munazza | G |
| R-A5 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Days with calls but zero import and export tonnes | A: no action. | Saneha, Fatima, Munazza | G |
| R-K2 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Type for chokepoint capacity | A: integer. | Saneha, Fatima, Munazza | G |
| R-A1 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Parse date to a date type | Approved. | Saneha, Fatima, Munazza | G |
| R-A4 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Confirm portcalls = sum of the 5 types | Approved. | Saneha, Fatima, Munazza | G |
| R-A6 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Confirm no duplicate (port_id, date) | Approved. | Saneha, Fatima, Munazza | G |
| R-A9 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Keep NULL import/export if any appears | Approved. | Saneha, Fatima, Munazza | G |
| R-A10 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Keep the date-window filter as a guard | Approved. | Saneha, Fatima, Munazza | G |
| R-A12 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Carry context_only; exclude from % change and rankings | Approved. | Saneha, Fatima, Munazza | G |
| R-K1 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Chokepoints: parse date to a date type | Approved. | Saneha, Fatima, Munazza | G |
| R-K4 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Chokepoints: confirm n_total = sum of types; keep capacity differences | Approved. | Saneha, Fatima, Munazza | G |
| R-K5 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Chokepoints: confirm no negative values | Approved. | Saneha, Fatima, Munazza | G |
| R-K6 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Chokepoints: confirm no duplicate keys | Approved. | Saneha, Fatima, Munazza | G |
| R-K7 | 5 Dec 2026 | CP2 rules meeting (Lane A) | Chokepoints: add outlier flag, keep values | Approved (method follows the Q-A-11 amendment). | Saneha, Fatima, Munazza | G |
| Q-D-8 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D5: PBS months with no import file | A (flagged): fill from next year's 'same month' column in the processed layer, flagged; raw unchanged. | Saneha, Fatima, Munazza | G |
| Q-D-10 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D5: 36 rows ending after or straddling the freeze | A: exclude them from the processed layer. | Saneha, Fatima, Munazza | G |
| Q-D-14 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D5: rows ending before 2024 | B: keep all rows with the pre_2024 flag. | Saneha, Fatima, Munazza | G |
| Q-D-17 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D1: dating unnamed or ambiguous periods | A: unnamed months get empty dates ('month not named'); April record stays 2026-04; March-to-March rows stay as written. | Saneha, Fatima, Munazza | G |
| Q-D-18 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D1: derive monthly figures from cumulative totals | A: record the rule as written (same source only). | Saneha, Fatima, Munazza | G |
| Q-D-19 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D2: are 'tons' / 'Tons' metric tonnes | A: yes, on all of them; assumption stated in the report. | Saneha, Fatima, Munazza | G |
| Q-D-20 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D2: scale of the PQA unit 'TEUS' | A: thousand TEU, with an inferred-scale flag. | Saneha, Fatima, Munazza | G |
| Q-D-21 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D2: standard unit for other rows and dash values | A: 'ship calls', 'PKR million', 'USD thousand'; no currency conversion; a dash becomes empty. | Saneha, Fatima, Munazza | G |
| Q-D-22 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D3: port ID for PBS national rows | A: no port ID; entity 'Pakistan'. | Saneha, Fatima, Munazza | G |
| Q-D-23 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D4: KPT FY 2023-24 ship total with source_rank 1 | A (Munazza): 1,767 rank 1, 1,751 rank 2. | Saneha, Fatima, Munazza | G |
| Q-D-24 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D4: ranking rule for the other 11 conflicts | A (Munazza): official beats press; latest publication wins; table or chart beats headline or prose. 'Latest' = latest retrieved for undated pages. | Saneha, Fatima, Munazza | G |
| Q-D-25 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D4: PBS revisions | A: keep the first publication and add a revision note. | Saneha, Fatima, Munazza | G |
| Q-D-26 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D4: PQA terminal counts vs printed total | A: use the printed total and flag the three years. | Saneha, Fatima, Munazza | G |
| Q-D-27 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D4: KPT December 2025 Total Dry Cargo | B: use 3.469 calculated from the components, flagged 'corrected'; raw unchanged. | Saneha, Fatima, Munazza | G |
| Q-D-28 | 5 Dec 2026 | CP2 rules meeting (Lane D) | R-D6: totals in validation_periods | A: all 12 official rows (rank 2 kept, not plotted) plus 7 press rows as a separate class. | Saneha, Fatima, Munazza | G |
| R-C1 | 5 Dec 2026 | CP2 rules meeting (Lane C) | Text split across pages | Approved, option A: join each fragment to its parent row. | Saneha, Fatima, Munazza | G |
| R-C2 | 5 Dec 2026 | CP2 rules meeting (Lane C) | NSTR rows | Approved, option A: remove from incidents and count them. | Saneha, Fatima, Munazza | G |
| R-C9 | 5 Dec 2026 | CP2 rules meeting (Lane C) | Incidents after the freeze | Approved, option A: remove from incidents and report it. | Saneha, Fatima, Munazza | G |
| R-C13 | 5 Dec 2026 | CP2 rules meeting (Lane C) | Reference typos and reuse | Approved, option A: keep as written and add a note. | Saneha, Fatima, Munazza | G |
| R-C14 | 5 Dec 2026 | CP2 rules meeting (Lane C) | Words split by line wrapping | Approved, option A: replace line breaks by spaces; repair split words from a reviewed list. | Saneha, Fatima, Munazza | G |
| R-C15 | 5 Dec 2026 | CP2 rules meeting (Lane C) | Placeholder vessel names | Approved, option A: vessel name empty with name_withheld = true; raw kept. | Saneha, Fatima, Munazza | G |
| R-C16 | 5 Dec 2026 | CP2 rules meeting (Lane C) | Indicators file | Approved, option A: use 166 for Update 110's total (167 kept); leave blank 'new since last report' values blank. | Saneha, Fatima, Munazza | G |
| Q-C-12 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C3: which date is the incident date | C: narrative date where earlier, only after a person checks each moved row. Saneha checks the 38 rows (PENDING). | Saneha, Fatima, Munazza | G |
| Q-C-13 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C4: gas carriers and generic cargo vessels | A: Gas carrier its own category, generic cargo to Other; plus a helper column portwatch_type. | Saneha, Fatima, Munazza | G |
| Q-C-14 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C5: category for Blockade enforcement | A: Other; raw label kept. | Saneha, Fatima, Munazza | G |
| Q-C-15 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C5: soft-labelled rows whose narrative describes a strike or boarding | B: map the label only, plus column narrative_says_hit. | Saneha, Fatima, Munazza | G |
| Q-C-16 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C6: zone rules and Unknown rows | B: keywords approved; Saneha assigns the 17 Unknown rows (PENDING); the 36 place-to-zone assignments approved. | Saneha, Fatima, Munazza | G |
| Q-C-17 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C7: AZINI survivor and possible duplicates | A: keep the Update 110 row, Update 111 narrative as a later note; keep both pairs as two incidents each. | Saneha, Fatima, Munazza | G |
| Q-C-18 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C10: approximate coordinates | A: coordinates only for written positions, others at zone level; V4 drawn at zone level at documented representative points. | Saneha, Fatima, Munazza | G |
| Q-C-19 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C11/C5: Update 080 list has 6 rows more than its total | A: keep all rows and state the difference in the reconciliation. | Saneha, Fatima, Munazza | G |
| Q-C-20 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C12: ZEFYROS event type lost in extraction | A: restore 'Attack (serious)' in cleaning, citing Update 080 page 13. | Saneha, Fatima, Munazza | G |
| R-C17 | 5 Dec 2026 | CP2 rules meeting (Lane C) | NEW rule: extraction accuracy | Added: spot-check 20 random incident rows against their PDF pages and record the error rate (PENDING). | Saneha, Fatima, Munazza | G |
| Q-C-21 | 5 Dec 2026 | CP2 rules meeting (Lane C) | R-C11: which count is set against IMO's 121 | C: show the whole table of definitions with no single headline. | Saneha, Fatima, Munazza | G |
| Q-E-38 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Gwadar label_note text | A: "Context only: below 1 call/day in 2024; raw counts only (Q-E-23)". | Saneha, Fatima, Munazza | G |
| Q-E-39 | 5 Dec 2026 | Phase 2 rules meeting (type G) | How to apply the Gwadar change | A: change the text in E07 and update the pinned hashes in E00, E13 and E15. Condition: Lane A must also update the pinned hash in A06 and A09. | Saneha, Fatima, Munazza | G |
| Q-E-40 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Blank Pre-war start | A: fill it in the Phase 3 clean copy (start 2019-01-01, days 2615); raw file untouched. | Saneha, Fatima, Munazza | G |
| R-E2 | 5 Dec 2026 | Phase 2 rules meeting (type G) | dim_port columns complete | Confirmed; no change. | Saneha, Fatima, Munazza | G |
| Q-B-3 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Brent fill-in dry run and rules R-B1 to R-B5 | A: approve all as proposed. | Saneha, Fatima, Munazza | G |
| Q-B-4 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-B6: days in the monthly Brent mean | A: trading days only (brent_imputed = false). | Saneha, Fatima, Munazza | G |
| Q-B-5 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Columns kept in brent_filled | B: keep last_trading_date as well. | Saneha, Fatima, Munazza | G |
| Q-A-6 | 5 Dec 2026 | Phase 2 rules meeting (type G) | D-06a distance cutoff X | A: X = 300 km. | Saneha, Fatima, Munazza | G |
| Q-A-7 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Day rule: does the trailing 30-day mean include the tested day? | A: no, the 30 days before it. | Saneha, Fatima, Munazza | G |
| Q-A-8 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-A11: what counts as previously active before a zero-run | A: mean of at least 1 call/day in the 90 days before. | Saneha, Fatima, Munazza | G |
| Q-A-9 | 5 Dec 2026 | Phase 2 rules meeting (type G) | C1: what happens to qualifying zero-runs | B: also set low_confidence on run days; rows stay in calculations. | Saneha, Fatima, Munazza | G |
| Q-A-10 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-A7: D-06b where MAD = 0 | B: portcalls only, with the mean-absolute-deviation fallback where MAD = 0. Condition: Lane A confirms no port changes cutoff status. | Saneha, Fatima, Munazza | G |
| Q-A-11 | 5 Dec 2026 | Phase 2 rules meeting (type G) | D-06b in 2026 | B: D-06b amended: 2026 is computed separately before and from 28 Feb. | Saneha, Fatima, Munazza | G |
| R-A2 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Type for import and export tonnes | A: float. | Saneha, Fatima, Munazza | G |
| R-A3 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Port name | A: take port_name_std from dim_port, joined on port_id. | Saneha, Fatima, Munazza | G |
| R-A5 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Days with calls but zero import and export tonnes | A: no action. | Saneha, Fatima, Munazza | G |
| R-K2 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Type for chokepoint capacity | A: integer. | Saneha, Fatima, Munazza | G |
| R-A1 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Parse date to a date type (ports) | Approved. | Saneha, Fatima, Munazza | G |
| R-A4 | 5 Dec 2026 | Phase 2 rules meeting (type G) | portcalls = sum of the 5 types | Approved. | Saneha, Fatima, Munazza | G |
| R-A6 | 5 Dec 2026 | Phase 2 rules meeting (type G) | No duplicate (port_id, date) | Approved. | Saneha, Fatima, Munazza | G |
| R-A9 | 5 Dec 2026 | Phase 2 rules meeting (type G) | NULL import/export while calls > 0 stays NULL | Approved. | Saneha, Fatima, Munazza | G |
| R-A10 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Date-window filter on ports | Approved. | Saneha, Fatima, Munazza | G |
| R-A12 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Context-only ports: carry flag, exclude from % change and rankings | Approved. | Saneha, Fatima, Munazza | G |
| R-K1 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Parse date to a date type (chokepoints) | Approved. | Saneha, Fatima, Munazza | G |
| R-K4 | 5 Dec 2026 | Phase 2 rules meeting (type G) | n_total = sum of types; capacity differences kept | Approved. | Saneha, Fatima, Munazza | G |
| R-K5 | 5 Dec 2026 | Phase 2 rules meeting (type G) | No negative values (chokepoints) | Approved. | Saneha, Fatima, Munazza | G |
| R-K6 | 5 Dec 2026 | Phase 2 rules meeting (type G) | No duplicate keys (chokepoints) | Approved. | Saneha, Fatima, Munazza | G |
| R-K7 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Chokepoint outlier flag, values kept | Approved. | Saneha, Fatima, Munazza | G |
| Q-D-8 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Fill the 5 missing PBS months in the processed layer | A: fill from next year's 'same month' column, flagged (+70 rows). | Saneha, Fatima, Munazza | G |
| Q-D-10 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Rows ending after the freeze or straddling it | A: exclude from the processed layer (36 rows). | Saneha, Fatima, Munazza | G |
| Q-D-14 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Rows ending before 2024 | B: keep all, with the pre_2024 flag. | Saneha, Fatima, Munazza | G |
| Q-D-17 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Periods that name no month or are ambiguous | A: unnamed months get NULL dates; April record stays 2026-04; March 2025 to March 2026 stays as written. | Saneha, Fatima, Munazza | G |
| Q-D-18 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Deriving months by differencing | A: record the same-source rule; it derives nothing from today's data. | Saneha, Fatima, Munazza | G |
| Q-D-19 | 5 Dec 2026 | Phase 2 rules meeting (type G) | 'tons' / 'Tons' as metric tonnes | A: yes, on all rows; the assumption is stated in the report. | Saneha, Fatima, Munazza | G |
| Q-D-20 | 5 Dec 2026 | Phase 2 rules meeting (type G) | PQA 'TEUS' scale | A: thousand TEU (x 1,000), with an inferred-scale flag. | Saneha, Fatima, Munazza | G |
| Q-D-21 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Units other than tonnes and TEU; values written as a dash | A: unit_std 'ship calls', 'PKR million', 'USD thousand'; no currency conversion; dash becomes NULL. | Saneha, Fatima, Munazza | G |
| Q-D-22 | 5 Dec 2026 | Phase 2 rules meeting (type G) | port_id for PBS national rows | A: NULL port_id, entity 'Pakistan'. | Saneha, Fatima, Munazza | G |
| Q-D-23 | 5 Dec 2026 | Phase 2 rules meeting (type G) | KPT FY 2023-24 ship total, source_rank | A (decided by Munazza): 1,767 rank 1; 1,751 rank 2; both kept. | Saneha, Fatima, Munazza | G |
| Q-D-24 | 5 Dec 2026 | Phase 2 rules meeting (type G) | source_rank rule for the other 11 conflicts | A (decided by Munazza): official beats press; latest publication wins; table or chart beats headline or prose. 'Latest' = latest retrieved for undated pages. | Saneha, Fatima, Munazza | G |
| Q-D-25 | 5 Dec 2026 | Phase 2 rules meeting (type G) | PBS revisions in later files | A: keep the first publication and add a revision note. | Saneha, Fatima, Munazza | G |
| Q-D-26 | 5 Dec 2026 | Phase 2 rules meeting (type G) | PQA terminal ship counts differ from the printed total | A: use the printed total; flag the three years. | Saneha, Fatima, Munazza | G |
| Q-D-27 | 5 Dec 2026 | Phase 2 rules meeting (type G) | KPT December 2025 Total Dry Cargo | B: use 3.469 from the components, flagged "corrected" (processed layer). | Saneha, Fatima, Munazza | G |
| Q-D-28 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Contents of validation_periods (V12) | A: all official rows (rank 2 kept, not plotted) plus press rows as a separate class. | Saneha, Fatima, Munazza | G |
| R-C1 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Text split across pages | Approved, option A: join each fragment to its parent row. | Saneha, Fatima, Munazza | G |
| R-C2 | 5 Dec 2026 | Phase 2 rules meeting (type G) | NSTR rows | Approved, option A: remove from incidents and count them. | Saneha, Fatima, Munazza | G |
| R-C9 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Incidents after the freeze | Approved, option A: remove from incidents and report it. | Saneha, Fatima, Munazza | G |
| R-C13 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Reference typos and reuse | Approved, option A: keep as written and add a note. | Saneha, Fatima, Munazza | G |
| R-C14 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Words split by line wrapping | Approved, option A: replace line breaks by spaces; repair split words from a reviewed list. | Saneha, Fatima, Munazza | G |
| R-C15 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Placeholder vessel names | Approved, option A: vessel name empty with name_withheld = true; raw kept. | Saneha, Fatima, Munazza | G |
| R-C16 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Indicators file | Approved, option A: use 166 for Update 110's total (167 kept); blanks stay blank. | Saneha, Fatima, Munazza | G |
| Q-C-12 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C3: which date is the incident date | C: the narrative's earlier explicit date, only after a person has checked each row. Saneha checks the 38 rows. | Saneha, Fatima, Munazza | G |
| Q-C-13 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C4: gas carriers and generic cargo vessels | A: as in the mapping table; plus a helper column portwatch_type. | Saneha, Fatima, Munazza | G |
| Q-C-14 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C5: 'Blockade enforcement' category | A: Other, raw label kept. | Saneha, Fatima, Munazza | G |
| Q-C-15 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C5: soft label but narrative describes a strike or boarding | B: map the label and add a column narrative_says_hit. | Saneha, Fatima, Munazza | G |
| Q-C-16 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C6: zone rules and Unknown rows | B: approve; Saneha assigns the 17 Unknown rows; the 36 place-to-zone assignments are approved. | Saneha, Fatima, Munazza | G |
| Q-C-17 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C7: AZINI survivor and the two manual-review pairs | A: keep Update 110's row, add Update 111's narrative as a later note; both pairs stay as two incidents. | Saneha, Fatima, Munazza | G |
| Q-C-18 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C10: coordinates | A: coordinates only for written positions; V4 is drawn at zone level at documented representative points. | Saneha, Fatima, Munazza | G |
| Q-C-19 | 5 Dec 2026 | Phase 2 rules meeting (type G) | Update 080 list has 6 rows more than its stated total | A: keep all; state the difference in the reconciliation. | Saneha, Fatima, Munazza | G |
| Q-C-20 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C12: ZEFYROS event type lost in extraction | A: restore 'Attack (serious)' in cleaning, citing Update 080 page 13. | Saneha, Fatima, Munazza | G |
| R-C17 | 5 Dec 2026 | Phase 2 rules meeting (type G) | NEW rule: accuracy spot check of incident extraction | New: spot-check 20 random incident rows against their PDF pages and record the error rate. | Saneha, Fatima, Munazza | G |
| Q-C-21 | 5 Dec 2026 | Phase 2 rules meeting (type G) | R-C11: which count is set against IMO's 121 | C: show the whole definitions table and no single headline. | Saneha, Fatima, Munazza | G |
| Q-E-38 | 5 Dec 2026 | Rules meeting (Phase 2) | R-E1: new text for Gwadar's label_note | A: 'Context only: below 1 call/day in 2024; raw counts only (Q-E-23)' (1 row, port431). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-E-39 | 5 Dec 2026 | Rules meeting (Phase 2) | R-E1: how to apply the Gwadar change | A: change the text in scripts/E07_write_dim_port.py and update the pinned hashes in E00, E13 and E15. Lane A must also update the pinned hash in scripts/A06_download_ports.py and scripts/A09_checkpoint_CP2A.py. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-E-40 | 5 Dec 2026 | Rules meeting (Phase 2) | R-E3: blank Pre-war start date | A: fill start_date = 2019-01-01 and days = 2615 in the clean copy made in Phase 3 (item C8); raw file unchanged. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-E2 | 5 Dec 2026 | Rules meeting (Phase 2) | dim_port columns | Confirmed (14 of 14 checks pass, 0 rows affected). | Saneha, Fatima, Munazza | G |
| Q-B-3 | 5 Dec 2026 | Rules meeting (Phase 2) | Approve the fill-in dry run and rules R-B1 to R-B5 (including R-B1b) | A: approve all as proposed. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-B-4 | 5 Dec 2026 | Rules meeting (Phase 2) | R-B6: days in the monthly Brent mean | A: trading days only (brent_imputed = false). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-B-5 | 5 Dec 2026 | Rules meeting (Phase 2) | Columns of brent_filled | B: date, brent_usd, brent_imputed, last_trading_date (keep last_trading_date). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-6 | 5 Dec 2026 | Rules meeting (Phase 2) | D-06a: distance X | A: X = 300 km (adds Khor Fakkan, Fujairah, Port of Sohar to the region rule). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-7 | 5 Dec 2026 | Rules meeting (Phase 2) | D-06a day rule: does the trailing 30-day mean include the tested day? | A: no, use the 30 days before the tested day. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-8 | 5 Dec 2026 | Rules meeting (Phase 2) | R-A11 / C1: 'previously active' before a zero-run of 14 days or more | A: mean of 1 call/day or more in the 90 days before. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-9 | 5 Dec 2026 | Rules meeting (Phase 2) | C1: handling of qualifying zero-runs | B: zero_run flag and footnote, and low_confidence on run days; rows stay in all calculations. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-10 | 5 Dec 2026 | Rules meeting (Phase 2) | R-A7: D-06b where MAD = 0, and which columns | B: portcalls only; where MAD = 0 use z = (x - median) / (1.253314 x mean absolute deviation). CONDITION: Lane A confirms no port changes cutoff status (confirmation PENDING). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-A-11 | 5 Dec 2026 | Rules meeting (Phase 2) | D-06b: 2026 mixes two regimes | B: D-06b amended: 2026 is computed separately before 28 Feb and from 28 Feb. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A2 | 5 Dec 2026 | Rules meeting (Phase 2) | Type for import and export tonnes | A: float. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A3 | 5 Dec 2026 | Rules meeting (Phase 2) | Port name | A: port_name_std from dim_port, joined on port_id. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A5 | 5 Dec 2026 | Rules meeting (Phase 2) | Days with calls but zero import and export tonnes | A: no action. | Saneha, Fatima, Munazza | G |
| R-K2 | 5 Dec 2026 | Rules meeting (Phase 2) | Type for chokepoint capacity | A: integer. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A1 | 5 Dec 2026 | Rules meeting (Phase 2) | Parse port date to a date type | Approved. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A4 | 5 Dec 2026 | Rules meeting (Phase 2) | Confirm portcalls = sum of the 5 types | Approved. | Saneha, Fatima, Munazza | G |
| R-A6 | 5 Dec 2026 | Rules meeting (Phase 2) | Confirm no duplicate (port_id, date) | Approved. | Saneha, Fatima, Munazza | G |
| R-A9 | 5 Dec 2026 | Rules meeting (Phase 2) | Keep NULL import/export if any appears | Approved. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A10 | 5 Dec 2026 | Rules meeting (Phase 2) | Keep the port date-window filter as a guard | Approved. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-A12 | 5 Dec 2026 | Rules meeting (Phase 2) | Carry context_only (Bandar Abbas, Gwadar); exclude from % change and rankings | Approved. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-K1 | 5 Dec 2026 | Rules meeting (Phase 2) | Parse chokepoint date to a date type | Approved. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-K4 | 5 Dec 2026 | Rules meeting (Phase 2) | Confirm n_total = sum of types; capacity differences kept (Q-A-3) | Approved. | Saneha, Fatima, Munazza | G |
| R-K5 | 5 Dec 2026 | Rules meeting (Phase 2) | Confirm no negative chokepoint values | Approved. | Saneha, Fatima, Munazza | G |
| R-K6 | 5 Dec 2026 | Rules meeting (Phase 2) | Confirm no duplicate chokepoint keys | Approved. | Saneha, Fatima, Munazza | G |
| R-K7 | 5 Dec 2026 | Rules meeting (Phase 2) | Chokepoint outlier flag, values kept | Approved (2026 split per Q-A-11 B). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-8 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D5: five PBS months with no import file | A: fill from next year's 'same month' column in the processed layer, flagged. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-10 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D5: 36 rows ending after or straddling the freeze | A: exclude them from the processed layer. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-14 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D5: rows ending before 2024 | B: keep all rows with the pre_2024 flag. | Saneha, Fatima, Munazza | G |
| Q-D-17 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D1: periods with no named month or an ambiguous label | A: unnamed months get empty dates (type 'month not named'); April record stays 2026-04; March-to-March rows stay as written. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-18 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D1: derive monthly figures by differencing cumulatives? | A: record the rule as written (same source only). | Saneha, Fatima, Munazza | G |
| Q-D-19 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D2 / C6: are 'tons' and 'Tons' metric tonnes? | A: yes, on all of them; the assumption is stated in the report. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-20 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D2: scale of the PQA unit 'TEUS' | A: thousand TEU (x 1,000), with an inferred-scale flag. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-21 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D2: standard units for other rows, and dash values | A: 'ship calls', 'PKR million', 'USD thousand'; no currency conversion; a dash becomes empty. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-22 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D3: port ID for PBS national rows | A: no port ID; entity 'Pakistan'. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-23 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D4: source_rank 1 for KPT FY 2023-24 ship total | A: 1,767 rank 1, 1,751 rank 2 (Munazza). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-24 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D4: ranking rule for the other 11 conflicting figures | A: official beats press; latest publication wins; table or chart beats headline or prose. 'Latest' = latest retrieved for undated pages (Munazza). Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-25 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D4: PBS revisions | A: keep the first publication and add a revision note. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-26 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D4: PQA ship counts that do not add up | A: use the printed total and flag the three years. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-27 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D4: KPT December 2025 Total Dry Cargo | B: use 3.469 million (from components), flagged 'corrected'; raw unchanged. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-D-28 | 5 Dec 2026 | Rules meeting (Phase 2) | R-D6: totals in validation_periods | A: all 12 official rows (rank 2 kept, not plotted) plus 7 press rows as a separate class. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C1 | 5 Dec 2026 | Rules meeting (Phase 2) | Join text split across pages | Approved, option A: join each fragment to its parent row. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C2 | 5 Dec 2026 | Rules meeting (Phase 2) | NSTR rows | Approved, option A: remove from incidents and count them. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C9 | 5 Dec 2026 | Rules meeting (Phase 2) | Incidents after the freeze | Approved, option A: remove from incidents and report. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C13 | 5 Dec 2026 | Rules meeting (Phase 2) | Reference typos and reuse | Approved, option A: keep as written and add a note. | Saneha, Fatima, Munazza | G |
| R-C14 | 5 Dec 2026 | Rules meeting (Phase 2) | Words split by line wrapping | Approved, option A: replace line breaks by spaces and repair split words from a reviewed list. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C15 | 5 Dec 2026 | Rules meeting (Phase 2) | Placeholder vessel names | Approved, option A: vessel name empty with name_withheld = true; raw kept. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C16 | 5 Dec 2026 | Rules meeting (Phase 2) | Indicators file | Approved, option A: use 166 for Update 110's total (167 kept); the 8 blank values stay blank. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-12 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C3: which date is the incident date? | C: narrative date where earlier than the UKMTO-number date, only after a person checks each moved row; report date kept in its own column. Saneha checks the 38 rows (PENDING). | Saneha, Fatima, Munazza | G |
| Q-C-13 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C4: gas carriers and generic cargo vessels | A: Gas carrier is its own category, generic cargo goes to Other; plus a helper column portwatch_type. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-14 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C5: category for 'Blockade enforcement' | A: Other; raw label kept. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-15 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C5: soft-label rows whose narrative describes a strike or boarding | B: map the label only and add column narrative_says_hit. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-16 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C6: zone rules and Unknown rows | B: approve the keywords; Saneha assigns the 17 Unknown rows (PENDING). The 36 place-to-zone assignments are approved. | Saneha, Fatima, Munazza | G |
| Q-C-17 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C7: surviving AZINI row and two possible duplicates | A: keep the Update 110 row, add the Update 111 narrative as a later note; keep both pairs as two incidents each. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-18 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C10: approximate coordinates | A: coordinates only for written positions, others at zone level; V4 is drawn at zone level at documented representative points. Not yet applied. | Saneha, Fatima, Munazza | G |
| Q-C-19 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C11 / C5: Update 080 list has 6 rows more than its stated total | A: keep all rows and state the difference in the reconciliation. | Saneha, Fatima, Munazza | G |
| Q-C-20 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C12: ZEFYROS event type lost in extraction | A: restore 'Attack (serious)' in cleaning, citing Update 080 page 13; raw unchanged. Not yet applied. | Saneha, Fatima, Munazza | G |
| R-C17 | 5 Dec 2026 | Rules meeting (Phase 2) | New rule: extraction accuracy check | Added: spot-check 20 random incident rows against their PDF pages and record the error rate (PENDING). | Saneha, Fatima, Munazza | G |
| Q-C-21 | 5 Dec 2026 | Rules meeting (Phase 2) | R-C11: which count is set against IMO's 121 at 27 Oct? | C: show the whole table of definitions with no single headline. Not yet applied. | Saneha, Fatima, Munazza | G |
