CP3-M open questions (Lane M, Phase 3 merge plan)
Source: reports/checkpoints/CP3-plan.html, prep/build_sheet_merge.md, scripts/P3_reference_merge.py (7 Dec 2026).
All counts come from the Python reference run on the Phase 2 stand-ins. Nothing has been applied, and nothing is in data/clean.
Status of every question: WAITING.


Q-M-1: Which dim_port fields go into port_day_master?
ports_clean already has port_name_std, country, ISO3, zone, dist_hormuz_km and context_only. The question is about the other dim_port_typed fields.
  Option A (as built): also add lat, lon, inside_hormuz, control_group and label_note. The master has 50 fields.
    Rows affected: 0 rows added or removed. Each of the 202,160 rows gets 5 more cells, copied from dim_port_typed by port_id.
  Option B: add none of them. The master has 45 fields, and Tableau relates dim_port_typed by port_id when those fields are needed.
    Rows affected: 0 rows; 5 fields fewer than A.
  Option C: as B, plus portname_raw (46 fields).
    Rows affected: 0 rows; 1 field more than B.
  Suggestion: A. The V5-V8 control filter (control_group) and the port map (lat, lon) then work from one table with no extra relationship. The values are an exact copy of dim_port_typed, and check X3 confirms the overlapping fields agree on all 202,160 rows.
  Who decides: Fatima (merge owner; V5-V8).


Q-M-2: Should chokepoint_day also carry incidents_day?
  Option A (as built, as instructed): no. chokepoint_day = chokepoints_clean + dim_date + crisis phase + Brent, 29 fields.
    Rows affected: 0 rows; 11,552 rows unchanged.
  Option B: yes, with the same rule (NULL before 2026-03-01, 0 on or after if there was no incident). 30 fields.
    Rows affected: 0 rows; 11,552 rows unchanged, 1 field added. On the 2,616 days before 1 Mar each of the 4 chokepoints gets NULL (10,464 cells); on the other 272 days it gets the daily count (1,088 cells).
  Suggestion: A for now. V1 and V3 can relate incidents_clean by date in Tableau Desktop. Choose B if S1 wants V1/V3 built from one table.
  Who decides: Saneha (S1, owns V1-V4).


Q-M-3: Should brent_filled.last_trading_date go into the merged outputs? (Q-B-5 B kept it in brent_filled itself.)
  Option A (as built, as instructed): no. Only brent_usd and brent_imputed are joined.
    Rows affected: 0 rows; 0 fields added.
  Option B: yes. 1 more field in port_day_master (51) and in chokepoint_day (30); it could feed a tooltip such as "price of <date>".
    Rows affected: 0 rows; 202,160 + 11,552 cells added. The value differs from date on the 882 imputed days (x 70 ports = 61,740 master rows; x 4 = 3,528 chokepoint rows).
  Suggestion: A. brent_filled still keeps the column for anyone who needs it, and the merged tables stay smaller.
  Who decides: Saneha (Lane B reviewer; Brent).


Q-M-4: What should match_status mean in validation_v12?
  Option A (as built): coverage only, with four values: "no period dates", "no AIS rows", "partial AIS coverage", "full AIS coverage".
    Rows affected: 0 rows removed. Today all 19 rows are "full AIS coverage".
  Option B: add an agreement band, for example "within +/-X %" of the official figure. X is a threshold that people choose.
    Rows affected: 0 rows removed. Today's ratios (AIS / official) are 0.46 to 0.74, so any band of +/-25 % or narrower marks all 19 rows "outside". At +/-26 % one row (Karachi FY 2023-24, 1,751, ratio 0.744) is "inside".
  Option C: the older wording "both / AIS only / official only", from the monthly full-outer-join plan.
    Rows affected: 0 rows removed. With period totals every row is "both" (19 of 19), so the field carries no information.
  Suggestion: A. It invents no threshold. If S3 wants a band for V12, Munazza chooses X and the band is added as a separate field.
  Who decides: Munazza (S3; V9-V12).


Q-M-5: What happens to the official_clean ship-call rows that have no period dates?
There are 4 such rows: Port Qasim press figures of 107 and 122 vessel calls, "month not named", one of each from two articles (Profit / Pakistan Today and Express Tribune). They are not in validation_periods (Q-D-28 A: 12 official + 7 press rows), so validation_v12 never sees them.
  Option A (as built): list them on CP3-plan.html (section 6) and in data/interim/M/p3_reference/undated_ship_call_rows.csv. validation_v12 stays at 19 rows. The flow still keeps any undated row that does reach validation_periods, with status "no period dates" (none today).
    Rows affected: 0 rows in validation_v12; 4 rows listed for information.
  Option B: add them to validation_v12 as rows with match_status "no period dates", ais_calls empty and no ratio. This needs a Union of those official_clean rows in Prep.
    Rows affected: +4 rows in validation_v12 (19 -> 23). Lane D's approved V12 set changes.
  Suggestion: A. Without dates no AIS sum can be made over them, and B would change Lane D's approved V12 set (Q-D-28 A).
  Who decides: Munazza (Lane D reviewer; S3).


Q-M-6: Should the merge flow read the Prep-written CSVs or the .hyper files?
  Option A: CSV, retyped in each Input step as in all Phase 2 sheets. Fallback for a Boolean read as text: LOWER([x]) = "true".
    Rows affected: 0 rows either way. Risk: a field typed wrongly by hand (dates, Booleans) on any of the 8 inputs.
  Option B: .hyper, which keeps the types. The Prep help's connect page lists Tableau extracts as an input, but its details could not be fully read, so this must be confirmed on screen.
    Rows affected: 0 rows either way.
  Suggestion: B if Prep opens the .hyper files on screen, otherwise A. No row count depends on the choice.
  Who decides: Fatima (merge owner), with whoever builds the flow in Prep.


Q-M-7: Where are this sheet's Tableau Desktop items recorded?
The items:
  (1) relationships from port_day_master / chokepoint_day to incidents_clean (date = incident_date) and to events_typed (date = event_date);
  (2) incidents_day must be taken once per date (MAX or AVG per date), never summed across ports: a SUM over the master gives 14,910 = 70 x 213;
  (3) V12 plots rank-1 official rows only, with rank-2 and press rows kept but not plotted (Q-D-28 A);
  (4) weekly Brent for V3 uses brent_imputed = false (D-08).
  Option A: the humans add them to tableau/desktop_items.md. That file is not Lane M's and is currently untracked.
    Rows affected: 0 (documentation only).
  Option B: Lane M appends them to tableau/desktop_items.md. This needs write permission for that file.
    Rows affected: 0 (documentation only).
  Suggestion: A, unless write permission for B is granted. Lane M writes only in its own folders (04_agent_protocol rule 3).
  Who decides: Fatima (merge owner; Q-A-17 put the Desktop items in that file).
