CP2-D · Open Phase 2 questions · Lane D (Pakistan official statistics)
Written 5 December 2026. Evidence: reports/checkpoints/CP2-D-profile.html
Status of every question below: WAITING. Nothing has been applied.

These go to the group rules meeting on Monday 7 December (type G: Saneha, Fatima, Munazza).
Raw data (1,589 rows) stays unchanged under every option. "Rows affected" refers to the processed layer.

Open questions: Q-D-8, Q-D-10, Q-D-14, Q-D-17, Q-D-18, Q-D-19, Q-D-20, Q-D-21, Q-D-22, Q-D-23,
Q-D-24, Q-D-25, Q-D-26, Q-D-27, Q-D-28


Q-D-8 (rule R-D5)
Question: PBS has no import file for 2024-08, 2024-09, 2024-10, 2024-11 and 2025-05. Fill these months in the processed layer?
Option A: Fill from next year's "same month" column, flagged.
  Rows affected: +70. Example: 2024-08, petroleum products quantity = 610068.242178.
Option B: As A, but use next month's "previous month" column where it exists (2024-11 and 2025-05). The two columns differ by more than 1 in 10 of 28 cells.
  Rows affected: +70, of which 28 are taken from the other column. Example: 2024-11 group USD thousand 1407577 under A, 1,407,281 under B.
Option C: Leave the five months empty.
  Rows affected: 0. The monthly chart shows five missing months.
Suggestion: A.
Reason: one rule covers all five months. The values come from later publications and may be revised, so the flag must stay visible.
Who decides: group rules meeting.


Q-D-10 (rule R-D5)
Question: The default tonnage query view and the two daily reports give 36 rows that all end after the 27 November freeze or straddle it. What happens to them?
Option A: Exclude them from the processed layer.
  Rows affected: 36 excluded. Example: KPT daily container imports, 37802 tons, 24 hours ending 3 December 2026.
Option B: Keep them with the freeze_status flag.
  Rows affected: 0. Every chart then has to filter them.
Option C: Exclude every row flagged as beyond fallback C.
  Rows affected: 324 excluded. These are 162 single-month rows, 70 fiscal-year rows, 56 multi-month rows and the 36 rows above. KPT loses its official monthly cargo and TEU figures, and the fiscal-year and multi-month rows in that group too. (The profile report mentions only the monthly figures for this option.)
Suggestion: A.
Reason: decision D-09 says rows after the freeze are cut in Phase 2, and these 36 are exactly those rows in this file.
Who decides: group rules meeting.


Q-D-14 (rule R-D5)
Question: 386 rows end before 2024. 168 are PBS 2023; 218 are the FY 2021-22 and 2022-23 columns of the PQA and KPT web tables. What happens to them?
Option A: Exclude the 218 from the processed layer.
  Rows affected: 218 excluded. This also removes the PQA ship totals 1,691 (FY 2021-22) and 1,490 (FY 2022-23) from the V12 validation.
Option B: Keep all rows with the pre_2024 flag.
  Rows affected: 0. V12 keeps two more PQA years from before the crisis.
Option C: Exclude everything before 2024, including PBS 2023.
  Rows affected: 386 excluded. The PBS series then starts in 2024.
Suggestion: B.
Reason: PortWatch starts in 2019, so the two older PQA totals can be validated too. This differs from my suggestion at CP1-D2, which was to exclude them in the processed layer.
Who decides: group rules meeting.


Q-D-17 (rule R-D1)
Question: How are periods dated when the label names no month or is ambiguous? This covers 8 "monthly" rows with no month (PQA 107 and 122 vessels and related figures), 2 April-record rows whose label omits the month, and 3 rows labelled "MARCH 2025 – MARCH 2026".
Option A: Unnamed months get empty dates (type "month not named"). The April record stays 2026-04. The March to March rows stay 2025-03-01 to 2026-03-31, as written.
  Rows affected: 8 rows have their dates emptied.
Option B: Keep the article's window on the unnamed months, as in the current flags file.
  Rows affected: 0. A "monthly" figure then carries 2025-07-01 to 2026-03-31 and looks like a nine-month total.
Option C: Read March to March as 12 months (2025-04-01 to 2026-03-31).
  Rows affected: 3. This contradicts the printed label.
