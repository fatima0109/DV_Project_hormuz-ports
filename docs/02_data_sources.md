# 02 · Data Sources: what, where, how, and what can go wrong

Six sources. Four are the ones in the proposal; one is a **replacement** (JMIC/UKMTO instead of IMO for incident rows), and one is a small **events table** we build ourselves for annotations.

> **Rule:** every raw file is saved with a sidecar `<file>.meta.json`: `{source, url, download_utc, http_status, rows, sha256, notes}`. Raw files are never edited after CP1.

---

## S-A · IMF PortWatch: Daily Port Activity (core dataset)

| Item | Detail |
|---|---|
| What | Daily port calls per port, by vessel type, plus estimated import/export volumes (metric tonnes), from satellite AIS. Covers 2019-01-01 → present, about 1,650 ports |
| Portal | https://portwatch.imf.org → *Datasets* → "Daily Port Activity Data and Trade Estimates" |
| API (ArcGIS FeatureServer) | `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Trade_Data/FeatureServer/0/query` |
| Query pattern | `?where=portid='port1234'&outFields=*&orderByFields=date&resultOffset=0&resultRecordCount=1000&f=json` → loop `resultOffset += 1000` until `exceededTransferLimit` is false / no features |
| Expected fields (verify at CP1-A) | `date` (epoch ms or date string), `year`, `month`, `day`, `portid`, `portname`, `country`, `ISO3`, `portcalls_container`, `portcalls_dry_bulk`, `portcalls_general_cargo`, `portcalls_roro`, `portcalls_tanker`, `portcalls_cargo`, `portcalls`, `import_container`, `import_dry_bulk`, `import_general_cargo`, `import_roro`, `import_tanker`, `import_cargo`, `import`, `export_…` (same 7), `export`, `ObjectId` |
| Our slice | ~60 ports (list decided at CP1-E) × 2019-01-01 → freeze date ≈ **172k rows × ~30 cols** |
| Grain | one row = one port × one day |
| Known issues | (1) days with no row (no activity, or no data?); (2) AIS gaps / spoofing in the Gulf in 2026 → undercounts; (3) trade volumes are *preliminary estimates* (model-based), so treat them as indicative; (4) weekly updates with ~10 days' lag, so recent weeks may be revised; (5) `portcalls` should equal the sum of the 5 type columns, which we check |
| Owner / lane | S2 / Lane A |

## S-A2 · IMF PortWatch: Daily Chokepoint Transits

| Item | Detail |
|---|---|
| What | Daily transit counts and capacity through 24+ chokepoints, by vessel type |
| API | `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query` |
| Fields | `date, year, month, day, portid, portname, n_container, n_dry_bulk, n_general_cargo, n_roro, n_tanker, n_cargo, n_total, capacity_container, capacity_dry_bulk, capacity_general_cargo, capacity_roro, capacity_tanker, capacity_cargo, capacity, ObjectId` |
| Our slice | **Strait of Hormuz** (main) + **Bab el-Mandeb**, **Suez Canal**, **Cape of Good Hope** (to see re-routing) ≈ 4 × 2,870 ≈ 11.5k rows |
| Chokepoint IDs | Look up in `PortWatch_chokepoints_database/FeatureServer/0` (fields include `portid`, `portname`, `lat`, `lon`). **Do not guess IDs.** List them at CP1-A |
| Owner | S1 / Lane A |

## S-A3 · IMF PortWatch: Ports database (metadata)

