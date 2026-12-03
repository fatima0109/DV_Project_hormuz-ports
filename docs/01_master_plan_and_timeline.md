# 01 · Master Plan & Timeline

Today: **Tue 1 Dec 2026** → Deadline: **Sun 27 Dec 2026** (26 days). Internal finish: **Sat 26 Dec**.

## 1. Roles

| Code | Theme (from proposal) | Name (fill in, D-01) | Owns these visuals | Also owns |
|---|---|---|---|---|
| **S1** | The Hormuz shock | **Saneha Akhtar** | V1–V4 | Chokepoint data, Brent, incidents (JMIC), events |
| **S2** | Winning & losing ports | **Fatima Malik** | V5–V8 | Port list, port metadata, control group, merge owner |
| **S3** | Pakistan | **Munazza** | V9–V12 | Pakistan official data, validation |
| **Lead** | Rotates weekly | S1 (wk1) → S2 (wk2) → S3 (wk3) | — | Runs the daily 15-min sync, keeps `05_decisions_log.md` up to date, approves merges |

**Agents** are assistants. They download, extract, profile, check and draft. **Humans decide, clean in Tableau Prep, build in Tableau and present.** Each agent lane has a human *reviewer* who approves its checkpoints.

## 2. Phase overview (with parallel lanes)

```mermaid
gantt
    dateFormat  YYYY-MM-DD
    title Hormuz Ports — Dec 2026
    section P0 Setup
    Repo, decisions D-01..D-08        :p0, 2026-12-01, 2d
    section P1 Acquisition (parallel)
    A PortWatch ports+chokepoints     :a1, 2026-12-02, 3d
    B FRED Brent                       :b1, 2026-12-02, 1d
    C JMIC/UKMTO incident PDFs         :c1, 2026-12-02, 3d
    D Pakistan official                :d1, 2026-12-02, 4d
    E Port metadata + events table     :e1, 2026-12-02, 2d
    CP1 acquisition review             :milestone, 2026-12-05, 0d
    section P2 Profile & clean (parallel)
    Profiles per source (agents)       :p2a, 2026-12-05, 2d
    Rules approval meeting             :milestone, 2026-12-07, 0d
    Tableau Prep flows (humans)        :p2b, 2026-12-07, 3d
    CP2 cleaning review                :milestone, 2026-12-09, 0d
    section P3 Merge (single lane)
    Merge 3a-3d with checkpoints       :p3, 2026-12-09, 3d
    CP3 merged data frozen             :milestone, 2026-12-11, 0d
    section P4 EDA (parallel by theme)
    S1 / S2 / S3 EDA                   :p4, 2026-12-11, 4d
    CP4 EDA review                     :milestone, 2026-12-14, 0d
    section P5 Dashboard
    Build 12 visuals + actions         :p5, 2026-12-14, 5d
    CP5 dashboard review               :milestone, 2026-12-18, 0d
    Polish + freeze                    :p5b, 2026-12-19, 2d
    section P6-P8
    Insights (parallel)                :p6, 2026-12-19, 3d
    Report + slides (parallel)         :p7, 2026-12-20, 5d
    Rehearse x2, package, submit       :p8, 2026-12-25, 2d
    Buffer                             :2026-12-27, 1d
```

## 3. Day-by-day timeline

