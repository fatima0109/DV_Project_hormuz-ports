# 03 · Data Model & Merge Plan

**The one idea to remember:** our sources have **different grains** (port×day, day, event, port×month, country×month). The proposal says "joined by date and port", but **joining unlike grains directly duplicates or loses rows**. So we
1. bring each source to a clean table at its *own* grain,
2. aggregate where needed **before** joining,
3. produce **a few output tables**, not one giant one,
4. connect them in Tableau with **relationships** (logical layer) on `date` / `port_id`.

---

## 1. Tables (final, in `data/clean/`)

| Table | Grain (one row =) | Key | Approx rows | Built from |
|---|---|---|---|---|
| `dim_port` | a port | `port_id` | ~60 | PortWatch ports DB + our zone classification |
| `dim_date` | a calendar day | `date` | ~2,870 | generated (2019-01-01 → freeze date) |
| `events` | an annotated event | `event_id` | 10–20 | Lane E, human-approved |
| **`port_day_master`** | a port on a day | (`port_id`,`date`) | ~172,000 | PortWatch ports + date spine + Brent (by date) + incident counts (by date) |
| `chokepoint_day` | a chokepoint on a day | (`choke_id`,`date`) | ~11,500 | PortWatch chokepoints (+ Brent by date) |
| `incidents_clean` | a unique incident | `incident_id` | ~150–250 | JMIC PDFs, de-duplicated |
| `monthly_validation` | a Pakistani port (or PK) in a month × metric | (`entity`,`month`,`metric`) | ~100–300 | official monthly + PortWatch aggregated to month |

## 2. Diagram

```mermaid
erDiagram
    dim_port ||--o{ port_day_master : port_id
    dim_date ||--o{ port_day_master : date
    dim_date ||--o{ chokepoint_day : date
    dim_date ||--o{ incidents_clean : date
    dim_date ||--o{ events : event_date
    dim_port ||--o{ monthly_validation : port_id
    port_day_master {
      string port_id
      date date
      int portcalls
      int portcalls_tanker
      int portcalls_container
      int portcalls_dry_bulk
      int portcalls_general_cargo
      int portcalls_roro
      float import_t
      float export_t
      bool row_was_missing
      float brent_usd
      bool brent_imputed
      int incidents_day
      string crisis_phase
      bool low_confidence
    }
    dim_port {
      string port_id
      string port_name_std
      string country
      string zone
      float lat
      float lon
      float dist_hormuz_km
      bool inside_hormuz
      bool control_group
    }
```

## 3. Port zones (classification, approved at CP1-E)

| Zone code | Zone | Candidate ports (agent confirms which exist in PortWatch, by `portid`) |
|---|---|---|
| Z1 | **Inside the Gulf** (west of Hormuz) | Jebel Ali, Khalifa (Abu Dhabi), Dammam, Jubail, Shuwaikh/Shuaiba (Kuwait), Umm Qasr, Hamad (Doha), Ras Laffan, Khalifa Bin Salman (Bahrain), Bandar Abbas*, Bushehr |
| Z2 | **Just outside Hormuz** (Gulf of Oman / Arabian Sea, Oman & Iran) | Fujairah, Khor Fakkan, Sohar, Sultan Qaboos (Muscat), Duqm, Salalah, Chabahar |
| Z3 | **Pakistan** | Karachi, Port Qasim, Gwadar |
| Z4 | **West India** | Mundra, Deendayal (Kandla), JNPT (Nhava Sheva), Mumbai, Sikka/Vadinar |
| Z5 | **Red Sea / West Arabia / Horn** | Jeddah, King Abdullah, Yanbu, Aqaba, Djibouti, Aden |
| Z6 | **Control** (far away, large, unaffected by Hormuz directly) | **Priority:** Rotterdam, Antwerp, Busan, Santos, Los Angeles (+ similar distant mega-ports). **To be checked, not assumed:** Singapore, Port Klang (Asian transshipment spillover?), Durban (Cape-route rerouting?). **Excluded:** Colombo (transshipment hub, plausible rerouting gainer). 8–15 ports in total (D-02) |

\*Bandar Abbas sits on the Strait itself. It stays in **Z1** with a note (decided, D-02); a 1-port zone would break zone averages.

**Port-count check (D-02):** the Z1–Z5 cutoff (≥ 1 call/day in 2024) must give roughly 60 ports. If it gives far more (e.g. 90+), Lane E shows the counts for cutoffs of 1, 1.5 and 2 calls/day at CP1-E1, and humans choose.

**Control-port spillover check (CP1-E1):** for every candidate Z6 port, Lane E shows the monthly calls for 2024–2026, indexed to 2024 = 100, next to the control median. Any port with a visible break around Mar 2026 is listed as a question, not dropped or kept by the agent.

## 4. Merge steps: where, with what, why

All merges are done **in Tableau Prep** (graded tool, screenshots). An agent builds the **same flow in Python** as a *reference* and compares outputs. If they differ, we find out why before moving on.

### Step 3a · Build the port-day spine and attach PortWatch
| | |
|---|---|
| **Inputs** | `dim_port` (approved ports), `dim_date`, cleaned PortWatch port rows |
| **Operation** | Cross join `dim_port × dim_date` → spine (~172k). **Left join** PortWatch on (`port_id`,`date`) |
| **Why** | The spine shows which port-days have **no row** in PortWatch. Without it, missing days are invisible and averages are biased upward |
| **New columns** | `row_was_missing` (bool) |
| **Missing rows → ?** | **Decision D-07.** Recommended: if the API returns explicit zero rows elsewhere, missing = "no data" → NULL; if it never returns zeros, missing = 0 calls. Agent must *test* this and show evidence |
| **Checks** | rows = n_ports × n_days exactly; no duplicate keys; % missing per port (table + bar chart) |
| **Checkpoint** | **CP3a** |

