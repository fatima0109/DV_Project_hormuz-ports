# Agent log · Lane F2 (climate scenarios, straits.live)

| Time (PKT) | Script | Input | Output | Rows | Notes |
|---|---|---|---|---|---|
| 2026-12-08 | (profiling, inline pandas) | climate_scenarios_raw.csv, oil.csv, events.csv, dim_port_typed.csv | none | 41,025 / 3,687 / 52 / 70 | measure↔unit 1:1; 63/70 our ports in climate; 1,539 oil rows without symbol; lat/lng empty in all headlines |
| 2026-12-08 | (read-only) installed Prep jar `maestro-document-library-20263…` | Pivot classes | scratchpad only | n/a | Pivot = `.v2018_3_3.SuperPivot/Pivot`; entry shape not fully readable → R-F7 built as Clean + Aggregate MAX |
| 2026-12-08 | scripts/F21_write_flows_F2.py | skeleton_chokepoints/brent/dim_port (read-only) | prep/flow_climate.tfl, prep/flow_straits.tfl | 11 / 17 steps | synthetic skeleton (temp folder); P00 scan exit 0 for both |
| 2026-12-08 | scripts/F20_reference_climate_straits.py | raw files, dim_port_typed, B brent_filled, raw FRED | data/interim/F/p2_reference_2/ (11 files + expected_counts.json), reports/checkpoints/CP2-F2-buildsheet.html | climate 1,352 / all 26,954; oil 193; FRED overlap 142 (144 raw); headlines 52 → 11 groups | Brent close 26 Nov is a one-snapshot BZG27 flicker (Q-F2-5) |
| 2026-12-08 | (manual) | reference + scans | prep/build_sheet_climate.md, prep/build_sheet_straits.md, reports/pending_decisions_F2.md | n/a | Q-F2-1 … Q-F2-7 WAITING |
