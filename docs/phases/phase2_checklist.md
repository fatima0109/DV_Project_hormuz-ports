# Phase 2 · Step-by-step checklist (Sat 5 – Wed 9 Dec)

Put this file in `hormuz-ports\docs\phases\`. Tick `[ ]` → `[x]` as you go.

**What Phase 2 produces:** clean tables in `data/clean/` built in **Tableau Prep** (with a screenshot of every step), a rule-by-rule record in the decisions log, and a Python check that Prep's output is correct.

| Part | When | Who | Needs Tableau Prep? |
|---|---|---|---|
| 1 · Profiling + proposed rules | Sat 5 – Sun 6 | 5 agents in parallel | No |
| 2 · Rules approval meeting | Mon 7 (or Sun evening if profiles are ready) | All three (type G) | No |
| 3 · Prep build sheets | Mon 7 | Agents | No |
| 4 · Build the Prep flow + screenshots | Mon 7 – Tue 8 | You (Fatima leads; split by branch) | **Yes** |
| 5 · Verify Prep vs Python | Tue 8 – Wed 9 | Agents | No |
| CP2 · Cleaning review | Wed 9 | All three (type G) | — |

---

## 0 · Before you start (5 min)
- [ ] Replace these docs with the updated versions: `docs\02_data_sources.md`, `docs\phases\phase2_profiling_cleaning.md`; add this checklist
- [ ] Commit: `git add docs` → `git commit -m "Docs updated after Phase 1 (CP1)"` → `git push`
- [ ] `data\raw\` copied to the shared Drive
- [ ] Laptop awake; Claude app open

**Which sessions to use:** reuse each lane's **Phase 1 session** (sidebar: Lane A, B, C, D, E), since it already knows its data. If a session seems confused or very slow, open a **new** session with the folder + Sonnet and paste the same prompt; it works either way.

---

## 1 · Profiling prompts (paste one per lane; all five can run at once)

### Lane A · PortWatch ports + chokepoints (reviewer: Fatima; Hormuz items: Saneha)
```
PHASE 2, Part 1 (profiling). Read first: docs/04_agent_protocol.md, docs/02_data_sources.md
(updated), docs/phases/phase2_profiling_cleaning.md (updated, especially §0 and the R-A / R-K
tables), docs/05_decisions_log.md.

LANE = A. Profile data/raw/portwatch/ports_daily_raw.csv (70 ports) and the chokepoints raw
file. Read only from data/raw and data/interim; apply NO rule; write nothing to data/clean.
Produce reports/checkpoints/CP2-A-profile.html with everything in protocol §3 "Profiling"
and a proposed rules table for R-A1..R-A12 and R-K (rule, problem with count, options, rows
affected, before/after examples, your suggestion; nothing applied).
Must include: (1) carried item C1, profiling every zero-run of >= 14 days at previously
active ports (port, start, length, average before/after), with options, no decision;
(2) C2/R-A8, the distance table + each port's post-28-Feb change vs baseline, and candidate
X values (e.g. 250/300/400 km) listing the ports each includes, plus the day-rule count;
(3) the top 20 outliers (robust z > 4) with a small chart around each.
Always run Python as .venv\Scripts\python.exe. Don't commit. Stop at CP2-A-profile.
```

### Lane B · Brent (reviewer: Saneha)
```
PHASE 2, Part 1 (profiling). Read first: docs/04_agent_protocol.md, docs/02_data_sources.md
(updated), docs/phases/phase2_profiling_cleaning.md (updated, §0 and the R-B table),
docs/05_decisions_log.md.

LANE = B. Profile data/raw/fred/ (daily + monthly). Apply NO rule. Produce
reports/checkpoints/CP2-B-profile.html with the protocol §3 profile and a proposed rules
table for R-B1..R-B6. Include a dry run of the bounded fill-in join in Python (K = 7) on the
raw data, showing: rows in/out, that 2019-01-01 gets the 2018-12-28 price, the count of
imputed days, and that no NULL price remains in 2019-01-01 → 2026-11-27. The dry run is
evidence only; write nothing to data/clean.
Always run Python as .venv\Scripts\python.exe. Don't commit. Stop at CP2-B-profile.
```

### Lane C · Incidents (reviewer: Saneha)
```
PHASE 2, Part 1 (profiling). Read first: docs/04_agent_protocol.md, docs/02_data_sources.md
(updated), docs/phases/phase2_profiling_cleaning.md (updated, §0 item C5 and the R-C table),
docs/05_decisions_log.md.

LANE = C. Profile data/interim/jmic_ukmto/incidents_extracted_raw.csv and indicators_raw.csv.
Apply NO rule. Produce reports/checkpoints/CP2-C-profile.html with the protocol §3 profile and
a proposed rules table for R-C1..R-C11. Include: the proposed vessel-type and event-type
mapping tables (every raw value → category, with counts); the location → incident_zone
keyword rules with every unmatched value listed; the K3 de-dup result with the AZINI merge and
the manual-review pairs (097/098, 113/116) shown side by side; NSTR/NIL counts; and the
reconciliation table (our count vs JMIC running totals vs IMO 121 at 27 Oct) with reasons.
Always run Python as .venv\Scripts\python.exe. Don't commit. Stop at CP2-C-profile.
```

### Lane D · Pakistan official (reviewer: Munazza)
```
PHASE 2, Part 1 (profiling). Read first: docs/04_agent_protocol.md, docs/02_data_sources.md
(updated), docs/phases/phase2_profiling_cleaning.md (updated, §0 item C6 and the R-D table),
docs/05_decisions_log.md.

