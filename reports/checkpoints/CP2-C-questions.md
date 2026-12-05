# CP2-C: open Phase 2 questions (Lane C, JMIC incidents)

Written 5 Dec 2026. For the group rules meeting (7 Dec). Nothing has been applied.
Evidence: reports/checkpoints/CP2-C-profile.html. Preview files: data/interim/jmic_ukmto/p2/.

How to read the counts:
- "Rows" are the 215 incident rows in the preview unless stated otherwise (214 up to the freeze, 213 after the proposed K3 de-duplication).
- "At 27 Oct" counts are K3 groups dated up to 27 October: 168 in all areas, 120 in IMO's three areas (Strait of Hormuz, Arabian Gulf, Gulf of Oman), 84 of those labelled Attack. IMO's figure is 121.
- Each option's effect is given on its own. Effects of different questions are not added together.
- "Who should decide" is a proposal. All of these go to the group meeting; the name is who I suggest leads the item.


## Q-C-12 (rule R-C3): Which date is the incident date?

Background: 38 rows have an explicit date in the narrative that is earlier than the date in the date cell. 2 rows have a later one. 105 rows have no date that my three text patterns read. In 2 cells the first date written is not the one next to the UKMTO number.

Option A: use the date written with the UKMTO number (the report date).
  Rows affected: 0 move from report date. 2 rows differ from "first date in the cell" (GHANA PROSPERITY, 182-26; AZINI, Update 110).
Option B: use the narrative date where it is earlier than A, otherwise A; keep the report date in its own column.
  Rows affected: 38 rows move. 1 changes month (1 Aug to 31 Jul). 0 change crisis phase. The 168 count at 27 Oct does not change.
Option C: as B, but only after a person has checked each moved row.
  Rows affected: the same 38 rows are checked; the number that move may be fewer.

Suggestion: C. The pattern reading can pick up the wrong date, and 38 rows can be checked by hand.
Who should decide: group; lead Saneha. Fatima should be present, because incident dates feed the daily counts in the merge (step 3c).


## Q-C-13 (rule R-C4): Gas carriers and generic "cargo" vessels

Background: proposed categories give Tanker 129, Bulk carrier 21, Other 20, Container 19, Gas carrier 12, Unknown 11, General cargo 3.

Option A: Gas carrier is its own category; "Cargo" and "Cargo Vessel" go to Other.
  Rows affected: 12 Gas carrier, 7 generic cargo in Other. Counts as listed above.
Option B: as A, but generic cargo goes to General cargo.
  Rows affected: 7 rows move. General cargo 3 to 10; Other 20 to 13.
Option C: LNG and LPG vessels go to Tanker (no Gas carrier category); generic cargo goes to Other.
  Rows affected: 12 rows move. Tanker 129 to 141; Gas carrier 12 to 0.

Not part of the options: "Merchant Vessel" (1 row) is mapped to Unknown.

Suggestion: A. It does not claim a subtype the text does not give. If charts compare incidents with PortWatch tanker calls, C should be considered, because the categories would then need to line up.
Who should decide: group; lead Saneha.


## Q-C-14 (rule R-C5): Where does "Blockade enforcement" go?

Background: 5 rows carry this label (15 Jul, 17 Jul, 7 Nov, 22 Nov, 26 Nov).

Option A: category Other; raw label kept.
  Rows affected: 5. Other stays 10; Attack stays 140. At 27 Oct three areas, Attack: 84.
