# Agent log · Lane F

| Time (PKT) | Script | Input | Output | Rows | Notes |
|---|---|---|---|---|---|
| 2026-12-08 14:06 | scripts/F01_download_new_sources.py | portwatch_disruptions_database | data/raw/portwatch/disruptions_raw.csv | 132 | 1 pages; count check 132 = 132 |
| 2026-12-08 14:07 | scripts/F01_download_new_sources.py | disruptions_with_ports | data/raw/portwatch/disruption_ports_raw.csv | 490 | 1 pages; count check 490 = 490 |
| 2026-12-08 14:09 | scripts/F01_download_new_sources.py | climate_scenarios_climate_risk | data/raw/portwatch/climate_scenarios_raw.csv | 41025 | 42 pages; count check 41025 = 41025 |
| 2026-12-08 14:09 | scripts/F01_download_new_sources.py | https://straits.live/data/oil.csv | data/raw/straits_live/oil.csv | 3687 | snapshot of a rolling feed |
| 2026-12-08 14:09 | scripts/F01_download_new_sources.py | https://straits.live/data/events.csv | data/raw/straits_live/events.csv | 52 | snapshot of a rolling feed |
| 2026-12-08 14:20 | scripts/F10_reference_disruptions.py | disruptions_raw.csv (132), disruption_ports_raw.csv (490), ports_db.csv (2,071), dim_port_typed.csv (70) | data/interim/F/p2_reference/ disruptions_clean.csv (132×39), disruption_ports_clean.csv (516×18), ports_static_clean.csv (2,071×29), expected_counts.json | 132/516/2,071 | Lane F1 reference for R-F1..R-F6, R-F10 (proposed). STOP: split 472 pairs ≠ 490-row table (474 distinct pairs + 16 repeats; 2 split-only, 4 table-only of orphan event 1548473), Q-F1-1 |
| 2026-12-08 14:22 | scripts/F11_write_flows_F1.py | prep/skeleton_chokepoints.tfl (node templates), Prep sample Superstore.tflx (Split/Pivot form) | prep/flow_disruptions.tfl (28 steps), prep/flow_ports_static.tfl (10 steps) | — | Input/Output nodes copied from the chokepoints skeleton (no skeleton for these files); P00_scan exit 0; not run in Prep |
| 2026-12-08 14:26 | scripts/F10_reference_disruptions.py | as above + reports/pending_decisions_F1.md | reports/checkpoints/CP2-F1-buildsheet.html | — | Checkpoint CP2-F1; Q-F1-1..Q-F1-9 WAITING; build sheets prep/build_sheet_disruptions.md, build_sheet_ports_static.md; notes appended to prep/tfl_format_notes.md §13 |
