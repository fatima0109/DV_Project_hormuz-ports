CP2-E · Lane E · Open Phase 2 questions for the group rules meeting (type G)

Evidence: reports/checkpoints/CP2-E-profile.html (script scripts/E16_checkpoint_E2p_profile.py).
Nothing has been applied. All three questions are WAITING.
R-E2 (dim_port columns) has no question: 14 of 14 checks pass, 0 rows affected, proposed "confirm".

Current files
  data/clean/dim_port.csv            70 ports   sha256 2d69a3029b3074509523277d67da74e7797545aff54262ea9b0288db45376be0
  data/raw/events/crisis_phase.csv   5 phases   sha256 ba9a25c60bd8d6842ffced92e8403a3b15943cf72e34913862a4d83ec5a1e904
New hashes below were computed on scratch copies, not on these files.


------------------------------------------------------------------------
Q-E-38 (rule R-E1): Which new text should Gwadar's label_note have?
------------------------------------------------------------------------
Old text (port431):
  Context only: below 1 call/day in 2024; raw counts only; needs Munazza's OK
Why it needs a change: Q-E-23 (Gwadar context-only) is approved.

Option A
  New text: Context only: below 1 call/day in 2024; raw counts only (Q-E-23)
  Rows affected: 1 of 70 (port431, label_note only)
  New dim_port sha256: 74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446
  Consequence: the note points to the decision, as Bandar Abbas's note points to (D-02).

Option B
  New text: Context only: below 1 call/day in 2024; raw counts only
  Rows affected: 1 of 70
  New dim_port sha256: 2dada80fdd09aabfad0af439c33d594f27660da1c41cd1382b671c5f56b72a50
  Consequence: no reference to the decision; shortest text if the note appears in a tooltip.

Option C
  New text: Context only: below 1 call/day in 2024; raw counts only; approved by Munazza (Q-E-23, 5 Dec 2026)
  Rows affected: 1 of 70
  New dim_port sha256: 50bbaa4b16aeb10ae3a3472897e438243563c08e86bb4d1f095a9739af941b61
  Consequence: puts a group member's name and a date inside the data. The text has a comma, so the CSV cell is quoted.

Option D
  Leave the old text.
  Rows affected: 0
  dim_port sha256: unchanged (2d69a302...)
  Consequence: the data keeps saying an approval is missing.

Suggestion (not applied): A. The file stays traceable to the decision without putting names in the data.
Who should decide: the group at the rules meeting; Fatima leads (Lane E ports reviewer).
Status: WAITING


------------------------------------------------------------------------
Q-E-39 (rule R-E1): How should the Gwadar change be applied?
------------------------------------------------------------------------
Only relevant if Q-E-38 is A, B or C. For the same text, both options give the same final dim_port.csv.

Option A
  Change the text where it is written (scripts/E07_write_dim_port.py) and update the pinned hashes in E00, E13 and E15.
  Rows affected: 1 data row; 4 Lane E scripts edited
  Evidence: tried on a scratch copy of the pipeline with the Q-E-38 option A text; E00 passed 12 of 12 checks.
  The 71-row intermediate hash also changes (Q-E-38 option A text):
    f0709d7957ce531ea3a1db9341532de17dce8763a837ff9f21a33534bbf559c7
    (now 3f153865222b88a710c80a9bda5523c951dac979dbcd4c392ebd8625751624b8)

Option B
  Add a new patch script that runs after E15; change only E00's final hash and run order.
  Rows affected: 1 data row; 1 new script, 1 edited script
  Consequence: E07 keeps writing the old text. Re-running E15 inside the project would then stop on its hash
  check (read from the code, not tried). This option has not been tried.

Both options: other lanes pin the current dim_port hash, and their owner (Lane A) would need to update it:
  scripts/A06_download_ports.py line 16 (stops if the hash differs)
  scripts/A09_checkpoint_CP2A.py line 415 (integrity check on the hash)
The decisions log row CP1-G2 also quotes the old hash; it stays as history.

Suggestion (not applied): A. The text is then right at its source, and it is the option that has been tested.
Who should decide: the group at the rules meeting; Fatima leads. Lane A's owner should hear the new hash.
Status: WAITING


------------------------------------------------------------------------
Q-E-40 (rule R-E3): How should the blank Pre-war start date be handled?
------------------------------------------------------------------------
Problem: the Pre-war row in crisis_phase.csv has no start_date and no days. Read as open-ended, the phases
cover all 2,888 days (2019-01-01 to 2026-11-27) with no gaps or overlaps. With a plain
start_date <= date <= end_date join on the file as stored, only 273 days get a phase and 2,615 get none.
No events are affected: all 17 fall in the other four phases and match their phase.

Row now:      Pre-war,,2026-02-27,,,
Row if filled: Pre-war,2019-01-01,2026-02-27,2615,,

Option A
  Fill start_date = 2019-01-01 and days = 2615 in the clean copy made in Phase 3 (item C8).
  Rows affected: 1 of 5 phase rows (decides the phase of 2,615 dates); raw file unchanged
  sha256 of that copy, if nothing else changes: 9492bd8fb863a847d6f76b6fc5c5fc636fa0b64327415f250782a76933df2f34
  Consequence: a plain date-range join then covers all 2,888 days. Until Phase 3, any join on the raw file still needs care.

Option B
  Keep the blank and treat a missing start as 2019-01-01 inside the join.
  Rows affected: 0 values changed (2,615 dates depend on the join logic)
  Consequence: every later join, in Tableau Prep and in the Python reference, must remember this.

Option C
  Change scripts/E14_write_events_final.py and rewrite data/raw/events/crisis_phase.csv.
  Rows affected: 1 of 5 phase rows
  Consequence: same bytes as the option A copy, but it edits a raw file after CP1-G6 made data/raw/ read-only.

Suggestion (not applied): A. The raw file stays untouched and the join needs no special case.
Who should decide: the group at the rules meeting; Saneha leads (Lane E events reviewer).
Status: WAITING