Option B: category Attack (IMO's 121 includes US blockade action).
  Rows affected: 5. Attack 140 to 145; Other 10 to 5. At 27 Oct three areas, Attack: 84 to 85.
Option C: category Seizure/Hijack.
  Rows affected: 5. Seizure/Hijack 6 to 11; Other 10 to 5. At 27 Oct three areas, Attack: 84.

Note: some blockade actions carry other labels (for example Advisory or Suspicious Activity), so this label does not capture all of them.

Suggestion: A. The raw label stays available, so charts and the reconciliation can add these rows when needed.
Who should decide: group; lead Saneha.


## Q-C-15 (rule R-C5): Rows with a soft label whose narrative describes a strike or boarding

Background: 18 rows would be Harassment/Suspicious (7), Advisory (8) or Other (3) by label, although the narrative says struck, hit, attacked, boarded, hijacked or fired upon. This is a word search; some may refer to another vessel's attack. 12 of the 18 are in the three areas at 27 Oct. One of the 18 is the ZEFYROS row in Q-C-20.

Option A: map the label only.
  Rows affected: 0 change. At 27 Oct three areas, Attack: 84.
Option B: as A, plus a column narrative_says_hit.
  Rows affected: 0 categories change; the new column is filled for all 215 rows and is true on these 18 among the soft-labelled rows. Counting "Attack label or narrative says hit" gives 96 at 27 Oct in the three areas.
Option C: a person reviews the 18 rows and sets the category by hand, recording the reason.
  Rows affected: up to 18 change category. At 27 Oct three areas, Attack could rise from 84 by up to 12.

Suggestion: B now, and C if the V1 to V4 charts split incidents by category. B keeps JMIC's own labels and still shows the problem.
Who should decide: group; lead Saneha.


## Q-C-16 (rule R-C6): Zone rules and the Unknown rows

Background: keywords match 198 rows; 17 are Unknown. Of the 17, the location mentions Oman in 9, the UAE in 4, Iran in 2 and Socotra in 2. All 17 are dated before 27 Oct. 36 of the matched rows depend on a place name rather than a sea name (for example Limah 5, Sohar 3, Aden 3, Balhaf 3).

Option A: approve the keywords; Unknown stays Unknown.
  Rows affected: 17 remain Unknown. At 27 Oct three areas: 120.
Option B: approve the keywords, and a person assigns the Unknown rows from the narrative at or before the meeting.
  Rows affected: up to 17 get a zone. At 27 Oct three areas: between 120 and 137.
Option C: add keywords, for example any Oman coast to Gulf of Oman.
  Rows affected (that example): 9 rows move. At 27 Oct three areas: 120 to 129; Attack there: 84 to 92. Risk: Oman has coasts on more than one of these zones, so some would be wrong.

Also needs approval under A, B or C: the place-to-zone assignments (36 rows). They come from my general geography, not from a project source. Limah, Kumzar, Musandam and Sirik are put in the Strait of Hormuz; Dibba, Fujairah, Khor Fakkan, Sohar, Muscat and Qalhat in the Gulf of Oman; Masirah and Ras al Hadd in the Arabian Sea.

Suggestion: B. Only 17 rows, and the narrative often says more than the location cell.
Who should decide: group; lead Saneha.


## Q-C-17 (rule R-C7): Which AZINI row survives, and what happens to the two possible duplicates?

Background: K3 folds one repeated report (AZINI, 190-26, in Updates 110 and 111). It cannot see two possible duplicates under different reference numbers: 097-26 / 098-26 and 113-26 / 116-26. Neither pair is confirmed.

Option A: keep the Update 110 row (first report), add the Update 111 narrative as a later note; keep both pairs as two incidents each.
  Rows affected: 1 row folded (214 to 213); the 4 pair rows stay.
Option B: keep the Update 111 row (latest text, says the vessel was liberated); keep both pairs as two incidents each.
  Rows affected: 1 row folded (214 to 213); the 4 pair rows stay.
Option C: also merge one or both pairs (the meeting names which); AZINI as in A.
  Rows affected: merging one pair gives 212; merging both gives 211.

Suggestion: A. It keeps the earlier date and loses no text. JMIC's totals count all four pair rows, and nothing read so far settles either pair.
Who should decide: group; lead Saneha.


## Q-C-18 (rule R-C10): Approximate coordinates

Background: the text offers a written latitude/longitude in 7 rows; distance with a named place in the location cell in 38 (34 with a bearing, 4 without); the same only in the narrative in 31 (30 with, 1 without); a distance from a coast or country only in 34; no distance with a place in 105. These classes come from a text search and need checking.

Option A: coordinates only for written positions; all other rows at zone level.
  Rows affected: 7 get coordinates; 208 are zone level.
Option B: A plus rows with place, distance and bearing, using a sourced list of place coordinates approved first.
  Rows affected: up to 71 get coordinates (7 + 34 + 30). 5 rows with distance but no bearing would still be zone level unless a further rule is set. At least 144 stay zone level.
Option C: no coordinates; maps by zone only.
  Rows affected: 0 get coordinates.

Open under A and B: where zone centroid coordinates come from. None are in this lane's files and none have been typed in.

Suggestion: A, unless one of V1 to V4 needs points. B needs a new source, a name-matching approval and row-by-row checking.
Who should decide: group; lead Saneha (visual owner).


## Q-C-19 (rules R-C11, C5): The Update 080 list has 6 rows more than its stated total

Background: the list has 86 rows against a stated 80. Compared with earlier stated totals, the surplus is 0 up to 3 May, 2 by 2 Jun, 5 by 17 Jul and 6 by 3 Aug. Nothing read so far identifies the rows.

Option A: keep all rows and state the difference in the reconciliation.
  Rows affected: 0.
Option B: a person compares the 080 list with the monthly reports to find them. The April list read earlier has colour-coded types and no locations.
  Rows affected: unknown until done; at most 6 would be identified.
Option C: remove rows chosen by a rule the meeting gives.
  Rows affected: depends on the rule; up to 6 would match the stated total.

Suggestion: A. Removing rows without knowing which ones would be guessing.
Who should decide: group; lead Saneha.


## Q-C-20 (rule R-C12): The ZEFYROS event type lost in extraction

Background: the event type cell is blank in the extracted file. Page 13 of Update 080 shows "Attack (serious)". It is the only blank cell in the incident rows. Other cells have not all been compared with the PDFs.

Option A: restore "Attack (serious)" in cleaning, citing Update 080 page 13.
  Rows affected: 1. Attack 140 to 141; Other 10 to 9. At 27 Oct three areas, Attack: 84 to 85. The soft-label list in Q-C-15 falls from 18 to 17.
Option B: leave it blank.
  Rows affected: 1 stays in Other.

Suggestion: A. The value is printed on the page; the raw file is not edited.
Who should decide: group; lead Saneha.


## Q-C-21 (rule R-C11): Which of our counts is set against IMO's 121 at 27 Oct?

Background: JMIC's own total was 156 on 25 Oct, and it is fully explained against our rows (166 groups from Updates 080 to 108, less 6 surplus in 080, 3 in Update 094 and 178-26). Other counts at 27 Oct: three areas with Attack, Attempted attack or Seizure/Hijack: 87; three areas with Attack label or narrative says hit: 96; the same plus Unknown-zone rows: 109.

Option A: three areas, all categories.
  Value: 120. Rows changed: 0. It is close to 121 but includes advisory and suspicious-activity rows and leaves out Unknown-zone rows, so closeness is not evidence of a match.
Option B: three areas, Attack only.
  Value: 84. Rows changed: 0. It leaves out strikes that carry softer labels.
Option C: show the whole table of definitions with no single headline.
  Value: all of the above. Rows changed: 0.

Suggestion: C, with reasons for each gap. The two sources differ in area, definition and verification, and the gap should be reported, not forced.
These values would change with the answers to Q-C-14, Q-C-16 and Q-C-20, so decide this one after those.
Note: docs/02_data_sources.md quotes 136 and 97 for the three areas. Those used the rougher Phase 1 grouping.
Who should decide: group; lead Saneha. It affects report wording, so all three should agree.


## Rules that also need approve / change / reject (no separate question number)

These have options in the rules table of CP2-C-profile.html. All are for the group meeting, lead Saneha.

R-C1: join text split across pages.
  A: join each fragment to its parent row (4 fragments removed as rows; the plan expected 3). B: keep apart (4 rows stay). C: re-type from the PDF (4 rows).
  Suggestion: A, because each fragment continues a sentence or location from the row at the foot of the previous page.

R-C2: NSTR rows.
  A: remove from incidents and count them (2 rows; no row contains "NIL"). B: keep with a flag (2 rows).
  Suggestion: A, because they report that nothing happened.

R-C7: de-duplication key. K3 was chosen as the Phase 2 proposal (Q-C-9, CP1-G4). Open details are in Q-C-17.

R-C8: rows JMIC's total appears not to count. Already decided (Q-C-10): keep and flag. 5 rows; 3 reasons from Update 094 and 1 from Update 107 are stated by JMIC, 1 (MSCIO 168/26) is inferred.

R-C9: incidents after the freeze.
  A: remove from incidents and report it (1 row, 225-26, 28 Nov). B: keep with a flag (1 row).
  Suggestion: A, because the freeze date applies to all sources.

R-C13: reference typos and reuse (10 rows noted).
  A: keep as written and add a note (0 values changed). B: correct by hand with evidence (changes only rows the meeting approves).
  Suggestion: A, because no source gives the correct numbers.

R-C14: words split by line wrapping in PDF cells.
  A: replace line breaks by spaces and repair split words from a reviewed list (12 rows have one of the listed split words; there may be others). B: replace line breaks only (split words remain).
  Suggestion: A, so that names and labels display correctly.

R-C15: placeholder vessel names (127 rows).
  A: vessel name empty, with name_withheld = true; raw kept. B: one label "Name withheld".
  Suggestion: A. Note that the placeholders include "Unknown" and "Unidentified", which are not the same as withheld; B would blur that more.

R-C16: indicators file.
  A: use 166 for Update 110's total (JMIC's own correction; 167 kept) and leave the 8 blank "new since last report" values blank. B: also derive the blanks from differences in totals (fills 8 values).
  Suggestion: A, because B would be filling in values.
