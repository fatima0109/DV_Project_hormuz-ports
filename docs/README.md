# When Hormuz Closed: Which Ports Lost, Which Gained?

CS 366 Data Visualization (Fall 2026) · NUST SEECS
Group: Saneha Akhtar · Fatima Malik · Munazza
**Final deadline: Sunday 27 December 2026.** Internal submission target: **Saturday 26 December**, which leaves one day of buffer.

---

## What this folder is

This folder is the project's operating manual. It covers:

1. what we are building and why (review + requirements check),
2. what data we use, where it comes from, and how it fits together,
3. who does what and when (humans and AI agents, in parallel lanes),
4. the exact rules AI agents must follow. **Agents never make decisions on their own.** They show us evidence (HTML pages with pictures and tables) and wait for approval.

Every task card is written so that a smaller model (e.g. Claude Sonnet) can carry it out without guessing.

## Read in this order

| # | File | What it is | Who reads it |
|---|------|-----------|--------------|
| 0 | `00_project_review.md` | Critical review of the idea against the official task sheet, plus a gap list | Everyone, first |
| 1 | `01_master_plan_and_timeline.md` | Phases, dates, parallel lanes, owners, Gantt chart | Everyone |
| 2 | `02_data_sources.md` | Every dataset: where it is, how to download it, its fields and known problems | Everyone + agents |
| 3 | `03_data_model_and_merge_plan.md` | Tables, keys, granularity, which joins happen where, and why | Everyone + merge agent |
| 4 | `04_agent_protocol.md` | **Rules for every AI agent**: stop points, checkpoint reports, the decision log | Every agent, always |
| 5 | `05_decisions_log.md` | Open decisions with options and a recommendation. Humans fill in the answers | Humans |
| 5b | `06_design_v2_chokepoint_shocks.md` | **Design v2 (8 Dec, D-13):** the dashboard design now followed, the new datasets, corrections to the design doc, cleaning rules R-F1…R-F12 | Everyone |
| 6 | `phases/` | One file per phase with numbered task cards | Owners + agents |
| 7 | `templates/` | Checkpoint HTML template, task-card template, copy-paste agent prompts | Agents |

## Phases at a glance

| Phase | Dates (Dec 2026) | Output | Parallel? |
|------|------------------|--------|-----------|
| P0 Setup & decisions | 1–2 | Repo, folders, decisions D-01…D-08 answered | Humans |
| P1 Acquisition | 2–5 | Raw files for 6 sources + an acquisition report | **5 agents in parallel** |
| P2 Profiling & cleaning | 5–9 | Profile reports, cleaning rules approved, Tableau Prep flow | **5 agents in parallel**, then humans in Prep |
| P3 Merge | 9–11 | `port_day_master`, `monthly_validation`, `incidents_clean` | **One lane only**, 4 checkpoints |
| P4 EDA | 11–14 | EDA notebook + HTML for each theme | **3 agents in parallel** (one per student theme) |
| P5 Dashboard | 14–20 | Tableau workbook with 12 linked visuals | Humans build; agents write specs and QA |
| P6 Insights | 19–21 | 10–12 insights, each tied to a visual | 3 in parallel |
| P7 Report & slides | 20–24 | Report PDF, slides, packaged `.twbx` | 3 in parallel |
| P8 Rehearse & submit | 25–27 | 10-minute talk rehearsed twice, files submitted | Humans |

## Folder layout for the project repo

```
hormuz-ports/
├── docs/                      ← this folder
├── data/
│   ├── raw/                   ← downloaded files, NEVER edited (read-only after P1)
│   │   ├── portwatch/
│   │   ├── fred/
│   │   ├── jmic_ukmto/
│   │   ├── pakistan_official/
│   │   └── events/
│   ├── interim/               ← extracted / typed but not yet cleaned
│   └── clean/                 ← outputs approved at checkpoints (inputs to Tableau)
├── scripts/                   ← Python: download, extract, profile, verify (numbered 01_…)
├── prep/                      ← Tableau Prep flow (.tfl) + exported step screenshots
├── tableau/                   ← Tableau workbook (.twb/.twbx)
├── reports/
│   ├── checkpoints/           ← HTML evidence pages agents produce (CP1…CP7)
│   └── eda/
├── deliverables/              ← final report PDF, slides, packaged workbook
└── docs/05_decisions_log.md   ← the single source of truth for every decision
```
