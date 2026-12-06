# Build sheet · branch `dim_port` (Lane E)

Phase 2, Part 2, step 2.3. Rules covered: **R-E1** (applied at source, 6 Dec), **R-E2** (confirmed, rules meeting). Nothing else is approved for this branch.
Python reference: `scripts/P2_reference_E.py` → `data/interim/E/p2_reference/dim_port_typed.csv` and `E_expected_counts.json`.

**Prep version assumed:** the current Tableau Prep Builder. Tableau's Prep help (read 6 Dec 2026) describes features up to version 2026.3.1. Each person should check **Help > About** and tell Claude if the version is older than 2025.1.
**Help pages used for the functions below:** `prep_function_reference.htm` (DATE, IIF, ISNULL, COUNT, SUM), `prep_filter.htm` (calculation filter), `prep_combine.htm` (aggregate, join types).

## Input and output

| | |
|---|---|
| Input | `data\clean\dim_port.csv`: 70 rows, 13 fields, sha256 `74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446` (after Q-E-38 A / Q-E-39 A). **Open it read-only; never overwrite it.** |
| Output | `data\clean\dim_port_typed.csv` and `data\clean\dim_port_typed.hyper`: 70 rows, 13 fields. **The file name is open: see Q-E-41.** |

## Steps

| Step # | Step name in Prep (rule ID first) | Step type | Exact clicks in Prep | Calculated field (Tableau syntax) | Expected rows after | Screenshot file name |
|---|---|---|---|---|---|---|
| 1 | `Input dim_port` | Input | Connect > Text file > `data\clean\dim_port.csv`. Text qualifier `"`, field separator comma, first row = header. Look at the profile pane: 13 fields. | none | 70 | `dim_port_01_input.png` |
| 2 | `R-E2 types` | Clean | In the profile pane set the data type of `lat`, `lon`, `dist_hormuz_km` to **Number (decimal)**. Check that `inside_hormuz`, `control_group`, `context_only` show the **Boolean** icon; if they show as String ("True"/"False"), use the fallback calculation below, then remove the string field and rename the new one back. Leave `port_id`, `portname_raw`, `port_name_std`, `country`, `ISO3`, `zone`, `label_note` as String. | Fallback only, one per Boolean field (example): `[context_only] = "True"` | 70 | `dim_port_02_types.png` |
| 3 | `R-E1 check Gwadar note` | Clean (check branch, off step 2; not in the output) | Add a Clean step after step 2. Filter > Calculation: `[port_id] = "port431"`. Then create the calculated field. Expect 1 row where `gwadar_ok` is true. | `gwadar_ok` = `[label_note] = "Context only: below 1 call/day in 2024; raw counts only (Q-E-23)"` | 1 | `dim_port_03_gwadar_check.png` |
| 4 | `R-E2 check completeness` | Aggregate (check branch, off step 2) | Add a Clean step with the calculated field `one`, then an Aggregate step: group by `one`; aggregated fields: COUNT of `port_id`, `port_name_std`, `lat`, `lon`, `zone`, `inside_hormuz`, `control_group`, `context_only`, `dist_hormuz_km` and `label_note`. Expect 70 for the first nine, **5** for `label_note` (only the rows with a note). | `one` = `1` | 1 | `dim_port_04_complete_check.png` |
| 5 | `R-E2 check flags` | Aggregate (check branch, off step 2) | Clean step with the three calculated fields, then Aggregate: group by `one`, SUM of the three. Expect inside_hormuz 27, control_group 13, context_only 2. | `n_inside` = `IIF([inside_hormuz], 1, 0)`; `n_control` = `IIF([control_group], 1, 0)`; `n_context` = `IIF([context_only], 1, 0)`; `one` = `1` | 1 | `dim_port_05_flags_check.png` |
| 6 | `Output dim_port` | Output | Add Output **from step 2** (not from a check branch). Save to file > Comma-separated values: `data\clean\dim_port_typed.csv`. Add a second Output for the same step: Tableau Data Extract (.hyper): `data\clean\dim_port_typed.hyper`. Run the flow. | none | 70 | `dim_port_06_output.png` |

If step 4 or 5 shows another count, **stop and send the screenshot**: do not patch the data in Prep.

## Feasibility tag per rule

| Rule | What | Tag | Note |
|---|---|---|---|
| R-E1 | Gwadar `label_note` | **Prep** (check only) | The change itself is already in `dim_port.csv`; step 3 only confirms it. The authoritative check is `scripts/E00_run_all.py` (12 of 12 pass on 6 Dec). |
| R-E2 | 13 columns complete, typed | **Prep** | Steps 2, 4, 5. **To confirm on screen at step 1/2:** whether Prep types the "True"/"False" text as Boolean. The help pages read do not say; the fallback calculation uses only functions listed in the function reference. |

**Not feasible in Prep:** none. **Desktop-only:** none.

## Questions for the group

- **Q-E-41 · Output file names.** `data\clean\dim_port.csv` is the approved file (sha256 74d4dea1…), pinned by `E00`, by Lane A's A06 and A09, and by the decisions log. A Prep CSV written to the same name would replace it with different bytes (quoting, Boolean text) and break those pins. This sheet therefore uses `dim_port_typed.csv/.hyper`. Option A: use the `_typed` names (suggested). Option B: write `dim_port.csv` and re-pin the hash in all four places after the run. Only the group can choose.
- **Verification (step 2.5) will compare values, not bytes:** Prep may write Boolean and number text differently from pandas; the comparison will normalise `True/true` and trailing zeros.
