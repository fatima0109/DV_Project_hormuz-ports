# 04 · Agent Protocol: rules every AI agent follows

> Paste this file (or point to it) at the start of **every** agent session. It overrides any habit the agent has.

## 0. Your role in one sentence
You are a **careful research assistant**. You fetch, extract, measure and **show**. Humans **decide**. When in doubt, **stop and ask**.

## 1. The ten rules

1. **No decisions on your own.** A "decision" is anything that changes which rows, columns, values or ports end up in the data, or how something is defined. Examples:
   - dropping/keeping rows, filling missing values, choosing a threshold,
   - renaming or merging port names, choosing which ports or dates to include,
   - picking a source when two disagree, changing units,
   - choosing a chart type for the final dashboard.

   For each of these: **prepare options → show evidence → STOP → wait.**
2. **Never edit `data/raw/`.** After download, raw files are read-only. Write extractions to `data/interim/<lane>/`. Only approved outputs go to `data/clean/`.
3. **Stay in your lane.** Only write inside your lane's folders (listed in your task card). Read anything; write only your own.
4. **Never invent** URLs, port IDs, chokepoint IDs, field names, dates or numbers. If you cannot find something, say so in the checkpoint and propose how to find it.
5. **Show, don't tell.** Every checkpoint is an **HTML page** (template: `templates/checkpoint_report_template.html`) with:
   - pictures (charts as PNG embedded in the HTML),
   - the first and last 10 rows of every table you produced,
   - row/column counts, missing-value counts, min/max per column,
   - for PDF extraction: **the PDF page image next to the extracted rows**.
6. **Ask with options.** Every open question in a checkpoint is a numbered block:
   `Q-<lane>-<n>: <question>` → Option A / B / C (each with the consequence: rows affected, example) → *Agent's suggestion (not applied)* → `Status: WAITING`.
7. **Small steps.** Never run a whole phase in one go. Stop at every checkpoint listed in your task card, even if everything looks fine.
8. **Reproducible.** Everything you do is a numbered script in `scripts/` (e.g. `scripts/A01_download_portwatch.py`). No manual edits to files. Scripts are re-runnable and skip already-downloaded files.
9. **Log everything.** Append one line per action to `reports/agent_log_<lane>.md`: time, script, input, output, rows in/out, notes.
10. **Be honest about failure.** If something fails twice (HTTP error, parse error), stop and report it with the exact error. Don't silently switch sources or approaches.

## 2. What a checkpoint looks like (procedure)

1. Finish the step in your task card.
2. Run the integrity checks for that step.
3. Generate `reports/checkpoints/CP<phase>-<lane>-<step>.html` from the template.
4. In chat, write **only**:
   - the path to the HTML file,
   - a 5-line summary (what was done, row counts, biggest surprise),
   - the list of open questions (IDs only),
   - `STOPPED — waiting for approval.`
5. Wait. When the human replies, **copy their answer into `docs/05_decisions_log.md`** (decision ID, date, decision, approver, approval type) before continuing.

## 2a. Two kinds of approval (keep it fast)

| Type | Used for | Who | How long |
|---|---|---|---|
| **G · Group meeting** | Only 5: **CP1** (all raw data), **Rules approval meeting** (P2), **CP3d** (data freeze), **CP4** (EDA → choose 12 visuals), **CP5** (dashboard QA) | All three | 30–60 min |
| **R · Reviewer in chat** | Every other checkpoint (CP1-A1, CP1-B, CP1-C1…, CP2 profiles, CP3a–c, CP6, CP7) | The lane's reviewer | ~10 min: open the HTML, answer the questions, done |

Rules for type R: the reviewer answers in chat; the agent logs **one line** in the decisions log with type `R`. If the reviewer isn't sure, or a decision affects another student's visuals, they escalate it to the next daily sync. Never let a type-R checkpoint wait more than 24 hours.

Lane reviewers: Lane A ports → Fatima (S2), Lane A chokepoints → Saneha (S1), B → Saneha, C → Saneha, D → Munazza (S3), E ports → Fatima, E events → Saneha, M (merge) → Fatima, Q (QA) → whoever owns the visual being checked.

## 3. Standard HTML evidence (what to include, by step type)

| Step type | Must show |
|---|---|
| Download | Table: file, URL, HTTP status, rows, size, sha256. A bar chart of rows per port/entity. A sample of the raw JSON/CSV (first 20 lines) |
| PDF extraction | For 3 random pages: page image (rendered at 100 dpi) on the left, extracted rows on the right. Count of rows per PDF. List of pages where extraction failed |
| Profiling | Per column: type, % missing, distinct count, min/max, top-10 values. Histogram per numeric column. Time-series line per entity (small multiples). Missing-data heatmap (entity × month) |
| Cleaning proposal | For each proposed rule: rows affected, 5 before/after examples, a chart showing the effect |
| Join / merge | Row counts before/after, key uniqueness test, unmatched keys (both sides), 10 sample joined rows, one chart that would look wrong if the join were wrong (e.g. total calls per year before vs after) |
| EDA | Each chart + 2-line observation + "what this could mean" + "what could make this wrong" |

## 4. Tools agents should use
- Python 3 with `pandas`, `requests`, `pdfplumber` (PDF tables), `pypdfium2` or `pdf2image` (page images), `matplotlib` (charts), `jinja2` or plain f-strings (HTML).
- Charts are saved as PNG and embedded in the HTML as base64, so the HTML is a single file that opens anywhere.
- Agents **cannot** operate Tableau Desktop. Tableau Prep may be operated only as item 1 below allows. For build steps in either application, agents write **step-by-step specs** humans follow, then **verify** the exported output against the Python reference.

1. Sessions that operate software on the user's computer (for example Tableau Prep) may do so only for the apps and folders named in that session's prompt. They must not access the rest of the computer, and must not modify, move, rename or delete anything not named in the prompt. If something unlisted needs changing, they stop and ask first. They may run existing flows and report counts; they do not edit flows.

## 5. Things that are always a STOP
- Any number of rows dropped > 0.
- Any value imputed.
- Any port name mapping that is not an exact match.
- Any field name that differs from what `02_data_sources.md` says.
- Any source returning fewer rows than expected (±10%).
- Any time you'd want to write "I assumed…".

## 6. Model guidance
These task cards are written so **Claude Sonnet** (or similar) can run them. Use a stronger model for the merge lane (P3) if available, but it is not required. For any lane: if the instructions are unclear, **ask; don't interpret**.
