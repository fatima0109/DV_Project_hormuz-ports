# Phase 5 · Interactive Dashboard (Mon 14 – Sun 20 Dec)

**Tool:** Tableau Desktop (D-10). **Data:** frozen `.hyper` files, connected by **relationships** (not physical joins): `port_day_master`–`dim_port` on `port_id`; `dim_date` to every fact table on `date`; `monthly_validation`–`dim_port` on `port_id`.
**Who builds:** S1 → V1–V4, S2 → V5–V8, S3 → V9–V12. **Agents:** write the calculated-field specs, check every number against Python, and run the final QA. They don't build the workbook.

---

## 1. The 12 visuals: what–why–how spec (this table goes straight into the report)

| # | Owner | Title (as a question) | WHAT (data/attributes) | WHY (action → target) | HOW (mark · channels · idiom) | Interaction |
|---|---|---|---|---|---|---|
| V1 | S1 | How fast did Hormuz traffic fall, and has it come back? | temporal `date`; quant `n_total` 7d; events (categorical) | discover → trend; identify → anomalies | line; position x=time, y=transits; grey band = 2019–25 range; event annotations; incident tick strip below | date-range slider; phase highlight; hover tooltip with Brent & incidents |
| V2 | S1 | Which ship types disappeared from Hormuz? | categorical vessel type; quant transits indexed (base = 100) | compare → trends across categories | small-multiple lines on a **common y-scale** (position beats stacked area for comparing types) | ship-type parameter syncs with V10 |
| V3 | S1 | Did oil prices move with Hormuz traffic? | quant weekly transits; quant Brent; ordinal phase | identify → correlation | connected scatter; x=transits, y=Brent; colour=phase; path=time order | phase filter; tooltip shows week |
| V4 | S1 | Where were ships attacked? | spatial (approximate) lat/lon; categorical event type; temporal | locate → spatial distribution | symbol map; size=count, colour=event type (≤5 hues); precision shown by opacity | click a zone → filters V1 strip; month filter |
| V5 | S2 | Which ports lost ships and which gained? | spatial port lat/lon; quant % change; quant baseline volume | locate → extremes | symbol map; **diverging colour** (loss vs gain, colour-blind safe), size=baseline calls | **select port → filters V6–V9**; viz-in-tooltip sparkline |
| V6 | S2 | Ranking: biggest winners and losers | categorical port; ordinal rank; quant % change / excess change | compare → extremes; sort | diverging horizontal bar, sorted; colour=zone; zero line | **drill-down Zone → Country → Port**; metric parameter (% change ↔ excess change) |
| V7 | S2 | Does distance from Hormuz explain the change? | quant distance km; quant % change; categorical zone | identify → correlation | scatter + trend line (R² in tooltip); size=baseline calls | highlight zone on hover |
| V8 | S2 | Did daily traffic shift, or just a few busy days? | quant daily calls; categorical zone; ordinal period (pre/post) | compare → distributions | box plots (or jittered strips) per zone, pre vs post side by side | zone filter; low-confidence days shown lighter |
| V9 | S3 | Karachi & Port Qasim against their own history | temporal; quant index (baseline = 100); band = historical min–max | compare → trend vs baseline | line on index scale + shaded band; reference line at 100 | **baseline parameter**; port selector |
| V10 | S3 | What kind of ships came to Pakistan? | categorical ship type; quant share / calls; ordinal period | compare → part-to-whole change | dumbbell (2025 vs 2026) or 100% stacked bars per period | ship-type parameter shared with V2 |
| V11 | S3 | **Did Pakistan really gain? (baseline test)** | ordinal baseline choice; quant % change; categorical port + control median | compare → sensitivity of the result | dot plot: rows = baseline year, dots = Karachi, Qasim, Gwadar, control median; reference line at 0 | highlights the row of the selected baseline parameter |
| V12 | S3 | Do ship-tracking counts match official port records? | temporal month; quant AIS calls; quant official calls; ratio | compare → agreement; identify → outliers | scatter with 45° line + small line chart of ratio over time | port selector; tooltip shows source URL |

Effectiveness notes (say these in the presentation):
- The **key comparisons use position on a common scale** (bars, dots, lines), which is the most accurate channel. Colour is used only for **categories** (zone, ship type) or **sign** (diverging gain/loss).
- **No dual-axis charts** unless the axes are clearly labelled. V3 uses a scatter instead to avoid misleading dual axes.
- Every chart has a **source footnote** and a one-line **takeaway subtitle**.

## 2. Dashboards & layout
| Dashboard | Contents | Size |
|---|---|---|
| D0 Overview | 3 KPI tiles (Hormuz change, Brent peak, Karachi % change under the selected baseline) + mini V1 + navigation buttons | Fixed 1600 × 900 |
| D1 The Hormuz shock (S1) | V1 top (full width), V2 + V3 middle, V4 bottom-right | same |
| D2 Winners & losers (S2) | V5 map left (large), V6 right, V7 + V8 bottom | same |
| D3 Pakistan (S3) | V11 top-left (headline), V9 top-right, V10 + V12 bottom | same |

Global controls (top bar of every dashboard, synced): **Baseline** parameter · **Comparison window** parameter · **Ship type** parameter · **Zone** filter (apply to all using this data source) · **Crisis phase** filter.

Colour system (decide once, use everywhere):
- Gain/loss diverging: colour-blind-safe (e.g. blue ↔ orange), neutral grey at 0.
- Zones Z1–Z6: one categorical palette, max 6 hues, same in every chart.
- Crisis phases: one sequential set, used for bands/annotations.
- Low-confidence data: same hue, 40% opacity.

