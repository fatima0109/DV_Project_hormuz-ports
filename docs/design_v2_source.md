# Global Maritime Chokepoint Shocks and Pakistan Port Spillovers

## 1. Context

On **28 February 2026**, attacks on commercial shipping in the Strait of Hormuz (`eventc10000004`, `chokepoint6`) began. They caused an acute disruption to Middle Eastern oil and LNG exports bound for Asia.

An independent maritime tracker that analyses IMF PortWatch daily counts reports these October 2026 averages (measured through 25 October):

| Chokepoint | Average daily transits, Oct 2026 |
|---|---|
| Strait of Hormuz | **3.5** |
| Cape of Good Hope | **86.7** (≈ 25× Hormuz) |
| Suez Canal | **43.2** |
| Bab el-Mandeb | **28.1** |

For comparison, the highest Hormuz value in the series was **133 transits on 9 June 2025**.

This project links that global chokepoint shock directly to **Karachi (`port543`)** and **Gwadar (`port431`)**, using the context from IMF PortWatch's Karachi Spillover Simulator and port-level commodity shares. That link turns a major international crisis into a decision-support tool that **Pakistani trade planners and marine underwriters** can use right away.

---

## 2. Data Sources

### 2.1 IMF PortWatch

PortWatch is built from UN Global Platform AIS satellite signals. It covers **2,099 ports and chokepoints** and has tracked about **95,000 ships daily since 2019**. That is roughly 99% of global maritime trade volume, worth about USD 14 trillion a year. It provides several relational tables that can be merged:

| Layer | Contents | Notes |
|---|---|---|
| **Ports** (static) | 2,071 ports: `portid`, `portname`, `lat`, `lon`, five vessel-class averages, `industry_top1/2/3`, `share_country_maritime_import`, `share_country_maritime_export` | Updated November 2026 |
| **Chokepoints** | 28 global chokepoints | — |
| **Daily transit series** (incl. `Daily_Ports_Data`) | Daily counts, 2019-01-01 → November 2026 | The full global `Daily_Ports_Data` layer holds **5,920,355 records across 2,065 ports**. Query or filter it down to Persian Gulf, Arabian Sea, Red Sea and benchmark East–West corridor hubs |
| **Disruptions** | 132 GDACS red-alert natural disasters plus geopolitical events | `affectedports` holds several port IDs in one field (see §4) |
| **Climate scenarios** | Annual expected asset damage (USD millions) and downtime days across six hazard categories | — |

> **Operational note:** PortWatch daily feeds go down for scheduled maintenance every **Tuesday, 6:00–9:00 AM ET** (16:00–19:00 PKT while the US is on standard time). Schedule automated data pulls outside this window.

### 2.2 straits.live (independent tracker)

| File | Contents |
|---|---|
| `oil.csv` | Historical Brent and WTI prices |
| `events.csv` | War and diplomacy headlines, one row per headline |

---

## 3. Dashboard Design: Member Views

Each member builds **four connected visuals**, for **12 visuals in total**.

### 3.1 Summary

| Member | Dashboard view | Stakeholder decision supported |
|---|---|---|
| **Member 1** | Chokepoint Rerouting Monitor | Shows when maritime rerouting stabilises and measures how much traffic each corridor absorbs from the others |
| **Member 2** | Port and Pakistan Exposure | Shows which Pakistani ports, industries and trade shares face chronic disruption or climate downtime |
| **Member 3** | Commodity and Disruption Mechanics | *[DRAFT — confirm]* Measures how chokepoint transit collapses pass through to oil prices, and how long and how severe disruptions typically are, to inform pricing, hedging and recovery-time assumptions |

### 3.2 Member 1: Chokepoint Rerouting Monitor

| # | Visual | Primary data |
|---|---|---|
| 1.1 | Map of global chokepoint corridors, sized by transit delta | Chokepoints + daily transits |
| 1.2 | Daily time series for several chokepoints (Hormuz, Bab el-Mandeb, Suez, Cape of Good Hope) with a 7-day moving average | Daily transits |
| 1.3 | Tanker vs. cargo vessel mix, before vs. after February 2026 | Daily transits (vessel-class counts) |
| 1.4 | Boxplot of daily Hormuz transits, 2025 regime vs. 2026 regime | Daily transits (`chokepoint6`) |

**Decision supported:** shows when maritime rerouting stabilises and measures how much traffic each corridor absorbs from the others.

### 3.3 Member 2: Port and Pakistan Exposure

| # | Visual | Primary data |
|---|---|---|
| 2.1 | Scatter of each country's dependence on maritime imports and exports | Ports (`share_country_maritime_import`, `share_country_maritime_export`) |
| 2.2 | Treemap of dominant HS industries (`industry_top1/2/3`) tied to affected corridors | Ports |
| 2.3 | Vessel-class profiles: Karachi (`port543`) vs. Gwadar (`port431`) and regional hubs | Ports (vessel-class averages), `Daily_Ports_Data` |
| 2.4 | Climate-risk scatter of annual asset damage vs. downtime days | Climate scenarios |

**Decision supported:** shows which Pakistani ports, industries and trade shares face chronic disruption or climate downtime.

### 3.4 Member 3: Commodity and Disruption Mechanics

| # | Visual | Primary data |
|---|---|---|
| 3.1 | Timeline with two metrics, lining up Hormuz transits against Brent and WTI prices | Daily transits + `oil.csv` |
| 3.2 | Distributions of disruption duration by disaster type (EQ, TC, FL, OT) | Disruptions |
| 3.3 | Scatter of `n_affectedports` vs. `affectedpopulation`, coloured by GDACS alert severity | Disruptions |
| 3.4 | Timeline of headline events, clustered and deduplicated from `events.csv` | `events.csv` |

**Decision supported:** *[DRAFT — confirm]* measures how chokepoint transit collapses pass through to oil prices, and how long and how severe disruptions typically are, to inform pricing, hedging and recovery-time assumptions.

---

## 4. Data Quality and Cleaning (Task 4)

The sources come with several cleaning problems already built in, so Task 4 is straightforward to document:

| # | Issue | Field / source | Required treatment |
|---|---|---|---|
| 1 | **AIS distortion in conflict zones.** GPS jamming, AIS spoofing and vessels going dark. IMF PortWatch and downstream trackers both warn about this explicitly | Daily transit counts (Hormuz, Red Sea) | Do not read fewer AIS pings as zero physical ship movement. Flag affected periods and add caveats to low counts |
| 2 | **Several port IDs in one field** | `affectedports` (Disruptions) | Split the delimited field into one row per port before joining to Ports |
| 3 | **Provisional recent data** | `transits_provisional` (PortWatch daily feeds) | The newest rows are provisional and change in the weekly Tuesday revisions. Flag them and refresh after each revision |
| 4 | **Mixed Brent price basis** | `brent_basis` (straits.live `oil.csv` and status feeds) | The basis switches between futures and delayed EIA spot closes. Keep the basis as its own column and do not combine bases in one series without labelling them |
| 5 | **Duplicate event records** | `events.csv` (straits.live) | The file has one row per headline, so a single incident appears many times. Group the headlines into incidents before plotting |
