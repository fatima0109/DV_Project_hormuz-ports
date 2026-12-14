# Tableau calculated fields and parameters (Phase 5)

Data source: the frozen `.hyper` files in `data/clean/` (never the CSVs: they hold dates as text on some machines).
Fields come from `port_day_master.hyper` (one row per port per day, 50 fields) unless stated.

## Status (12 Dec 2026, built and checked in Tableau 2026.2)
Done in `tableau/hormuz_ports_FINAL.twbx`: connection to `port_day_master.hyper`; the four parameters; calculated fields Day Key, In Window, Is Comparison, Is Baseline, Calls Selected, Port Cmp Avg, Port Base Avg, Pct Change, Control Median Pct, Excess Change, Metric Shown, Brent Trading Day. Pct Change default aggregation is set to Minimum (one value per port) and shown as a percentage with 2 decimals.
Checked against `expected_values_cp5.csv` (default baseline, Mar-freeze, All): Karachi 28.16%, Muhammad Bin Qasim 12.14%, Jebel Ali -82.76%, Mina Al Ahmadi -92.59%, El Sokhna 91.07%, all equal. Still to check: baselines 2025 and 2019, and the control median lines.
Tableau shows fields under their renamed captions (for example [Date], [Port Id], [Context Only]); the formulas below use those captions.
Sheets built so far (12 Dec, 14:12): V5 Port ranking, V7 Port map, V8 Distance vs change, V9 Karachi 7-day (filter Karachi, moving average 6 previous + current).
Not yet built: Index 100, the other data sources (relationships), sheets V1-V4, V6, V10-V12, dashboards D0 to D3. The parameter controls are shown on sheets but not yet checked for the 2025 and 2019 baselines.

## 0. Connect (once)
1. Open Tableau Desktop > Connect > **More...** > **Tableau Extract (.hyper)** > `port_day_master.hyper`.
2. In the data source canvas drag **`chokepoint_day.hyper`**, **`validation_v12.hyper`**, **`brent_monthly.hyper`** and **`dim_date.hyper`** next to it. Tableau joins them as **relationships** (noodle lines), not physical joins:
   - `port_day_master` ↔ `validation_v12` on `port_id`
   - `port_day_master` ↔ `dim_date` on `date`; `chokepoint_day` ↔ `dim_date` on `date`
3. Set `date` to **Date** (not date-time) if Tableau shows a clock icon. Check the four boolean fields (`context_only`, `control_group`, `low_confidence`, `outlier_flag`) show the true/false icon.

## 1. Parameters (right-click in the Data pane > Create Parameter; data type String, list of values)
| Name | Values | Default |
|---|---|---|
| `p_baseline` | `2019`, `2022`, `2023`, `2024`, `2025`, `Mean 2022-24` | `Mean 2022-24` |
| `p_window` | `Mar-freeze`, `May-Oct` | `Mar-freeze` |
| `p_shiptype` | `All`, `Tanker`, `Container`, `Dry bulk`, `General cargo`, `RoRo` | `All` |
| `p_metric` | `% change`, `Excess change` | `% change` |
Use the plain hyphen in `Mean 2022-24` and `Mar-freeze` so the values match the formulas below exactly. After creating each, right-click > **Show Parameter**.

## 2. Calculated fields (Analysis > Create Calculated Field; create them in this order)
```
[Day Key] = MAKEDATE(2000, MONTH([Date]), DAY([Date]))

[In Window] =
IF [p_window] = 'May-Oct'
THEN [Day Key] >= #2000-05-01# AND [Day Key] <= #2000-10-31#
ELSE [Day Key] >= #2000-03-01# AND [Day Key] <= #2000-11-27#
END

[Is Comparison] = YEAR([Date]) = 2026 AND [In Window]

[Is Baseline] = [In Window] AND
  IF [p_baseline] = 'Mean 2022-24'
  THEN YEAR([Date]) >= 2022 AND YEAR([Date]) <= 2024
  ELSE STR(YEAR([Date])) = [p_baseline]
  END

[Calls Selected] = CASE [p_shiptype]
  WHEN 'Tanker' THEN [Portcalls Tanker]
  WHEN 'Container' THEN [Portcalls Container]
  WHEN 'Dry bulk' THEN [Portcalls Dry Bulk]
  WHEN 'General cargo' THEN [Portcalls General Cargo]
  WHEN 'RoRo' THEN [Portcalls Roro]
  ELSE [Portcalls] END

[Port Cmp Avg]  = {FIXED [Port Id]: AVG(IF [Is Comparison] THEN [Calls Selected] END)}
[Port Base Avg] = {FIXED [Port Id]: AVG(IF [Is Baseline] THEN [Calls Selected] END)}
[Pct Change]    = IF [Context Only] THEN NULL ELSE ([Port Cmp Avg] - [Port Base Avg]) / [Port Base Avg] END
[Control Median Pct] = {FIXED : MEDIAN(IF [Control Group] THEN [Pct Change] END)}
[Excess Change] = [Pct Change] - [Control Median Pct]
[Metric Shown]  = IF [p_metric] = 'Excess change' THEN [Excess Change] ELSE [Pct Change] END
[Index 100]     = WINDOW_AVG(SUM([Calls Selected]), -6, 0) / MIN([Port Base Avg]) * 100
[Brent Trading Day] = IF NOT [Brent Imputed] THEN [Brent Usd] END
```
Notes:
- The comparison window ends on 27 Nov, the freeze date. The context-only ports (Bandar Abbas, Gwadar) have `Pct Change` = NULL on purpose; their raw counts still plot.
- **FIXED calculations ignore ordinary filters.** If a filter must change them (for example a Zone filter), right-click the filter > **Add to Context**.
- `Mean 2022-24` is ONE pooled average over all valid days of 2022-24 in the window, never the mean of three yearly means.
- A `MEDIAN` over rows weights each port by its number of rows; every port has the same number of rows, so it equals the median of the port-level values. Check this against `tableau/expected_values_cp5.csv` (line 16 to 18).
- If `{FIXED : MEDIAN(...)}` is refused, use `{FIXED : MEDIAN(IF [Control Group] THEN [Pct Change] END)}` on a sheet filtered to `control_group = True`, or tell me and the calculation will be adapted.

## 3. First test sheet (do this before any dashboard)
1. New sheet. Drag `Port Name Std` to Rows and `Pct Change` to Columns (aggregation: **Minimum**, because it is one value per port).
2. Right-click `Pct Change` > Format > Percentage, 1 decimal.
3. Set `p_baseline` = `Mean 2022-24`, `p_window` = `Mar-freeze`, `p_shiptype` = `All`.
4. Compare with `tableau/expected_values_cp5.csv` (Karachi 28.16%, Muhammad Bin Qasim 12.14%, Jebel Ali -82.76%, Mina Al Ahmadi -92.59%, El Sokhna 91.07%). Then `p_baseline` = `2025` and `2019` (lines 6 to 15), and the control medians (lines 16 to 18).
5. All 20 numbers in `reports/checkpoints/CP5-qa.html` must match to rounding before you build V5 to V12.
