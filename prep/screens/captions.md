# Screenshot captions

Format: step · what · why (rule ID) · expected rows.

## Branch dim_date (flow `prep/flow_dim_date.tfl`, screenshots 7 Dec 2026)

Prep shows large row counts rounded ("202K rows", "3K rows"). The exact counts come from the verify page `reports/checkpoints/CP2-A-verify-dim_date.html`.

- `dim_date_01_input.png`: step 1 · load `ports_daily_raw.csv` (31 fields listed: 30 file columns plus Prep's Source Row Number, which is excluded) · why: it holds every calendar day (Q-A-13; D-09) · expected 202,160 rows · build sheet step 1 reworded 7 Dec 2026 to match the flow: all 30 file columns pass into step 2 and only `date` survives the aggregate in step 3 (output unchanged)
- `dim_date_02_R-A1_date.png`: step 2 · `date` set to the Date type · why: R-A1 · expected 202,160 rows, 0 null dates
- `dim_date_03_distinct_days.png`: step 3 · aggregate, grouped by `date` only · why: one row per day (Q-A-13) · expected 2,888 rows
- `dim_date_04_R-A10_window.png`: step 4 · keep 2019-01-01 to 2026-11-27 · why: R-A10 / D-09, a guard that removes 0 rows · expected 2,888 rows
- `dim_date_05_check.png`: step 5 · gap check (first_d, last_d, n_days, calendar_ok = True) · why: Q-A-13 (2,888 rows, no gaps) · expected 2,888 rows
- `dim_date_06_attributes.png`: step 6 · calendar columns added · why: Q-A-14 · expected 2,888 rows (is_weekend True = 824, count on the verify page; that card is off screen)
- `dim_date_07_output_fields.png`: step 7 · check fields removed, 8 fields left · why: Q-A-12 / Q-A-14 · expected 2,888 rows
- `dim_date_08_output.png`: step 8 · output `data/clean/dim_date.csv` · why: Q-A-12 · expected 2,888 rows
- `dim_date_08b_output_hyper.png`: step 8 (second output) · output `data/clean/dim_date.hyper` · why: Q-A-12 · expected 2,888 rows

## Branch dim_port (flow `prep/flow_dim_port.tfl`, screenshots 7 Dec 2026)

Prep rounds large row counts; the exact counts come from the verify page `reports/checkpoints/CP2-E-verify-dim_port.html`.

- `dim_port_01_input.png`: step 1 · load `data/clean/dim_port.csv` (14 fields listed: 13 file columns plus Prep's Source Row Number, which is excluded) · why: R-E2 · expected 70 rows (no row count on this screen)
- `dim_port_02_types.png`: step 2 · `lat`, `lon`, `dist_hormuz_km` as decimal, 13 fields · why: R-E2 · expected 70 rows
- `dim_port_03_gwadar_check.png`: step 3 · check branch: keep port431, `gwadar_ok` = True · why: R-E1 · expected 1 row
- `dim_port_04a_complete_check.png`: step 4 (Clean "(key)" node) · adds `one` = 1 · why: R-E2 · expected 70 rows
- `dim_port_04b_complete_check.png`: step 4 (Aggregate node) · COUNT per field · why: R-E2 · expected 1 row (70 per field, 5 for `label_note`; `label_note` is off screen here, count on the verify page)
- `dim_port_05a_flags_check.png`: step 5 (Clean "(calc)" node) · adds `n_inside`, `n_control`, `n_context`, `one` · why: R-E2 · expected 70 rows
- `dim_port_05b_flags_check.png`: step 5 (Aggregate node) · SUM per flag: 27 / 13 / 2 · why: R-E2 · expected 1 row
- `dim_port_06a_output.png`: step 6 · output `data/clean/dim_port_typed.csv` · why: R-E2, Q-E-41 A · expected 70 rows
- `dim_port_06b_output.png`: step 6 (second output) · output `data/clean/dim_port_typed.hyper` · why: R-E2, Q-E-41 A · expected 70 rows
