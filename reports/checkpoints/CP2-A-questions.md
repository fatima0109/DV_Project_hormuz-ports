# CP2-A · Open Phase 2 questions from Lane A (for the group rules meeting)

Status of every item below: WAITING. Nothing has been applied.
Evidence and charts: reports/checkpoints/CP2-A-profile.html
Port data: 202,160 port-days (70 ports). Chokepoints: 11,560 raw rows, 11,552 up to 2026-11-27.
"Who should decide": all go to the group rules meeting (type G); the named person leads the item.

---

## Q-A-6 · D-06a: which distance X?

Z1 ports are flagged from 28 Feb 2026 whatever X is. The day rule adds 3,395 port-days (see Q-A-7).

- A: X = 300 km (250 and 400 km give the same set). Adds Khor Fakkan (116 km), Fujairah (132), Port of Sohar (200). Region-rule rows 8,190; flagged rows including the day rule 11,233.
- B: X = 150 km. Adds Khor Fakkan, Fujairah; Port of Sohar is left out. Region-rule rows 7,917; including the day rule 10,965.
- C: X = 600 km. Adds the three in A plus Gwadar (564, context-only). Region-rule rows 8,463; including the day rule 11,506.
- D: X = 1,100 km. Adds the four in C plus Karachi (1,028), Muhammad Bin Qasim (1,062), Salalah (1,081). Region-rule rows 9,282; including the day rule 12,311.

Suggestion (not applied): A.
Reason: it covers the three non-Z1 ports within 200 km, and Sohar is down 29.3% (1 Mar to 27 Nov 2026 against pooled 2022-24). Caveat: Khor Fakkan, inside every radius listed, rose, so the flag states reduced confidence, not a measured AIS fault.

Who should decide: group rules meeting; lead Fatima.

---

## Q-A-7 · D-06a day rule: does the "trailing 30-day mean" include the day being tested?

The rule flags a day with portcalls = 0 while the trailing 30-day mean is 2 or more.

- A: No, use the 30 days before the tested day. Flags 3,395 port-days (471 from 28 Feb 2026, 2,924 before).
- B: Yes, use the 30 days ending on the tested day. Flags 3,213 port-days (439 from 28 Feb 2026). 184 rows differ from A.

The union totals in Q-A-6 and the counts in Q-A-9 were computed with A.
In both readings no day in the first 30 days of 2019 can be flagged.

Suggestion (not applied): A.
Reason: the zero being tested should not lower its own threshold.

Who should decide: group rules meeting; lead Fatima.

---

## Q-A-8 · R-A11 / C1: what counts as "previously active" before a zero-run of 14 days or more?

- A: mean of 1 call/day or more in the 90 days before. 15 runs, 12 ports, 535 port-days.
- B: 0.5 or more. 21 runs, 12 ports, 783 port-days.
- C: 2 or more. 6 runs, 5 ports, 182 port-days. Drops Mina Al Ahmadi and other low-traffic ports.
- D: no condition. 88 runs, 15 ports, 3,970 port-days.

Suggestion (not applied): A.
Reason: it matches the 1 call/day idea of D-02. Limitation: a later run at an already collapsed port can be left out, because its 90 days before were no longer active.

Who should decide: group rules meeting; lead Fatima.

---

## Q-A-9 · C1: what happens to qualifying zero-runs?

Counts use Q-A-8 option A (1 call/day or more) and Q-A-7 option A.

- A: flag only (new zero_run column) and a footnote. 535 port-days flagged; no figure changes.
- B: as A, and also set low_confidence on run days. 535 run days, of which 173 are not already covered by the region rule at X = 300 km or by the day rule. Rows stay in all calculations, as D-06a requires.
- C: exclude run days from % change. 431 port-days leave the 1 Mar to 27 Nov 2026 window (none from the 2022-24 baseline window). % change against pooled 2022-24, all days -> run days excluded:
  - Das Island -40.1 -> -18.2
  - Magdalla 22.1 -> 47.6
  - Shuaiba -89.2 -> -84.2
  - Rabigh -30.5 -> -25.6
  - Yanbu (King Fahd Port) -17.2 -> -12.3
  - Shuwaikh -88.0 -> -85.2
  - Ajman -62.2 -> -59.7
  - Juaymah -87.6 -> -85.8
  - Basrah Oil Terminal -91.1 -> -89.7
  - Jabal Az Zannah-Ruways -94.3 -> -93.6
  - Mina Al Ahmadi -92.6 -> -92.0

Suggestion (not applied): B.
Reason: these files cannot tell a real stoppage from an AIS gap (calls and tonnage come from the same AIS source), so keep the values and show the doubt. C would remove the very days that may be the real effect.

