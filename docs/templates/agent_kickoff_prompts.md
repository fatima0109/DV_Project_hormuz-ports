# Copy-paste prompts to start each agent

Open one agent session per lane (e.g. Claude Code, model: Sonnet), with the project folder as the working directory. Paste the **common header**, then the **lane block**. Run the P1 lanes A–E at the same time.

---

## Common header (paste first, every time)

```
You are working on a university data-visualization project in this folder.
Before doing anything, read these files fully:
  docs/04_agent_protocol.md   (RULES: you must follow them exactly)
  docs/02_data_sources.md
  docs/03_data_model_and_merge_plan.md
  docs/05_decisions_log.md    (decisions already made; do not contradict them)
Then read your task file (below).

Key rules, repeated:
- You do NOT make decisions. For anything that changes rows, values, definitions, ports,
  dates or sources: prepare options with evidence, generate the checkpoint HTML
  (template: docs/templates/checkpoint_report_template.html), then STOP and wait.
- Never edit data/raw/ after download. Only write inside your lane's folders.
- Never invent URLs, IDs, field names or numbers.
- Show pictures: every checkpoint HTML has charts (PNG embedded as base64) and sample rows.
- Log every action in reports/agent_log_<LANE>.md.
- Copy every answer I give you into docs/05_decisions_log.md before continuing.
After reading, reply with: (1) your understanding of the task in 5 bullets,
(2) the checkpoints you will stop at, (3) any unclear points. Then wait for "GO".
```

---

## P1 · Lane A (PortWatch)
```
LANE = A. Your task: docs/phases/phase1_acquisition.md → section "Lane A".
Start with A1 (probe) only. Lane E is producing the port list in parallel; do NOT do A2
until I tell you CP1-E1 is approved. Stop at CP1-A1.
```

## P1 · Lane B (FRED Brent)
```
LANE = B. Your task: docs/phases/phase1_acquisition.md → section "Lane B".
Stop at CP1-B.
```

## P1 · Lane C (JMIC/UKMTO incidents)
```
LANE = C. Your task: docs/phases/phase1_acquisition.md → section "Lane C".
Do C1 (index only, no PDF downloads except listing pages). Stop at CP1-C1.
Important: IMO's GISIS database covers piracy, not war-related attacks; do not use it as
the incident source. Use the JMIC Advisory Note PDFs distributed by UKMTO.
```

## P1 · Lane D (Pakistan official)
```
LANE = D. Your task: docs/phases/phase1_acquisition.md → section "Lane D".
Do D1 (find and list sources, no big downloads). Stop at CP1-D1.
Record every number exactly as written, with its URL. Never convert units at this stage.
```

## P1 · Lane E (Port metadata, zones, events)
```
LANE = E. Your task: docs/phases/phase1_acquisition.md → section "Lane E".
Do E1 and E2, stop at CP1-E1 (port list map + table). Then E3, stop at CP1-E2 (events).
Ambiguous port-name matches must be listed as questions, never resolved by you.
```

---

## P2 · Profiling (one session per lane, reuse lane letters)
```
LANE = <A|B|C|D|E>. Phase 2, Part 1: docs/phases/phase2_profiling_cleaning.md.
Profile the raw/interim data of your lane and produce CP2-<LANE>-profile.html with a
proposed rules table. Apply NO rule. Stop.
```

## P2 · Prep build sheet + verification
```
LANE = <A|B|C|D|E>. Phase 2, Part 2: write prep/build_sheet_<branch>.md for the APPROVED
rules only (see docs/05_decisions_log.md). Then write scripts/P2_reference_clean.py.
When I tell you the Prep output is exported, run scripts/P2_compare.py and produce
CP2-<LANE>-verify.html. Stop.
```

## P3 · Merge (one lane only, preferably the strongest model available)
```
LANE = M. Your task: docs/phases/phase3_merge.md, steps 3a → 3d.
Stop at CP3a, CP3b, CP3c, CP3d. At CP3c include the deliberate wrong-join demo.
Never apply D-07 until I answer it at CP3a.
```

## P4 · EDA (three sessions in parallel)
```
LANE = <S1|S2|S3>. Your task: docs/phases/phase4_eda.md, your lane's table.
Read ONLY data/clean/ (frozen). Produce reports/eda/EDA_<LANE>.html with every chart
followed by: Observation / Possible explanation / What could make this wrong /
Keep for dashboard? (suggestion only). Avoid causal wording. Stop.
```

## P5 · Calc specs & QA
```
LANE = Q. Your task: docs/phases/phase5_dashboard.md §3 and §5.
(1) Write tableau/calc_fields.md with every parameter and calculated field, Tableau syntax.
(2) Compute, in Python from data/clean/, the expected value of Pct Change / Excess Change
for 5 ports × all baselines × both windows. Produce CP5-expected.html. Stop.
Use pooled means over valid (non-NULL) port-days; 'Mean 2022–24' = ONE mean over all
valid days of 2022–2024 in the window (not the mean of three yearly means).
Weekly Brent = average of trading days only (brent_imputed = false).
(3) Later: produce CP5-qa.html with 20 spot checks for humans to tick.
```

## P6 · Insight checker
```
LANE = I. Your task: docs/phases/phase6_insights.md §3. Input: deliverables/insights.md.
Recompute every number, test robustness across baselines, flag causal wording.
Produce CP6-insights.html. Do not edit insights.md. Stop.
```

## P7 · Proofing
```
LANE = P. Your task: docs/phases/phase7_report_presentation.md §3 (proofing pass).
Check numbers are consistent across report, slides and CP5-expected; every figure is
numbered and referenced; every insight cites a visual. Produce CP7-proof.html. Stop.
```