| Date | Phase | S1 | S2 | S3 | Agents running | Checkpoint / meeting |
|---|---|---|---|---|---|---|
| **Tue 1** | P0 | Read docs 00–05 | Read docs | Read docs | — | Evening: **Decision meeting** (answer D-01…D-08) |
| **Wed 2** | P0→P1 | Create repo & folders (`phases/phase0`) | Install tools; test Tableau Prep | Collect links to Pakistani sources | **Launch lanes A, B, C, D, E in parallel** | — |
| **Thu 3** | P1 | Review lane A/C mini-checkpoints | Review lane E (port list) | Review lane D candidates | A, C, D running; B done | **CP1-B** (Brent), **CP1-E** (port list, must approve before A downloads all ports) |
| **Fri 4** | P1 | — | — | Pick which official tables to use | A, C, D | **CP1-A**, **CP1-C** |
| **Sat 5** | P1→P2 | — | — | — | D finishes; profile agents start | **CP1 full review** (all raw data frozen) |
| **Sun 6** | P2 | Read profile reports | Read profile reports | Read profile reports | Profiling lanes A–E | — |
| **Mon 7** | P2 | Prep flow: chokepoints + Brent + incidents | Prep flow: port-day | Prep flow: official monthly | Agents: Python *reference* cleaning to cross-check Prep | **Rules approval meeting** (every cleaning rule signed off) |
| **Tue 8** | P2 | Screenshot every step | Screenshot every step | Screenshot every step | Agents compare Prep output vs reference | — |
| **Wed 9** | P2→P3 | — | Merge owner | — | Merge agent 3a | **CP2** cleaning review; **CP3a** |
| **Thu 10** | P3 | Review | Review | Review | Merge agent 3b, 3c | **CP3b**, **CP3c** |
| **Fri 11** | P3→P4 | — | — | — | Merge 3d; EDA lanes start | **CP3d: data FROZEN** |
| **Sat 12 – Sun 13** | P4 | EDA: shock | EDA: winners/losers | EDA: Pakistan + baseline test | 3 EDA agents | — |
| **Mon 14** | P4→P5 | — | — | — | — | **CP4 EDA review**: pick the final 12 visuals |
| **Tue 15 – Thu 17** | P5 | Build V1–V4 | Build V5–V8 | Build V9–V12 | Agents write calc-field specs, QA numbers | Daily 15-min syncs |
| **Fri 18** | P5 | Assemble dashboards + actions | | | QA agent: reconcile numbers on screen vs data | **CP5 dashboard review** |
| **Sat 19 – Sun 20** | P5/P6 | Polish; draft insights 1–4 | Insights 5–8 | Insights 9–12 | Insight-check agent | **Dashboard freeze (Sun 20 night)** |
| **Mon 21** | P6/P7 | Report §a, §e(S1) | Report §b, §c, §e(S2) | Report §d, §e(S3) | Drafting agents | Insights final |
| **Tue 22 – Wed 23** | P7 | Slides 1–4 | Slides 5–8 | Slides 9–12 | Formatting / consistency agent | — |
| **Thu 24** | P7 | Full report read-through | | | Proofing agent | **CP7** report + slides review |
| **Fri 25** | P8 | Rehearsal 1 (timed) | | | — | Fix list |
| **Sat 26** | P8 | Rehearsal 2; package `.twbx`; **submit** | | | — | **Submitted** |
| **Sun 27** | Buffer | | | | | Official deadline |

## 4. Why the lanes are split this way (parallel design)

- **P1 and P2 are split by source**, not by student. Each source is independent until the merge, so 5 agents can run at once without touching each other's files. Every lane writes only into its own folders (`data/raw/<source>/`, `data/interim/<source>/`, `reports/checkpoints/CP1-<lane>.html`).
- **P3 (merge) is deliberately a single lane.** Merging is where silent errors happen (duplicated rows, wrong grain). One agent, four small checkpoints, one human approver.
- **P4–P7 are split by student theme**, matching the 4-visuals-per-student rule. They all read the *same frozen* `data/clean/` files.
- **Hand-offs are files, not conversations.** A lane is "done" only when its checkpoint HTML is approved and logged in `05_decisions_log.md`.

### Dependency rules
```
P0 decisions ──► P1 lanes A..E (parallel)
CP1-E (port list) ──► lane A full download     (A may test 3 ports before CP1-E)
CP1 (all) ──► P2 profiling (parallel)
P2 rules approved ──► Prep flows (humans)
CP2 ──► P3 merge (serial 3a→3b→3c→3d)
CP3d FREEZE ──► P4 EDA (parallel S1|S2|S3)
CP4 ──► P5 build ──► CP5 ──► P6 insights ──► P7 report/slides ──► P8
```

## 5. Meetings

| Meeting | When | Length | Output |
|---|---|---|---|
| Daily sync | Every day 21:00 PKT (online is fine) | 15 min | Each person: done / next / blocked. Lead updates the decisions log |
| Checkpoint review, **type G** (group) | Only CP1, the rules approval meeting, CP3d, CP4, CP5 | 30–60 min | Approve / reject / change, written into `05_decisions_log.md` |
| Checkpoint review, **type R** (reviewer in chat) | All other checkpoints | ~10 min | Lane reviewer answers in chat; agent logs one line. Max 24 h wait (see `04_agent_protocol.md` §2a) |
| Instructor check-in (optional, recommended) | Week of 7 Dec | — | Show the review doc + merge plan; confirm Python is allowed for *extraction* |

## 6. Scope cuts if we fall behind (agreed in advance)

Cut in this order and never touch the core question:
1. PQA daily-PDF sampling (lane D, part 2). Keep only monthly official totals.
2. Ship-type import/export *tonnage* visuals. Keep ship-type *call counts*.
3. Control-group size: 15 ports → 8 ports.
4. Incident map (V4). Use an incident calendar strip on V1 instead.

**Never cut:** baseline-year parameter, validation against official data, cleaning screenshots, what–why–how table.

## 7. Definition of done (project)
- [ ] 12 visuals on ≤3 dashboards (one per student theme) + 1 overview/story; all connected by actions
- [ ] Baseline parameter works on every relevant sheet
- [ ] 10–12 insights, each citing a visual number (V1…V12)
- [ ] Report sections a–f complete, with cleaning screenshots
- [ ] Slides for a 10-minute talk, rehearsed twice under 10:00
- [ ] `.twbx` opens on a machine that doesn't have our data folder
- [ ] Decisions log complete. Every rule has a date and an approver