Background: the ports carried from CP1-A2 are 8 (Shuaiba, Basrah Oil Terminal, Shuwaikh, Jabal Az Zannah-Ruways, Juaymah, Mina Al Ahmadi, Rabigh, Yanbu). The wording in the phase doc ("... Mina Al Ahmadi + 6 Gulf ports") suggests 9. Rabigh and Yanbu are Red Sea ports about 1,850 km from Hormuz; both dropped abruptly about 23-24 July 2026. Magdalla (India) has zero-runs starting before the war (2025-12-08 and 2026-01-11). No external sources have been searched.

Who should decide: group rules meeting; lead Fatima. It affects V5-V8.

---

## Q-A-10 · R-A7: how to apply D-06b where MAD = 0, and to which columns?

28 of 560 port-years have MAD = 0.

- A: portcalls only; where MAD = 0 flag nothing (as in Lane E's cutoff re-run). 827 port-days flagged.
- B: portcalls only; where MAD = 0 use the mean-absolute-deviation fallback, z = (x - median) / (1.253314 x mean absolute deviation). 1,140 port-days flagged (313 more than A).
- C: A, plus separate flags on tonnage: import 11,699 port-days, export 9,679.

Suggestion (not applied): A.
Reason: consistent with how the approved port list was built; tonnage is zero-heavy and model-estimated and produces very many flags.
Cost of A: Juaymah's 47 calls on 2026-03-12 (30 tanker; 2026 median 0, MAD 0) are not flagged. B flags that day.

Who should decide: group rules meeting; lead Fatima.

---

## Q-A-11 · D-06b: 2026 mixes two regimes, so per-year z flags ordinary pre-war days. Keep the rule as written?

- A: keep per port-year (per chokepoint-year). Ports: 827 flags, of which 199 are 2026 days before 28 Feb. Chokepoints: 106 flags, of which 58 are 2026 days before 28 Feb. Explain in report section d.
- B: amend D-06b: compute 2026 separately before 28 Feb and from 28 Feb. Ports: 650 flags (203 rows change flag compared with A). Chokepoints: 58 flags (106 under A).
- C: keep A's flag and add a second column with B's flag, so both can be shown. No values changed; two flag columns (ports 827 and 650, chokepoints 106 and 58).

Counts use the MAD = 0 handling of Q-A-10 option A.
14 of the top 20 port outliers are 2026 days before 28 Feb.

Suggestion (not applied): B.
Reason: a flag meant to mark unusual days should not mark ordinary pre-war traffic.

Who should decide: group rules meeting, all three (it amends a decided rule). Leads: Fatima (ports), Saneha (Hormuz).

---

# Rule choices in the proposed rules table that also need a ruling

These have no Q number; they are identified by rule ID.

## R-A2 · Type for import and export tonnes
- A: float (as the phase doc says). 202,160 rows typed.
- B: integer (as the source delivers them). 202,160 rows typed.
Suggestion: A, because the phase doc and the data model describe tonnes as float. No value differs between A and B.
Who: group rules meeting; lead Fatima.

## R-A3 · Port name
- A: take port_name_std from dim_port, joined on port_id. 202,160 rows joined; 0 names change.
- B: keep the source portname. 0 rows change.
Suggestion: A, because the phase doc says to join on port_id, never on name.
Who: group rules meeting; lead Fatima.

## R-A5 · Days with calls but zero import and export tonnes
- A: no action. 0 rows affected.
- B: add an information flag. 6,656 port-days.
Suggestion: A, because nothing is negative or invalid and no later calculation has been defined that would use the flag.
Who: group rules meeting; lead Fatima.

## R-K2 · Type for chokepoint capacity
- A: integer. 11,560 rows typed.
- B: float. 11,560 rows typed.
Suggestion: A, because the source delivers whole numbers.
Who: group rules meeting; lead Saneha.

## Rules with a single proposal (approve or reject)
- R-A1: parse date to a date type. 202,160 rows. Lead Fatima.
- R-A4: confirm portcalls = sum of 5 types. 0 violations. Lead Fatima.
- R-A6: confirm no duplicate (port_id, date). 0. Lead Fatima.
- R-A9: keep NULL import/export if any appears. 0 rows. Lead Fatima.
- R-A10: keep the date-window filter as a guard. 0 rows removed. Lead Fatima.
- R-A12: carry context_only (Bandar Abbas, Gwadar); exclude from % change and rankings, as decided in Q-E-23. 5,776 port-days. Lead Fatima.
- R-K1: parse date to a date type. 11,560 rows. Lead Saneha.
- R-K4: confirm n_total = sum of types (0 violations); capacity differences are kept (Q-A-3). Lead Saneha.
- R-K5: confirm no negative values. 0. Lead Saneha.
- R-K6: confirm no duplicate keys. 0. Lead Saneha.
- R-K7: add outlier flag, keep values. 106 days (method depends on Q-A-11). Lead Saneha.
- R-K8: Hormuz low_confidence from 28 Feb 2026. 273 days. Already decided (Q-A-2), not yet applied.
- R-K10: cut rows after 2026-11-27. 8 rows. Already decided (D-09), not yet applied.