## 3. Calculated fields (agent writes them into `tableau/calc_fields.md`; humans paste them in)

Parameters:
- `p_baseline` (string list): `2019`, `2022`, `2023`, `2024`, `2025`, `Mean 2022–24` (default).
- `p_window` (string list): `Mar–freeze` (default), `May–Oct`.
- `p_shiptype` (string list): `All`, `Tanker`, `Container`, `Dry bulk`, `General cargo`, `RoRo`.
- `p_metric` (string list): `% change`, `Excess change`.

Core calcs (Tableau syntax; verify each number against Python at CP5):
```
// In Window (same calendar window in any year; MAKEDATE with year 2000 handles leap days)
[In Window] =
  CASE [p_window]
  WHEN 'May–Oct' THEN MAKEDATE(2000, MONTH([date]), DAY([date])) >= #2000-05-01#
                  AND MAKEDATE(2000, MONTH([date]), DAY([date])) <= #2000-10-31#
  ELSE MAKEDATE(2000, MONTH([date]), DAY([date])) >= #2000-03-01#
   AND MAKEDATE(2000, MONTH([date]), DAY([date])) <= MAKEDATE(2000, MONTH(#<FREEZE>#), DAY(#<FREEZE>#))
  END

[Is Comparison] = YEAR([date]) = 2026 AND [In Window]
[Is Baseline]   = [In Window] AND
  (IF [p_baseline] = 'Mean 2022–24' THEN YEAR([date]) >= 2022 AND YEAR([date]) <= 2024
   ELSE STR(YEAR([date])) = [p_baseline] END)

[Calls Selected] = CASE [p_shiptype]
  WHEN 'Tanker' THEN [portcalls_tanker] WHEN 'Container' THEN [portcalls_container]
  WHEN 'Dry bulk' THEN [portcalls_dry_bulk] WHEN 'General cargo' THEN [portcalls_general_cargo]
  WHEN 'RoRo' THEN [portcalls_roro] ELSE [portcalls] END

// AVG skips NULLs, and there is one row per port-day, so this is correct whether
// D-07 treats missing days as 0 or as NULL. (A SUM/COUNTD version would wrongly
// count NULL spine days in the denominator.)
[Port Cmp Avg]  = {FIXED [port_id]: AVG(IF [Is Comparison] THEN [Calls Selected] END)}
[Port Base Avg] = {FIXED [port_id]: AVG(IF [Is Baseline]   THEN [Calls Selected] END)}
// For 'Mean 2022–24' this is ONE pooled average over all valid days of 2022, 2023
// and 2024 in the window, not the mean of three yearly means (D-05).
[Pct Change]    = ([Port Cmp Avg] - [Port Base Avg]) / [Port Base Avg]
[Control Median Pct] = {FIXED : MEDIAN(IF [control_group] THEN [Pct Change] END)}
[Excess Change] = [Pct Change] - [Control Median Pct]
[Metric Shown]  = IF [p_metric] = 'Excess change' THEN [Excess Change] ELSE [Pct Change] END
[Index 100]     = WINDOW_AVG(SUM([Calls Selected]), -6, 0) / MIN([Port Base Avg]) * 100

// V3 · weekly Brent from trading days only (D-08): forward-filled weekend rows
// would otherwise make Friday count 3×
[Brent Trading Day] = IF NOT [brent_imputed] THEN [brent_usd] END
// On V3 use AVG([Brent Trading Day]) with DATETRUNC('week', [date]) on the detail shelf.
```
Notes for builders:
- FIXED LODs ignore normal filters (good: the control median stays fixed when you filter zones). If a filter *should* affect them, add it to **context**.
- Missing-day handling follows D-07. The AVG-based formulas are correct under either choice.
- **Python must match Tableau exactly (CP5-expected):** compute every average as a pooled mean over valid (non-NULL) port-days. For "Mean 2022–24", pool all valid days of 2022, 2023 and 2024 in the window into **one** mean; never average three yearly means. Weekly Brent uses trading days only.
- `MEDIAN` over rows weights each port by its row count. All ports have equal rows in the spine, so this is fine, **but the agent must confirm the value equals the Python median of port-level values**.

## 4. Build order (Tue 15 → Fri 18)
1. **Tue 15:** connect data, relationships, parameters, the core calcs; one test sheet showing `Pct Change` per port. **Agent check:** numbers match Python for 5 ports × 3 baselines.
2. **Tue 15 – Wed 16:** each student builds their 4 sheets.
3. **Thu 17:** dashboards, actions (filter/highlight/parameter actions), navigation buttons, tooltips (viz in tooltip for V5).
4. **Fri 18 – CP5:** QA, below.

## 5. CP5 · Dashboard QA (Fri 18): agent-assisted checklist
The agent prepares `reports/checkpoints/CP5-qa.html` with expected numbers (from Python) for 20 spot checks. Humans read the on-screen value and tick:

- [ ] 20/20 spot-check numbers match (± rounding)
- [ ] Every parameter changes every sheet it should (test each value)
- [ ] Selecting a port on V5 filters V6–V9; clearing restores
- [ ] Drill-down works on V6
- [ ] Tooltips: readable, units, no raw field names (`SUM(portcalls)` → "Ship calls per day")
- [ ] Titles as questions, takeaway subtitles, source footnotes
- [ ] Colour consistency (zone colours identical across sheets)
- [ ] Low-confidence marks visible + legend explains them
- [ ] Works at 1600 × 900; no scrollbars
- [ ] Packaged `.twbx` opens on another laptop without the data folder

## 6. Freeze (Sun 20, night)
Save `tableau/hormuz_ports_FINAL.twbx`. After this: only typo fixes.
