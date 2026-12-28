# Decisions log rows · PENDING

Paste under **Checkpoint decisions** in `docs/05_decisions_log.md` **after the group meets**. For each row: fill the date, change the decision if the group chose otherwise, replace `PENDING` with the approver's name, and delete `[NEEDS DISCUSSION]`. Do not paste a row that was not decided. Type: G = group meeting, R = lane reviewer in chat.

## Decision rows (filled with the recommended option)

| ID | Date | Checkpoint | Question | Decision | Approver | Type |
|---|---|---|---|---|---|---|
| DEC-01 (Q-S-1 / D-13b) | __ Dec 2026 | Design v2 | Which member builds which view? | Option A. View 1 = Saneha, View 2 = Fatima, View 3 = Munazza. | PENDING | G |
| DEC-02 (Q-S-2, Q-F1-7, F13) | __ Dec 2026 | CP2-F1 / Lane S | Visual 2.1 cannot show 'country dependence on maritime trade'. What does it show instead? | Option A. 2.1 is reframed to port concentration within a country (same share fields). | PENDING | G |
| DEC-03 (Q-S-3, Q-F1-5, F32) | __ Dec 2026 | Lane S | Visual 3.3: alert colour is useless (131 RED, 1 ORANGE) and population exists only for cyclones. What does 3.3 plot? | [NEEDS DISCUSSION] Option A. 3.3: x = ports affected, y = duration, colour = type group, size = population (optional, basis labelled). | PENDING | G |
| DEC-04 (Q-S-4, F37) | __ Dec 2026 | Lane S | Visual 3.4: keep the straits.live headlines or use JMIC/UKMTO incidents? | Option A. 3.4 shows weekly JMIC/UKMTO incidents with event lines; headlines only as a de-duplication inset. | PENDING | G |
| DEC-05 (Q-S-12) | __ Dec 2026 | Lane S | How do zone and ISO3 meet in the ports data source? | Option A. One physical 1:1 left join is allowed (check 2,071 rows); noted in the report. | PENDING | G |
| DEC-06 (Q-F1-1 (amends R-F3)) | __ Dec 2026 | CP2-F1-buildsheet | Event x port table: our split of affectedports (516 rows) does not equal PortWatch's 490-row table. Which one do we use? | Option A. disruption_ports_clean = the split (516 rows). R-F3's 'must equal 490' is replaced by a reported mismatch (472 pairs vs 474 distinct). | PENDING | R |
| DEC-07 (Q-S-5) | __ Dec 2026 | Lane S | Only 1.1 is a map. Is that enough geography? | [NEEDS DISCUSSION] Option A. Add a map/scatter toggle to 2.1. | PENDING | G |
| DEC-08 (Q-S-6, F02, F05) | __ Dec 2026 | Lane S | 1.1 takeaway: do we still say the other corridors 'absorbed' Hormuz traffic? | Option A. 1.1 states that absorption of Hormuz traffic was tested and largely not found. | PENDING | G |
| DEC-09 (Q-S-8) | __ Dec 2026 | Lane S | 3.2 / 3.3: show the two open-ended events (Red Sea 2023, HORMUZ-26) by default? | [NEEDS DISCUSSION] Option A. Open-ended events hidden by default; parameter p_include_ongoing shows them. | PENDING | G |
| DEC-10 (Q-F1-2) | __ Dec 2026 | CP2-F1-buildsheet | 3 events list chokepoint ids, not ports (5 rows). What does 3.3 do with them? | [NEEDS DISCUSSION] Option A in the data; C in 3.3. Chokepoint rows stay labelled id_kind = chokepoint; the OT events are left out of 3.3. | PENDING | R |
| DEC-11 (Q-F1-9) | __ Dec 2026 | CP2-F1-buildsheet | Treemap 2.2: what does a box count? | [NEEDS DISCUSSION] Option A. 2.2 counts ports by industry_top1_label. | PENDING | G |
| DEC-12 (Q-F2-2) | __ Dec 2026 | CP2-F2-buildsheet | Climate port names: PortWatch spelling or our standard names? | [NEEDS DISCUSSION] Option B. 2.4 uses port_name_std and zone from dim_port_typed (join on port id). | PENDING | R |
| DEC-13 (Q-F2-1) | __ Dec 2026 | CP2-F2-buildsheet | Climate scope for 2.4 | Option B. Keep both climate outputs: 63 study ports and all ports with in_study. | PENDING | R |
| DEC-14 (Q-S-9) | __ Dec 2026 | Lane S | 2.3: how is Gwadar's vessel mix shown (9 vessels)? | [NEEDS DISCUSSION] Option B. Gwadar is shown as raw counts only (no 100% bar). | PENDING | G |
| DEC-15 (Q-S-7) | __ Dec 2026 | Lane S | 3.2: all 32 earthquakes have start date = end date. Show them? | Option A. Earthquakes stay in 3.2 on a log(+1) axis, labelled single-day records. | PENDING | G |
| DEC-16 (Q-F1-3) | __ Dec 2026 | CP2-F1-buildsheet | Duration of ongoing events: measured to which instant? | Option A. Ongoing durations run to 2026-11-27 00:00, with a footnote. | PENDING | R |
| DEC-17 (Q-F1-4) | __ Dec 2026 | CP2-F1-buildsheet | Duration outlier flag: which events set the median / MAD? | Option A. duration_outlier uses all 132 events. | PENDING | R |
| DEC-18 (Q-F2-4) | __ Dec 2026 | CP2-F2-buildsheet | Oil prices after the 27 Nov freeze (9 closes to 8 Dec) | [NEEDS DISCUSSION] Option A. Keep all 193 days with the after_freeze flag. | PENDING | R |
| DEC-19 (Q-F2-5) | __ Dec 2026 | CP2-F2-buildsheet | One-snapshot contract-roll flickers in the daily oil close (e.g. 26 Nov 91.67 vs about 96) | Option A. Daily close stays the last snapshot; flickers are annotated. | PENDING | R |
| DEC-20 (Q-F2-6) | __ Dec 2026 | CP2-F2-buildsheet | Headline grouping key | Option A. incident_group = UTC date + keyword class. | PENDING | R |
| DEC-21 (Q-S-10) | __ Dec 2026 | Lane S | 3.1 stakeholder decision text (still DRAFT in the design) | Option A. 3.1 uses the hedging-horizon / recovery-time wording. | PENDING | G |
| DEC-22 (Q-F1-6, Q-F1-8, Q-F2-7) | __ Dec 2026 | CP2-F1 / CP2-F2 | Remove unused raw columns (htmldescription, ObjectId, Shape__*, year, empty lat/lng ...) from the outputs? | Option A. Keep all raw columns; visuals use from_year, not year. | PENDING | R |
| DEC-23 (R-F1 to R-F12) | __ Dec 2026 | CP2-F1 / CP2-F2 | Approve the new cleaning rules as built (disruptions, climate, ports static, oil, headlines)? | Option A. R-F1 to R-F12 approved as built; R-F3 check reworded (516-row split, mismatch reported). | PENDING | G |
| DEC-24 (Q-S-13, F03) | __ Dec 2026 | Lane S | October 2026 Hormuz average: design says 3.5, our file says 3.6 | Option A. Report uses 3.6 ships/day (1-25 Oct 2026). | PENDING | G |

## Record rows (already settled; paste if the group wants them logged)

| ID | Date | Checkpoint | Question | Decision | Approver | Type |
|---|---|---|---|---|---|---|
| D-13 (group) | __ Dec 2026 | — | Group confirmation of design v2 | Design v2 (docs/06_design_v2_chokepoint_shocks.md) confirmed by the group. | PENDING | G |
| Q-P-1..6 | __ Dec 2026 | Lane P | flow_incidents and flow_ports differences from the build sheets | Kept as built (P07: steps 18 and 19 are two Clean steps each, step 26 a filter plus an Aggregate; P08: Q-P-1..3). Prep outputs match the references; indicators_clean differs only by CRLF inside text. | PENDING | R |
| Q-F2-3, Q-S-11 | __ Dec 2026 | CP2-F2 / Lane S | Output names; build Prep flows for the new sources | Prep flows built and run; names as written in data/clean (climate_ports_clean, climate_all_ports_clean, oil_daily_clean, straits_headlines_grouped, straits_incident_groups and the disruption / ports static outputs). | PENDING | R |