Suggestion: A.
Reason: no date is invented, and none of these rows can be mistaken for a period total.
Who decides: group rules meeting.


Q-D-18 (rule R-D1)
Question: Should any monthly figures be derived by differencing cumulative totals? The raw file holds 0 pairs of consecutive cumulatives from one source.
Option A: Record the rule as written (same source only).
  Rows affected: 0. It derives nothing from today's data.
Option B: Also difference across different sources, for example a fiscal-year total minus a July to March press total.
  Rows affected: adds derived April to June values; I have not counted how many pairs would qualify. Example: PQA 1,488 minus 1,161 = 327 for April to June 2026, mixing official and press figures.
Suggestion: A.
Reason: option B breaks the "same source" condition in R-D1.
Who decides: group rules meeting.


Q-D-19 (rule R-D2, carried item C6)
Question: Are "tons" and "Tons" metric tonnes? This spelling is on 292 rows, 2 of them press.
Option A: Yes, on all of them.
  Rows affected: 292 converted as metric tonnes. Example: 28.335 million tons = 28,335,000 tonnes.
Option B: Only on official rows; leave the standard unit empty on press rows.
  Rows affected: 2 left empty. The INP cargo figures drop out of comparisons.
Option C: Convert no "tons" row until a source confirms the unit.
  Rows affected: 292 left empty. Most KPT cargo becomes unusable.
Suggestion: A.
Reason: KPT FY 2023-24 total cargo appears as 51.655 "Million Tons" and 51.654 "million tonnes", and the INP press figure 28.335 "million tons" agrees with the official KPT sum of 28.334. No source states the definition, so it remains an assumption to write in the report.
Who decides: group rules meeting.


Q-D-20 (rule R-D2)
Question: The PQA unit "TEUS" prints no scale. What is it?
Option A: Thousand TEU (multiply by 1,000).
  Rows affected: 15. Example: 996 = 996,000 TEU.
Option B: Plain count.
  Rows affected: 15. Example: 996 = 996 TEU.
Option C: Leave the standard value empty until PQA confirms.
  Rows affected: 15. No PQA TEU in charts.
Suggestion: A, with an "inferred scale" flag.
Reason: read as thousands, container weight divided by TEU gives 12.1 to 13.5 tonnes per TEU, which is physically plausible. Read as a count it gives thousands of tonnes per TEU.
Who decides: group rules meeting.


Q-D-21 (rule R-D2)
Question: What standard unit do the 644 rows that are neither tonnes nor TEU get (ship counts and PBS money), and what happens to the 6 values written as a dash?
Option A: Standard units "ship calls", "PKR million" and "USD thousand"; no currency conversion; a dash becomes empty.
  Rows affected: 644 given a unit, 6 emptied. Example: 1,326,208 stays 1,326,208 USD thousand.
Option B: Standard unit only for tonnes and TEU; the others stay empty.
  Rows affected: 644. Ship counts lose their unit.
Option C: As A, but a dash becomes 0.
  Rows affected: 6. This asserts a zero that the source did not print.
Suggestion: A.
Reason: nothing is converted that has no stated target, and no value is invented.
Who decides: group rules meeting.


Q-D-22 (rule R-D3)
Question: Which port ID do the 574 PBS national rows get? (KPT = port543 and PQA = port775 for the other 1,015 rows.)
Option A: No port ID; entity "Pakistan".
  Rows affected: 574. They join to no port.
Option B: Copy them to both port543 and port775.
  Rows affected: 574 extra rows. National imports are counted twice.
Suggestion: A.
Reason: PBS publishes a national total that cannot be assigned to one port, and copying it would double count.
Who decides: group rules meeting.


Q-D-23 (rule R-D4, failed check on KPT FY 2023-24)
Question: KPT FY 2023-24 ship total: which figure gets source_rank 1?
Option A: 1,767 (April to June 2025 newsletter) rank 1; 1,751 rank 2.
  Rows affected: 2 totals ranked, both kept. The ship types in that publication add to 1,764; the total equals its printed arrivals of 1,767.
Option B: 1,751 (volume 48 newsletter, July 2024) rank 1.
  Rows affected: 2 totals ranked, both kept. Its types add up (998 + 208 + 133 + 412 = 1,751), but it is the older publication.
