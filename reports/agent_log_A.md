# Agent log · Lane A

| Time (PKT) | Script | Input | Output | Rows in → out | Notes |
|---|---|---|---|---|---|
| 2026-12-03 11:32 | (none; read-only checks) | docs/04, 02, 03, 05, phases/phase1 (Lane A), checkpoint template, data/interim/ports_db.csv, chokepoints_db_page_1.json, reports/agent_log_E.md | reports/agent_log_A.md | ports_db.csv 2071 rows read; chokepoints 28 rows read | Read task docs; looked up test-port and Hormuz IDs; sent understanding, checkpoints, unclear points; waiting for GO. No downloads. |
| 2026-12-03 11:35 | (none) | chat answers (5) + GO | docs/05_decisions_log.md, shared note laneA_to_all_D09_amendment.md | 5 rows appended | Logged A-Q1..A-Q5, type R, approver Fatima. GO for A1. |
| 2026-12-03 11:35 | scripts/A01_probe_services.py | PortWatch portal dataset search q=chokepoint | A1_portal_search_chokepoint.json | 3 | HTTP 200; service-name check |
| 2026-12-03 11:35 | scripts/A01_probe_services.py | PortWatch portal dataset search q=daily | A1_portal_search_daily.json | 6 | HTTP 200; service-name check |
| 2026-12-03 11:35 | scripts/A01_probe_services.py | Daily_Ports_Data layer metadata | A1_ports_service_metadata.json | 0 | HTTP 200; field list and types |
| 2026-12-03 11:35 | scripts/A01_probe_services.py | Daily_Ports_Data one record | A1_ports_sample_record.json | 1 | HTTP 200; probe |
| 2026-12-03 11:36 | scripts/A01_probe_services.py | Daily_Ports_Data total count | A1_ports_count.json | 0 | HTTP 200; probe |
| 2026-12-03 11:36 | scripts/A01_probe_services.py | Daily_Ports_Data min/max date | A1_ports_daterange.json | 1 | HTTP 200; probe |
| 2026-12-03 11:36 | scripts/A01_probe_services.py | Daily_Chokepoints_Data layer metadata | A1_chokepoints_service_metadata.json | 0 | HTTP 200; field list and types |
| 2026-12-03 11:36 | scripts/A01_probe_services.py | Daily_Chokepoints_Data one record | A1_chokepoints_sample_record.json | 1 | HTTP 200; probe |
| 2026-12-03 11:36 | scripts/A01_probe_services.py | Daily_Chokepoints_Data total count | A1_chokepoints_count.json | 0 | HTTP 200; probe |
| 2026-12-03 11:36 | scripts/A01_probe_services.py | Daily_Chokepoints_Data min/max date | A1_chokepoints_daterange.json | 1 | HTTP 200; probe |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data count port543 | A1_ports_port543_count.json | 0 | HTTP 200; row count for completeness check |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port543 | A1_ports_port543_page_1.json | 1000 | HTTP 200; port543 page 1, offset 0 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port543 | A1_ports_port543_page_2.json | 1000 | HTTP 200; port543 page 2, offset 1000 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port543 | A1_ports_port543_page_3.json | 888 | HTTP 200; port543 page 3, offset 2000 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data count port744 | A1_ports_port744_count.json | 0 | HTTP 200; row count for completeness check |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port744 | A1_ports_port744_page_1.json | 1000 | HTTP 200; port744 page 1, offset 0 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port744 | A1_ports_port744_page_2.json | 1000 | HTTP 200; port744 page 2, offset 1000 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port744 | A1_ports_port744_page_3.json | 888 | HTTP 200; port744 page 3, offset 2000 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data count port1201 | A1_ports_port1201_count.json | 0 | HTTP 200; row count for completeness check |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port1201 | A1_ports_port1201_page_1.json | 1000 | HTTP 200; port1201 page 1, offset 0 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port1201 | A1_ports_port1201_page_2.json | 1000 | HTTP 200; port1201 page 2, offset 1000 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Ports_Data port1201 | A1_ports_port1201_page_3.json | 888 | HTTP 200; port1201 page 3, offset 2000 |
| 2026-12-03 11:36 | scripts/A02_download_test.py | raw pages | data/interim/A/A1_ports_test.csv | 8664 → 8664 | flatten; 0 rows after freeze 2026-11-27 excluded (A-Q1) |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Chokepoints_Data count chokepoint6 | A1_chokepoints_chokepoint6_count.json | 0 | HTTP 200; row count for completeness check |
| 2026-12-03 11:36 | scripts/A02_download_test.py | Daily_Chokepoints_Data chokepoint6 | A1_chokepoints_chokepoint6_page_1.json | 1000 | HTTP 200; chokepoint6 page 1, offset 0 |
| 2026-12-03 11:37 | scripts/A02_download_test.py | Daily_Chokepoints_Data chokepoint6 | A1_chokepoints_chokepoint6_page_2.json | 1000 | HTTP 200; chokepoint6 page 2, offset 1000 |
| 2026-12-03 11:37 | scripts/A02_download_test.py | Daily_Chokepoints_Data chokepoint6 | A1_chokepoints_chokepoint6_page_3.json | 890 | HTTP 200; chokepoint6 page 3, offset 2000 |
| 2026-12-03 11:37 | scripts/A02_download_test.py | raw pages | data/interim/A/A1_hormuz.csv | 2890 → 2888 | flatten; 2 rows after freeze 2026-11-27 excluded (A-Q1) |
| 2026-12-03 11:37 | scripts/A03_probe_zero_evidence.py | Daily_Ports_Data count where portcalls=0 | A1_ports_all_zero_count.json | 0 | HTTP 200; D-07 evidence |
| 2026-12-03 11:37 | scripts/A03_probe_zero_evidence.py | Daily_Ports_Data count where portcalls IS NULL | A1_ports_all_null_count.json | 0 | HTTP 200; D-07 evidence |
| 2026-12-03 11:37 | scripts/A03_probe_zero_evidence.py | Daily_Ports_Data count where date > date '2026-11-27' | A1_ports_all_after_freeze_count.json | 0 | HTTP 200; D-07 evidence |
| 2026-12-03 11:38 | scripts/A03_probe_zero_evidence.py | Daily_Ports_Data rows per portid | A1_ports_all_rows_per_port_page_1.json | 1000 | HTTP 200; page 1, offset 0 |
| 2026-12-03 11:38 | scripts/A03_probe_zero_evidence.py | Daily_Ports_Data rows per portid | A1_ports_all_rows_per_port_page_2.json | 1000 | HTTP 200; page 2, offset 1000 |
| 2026-12-03 11:38 | scripts/A03_probe_zero_evidence.py | Daily_Ports_Data rows per portid | A1_ports_all_rows_per_port_page_3.json | 71 | HTTP 200; page 3, offset 2000 |
| 2026-12-03 11:40 | scripts/A04_checkpoint_A1.py | data/interim/A/*.csv, data/raw/portwatch/A1_* | reports/checkpoints/CP1-A1.html | 8664 + 2888 read | checkpoint built; open Q-A-1..Q-A-4; STOPPED |
| 2026-12-03 11:41 | scripts/A04_checkpoint_A1.py | data/interim/A/*.csv, data/raw/portwatch/A1_* | reports/checkpoints/CP1-A1.html | 8664 + 2888 read | checkpoint built; open Q-A-1..Q-A-4; STOPPED |
| 2026-12-03 11:42 | scripts/A04_checkpoint_A1.py | data/interim/A/*.csv, data/raw/portwatch/A1_* | reports/checkpoints/CP1-A1.html | 8664 + 2888 read | checkpoint built; open Q-A-1..Q-A-4; STOPPED |
| 2026-12-03 11:42 | scripts/A04_checkpoint_A1.py | - | reports/checkpoints/CP1-A1.html | - | Note: first run wrote the HTML, then crashed on console encoding (cp1252) while printing; rerun with UTF-8 output; F2 caption and one problem bullet added, HTML rebuilt. Charts F2, F4, F6 checked by eye. |
| 2026-12-03 11:43 | (none) | chat answer 'Accept all suggestions' | docs/05_decisions_log.md | 4 rows appended | Logged Q-A-1=A, Q-A-2=C, Q-A-3=A, Q-A-4=A, type R; approver name not stated. |
| 2026-12-03 11:43 | (none) | chat answer 'Fatima approved all' | docs/05_decisions_log.md | 1 row appended | Logged A-Q6: Fatima approved Q-A-1..Q-A-4. |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint6_count.json | 0 | HTTP 200; chokepoint6 count |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint6_page_1.json | 1000 | HTTP 200; chokepoint6 page 1, offset 0 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint6_page_2.json | 1000 | HTTP 200; chokepoint6 page 2, offset 1000 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint6_page_3.json | 890 | HTTP 200; chokepoint6 page 3, offset 2000 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint4_count.json | 0 | HTTP 200; chokepoint4 count |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint4_page_1.json | 1000 | HTTP 200; chokepoint4 page 1, offset 0 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint4_page_2.json | 1000 | HTTP 200; chokepoint4 page 2, offset 1000 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint4_page_3.json | 890 | HTTP 200; chokepoint4 page 3, offset 2000 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint1_count.json | 0 | HTTP 200; chokepoint1 count |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint1_page_1.json | 1000 | HTTP 200; chokepoint1 page 1, offset 0 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint1_page_2.json | 1000 | HTTP 200; chokepoint1 page 2, offset 1000 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint1_page_3.json | 890 | HTTP 200; chokepoint1 page 3, offset 2000 |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint7_count.json | 0 | HTTP 200; chokepoint7 count |
| 2026-12-03 11:46 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint7_page_1.json | 1000 | HTTP 200; chokepoint7 page 1, offset 0 |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint7_page_2.json | 1000 | HTTP 200; chokepoint7 page 2, offset 1000 |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint7_page_3.json | 890 | HTTP 200; chokepoint7 page 3, offset 2000 |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_all_after_freeze_count.json | 0 | HTTP 200; rows after freeze, whole service |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | A2_chokepoints_*_page_*.json | chokepoints_daily_raw.csv + data/interim/A/A2_chokepoints_cut.csv | 11560 → 11552 | 8 rows after freeze 2026-11-27 cut in interim copy; raw keeps all |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint6_count.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint6_page_1.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint6_page_2.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint6_page_3.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint4_count.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint4_page_1.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint4_page_2.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint4_page_3.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint1_count.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint1_page_1.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint1_page_2.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint1_page_3.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint7_count.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint7_page_1.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint7_page_2.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_chokepoint7_page_3.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | Daily_Chokepoints_Data | A2_chokepoints_all_after_freeze_count.json | - | skipped (exists) |
| 2026-12-03 11:47 | scripts/A05_download_chokepoints.py | A2_chokepoints_*_page_*.json | chokepoints_daily_raw.csv + data/interim/A/A2_chokepoints_cut.csv | 11560 → 11552 | 8 rows after freeze 2026-11-27 cut in interim copy; raw keeps all |
| 2026-12-03 15:14 | (none) | chat answer | docs/05_decisions_log.md | 2 rows appended | Logged A-Q8 (wait for CP1-E1 list; not all 2,071 ports) and A-Q9 (A-Q7 approver Fatima; chokepoint download approved). Idle until CP1-E1 approval. |
| 2026-12-05 11:24 | (none) | chat answer | docs/05_decisions_log.md | 1 row appended | Logged A-Q10 (CP1-E1/E2 approved; do A2). dim_port.csv sha256 verified, 70 ports. |
| 2026-12-05 11:24 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port106_count.json | 0 | HTTP 200; port106 count |
| 2026-12-05 11:24 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port106_page_1.json | 1000 | HTTP 200; port106 page 1, offset 0 |
| 2026-12-05 11:24 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port106_page_2.json | 1000 | HTTP 200; port106 page 2, offset 1000 |
| 2026-12-05 11:24 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port106_page_3.json | 888 | HTTP 200; port106 page 3, offset 2000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port107_count.json | 0 | HTTP 200; port107 count |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port107_page_1.json | 1000 | HTTP 200; port107 page 1, offset 0 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port107_page_2.json | 1000 | HTTP 200; port107 page 2, offset 1000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port107_page_3.json | 888 | HTTP 200; port107 page 3, offset 2000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port108_count.json | 0 | HTTP 200; port108 count |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port108_page_1.json | 1000 | HTTP 200; port108 page 1, offset 0 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port108_page_2.json | 1000 | HTTP 200; port108 page 2, offset 1000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port108_page_3.json | 888 | HTTP 200; port108 page 3, offset 2000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1090_count.json | 0 | HTTP 200; port1090 count |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1090_page_1.json | 1000 | HTTP 200; port1090 page 1, offset 0 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1090_page_2.json | 1000 | HTTP 200; port1090 page 2, offset 1000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1090_page_3.json | 888 | HTTP 200; port1090 page 3, offset 2000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1091_count.json | 0 | HTTP 200; port1091 count |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1091_page_1.json | 1000 | HTTP 200; port1091 page 1, offset 0 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1091_page_2.json | 1000 | HTTP 200; port1091 page 2, offset 1000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1091_page_3.json | 888 | HTTP 200; port1091 page 3, offset 2000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1203_count.json | 0 | HTTP 200; port1203 count |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1203_page_1.json | 1000 | HTTP 200; port1203 page 1, offset 0 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1203_page_2.json | 1000 | HTTP 200; port1203 page 2, offset 1000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1203_page_3.json | 888 | HTTP 200; port1203 page 3, offset 2000 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port13_count.json | 0 | HTTP 200; port13 count |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port13_page_1.json | 1000 | HTTP 200; port13 page 1, offset 0 |
| 2026-12-05 11:25 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port13_page_2.json | 1000 | HTTP 200; port13 page 2, offset 1000 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port13_page_3.json | 888 | HTTP 200; port13 page 3, offset 2000 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1341_count.json | 0 | HTTP 200; port1341 count |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1341_page_1.json | 1000 | HTTP 200; port1341 page 1, offset 0 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1341_page_2.json | 1000 | HTTP 200; port1341 page 2, offset 1000 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1341_page_3.json | 888 | HTTP 200; port1341 page 3, offset 2000 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1342_count.json | 0 | HTTP 200; port1342 count |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1342_page_1.json | 1000 | HTTP 200; port1342 page 1, offset 0 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1342_page_2.json | 1000 | HTTP 200; port1342 page 2, offset 1000 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1342_page_3.json | 888 | HTTP 200; port1342 page 3, offset 2000 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port196_count.json | 0 | HTTP 200; port196 count |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port196_page_1.json | 1000 | HTTP 200; port196 page 1, offset 0 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port196_page_2.json | 1000 | HTTP 200; port196 page 2, offset 1000 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port196_page_3.json | 888 | HTTP 200; port196 page 3, offset 2000 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2025_count.json | 0 | HTTP 200; port2025 count |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2025_page_1.json | 1000 | HTTP 200; port2025 page 1, offset 0 |
| 2026-12-05 11:26 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2025_page_2.json | 1000 | HTTP 200; port2025 page 2, offset 1000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2025_page_3.json | 888 | HTTP 200; port2025 page 3, offset 2000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2026_count.json | 0 | HTTP 200; port2026 count |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2026_page_1.json | 1000 | HTTP 200; port2026 page 1, offset 0 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2026_page_2.json | 1000 | HTTP 200; port2026 page 2, offset 1000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2026_page_3.json | 888 | HTTP 200; port2026 page 3, offset 2000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2067_count.json | 0 | HTTP 200; port2067 count |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2067_page_1.json | 1000 | HTTP 200; port2067 page 1, offset 0 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2067_page_2.json | 1000 | HTTP 200; port2067 page 2, offset 1000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2067_page_3.json | 888 | HTTP 200; port2067 page 3, offset 2000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port22_count.json | 0 | HTTP 200; port22 count |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port22_page_1.json | 1000 | HTTP 200; port22 page 1, offset 0 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port22_page_2.json | 1000 | HTTP 200; port22 page 2, offset 1000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port22_page_3.json | 888 | HTTP 200; port22 page 3, offset 2000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2237_count.json | 0 | HTTP 200; port2237 count |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2237_page_1.json | 1000 | HTTP 200; port2237 page 1, offset 0 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2237_page_2.json | 1000 | HTTP 200; port2237 page 2, offset 1000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2237_page_3.json | 888 | HTTP 200; port2237 page 3, offset 2000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port24_count.json | 0 | HTTP 200; port24 count |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port24_page_1.json | 1000 | HTTP 200; port24 page 1, offset 0 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port24_page_2.json | 1000 | HTTP 200; port24 page 2, offset 1000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port24_page_3.json | 888 | HTTP 200; port24 page 3, offset 2000 |
| 2026-12-05 11:27 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2479_count.json | 0 | HTTP 200; port2479 count |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2479_page_1.json | 1000 | HTTP 200; port2479 page 1, offset 0 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2479_page_2.json | 1000 | HTTP 200; port2479 page 2, offset 1000 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2479_page_3.json | 888 | HTTP 200; port2479 page 3, offset 2000 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port25_count.json | 0 | HTTP 200; port25 count |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port25_page_1.json | 1000 | HTTP 200; port25 page 1, offset 0 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port25_page_2.json | 1000 | HTTP 200; port25 page 2, offset 1000 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port25_page_3.json | 888 | HTTP 200; port25 page 3, offset 2000 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port275_count.json | 0 | HTTP 200; port275 count |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port275_page_1.json | 1000 | HTTP 200; port275 page 1, offset 0 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port275_page_2.json | 1000 | HTTP 200; port275 page 2, offset 1000 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port275_page_3.json | 888 | HTTP 200; port275 page 3, offset 2000 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port306_count.json | 0 | HTTP 200; port306 count |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port306_page_1.json | 1000 | HTTP 200; port306 page 1, offset 0 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port306_page_2.json | 1000 | HTTP 200; port306 page 2, offset 1000 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port306_page_3.json | 888 | HTTP 200; port306 page 3, offset 2000 |
| 2026-12-05 11:28 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port5_count.json | 0 | HTTP 200; port5 count |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port5_page_1.json | 1000 | HTTP 200; port5 page 1, offset 0 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port5_page_2.json | 1000 | HTTP 200; port5 page 2, offset 1000 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port5_page_3.json | 888 | HTTP 200; port5 page 3, offset 2000 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port512_count.json | 0 | HTTP 200; port512 count |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port512_page_1.json | 1000 | HTTP 200; port512 page 1, offset 0 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port512_page_2.json | 1000 | HTTP 200; port512 page 2, offset 1000 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port512_page_3.json | 888 | HTTP 200; port512 page 3, offset 2000 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port526_count.json | 0 | HTTP 200; port526 count |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port526_page_1.json | 1000 | HTTP 200; port526 page 1, offset 0 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port526_page_2.json | 1000 | HTTP 200; port526 page 2, offset 1000 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port526_page_3.json | 888 | HTTP 200; port526 page 3, offset 2000 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port72_count.json | 0 | HTTP 200; port72 count |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port72_page_1.json | 1000 | HTTP 200; port72 page 1, offset 0 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port72_page_2.json | 1000 | HTTP 200; port72 page 2, offset 1000 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port72_page_3.json | 888 | HTTP 200; port72 page 3, offset 2000 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port743_count.json | 0 | HTTP 200; port743 count |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port743_page_1.json | 1000 | HTTP 200; port743 page 1, offset 0 |
| 2026-12-05 11:29 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port743_page_2.json | 1000 | HTTP 200; port743 page 2, offset 1000 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port743_page_3.json | 888 | HTTP 200; port743 page 3, offset 2000 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port744_count.json | 0 | HTTP 200; port744 count |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port744_page_1.json | 1000 | HTTP 200; port744 page 1, offset 0 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port744_page_2.json | 1000 | HTTP 200; port744 page 2, offset 1000 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port744_page_3.json | 888 | HTTP 200; port744 page 3, offset 2000 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port747_count.json | 0 | HTTP 200; port747 count |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port747_page_1.json | 1000 | HTTP 200; port747 page 1, offset 0 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port747_page_2.json | 1000 | HTTP 200; port747 page 2, offset 1000 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port747_page_3.json | 888 | HTTP 200; port747 page 3, offset 2000 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port362_count.json | 0 | HTTP 200; port362 count |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port362_page_1.json | 1000 | HTTP 200; port362 page 1, offset 0 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port362_page_2.json | 1000 | HTTP 200; port362 page 2, offset 1000 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port362_page_3.json | 888 | HTTP 200; port362 page 3, offset 2000 |
| 2026-12-05 11:30 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port561_count.json | 0 | HTTP 200; port561 count |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port561_page_1.json | 1000 | HTTP 200; port561 page 1, offset 0 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port561_page_2.json | 1000 | HTTP 200; port561 page 2, offset 1000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port561_page_3.json | 888 | HTTP 200; port561 page 3, offset 2000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port746_count.json | 0 | HTTP 200; port746 count |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port746_page_1.json | 1000 | HTTP 200; port746 page 1, offset 0 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port746_page_2.json | 1000 | HTTP 200; port746 page 2, offset 1000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port746_page_3.json | 888 | HTTP 200; port746 page 3, offset 2000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port988_count.json | 0 | HTTP 200; port988 count |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port988_page_1.json | 1000 | HTTP 200; port988 page 1, offset 0 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port988_page_2.json | 1000 | HTTP 200; port988 page 2, offset 1000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port988_page_3.json | 888 | HTTP 200; port988 page 3, offset 2000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port431_count.json | 0 | HTTP 200; port431 count |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port431_page_1.json | 1000 | HTTP 200; port431 page 1, offset 0 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port431_page_2.json | 1000 | HTTP 200; port431 page 2, offset 1000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port431_page_3.json | 888 | HTTP 200; port431 page 3, offset 2000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port543_count.json | 0 | HTTP 200; port543 count |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port543_page_1.json | 1000 | HTTP 200; port543 page 1, offset 0 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port543_page_2.json | 1000 | HTTP 200; port543 page 2, offset 1000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port543_page_3.json | 888 | HTTP 200; port543 page 3, offset 2000 |
| 2026-12-05 11:31 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port775_count.json | 0 | HTTP 200; port775 count |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port775_page_1.json | 1000 | HTTP 200; port775 page 1, offset 0 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port775_page_2.json | 1000 | HTTP 200; port775 page 2, offset 1000 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port775_page_3.json | 888 | HTTP 200; port775 page 3, offset 2000 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1199_count.json | 0 | HTTP 200; port1199 count |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1199_page_1.json | 1000 | HTTP 200; port1199 page 1, offset 0 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1199_page_2.json | 1000 | HTTP 200; port1199 page 2, offset 1000 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1199_page_3.json | 888 | HTTP 200; port1199 page 3, offset 2000 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2039_count.json | 0 | HTTP 200; port2039 count |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2039_page_1.json | 1000 | HTTP 200; port2039 page 1, offset 0 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2039_page_2.json | 1000 | HTTP 200; port2039 page 2, offset 1000 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port2039_page_3.json | 888 | HTTP 200; port2039 page 3, offset 2000 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port271_count.json | 0 | HTTP 200; port271 count |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port271_page_1.json | 1000 | HTTP 200; port271 page 1, offset 0 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port271_page_2.json | 1000 | HTTP 200; port271 page 2, offset 1000 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port271_page_3.json | 888 | HTTP 200; port271 page 3, offset 2000 |
| 2026-12-05 11:32 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port511_count.json | 0 | HTTP 200; port511 count |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port511_page_1.json | 1000 | HTTP 200; port511 page 1, offset 0 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port511_page_2.json | 1000 | HTTP 200; port511 page 2, offset 1000 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port511_page_3.json | 888 | HTTP 200; port511 page 3, offset 2000 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port540_count.json | 0 | HTTP 200; port540 count |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port540_page_1.json | 1000 | HTTP 200; port540 page 1, offset 0 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port540_page_2.json | 1000 | HTTP 200; port540 page 2, offset 1000 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port540_page_3.json | 888 | HTTP 200; port540 page 3, offset 2000 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port583_count.json | 0 | HTTP 200; port583 count |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port583_page_1.json | 1000 | HTTP 200; port583 page 1, offset 0 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port583_page_2.json | 1000 | HTTP 200; port583 page 2, offset 1000 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port583_page_3.json | 888 | HTTP 200; port583 page 3, offset 2000 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port679_count.json | 0 | HTTP 200; port679 count |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port679_page_1.json | 1000 | HTTP 200; port679 page 1, offset 0 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port679_page_2.json | 1000 | HTTP 200; port679 page 2, offset 1000 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port679_page_3.json | 888 | HTTP 200; port679 page 3, offset 2000 |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port709_count.json | 0 | HTTP 200; port709 count |
| 2026-12-05 11:33 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port709_page_1.json | 1000 | HTTP 200; port709 page 1, offset 0 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port709_page_2.json | 1000 | HTTP 200; port709 page 2, offset 1000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port709_page_3.json | 888 | HTTP 200; port709 page 3, offset 2000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port776_count.json | 0 | HTTP 200; port776 count |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port776_page_1.json | 1000 | HTTP 200; port776 page 1, offset 0 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port776_page_2.json | 1000 | HTTP 200; port776 page 2, offset 1000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port776_page_3.json | 888 | HTTP 200; port776 page 3, offset 2000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port777_count.json | 0 | HTTP 200; port777 count |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port777_page_1.json | 1000 | HTTP 200; port777 page 1, offset 0 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port777_page_2.json | 1000 | HTTP 200; port777 page 2, offset 1000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port777_page_3.json | 888 | HTTP 200; port777 page 3, offset 2000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port811_count.json | 0 | HTTP 200; port811 count |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port811_page_1.json | 1000 | HTTP 200; port811 page 1, offset 0 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port811_page_2.json | 1000 | HTTP 200; port811 page 2, offset 1000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port811_page_3.json | 888 | HTTP 200; port811 page 3, offset 2000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port907_count.json | 0 | HTTP 200; port907 count |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port907_page_1.json | 1000 | HTTP 200; port907 page 1, offset 0 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port907_page_2.json | 1000 | HTTP 200; port907 page 2, offset 1000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port907_page_3.json | 888 | HTTP 200; port907 page 3, offset 2000 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1081_count.json | 0 | HTTP 200; port1081 count |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1081_page_1.json | 1000 | HTTP 200; port1081 page 1, offset 0 |
| 2026-12-05 11:34 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1081_page_2.json | 1000 | HTTP 200; port1081 page 2, offset 1000 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1081_page_3.json | 888 | HTTP 200; port1081 page 3, offset 2000 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port146_count.json | 0 | HTTP 200; port146 count |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port146_page_1.json | 1000 | HTTP 200; port146 page 1, offset 0 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port146_page_2.json | 1000 | HTTP 200; port146 page 2, offset 1000 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port146_page_3.json | 888 | HTTP 200; port146 page 3, offset 2000 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port18_count.json | 0 | HTTP 200; port18 count |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port18_page_1.json | 1000 | HTTP 200; port18 page 1, offset 0 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port18_page_2.json | 1000 | HTTP 200; port18 page 2, offset 1000 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port18_page_3.json | 888 | HTTP 200; port18 page 3, offset 2000 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port19_count.json | 0 | HTTP 200; port19 count |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port19_page_1.json | 1000 | HTTP 200; port19 page 1, offset 0 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port19_page_2.json | 1000 | HTTP 200; port19 page 2, offset 1000 |
| 2026-12-05 11:35 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port19_page_3.json | 888 | HTTP 200; port19 page 3, offset 2000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port294_count.json | 0 | HTTP 200; port294 count |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port294_page_1.json | 1000 | HTTP 200; port294 page 1, offset 0 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port294_page_2.json | 1000 | HTTP 200; port294 page 2, offset 1000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port294_page_3.json | 888 | HTTP 200; port294 page 3, offset 2000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port321_count.json | 0 | HTTP 200; port321 count |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port321_page_1.json | 1000 | HTTP 200; port321 page 1, offset 0 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port321_page_2.json | 1000 | HTTP 200; port321 page 2, offset 1000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port321_page_3.json | 888 | HTTP 200; port321 page 3, offset 2000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port518_count.json | 0 | HTTP 200; port518 count |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port518_page_1.json | 1000 | HTTP 200; port518 page 1, offset 0 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port518_page_2.json | 1000 | HTTP 200; port518 page 2, offset 1000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port518_page_3.json | 888 | HTTP 200; port518 page 3, offset 2000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port570_count.json | 0 | HTTP 200; port570 count |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port570_page_1.json | 1000 | HTTP 200; port570 page 1, offset 0 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port570_page_2.json | 1000 | HTTP 200; port570 page 2, offset 1000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port570_page_3.json | 888 | HTTP 200; port570 page 3, offset 2000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port828_count.json | 0 | HTTP 200; port828 count |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port828_page_1.json | 1000 | HTTP 200; port828 page 1, offset 0 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port828_page_2.json | 1000 | HTTP 200; port828 page 2, offset 1000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port828_page_3.json | 888 | HTTP 200; port828 page 3, offset 2000 |
| 2026-12-05 11:36 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port9_count.json | 0 | HTTP 200; port9 count |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port9_page_1.json | 1000 | HTTP 200; port9 page 1, offset 0 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port9_page_2.json | 1000 | HTTP 200; port9 page 2, offset 1000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port9_page_3.json | 888 | HTTP 200; port9 page 3, offset 2000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port977_count.json | 0 | HTTP 200; port977 count |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port977_page_1.json | 1000 | HTTP 200; port977 page 1, offset 0 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port977_page_2.json | 1000 | HTTP 200; port977 page 2, offset 1000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port977_page_3.json | 888 | HTTP 200; port977 page 3, offset 2000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1114_count.json | 0 | HTTP 200; port1114 count |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1114_page_1.json | 1000 | HTTP 200; port1114 page 1, offset 0 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1114_page_2.json | 1000 | HTTP 200; port1114 page 2, offset 1000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1114_page_3.json | 888 | HTTP 200; port1114 page 3, offset 2000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1160_count.json | 0 | HTTP 200; port1160 count |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1160_page_1.json | 1000 | HTTP 200; port1160 page 1, offset 0 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1160_page_2.json | 1000 | HTTP 200; port1160 page 2, offset 1000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1160_page_3.json | 888 | HTTP 200; port1160 page 3, offset 2000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port118_count.json | 0 | HTTP 200; port118 count |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port118_page_1.json | 1000 | HTTP 200; port118 page 1, offset 0 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port118_page_2.json | 1000 | HTTP 200; port118 page 2, offset 1000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port118_page_3.json | 888 | HTTP 200; port118 page 3, offset 2000 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1265_count.json | 0 | HTTP 200; port1265 count |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1265_page_1.json | 1000 | HTTP 200; port1265 page 1, offset 0 |
| 2026-12-05 11:37 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1265_page_2.json | 1000 | HTTP 200; port1265 page 2, offset 1000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port1265_page_3.json | 888 | HTTP 200; port1265 page 3, offset 2000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port174_count.json | 0 | HTTP 200; port174 count |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port174_page_1.json | 1000 | HTTP 200; port174 page 1, offset 0 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port174_page_2.json | 1000 | HTTP 200; port174 page 2, offset 1000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port174_page_3.json | 888 | HTTP 200; port174 page 3, offset 2000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port218_count.json | 0 | HTTP 200; port218 count |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port218_page_1.json | 1000 | HTTP 200; port218 page 1, offset 0 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port218_page_2.json | 1000 | HTTP 200; port218 page 2, offset 1000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port218_page_3.json | 888 | HTTP 200; port218 page 3, offset 2000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port31_count.json | 0 | HTTP 200; port31 count |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port31_page_1.json | 1000 | HTTP 200; port31 page 1, offset 0 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port31_page_2.json | 1000 | HTTP 200; port31 page 2, offset 1000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port31_page_3.json | 888 | HTTP 200; port31 page 3, offset 2000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port311_count.json | 0 | HTTP 200; port311 count |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port311_page_1.json | 1000 | HTTP 200; port311 page 1, offset 0 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port311_page_2.json | 1000 | HTTP 200; port311 page 2, offset 1000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port311_page_3.json | 888 | HTTP 200; port311 page 3, offset 2000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port474_count.json | 0 | HTTP 200; port474 count |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port474_page_1.json | 1000 | HTTP 200; port474 page 1, offset 0 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port474_page_2.json | 1000 | HTTP 200; port474 page 2, offset 1000 |
| 2026-12-05 11:38 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port474_page_3.json | 888 | HTTP 200; port474 page 3, offset 2000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port57_count.json | 0 | HTTP 200; port57 count |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port57_page_1.json | 1000 | HTTP 200; port57 page 1, offset 0 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port57_page_2.json | 1000 | HTTP 200; port57 page 2, offset 1000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port57_page_3.json | 888 | HTTP 200; port57 page 3, offset 2000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port664_count.json | 0 | HTTP 200; port664 count |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port664_page_1.json | 1000 | HTTP 200; port664 page 1, offset 0 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port664_page_2.json | 1000 | HTTP 200; port664 page 2, offset 1000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port664_page_3.json | 888 | HTTP 200; port664 page 3, offset 2000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port815_count.json | 0 | HTTP 200; port815 count |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port815_page_1.json | 1000 | HTTP 200; port815 page 1, offset 0 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port815_page_2.json | 1000 | HTTP 200; port815 page 2, offset 1000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port815_page_3.json | 888 | HTTP 200; port815 page 3, offset 2000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port960_count.json | 0 | HTTP 200; port960 count |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port960_page_1.json | 1000 | HTTP 200; port960 page 1, offset 0 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port960_page_2.json | 1000 | HTTP 200; port960 page 2, offset 1000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | Daily_Ports_Data | A2_ports_port960_page_3.json | 888 | HTTP 200; port960 page 3, offset 2000 |
| 2026-12-05 11:39 | scripts/A06_download_ports.py | A2_ports_*_page_*.json | ports_daily_raw.csv + data/interim/A/A2_ports_cut.csv | 202160 → 202160 | 70 ports; 0 rows after freeze 2026-11-27 cut |
| 2026-12-05 11:40 | scripts/A07_checkpoint_A2.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, data/interim/A/A2_* | reports/checkpoints/CP1-A2.html | 202160 + 11552 read | checkpoint built; open Q-A-5; STOPPED |
| 2026-12-05 11:41 | scripts/A07_checkpoint_A2.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, data/interim/A/A2_* | reports/checkpoints/CP1-A2.html | 202160 + 11552 read | checkpoint built; open Q-A-5; STOPPED |
| 2026-12-05 11:41 | scripts/A07_checkpoint_A2.py | - | reports/checkpoints/CP1-A2.html | - | Rebuilt after adding the late-period zero list; charts F2 and F3 checked by eye. Open: Q-A-5. STOPPED. |
| 2026-12-05 12:23 | (none) | chat answer | docs/05_decisions_log.md | 1 row appended | Logged Q-A-5 = A (Fatima). CP2 open item: September zero-runs (see CP1-A2 section 7); nothing changed. Lane A Phase 1 complete; idle; no commit. |
| 2026-12-05 12:28 | (none) | CP1 group review answers (chat) | docs/05_decisions_log.md | 6 rows appended | Logged CP1-G1..G6, type G. CP1 complete; data/raw/ read-only. No data changed, no commit. Stopped. |
| 2026-12-05 12:41 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_zero_runs.csv | 202160 + 11560 → 88 | profiling evidence; no rule applied |
| 2026-12-05 12:41 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_distance_table.csv | 202160 + 11560 → 70 | profiling evidence; no rule applied |
| 2026-12-05 12:41 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_x_candidates.csv | 202160 + 11560 → 7 | profiling evidence; no rule applied |
| 2026-12-05 12:41 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_outliers_ports.csv | 202160 + 11560 → 827 | profiling evidence; no rule applied |
| 2026-12-05 12:41 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_outliers_chokepoints.csv | 202160 + 11560 → 106 | profiling evidence; no rule applied |
| 2026-12-05 12:41 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_zero_run_pct_effect.csv | 202160 + 11560 → 12 | profiling evidence; no rule applied |
| 2026-12-05 12:41 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_c1_ports.csv | 202160 + 11560 → 8 | profiling evidence; no rule applied |
| 2026-12-05 12:44 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_zero_runs.csv | 202160 + 11560 → 88 | profiling evidence; no rule applied |
| 2026-12-05 12:44 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_distance_table.csv | 202160 + 11560 → 70 | profiling evidence; no rule applied |
| 2026-12-05 12:44 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_x_candidates.csv | 202160 + 11560 → 7 | profiling evidence; no rule applied |
| 2026-12-05 12:44 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_outliers_ports.csv | 202160 + 11560 → 827 | profiling evidence; no rule applied |
| 2026-12-05 12:44 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_outliers_chokepoints.csv | 202160 + 11560 → 106 | profiling evidence; no rule applied |
| 2026-12-05 12:44 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_zero_run_pct_effect.csv | 202160 + 11560 → 12 | profiling evidence; no rule applied |
| 2026-12-05 12:44 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_c1_ports.csv | 202160 + 11560 → 8 | profiling evidence; no rule applied |
| 2026-12-05 12:45 | scripts/A09_checkpoint_CP2A.py | data/raw/portwatch/*_daily_raw.csv, data/clean/dim_port.csv (read only) | reports/checkpoints/CP2-A-profile.html, data/interim/A/CP2_rules_proposed.csv | 202160 + 11560 read | profile built; no rule applied; open Q-A-6..Q-A-11; STOPPED |
| 2026-12-05 12:52 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_zero_runs.csv | 202160 + 11560 → 88 | profiling evidence; no rule applied |
| 2026-12-05 12:52 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_distance_table.csv | 202160 + 11560 → 70 | profiling evidence; no rule applied |
| 2026-12-05 12:52 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_x_candidates.csv | 202160 + 11560 → 7 | profiling evidence; no rule applied |
| 2026-12-05 12:52 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_outliers_ports.csv | 202160 + 11560 → 827 | profiling evidence; no rule applied |
| 2026-12-05 12:52 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_outliers_chokepoints.csv | 202160 + 11560 → 106 | profiling evidence; no rule applied |
| 2026-12-05 12:52 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_zero_run_pct_effect.csv | 202160 + 11560 → 12 | profiling evidence; no rule applied |
| 2026-12-05 12:52 | scripts/A08_p2_analysis.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/CP2_c1_ports.csv | 202160 + 11560 → 8 | profiling evidence; no rule applied |
| 2026-12-05 12:52 | scripts/A09_checkpoint_CP2A.py | data/raw/portwatch/*_daily_raw.csv, data/clean/dim_port.csv (read only) | reports/checkpoints/CP2-A-profile.html, data/interim/A/CP2_rules_proposed.csv | 202160 + 11560 read | profile built; no rule applied; open Q-A-6..Q-A-11; STOPPED |
| 2026-12-05 12:52 | scripts/A09_checkpoint_CP2A.py | - | reports/checkpoints/CP2-A-profile.html | - | Rebuilt after chart check (F2, F5, F8): added Juaymah 12 Mar spike note and Red Sea late-July step. Open: Q-A-6..Q-A-11. STOPPED. |
| 2026-12-05 12:55 | (none) | CP2-A profile results; chat instruction | reports/checkpoints/CP2-A-questions.md, docs/05_decisions_log.md | Q-A-6..Q-A-11 + rule choices; 1 row appended | Questions deferred to rules meeting; nothing applied; idle; no commit. |
| 2026-12-05 17:37 | (manual) rules meeting log | user message in chat | docs/05_decisions_log.md | 61 | Appended one row per rules-meeting item (all lanes). No data or scripts changed. Q-A-10 B cutoff confirmation and the A06/A09 hash update are pending. |
| 2026-12-05 17:55 | scripts/A10_check_qa10_cutoff.py | laneE_calls_* (read only), ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv | (printed only) | 155 ports | Q-A-10 B check: 0 ports change cutoff status; no data file written |
| 2026-12-06 15:20 | scripts/A06 + A09 (hash pin) | data/clean/dim_port.csv (read only) | scripts/A06_download_ports.py, scripts/A09_checkpoint_CP2A.py | 70 ports | Q-E-39 A: pinned hash 2d69a302 -> 74d4dea1; integrity check read-only: A06 pin equals file, A09 prefix matches, 70 unique ports, no port105; A09 itself not re-run |
| 2026-12-06 15:32 | scripts/P2_reference_A.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/p2_reference/* | 202160 + 11552 + 2888 | Python reference for approved Lane A rules; Prep-method (running sum / LOOKUP) cross-checked; nothing written to data/clean |
| 2026-12-06 15:36 | scripts/P2_reference_A.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/p2_reference/* | 202160 + 11552 + 2888 | Python reference for approved Lane A rules; Prep-method (running sum / LOOKUP) cross-checked; nothing written to data/clean |
| 2026-12-06 15:40 | scripts/P2_reference_A.py | ports_daily_raw.csv, chokepoints_daily_raw.csv, dim_port.csv (read only) | data/interim/A/p2_reference/* | 202160 + 11552 + 2888 | Python reference for approved Lane A rules; Prep-method (running sum / LOOKUP) cross-checked; nothing written to data/clean |
| 2026-12-06 15:45 | scripts/A11_buildsheet_html.py | prep/build_sheet_{ports,chokepoints,dim_date}.md, data/interim/A/p2_reference/* | reports/checkpoints/CP2-A-buildsheet.html | 163464 bytes | build sheet HTML; steps, expected counts, feasibility, open questions |
| 2026-12-06 15:45 | (manual) build sheets | docs/phases/phase2_part2_checklist.md, phase2_profiling_cleaning.md, decisions log rules block + Q-A-10 check; Tableau Prep help pages | prep/build_sheet_ports.md, prep/build_sheet_chokepoints.md, prep/build_sheet_dim_date.md | 36 + 16 + 8 steps | approved Lane A rules only; 0 rules not feasible in Prep; Q-A-12..18 open; nothing written to data/clean |
| 2026-12-06 16:24 | (manual) Q-A-12..18 answers | user message in chat | tableau/desktop_items.md, docs/05_decisions_log.md | 5 items | Desktop items written; build sheets unchanged (accepted as proposed); no data changed |
| 2026-12-06 16:33 | (manual) V11 Gwadar decision | user message in chat | tableau/desktop_items.md, docs/05_decisions_log.md | 1 row | Munazza: drop Gwadar dot from V11; raw counts on V9 panel or tooltip; no data changed |
| 2026-12-07 09:28 | (manual) verify attempt | data/clean (listing only); searched user profile for ports_clean/chokepoints_clean/dim_date | (none) | 0 | STOPPED: data/clean holds only dim_port.csv; no Prep outputs found anywhere; CP2-A-verify.html not built |
| 2026-12-07 11:53 | (manual) dim_date screenshots | C:/Users/Shining star/Pictures/Screenshots (listing only) | (none) | 0 of 8 | STOPPED per instruction: no screenshot newer than 24 Nov 2026 (8 expected); nothing copied, no captions, comparison and HTML not run |
| 2026-12-07 12:24 | (manual) dim_date screenshots 2 | Pictures/Screenshots: Screenshot (52)..(60).png, viewed only | (none) | 9 files, 8 expected | STOPPED per instruction: nothing copied, no captions, comparison not run. Content: 52-58 = steps 1-7, 59 = Output csv, 60 = Output 2 hyper (both step 8) |
| 2026-12-07 12:27 | scripts/A12_verify_dim_date.py | data/clean/dim_date.csv, p2_reference/dim_date_ref.csv, ports_daily_raw.csv (all read only) | reports/checkpoints/CP2-A-verify-dim_date.html | 2888 rows | ALL CHECKS GREEN: 43/43 checks pass; nothing changed |
| 2026-12-07 12:35 | scripts/A12_verify_dim_date.py | data/clean/dim_date.csv, p2_reference/dim_date_ref.csv, data/clean/dim_date.hyper, ports_daily_raw.csv (all read only) | reports/checkpoints/CP2-A-verify-dim_date.html | 2888 rows | ALL CHECKS GREEN: 77/77 checks pass; nothing changed Also: build sheet dim_date step 1 and its caption reworded to match the flow; tableauhyperapi 0.0.27579 installed in .venv only; .hyper compared (shared check scripts/A_hyper.py, to be used for every later .hyper). |
| 2026-12-07 12:43 | scripts/A11_buildsheet_html.py | prep/build_sheet_{ports,chokepoints,dim_date}.md, data/interim/A/p2_reference/* | reports/checkpoints/CP2-A-buildsheet.html | 163681 bytes | regenerated so dim_date step 1 shows the new wording (only that row and the timestamp differ); requirements.txt: added tableauhyperapi==0.0.27579; no data changed |
| 2026-12-07 13:08 | scripts/A12_verify_dim_date.py | data/clean/dim_date.csv, p2_reference/dim_date_ref.csv, data/clean/dim_date.hyper, ports_daily_raw.csv (all read only) | reports/checkpoints/CP2-A-verify-dim_date.html | 2888 rows | ALL CHECKS GREEN: 77/77 checks pass; nothing changed |
| 2026-12-07 13:10 | scripts/A12_verify_dim_date.py | data/clean/dim_date.csv, p2_reference/dim_date_ref.csv, data/clean/dim_date.hyper, ports_daily_raw.csv (all read only) | reports/checkpoints/CP2-A-verify-dim_date.html | 2888 rows | ALL CHECKS GREEN: 77/77 checks pass; nothing changed |
