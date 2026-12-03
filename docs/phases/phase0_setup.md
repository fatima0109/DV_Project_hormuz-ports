# Phase 0 · Setup & Decisions (Tue 1 – Wed 2 Dec)

**Goal:** everyone has the same folders, tools and decisions before any data is touched.
**Owner:** Lead (S1 this week). **Agents:** none, or one helper agent for T0.3.

## T0.1 · Read (each person, 45 min)
Read `00_project_review.md`, `01_master_plan_and_timeline.md`, `02_data_sources.md`, `03_data_model_and_merge_plan.md`. Note questions.

## T0.2 · Decision meeting (Tue 1 Dec evening, 60 min)
Agenda:
1. Agree on the review's fixes (10 min).
2. Go through D-01 … D-10 in `05_decisions_log.md` and write the answers (40 min).
3. Confirm the timeline and daily-sync time (10 min).

**Output:** the decisions log with D-01, D-02, D-03, D-04, D-05, D-09, D-10 marked 🟢. (D-06, D-07, D-08 can stay open until their checkpoint; they need evidence.)

## T0.3 · Repo & folders (S1, 30 min, an agent may help)
1. Create the folder layout shown in `docs/README.md`.
2. Create a shared space (GitHub private repo or a shared drive). If using git: add `data/raw/` to Git LFS or keep raw data out of git and share it on a drive.
3. Python environment: `python -m venv .venv` → `pip install pandas requests pdfplumber pypdfium2 matplotlib jinja2 openpyxl`.
4. Create empty `reports/agent_log_A.md` … `_E.md`.
5. Copy `docs/templates/checkpoint_report_template.html` to `scripts/_template.html`.

**Acceptance:** `python -c "import pandas, pdfplumber, matplotlib"` works; folders exist.

## T0.4 · Tool check (S2, 20 min)
- Tableau Prep Builder and Tableau Desktop installed (student licence) on at least 2 laptops.
- Test: Prep can open a CSV and export a `.hyper`/`.csv`. Desktop can open `.hyper`.

## T0.5 · Originality log (S3, 10 min)
Create `docs/originality_log.md` with a table: `visual/text | designed by | inspired by question # | date`. Everyone fills it in as they create things (defence against the copying rule).

## T0.6 · (Recommended) Instructor check
Send a short email: "We use Python only for downloading/PDF extraction, then all cleaning in Tableau Prep. Is that acceptable?" Record the answer as D-11.

## Exit criteria → start Phase 1
- [x] D-01, D-02, D-03, D-04, D-05, D-06b, D-08, D-09, D-10 decided (1 Dec)
- [x] D-06a direction agreed (km threshold set at CP2); D-07 waits for CP1-A1/CP3a evidence
- [ ] D-11 instructor email sent (Saneha)
- [ ] Folders + Python env ready
- [ ] Each person knows their lanes