LANE = D. Profile data/raw/pakistan_official/official_monthly_raw.csv (1,589 rows). Apply NO
rule. Produce reports/checkpoints/CP2-D-profile.html with the protocol §3 profile and a
proposed rules table for R-D1..R-D6. Include: every distinct unit as written → proposed
unit_std, with counts; every period label → proposed period_start/period_end/period_type;
Q-D-8, Q-D-10, Q-D-14 each with rows affected and examples; the 6 failed checks and the KPT
FY 2023-24 conflict (1,751 vs 1,767) with options; and a draft list of every official
vessel-call period total that V12 can use (port, period, value, source).
Always run Python as .venv\Scripts\python.exe. Don't commit. Stop at CP2-D-profile.
```

### Lane E · Port metadata + events (reviewer: Fatima; events: Saneha)
```
PHASE 2, Part 1 (profiling). Read first: docs/04_agent_protocol.md,
docs/phases/phase2_profiling_cleaning.md (updated, §0 items C7–C8 and the R-E table),
docs/05_decisions_log.md.

LANE = E. Profile data/clean/dim_port.csv, data/raw/events/events_final.csv and
crisis_phase.csv. Apply NO rule (do not edit dim_port yet). Produce
reports/checkpoints/CP2-E-profile.html with a proposed rules table for R-E1..R-E3: show the
exact Gwadar label_note change you propose (old vs new text) and what the new sha256 would be
(compute it on a scratch copy, not the real file); confirm all dim_port columns; check that the
crisis phases cover every day 2019-01-01 → 2026-11-27 with no gaps or overlaps.
Always run Python as .venv\Scripts\python.exe. Don't commit. Stop at CP2-E-profile.
```

**What to check in each first reply before GO:** it says it will **apply no rule**, write **nothing to `data/clean`**, and stop at **CP2-<lane>-profile**. If it plans to clean anything: `No. Part 1 is profiling only. Re-read phase2_profiling_cleaning.md.`

---

## 2 · Reviewing a profile page (~10–15 min each)
Open `reports\checkpoints\CP2-<lane>-profile.html`. For each rule row:
- [ ] Is the **problem** shown with a count and examples?
- [ ] Are the **options** clear, with rows affected?
- [ ] Does the suggestion make sense? Write ✅ / ✏️ / ❌ next to it on paper or in a note

**Don't answer the rule questions in chat yet.** Collect them for the rules meeting, so all three of you decide together. Exception: if an agent is blocked on a factual question, answer it in chat (type R).

Send any profile page you're unsure about to Claude in the main chat.

---

## 3 · Commits during Phase 2
After each profile page is built:
```
git add "scripts/A*" "reports/checkpoints/CP2-A*" reports/agent_log_A.md docs/05_decisions_log.md
git commit -m "CP2-A profile: ports + chokepoints, proposed rules R-A1..R-A12, R-K"
git push
```
(Swap the letter and message for B, C, D, E.)

---

## 4 · Rules approval meeting agenda (all three, ~60 min, type G)
Open all five profile pages. For each rule: ✅ approve / ✏️ change / ❌ reject.

| Time | Topic | Lead | Key decisions |
|---|---|---|---|
| 10 min | **Lane A: ports** | Fatima | R-A8: **pick X km**; R-A11: **zero-runs** (flag / low-confidence / exclude from % change); R-A7: approve the outlier list |
| 5 min | **Lane A: chokepoints** | Saneha | R-K rules; cut 8 rows |
| 5 min | **Lane B: Brent** | Saneha | Approve the fill-in dry run; R-B1–B6 |
| 15 min | **Lane C: incidents** | Saneha | Type/zone mapping tables; K3 + manual-review pairs; NSTR/NIL; reconciliation wording |
| 15 min | **Lane D: Pakistan** | Munazza | Units, period mapping; **Q-D-8/10/14**; KPT 1,751 vs 1,767 (`source_rank`); V12 period list |
| 5 min | **Lane E** | Fatima / Saneha | Gwadar note; phase coverage |
| 5 min | **Next steps** | Lead | Who builds which Prep branch; **Tableau Prep availability** |

**After the meeting**, paste the outcomes into **one** session (e.g. Lane A) so one agent logs them all:
```
Rules meeting held (type G; approvers: Saneha, Fatima, Munazza). Log one row per rule ID in
docs/05_decisions_log.md: [paste the list, e.g. "R-A8: approve, X = 300 km; R-A11: option B; ..."].
Change no data. Don't commit. Stop.
```
Commit: `git commit -am "Phase 2 rules approved (type G)"` → `git push`.

---

## 5 · Part 2 · Prep build sheets → build → verify (Mon 7 – Wed 9)
Detailed steps come in the next checklist once the rules are approved. In short:
1. Each lane writes `prep/build_sheet_<branch>.md` for its **approved** rules only.
2. You build `prep/hormuz_master.tfl` in Tableau Prep, step by step from the sheets, **screenshotting every step** into `prep/screens/` with a caption.
3. You export CSV + `.hyper` to `data/clean/`.
4. Agents run `P2_compare.py` → `CP2-<lane>-verify.html`; you fix any mismatch in Prep.

> ⚠ **Tableau Prep is required for step 2.** If it isn't working by Monday: ask the instructor for a course key, or for permission to use the D-10 backup (Power BI's Power Query).

---

## 6 · Phase 2 exit checklist (CP2, Wed 9)
- [ ] All five profile pages built and reviewed
- [ ] Rules meeting held; every rule has a status in the decisions log
- [ ] Build sheets written for every approved rule
- [ ] Prep flow runs end-to-end; CSV + `.hyper` in `data/clean/`
- [ ] Screenshot + caption for every Prep step
- [ ] Python reference = Prep output (or every difference explained)
- [ ] Commits pushed
