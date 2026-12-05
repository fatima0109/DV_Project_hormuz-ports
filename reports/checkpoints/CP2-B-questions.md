# CP2-B · Open Phase 2 questions, Lane B (Brent)

Date: 5 December 2026. Evidence: reports/checkpoints/CP2-B-profile.html.
Nothing has been applied. All three questions are WAITING for the group rules meeting.
Window: 2019-01-01 to 2026-11-27 (2,888 calendar days).


## Q-B-3

Question: Approve the fill-in dry run and rules R-B1 to R-B5 (including R-B1b) as proposed?

The rules:
- R-B1: blank cells are missing (NULL); brent_usd = FLOAT([DCOILBRENTEU]); confirm no "." appears; count NULLs. (Wording already decided in Q-B-1.)
- R-B1b: drop NULL prices before the fill-in join.
- R-B2: brent_date = DATE([observation_date]).
- R-B3: bounded fill-in join with K = 7 (K already confirmed in B-K); brent_imputed = date <> last_trading_date.
- R-B4: keep pre-2019 prices until after the fill-in; apply the window filter after the join. (Cutting 30 Nov and 1 Dec already approved in B-CUT.)
- R-B5: the 2026 spike is real; keep all values and annotate.

Option A: approve all as proposed.
Rows affected:
- R-B1: 1,173 blank cells become NULL in the full file (58 of them in the window); no "." found.
- R-B1b: 1,173 rows removed from the Brent branch (10,315 to 9,142). Raw file unchanged.
- R-B2: 9,142 dates converted; none fails to parse.
- R-B3: output has 2,888 days: 2,006 trading days and 882 imputed (824 weekend days, 58 blank weekdays). No NULL price. Oldest price carried is 4 days old.
- R-B4: 2019-01-01 gets 50.57 from 2018-12-28. The 2 rows after the freeze (30 Nov, 1 Dec) are not in the output.
- R-B5: no values changed. 30 trading days in 2026 are above 120 USD; maximum 138.21 on 2026-04-07.

Option B: change or reject named rules (say which and how). The dry run is then rerun and the difference shown.
Rows affected, for the alternatives already tested:
- Skip R-B1b (keep blank rows): 82 days end with a NULL price.
- Filter to 2019 before the join (against R-B4): 1 day is NULL (2019-01-01).
- K = 4 or 5 instead of 7: same result as K = 7 on this data, no NULL days.
- K = 3: 12 days NULL.
- R-B5 without annotation: no values changed either way.

Suggestion (not applied): Option A.
Reason: all integrity checks pass, and a second method (pandas merge_asof) gives the same price on every day.

Who should decide: the group at the rules approval meeting (type G, all three); Saneha leads the Brent item.


## Q-B-4

Question: R-B6: which days go into the monthly Brent mean? (Already decided in B-Q4: monthly Brent is computed from the daily series cut at 2026-11-27, and MCOILBRENTEU is a cross-check only.)

Option A: trading days only (brent_imputed = false).
Rows affected: 95 monthly values, built from 2,006 trading days; the 882 imputed days are left out. Matches MCOILBRENTEU within 0.005 USD in 93 of 95 months. Example: October 2026 = 123.927.
The 2 months that differ: December 2019 (67.217 against 67.31; cause not known) and November 2026 (95.489 against 95.66; the freeze cuts the month, FRED's value covers all of it).

Option B: all calendar days, including carried-forward prices.
Rows affected: 95 monthly values, built from 2,888 days. Matches MCOILBRENTEU within 0.005 USD in 3 of 95 months. Example: October 2026 = 124.932, which is 1.005 USD above option A and the largest difference between the two.

In both options November 2026 covers 1 to 27 November only (20 trading days).

Suggestion (not applied): Option A.
Reason: it follows the D-08 rule already used for weekly Brent (trading days only), and weekend carry-overs would count some prices more than once.

Who should decide: the group at the rules approval meeting (type G, all three); Saneha leads the Brent item.


## Q-B-5

Question: Which columns does the Brent branch output (brent_filled) keep?

Option A: date, brent_usd, brent_imputed.
Rows affected: 2,888 rows, 3 columns. No row changes.

Option B: date, brent_usd, brent_imputed, last_trading_date.
Rows affected: 2,888 rows, 4 columns. No row changes. Example: 2019-01-01 shows last_trading_date 2018-12-28, which can be used to audit the fill-in or in a tooltip.

Suggestion (not applied): Option A.
Reason: the data model (docs/03) lists no further Brent column. Option B costs little if the group wants the audit trail.

Who should decide: the group at the rules approval meeting (type G, all three); Saneha leads the Brent item. Fatima owns the merge that reads this output.