| Item | Detail |
|---|---|
| What | One row per port: id, name, country, ISO3, lat/lon, region and other attributes |
| API | `https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/PortWatch_ports_database/FeatureServer/0/query?where=1=1&outFields=*&f=json` (verify the exact service name on the portal's "API" button; if it differs, **stop and report**) |
| Used for | Choosing our ~60 ports, the map, the zone classification, distance from Hormuz |
| Owner | S2 / Lane E |

---

## S-B · FRED: Brent crude, daily spot price

| Item | Detail |
|---|---|
| Series | `DCOILBRENTEU`: Crude Oil Prices, Brent – Europe, USD/barrel, daily, source EIA |
| Page | https://fred.stlouisfed.org/series/DCOILBRENTEU |
| Download | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU` (CSV, no API key needed). Optional: `MCOILBRENTEU` (monthly) for monthly joins |
| Fields | `observation_date` (or `DATE`), `DCOILBRENTEU` |
| Slice | 2019-01-01 → freeze date (~2,000 trading days) |
| Known issues | **Missing values are written as `"."`**, so the column loads as text (good cleaning evidence). No rows on weekends and holidays (≈30% of calendar days missing when joined to daily ship data). Price spiked in March–April 2026 (>$120), which is a real value, not an outlier to delete |
| Owner | S1 / Lane B |

---

## S-C · JMIC Advisory Notes (distributed by UKMTO): confirmed incidents *(replaces "IMO")*

| Item | Detail |
|---|---|
| What | Regular advisory notes ("Update NNN to JMIC Advisory Note 001-26") since 1 Mar 2026. They contain a table **"Confirmed Maritime Security Incidents List"** with columns *Date, Vessel, Vessel Type, Event Type, Location, Narrative/Summary*, plus operational indicators (attack counts, observed transits) |
| Where | UKMTO products: `https://www.ukmto.org/` → Products / Advisories (PDF links look like `https://www.ukmto.org/-/media/ukmto/products/update-080-jmic-advisory-note-04-august.pdf`). Mirrors: `mscio.eu/media/documents/Update_0NN_…pdf`, `londonpandi.com/documents/update-0NN-jmic-advisory-note-…/` |
| How | (1) Agent builds an **index** of all available update PDFs (number, date, URL) and **shows it at CP1-C before downloading**. (2) Downloads them. (3) Extracts incident tables with `pdfplumber` → raw CSV, one row per table row, **plus** `source_pdf`, `page`, `update_no`. (4) No cleaning yet |
| Why this source | IMO publishes *counts* of confirmed attacks in press briefings, but its GISIS database covers piracy/armed robbery, not war-related strikes. JMIC gives per-incident rows. IMO counts (e.g. 121 attacks by 27 Oct per IMO via Seatrade) become our **validation total** |
| Known issues | Same incident repeated across many updates (de-duplication needed); vessel names "withheld"; locations in free text ("10 NM north of Kumzar", "Omani TTW"), so we derive zone and, where possible, approximate lat/lon; mixed date formats ("02 August 2026, UKMTO 103-26"); multi-line cells split across rows; event types inconsistent ("Attack", "Advisory", "Suspicious activity", "Hijack") |
| Expected size | ~150–250 unique incidents (Mar–Nov 2026) |
| Owner | S1 / Lane C |
| Fallback (D-03) | If PDFs prove unreadable: hand-enter incidents from 10–15 key updates, with the PDF page cited per row |

---

## S-D · Pakistan official statistics (validation set)

Small and hand-verified. **Purpose: check whether AIS-based port calls at Karachi / Port Qasim agree with official counts.** It also gives us cargo tonnes and TEU, which AIS can't measure well.

| Sub-source | What | Where (agent must find & show links at CP1-D) | Grain |
|---|---|---|---|
| D1 · KPT | Ship movements, cargo tonnes (import/export, dry/liquid), TEU | kpt.gov.pk (statistics / annual reports), Ministry of Maritime Affairs releases, press reports quoting KPT (Business Recorder, Profit) | monthly / fiscal period |
| D2 · PQA | Vessel calls, cargo tonnes, by terminal | pqa.gov.pk (statistics; **daily shipping & cargo statement PDFs** under `/Content/Media/daily-shipping-and-cargo-handling-reports/`) | monthly; daily PDFs |
| D3 · PBS | Monthly imports: petroleum group (crude, products, LNG) value and quantity | pbs.gov.pk → Trade statistics → monthly "External Trade" releases | monthly, national |

| Item | Detail |
|---|---|
| Output | `data/raw/pakistan_official/official_monthly_raw.csv` with columns `port_or_country, metric, unit, period_label_as_written, value_as_written, source_name, source_url, page_or_table, retrieved_utc, entered_by` |
| Known issues | Fiscal year (Jul–Jun) vs calendar; "July–March" cumulative figures need differencing to get monthly; units in tonnes, '000 tonnes or million tonnes; TEU vs boxes; press figures may round |
| Optional D2b (cut first if late) | Sample **one PQA daily statement per week**, May–Oct 2025 and May–Oct 2026 (~52 PDFs), read the "TOTAL SHIPS" counts. This is an independent daily count against AIS. Agent shows 3 parsed examples next to the PDF images before doing the rest |
| Owner | S3 / Lane D |

---

## S-E · Events table (we build it) + port classification

| Item | Detail |
|---|---|
| Events | ~10–20 rows: `event_date, event_label, event_type (military / diplomatic / shipping / port), source_url`. Candidates the agent must *verify with sources and show*: 28 Feb war begins; US blockade from 13 Apr; IMO evacuation initiative (late Jun) and its pause; US–Iran MoU 18 Jun; ceasefire breakdown (Jul); Persian Gulf Strait Authority / blacklist; KPT monthly TEU record (Apr). **Humans approve the final list** |
| Port classification | Each selected port gets `zone` (see `03_…md` §3), `inside_hormuz` (bool), `distance_to_hormuz_km` (haversine from the PortWatch Hormuz chokepoint lat/lon) |
| Owner | S2 (ports), S1 (events) / Lane E |

---

## Attribute count (for Task 2 "8–10 meaningful attributes")

From the merged daily table alone: date, port, country, zone, lat, lon, 5 ship-type call counts, total calls, import tonnes, export tonnes, Brent price, daily incident count, distance to Hormuz, plus derived fields. That is **20+ meaningful attributes**, comfortably above the requirement.
