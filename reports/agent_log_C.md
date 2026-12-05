# Agent log · Lane C

| Time (PKT) | Script | Input | Output | Rows in → out | Notes |
|---|---|---|---|---|---|
| 2026-12-03 16:42 | (none) | docs/04, 02, 03, 05, phases/phase1_acquisition.md (Lane C) | — | — | Read rules and task; replied with understanding, checkpoints, unclear points; waiting for GO. No network requests, no downloads. |
| 2026-12-03 16:43 | (curl probe) | https://www.ukmto.org/ | data/raw/jmic_ukmto/listing/ukmto_home_403.html | 0 | HTTP 403, Cloudflare block page. |
| 2026-12-03 16:44 | (curl probe) | https://www.ukmto.org/robots.txt | data/raw/jmic_ukmto/listing/ukmto_robots_403.html | 0 | HTTP 403, Cloudflare block page. |
| 2026-12-03 16:44 | C01_checkpoint_C1a.py | the 2 saved responses | reports/checkpoints/CP1-C1a.html | 2 → 2 | Stopped: UKMTO blocked; Q-C-1 waiting. |
| 2026-12-03 16:50 | (curl probes) | mscio.eu pages; londonpandi.com home + robots.txt | listing/ (3 files saved) | — | mscio 200 (robots.txt 404); JMIC folder 79 PDF links; londonpandi 403 x2, not retried. Web searches used for update URLs (not fetched). |
| 2026-12-03 16:50 | C02_build_index.py (first run) | https://mscio.eu/folder/documents/JMIC%20Advisories/ | none | 0 | python-requests got HTTP 403 'Forbidden!!!'. Script changed to read the copy saved earlier; no further mscio requests. |
| 2026-12-03 16:50 | C02_build_index.py | mscio listing page + search_hits_20261203.csv | index.csv, missing_numbers.csv, listing_excluded.csv | 79 links + 67 hits -> 117 index rows | updates indexed 102, missing numbers 16, 23 listing links not indexed. No PDFs. |
| 2026-12-03 16:51 | C03_checkpoint_C1.py | index.csv, missing_numbers.csv | reports/checkpoints/CP1-C1.html | 117 -> 117 | Stopped: Q-C-2, Q-C-3 waiting. |
| 2026-12-03 16:54 | (none) | Saneha answers Q-C-2, Q-C-3 | docs/05_decisions_log.md | — | Logged. Update 073 has a link in index.csv. Waiting for the 5 PDFs and listing pages; no network requests. |
| 2026-12-03 16:57 | (file check) | data/raw/jmic_ukmto/samples/, listing/ | none | 0 | Told files were saved, but samples/ is empty and listing/ has no new page. Name search in the project, Downloads and Desktop (depth 2) found none. Nothing downloaded; CP1-C1 unchanged. |
| 2026-12-03 17:00 | (file check) | C:/Users/Shining star/Downloads | none copied | 0 | Folder named by user has no JMIC/UKMTO PDF or listing page; newest file there is dated 1 Dec. Nothing copied or downloaded. |
| 2026-12-03 17:05 | C04_copy_samples.py | C:/Users/Shining star/Desktop/Data Visualization | samples/ (5 PDFs), listing/JMIC Products.html + _files | 6 -> 6 | Copied, sha256 equal to originals; originals left. Files saved by the user in a browser. |
| 2026-12-03 17:07 | C05_check_cumulative.py | 5 sample PDFs | sample_list_rows.csv, sample_summary.csv | 5 PDFs -> 193 list rows | Check only, not C2 extraction. |
| 2026-12-03 17:08 | C03_checkpoint_C1.py | index.csv, missing_numbers.csv | reports/checkpoints/CP1-C1.html | 117 -> 117 | Updated with sample results. Stopped: Q-C-4, Q-C-5 waiting. |
| 2026-12-03 17:12 | (none) | Saneha answers Q-C-4, Q-C-5, C-ROWS | docs/05_decisions_log.md | — | Logged. Waiting for the Monthly Statistics page and Aug-Nov monthly PDFs; no network requests. |
| 2026-12-03 17:20 | C06_monthly_check.py | C:/Users/Shining star/Desktop/Data Visualization: monthly PDFs, UKMTO.html | monthly/, listing/, monthly_apr2026_ag_list_rows.csv, CP1-C1b.html | 20 PDFs; 37 list rows | No Aug-Nov 2026 report; no advisories page. Stopped: Q-C-6 waiting. |
| 2026-12-03 17:21 | C06_monthly_check.py (re-run) | same inputs | CP1-C1b.html rebuilt | 20 PDFs; 37 list rows | Added a note on name differences. I had removed this re-run line from the log; restored here. Stopped: Q-C-6 waiting. |
| 2026-12-03 17:23 | C07_download_list.py | index.csv, missing_numbers.csv | reports/checkpoints/C2_download_list.html | 38 numbers | {'download': 29, 'saved': 1, 'post': 1, 'none': 7}. Nothing downloaded. Stopped. |
| 2026-12-03 17:37 | C08_copy_c2_pdfs.py | C:/Users/Shining star/Downloads + samples/ | pdf/, listing/, c2_manifest.csv | 30 PDFs | Missing from 080-118: 081, 082, 084, 088, 107, 109, 110, 111, 115. Originals left. No network. |
| 2026-12-03 17:40 | C09_extract_incidents.py | 30 PDFs | incidents_extracted_raw.csv, indicators_raw.csv, c2_per_pdf.csv | 30 PDFs -> 188 rows | Raw text; nothing merged or removed. |
| 2026-12-03 17:41 | C10_checkpoint_C2.py | C2 interim files | reports/checkpoints/CP1-C2.html | 188 -> 188 | Stopped: Q-C-7, Q-C-8 waiting. |
| 2026-12-05 11:19 | C08_copy_c2_pdfs.py | C:/Users/Shining star/Downloads + samples/ | pdf/, listing/, c2_manifest.csv | 37 PDFs | Missing from 080-118: 084, 088. Originals left. No network. |
| 2026-12-05 11:21 | C09_extract_incidents.py | 37 PDFs | incidents_extracted_raw.csv, indicators_raw.csv, c2_per_pdf.csv | 37 PDFs -> 221 rows | Raw text; nothing merged or removed. |
| 2026-12-05 11:25 | C11_gaps.py | c2_per_pdf.csv, incidents_extracted_raw.csv | c2_gaps.csv, c2_absent_refs.csv | 37 PDFs -> 36 steps | Missing updates 084, 088; unexplained increase across them: 0. |
| 2026-12-05 11:26 | C12_c3_dedup.py | incidents_extracted_raw.csv, c2_per_pdf.csv; IMO figures read via web search/page reader (Seatrade 403, Al Jazeera connection reset: not retried further) | c3_candidate_keys/key_summary/imo_figures/imo_comparison/reconciliation.csv | 221 -> 215 incident rows, none removed | Proposal only. |
| 2026-12-05 11:26 | C12_c3_dedup.py | incidents_extracted_raw.csv, c2_per_pdf.csv; IMO figures read via web search/page reader (Seatrade 403, Al Jazeera connection reset: not retried further) | c3_candidate_keys/key_summary/imo_figures/imo_comparison/reconciliation.csv | 221 -> 215 incident rows, none removed | Proposal only. |
| 2026-12-05 11:27 | C13_checkpoint_C3.py | C3 interim files | reports/checkpoints/CP1-C3.html | 215 -> 215 | Nothing applied. Stopped: Q-C-9, Q-C-10, Q-C-11 waiting. |
| 2026-12-05 11:28 | (note) | C12_c3_dedup.py | - | - | First run stopped on its last print statement after writing outputs and a log line; print fixed, re-run once. Web search (2 queries) and page reader used for IMO figures; no files saved from them. |
| 2026-12-05 11:31 | C14_copy_seatrade.py | C:/Users/Shining star/Downloads: saved Seatrade article | data/raw/jmic_ukmto/imo/, c3_seatrade_text.csv | 4 text blocks with the figures | Original left. No network. |
| 2026-12-05 11:32 | C12_c3_dedup.py | incidents_extracted_raw.csv, c2_per_pdf.csv; IMO pages (page reader), Seatrade (user-saved copy), 150 (search excerpt) | c3_candidate_keys/key_summary/imo_figures/imo_comparison/imo_window/reconciliation.csv | 221 -> 215 incident rows, none removed | Proposal only. |
| 2026-12-05 11:32 | C13_checkpoint_C3.py | C3 interim files | reports/checkpoints/CP1-C3.html | 215 -> 215 | Rebuilt with Q-C-9 to Q-C-11 answered. Nothing applied. Lane C complete; stopped. |
| 2026-12-05 11:32 | C13_checkpoint_C3.py | C3 interim files | reports/checkpoints/CP1-C3.html | 215 -> 215 | Rebuilt with Q-C-9 to Q-C-11 answered. Nothing applied. Lane C complete; stopped. |