### Step 3b · Attach Brent (date-only key)
| | |
|---|---|
| **Inputs** | spine from 3a, clean Brent (`date`, `brent_usd`) |
| **Operation** | **Left join on `date`** (many port-days → one price; safe, no duplication) |
| **Weekend/holiday gaps** | **D-08 (decided):** `brent_filled` already carries the forward-filled price + `brent_imputed` flag (built in P2 with the bounded join, see `phase2_profiling_cleaning.md` 2.1) |
| **Why** | Lets us relate price to traffic on the same timeline |
| **Checks** | row count unchanged after join; no NULL brent after fill (except before first observation) |
| **Checkpoint** | **CP3b** |

### Step 3c · Attach incident counts (aggregate first!)
| | |
|---|---|
| **Inputs** | `incidents_clean` |
| **Operation** | **Aggregate** incidents to `date` → `incidents_day` (and optionally by `incident_zone`). *Then* left join on `date`. Fill NULL → 0 *only for dates ≥ 2026-03-01* (JMIC coverage start); before that → NULL ("not covered") |
| **Why aggregate first** | Joining event rows directly would **duplicate each port-day once per incident** (3 incidents on a day → 3 copies of every port row) |
| **Checks** | row count unchanged; `sum(incidents_day over distinct dates)` = number of incidents |
| **Checkpoint** | **CP3c** |

### Step 3d · Monthly validation table (Pakistan)
| | |
|---|---|
| **Inputs** | `port_day_master` (Karachi, Port Qasim only), cleaned official monthly |
| **Operation** | Aggregate PortWatch to (`port_id`, `month`) → `ais_calls_month`. **Full outer join** with official on (`port_id`,`month`,`metric = vessel calls`) |
| **Why full outer** | We want to *see* months that exist in only one source |
| **New columns** | `official_calls`, `ais_calls`, `ratio_ais_to_official`, `abs_diff` |
| **Checks** | every official row matched or explicitly listed as unmatched |
| **Checkpoint** | **CP3d → FREEZE** |

`chokepoint_day` follows the 3b pattern (Brent by date). `events` and `incidents_clean` stay separate and are related in Tableau by date.

## 5. Derived variables (Task 4 "derived variables")

| Name | Formula / rule | Where computed | Used in |
|---|---|---|---|
| `calls_7d` | 7-day centred (or trailing, D-08) rolling mean of `portcalls` per port | Prep (or Tableau table calc) | V1, V9 |
| `crisis_phase` | Pre-war (< 28 Feb 2026) · Shock (28 Feb–12 Apr) · Blockade (13 Apr–17 Jun) · MoU window (18 Jun–[breakdown date]) · Renewed conflict ([date]–freeze). **Dates confirmed from the events table** | Prep | Colour/filters everywhere |
| `zone`, `inside_hormuz`, `control_group` | from `dim_port` | Prep | V5–V8 |
| `dist_hormuz_km` | haversine(port lat/lon, Hormuz chokepoint lat/lon) | Python at P1-E → `dim_port` | V7 scatter |
| `tanker_share` | `portcalls_tanker / portcalls` | Tableau calc | V10 |
| `baseline_mean` | mean daily calls for the **same calendar window** in the **baseline year chosen by parameter** (2019, 2022, 2023, 2024, 2025, or Mean 2022–24). **Mean 2022–24 = pooled AVG over all valid days of the three years**, not the average of three yearly means (D-05) | Tableau calc (parameter-driven) | V6, V9, V11 |
| `pct_change_vs_baseline` | `(mean calls in window 2026 − baseline_mean) / baseline_mean` | Tableau calc | V5, V6, V11 |
| `index_100` | `calls_7d / baseline_mean × 100` | Tableau calc | V9 |
| `excess_change` | port `pct_change` − **median** `pct_change` of control group (Z6) | Tableau calc | V6, V11 |
| `low_confidence` | D-06a: (zone = Z1 **or** `dist_hormuz_km` ≤ X) and date ≥ 2026-02-28, **or** (`portcalls` = 0 and trailing 30-day mean ≥ 2). X is set at CP2 from the distance + AIS-drop table; no port is assumed in or out. Flagged rows stay in all calculations | Prep | lighter marks + footnote |
| `brent_imputed` | true when forward-filled (non-trading day). Weekly Brent averages (V3) use only `brent_imputed = false` rows (D-08) | Prep | tooltip, V3 |
| `incidents_day`, `incidents_7d` | count; 7-day sum | Prep / Tableau | V1, V3 |
| `ratio_ais_to_official` | `ais_calls / official_calls` | Prep | V12 |
| `outlier_flag` | robust z = (x − median)/(1.4826·MAD) per port & year; \|z\| > 4 → flag (D-06b) | Python profile → rule implemented in Prep | QA, footnote |

## 6. Integrity checks (run after every step; agent prints them in the checkpoint HTML)

1. Row count before vs after each join (must match for left joins onto the spine).
2. No duplicate keys: `(port_id, date)` unique in `port_day_master`.
3. `portcalls == sum(5 type columns)` (count of violations; show examples).
4. No negative counts / tonnes.
5. Dates within [2019-01-01, freeze date]; no future dates.
6. Every `port_id` in facts exists in `dim_port`.
7. Totals reconcile: sum of calls per port per year in master = sum in raw.
8. Incidents: unique count vs IMO-reported total for the same date (report the gap, don't force it to match).