Option C: No rank 1; V12 shows both as a range.
  Rows affected: 2. The figures are 16 calls apart, 0.9% of 1,751.
Suggestion: A, with a footnote in V12 giving 1,751.
Reason: it follows the Q-D-11 "latest publication wins" rule, which did not settle this particular case.
Who decides: Munazza (R-D4 gives source_rank to Munazza), at the group rules meeting.


Q-D-24 (rule R-D4)
Question: What ranking rule applies to the other 11 conflicting figures?
Option A: Official beats press; between publications the latest wins (as in Q-D-11); within one publication the table or chart beats a headline or prose.
  Rows affected: 11 figures ranked. Examples: KPT January to March 2025 ships, 512 over 514; PQA container vessels, chart 546 over text 544.
Option B: Decide each one separately.
  Rows affected: 11. Costs meeting time.
Option C: No ranks, flag only.
  Rows affected: 11. Each chart would pick its own source.
Suggestion: A.
Reason: it extends an accepted rule and gives one repeatable answer. Web pages print no publication date, so "latest" would mean the latest retrieved page; the meeting should confirm that.
Who decides: Munazza (source_rank), at the group rules meeting.


Q-D-25 (rule R-D4, failed checks on PBS revisions)
Question: Later PBS files revise 110 of the stored values by more than 1 unit. Which figure does the processed layer use?
Option A: Keep the first publication and add a revision note (extends Q-D-9).
  Rows affected: 0 values change. Example: January 2023 group USD thousand stays 1,326,208.
Option B: Use the latest published figure.
  Rows affected: 110 values change. Example: January 2023 group USD thousand becomes 1,326,205.
Suggestion: A.
Reason: it keeps one consistent basis, since the latest months have no later revision to apply.
Who decides: group rules meeting.


Q-D-26 (rule R-D4, failed check on PQA ship counts)
Question: PQA terminal ship counts do not add up to the printed TOTAL NO. OF SHIPS in FY 2021-22 (1,718 against 1,691), FY 2022-23 (1,489 against 1,490) and FY 2024-25 (1,396 against 1,544). Which is used?
Option A: Use the printed total and flag the three years.
  Rows affected: 0 values change. Example: FY 2024-25 = 1,544; the terminal sum is 1,396 and the FOTCO cell is blank.
Option B: Use the terminal sum.
  Rows affected: 3 totals change. Example: FY 2024-25 = 1,396.
Option C: Drop those years from V12.
  Rows affected: 3 periods. PQA keeps 2 of 5 years.
Suggestion: A.
Reason: for FY 2024-25 the Year Book port callings chart also gives 1,544.
Who decides: group rules meeting.


Q-D-27 (rule R-D4, failed check on KPT December 2025)
Question: KPT December 2025 combined Total Dry Cargo is printed as 3.496 million, but its components give 3.469. What does the processed layer hold?
Option A: Keep the printed 3.496, flagged.
  Rows affected: 0 values change. Dry plus liquid then does not equal the printed total of 4.688.
Option B: Use 3.469, calculated from the components, flagged "corrected".
  Rows affected: 1 value changes (3,496,000 to 3,469,000 tonnes).
Option C: Leave the standard value empty.
  Rows affected: 1. Dry cargo has a gap for December 2025.
Suggestion: B.
Reason: the components, imports plus exports, and the grand total all agree with 3.469.
Who decides: group rules meeting.


Q-D-28 (rule R-D6, V12 table)
Question: Which vessel-call period totals go into validation_periods? The draft list is in data/interim/D/D13_validation_periods_draft.csv.
Option A: All 12 official rows (rank 2 rows kept but not plotted) plus 7 press rows as a separate class.
  Rows affected: 19 rows. Overlapping periods are shown but not counted as independent points.
Option B: Official only.
  Rows affected: 12 rows. Loses the KPT October to March and PQA July to March press totals, which are among the windows closest to the crisis.
Option C: Official rank 1 only, for periods ending in 2024 or later.
  Rows affected: 8 rows. The smallest and simplest list.
Suggestion: A.
Reason: it keeps all the evidence while the class and rank columns control what is plotted. Some totals include days after 28 February 2026, but none isolates the crisis period.
Who decides: group rules meeting.
Depends on: Q-D-14 (whether the two older PQA totals stay) and Q-D-23 (KPT FY 2023-24 rank).
