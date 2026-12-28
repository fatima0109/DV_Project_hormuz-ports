# Pending decisions · Lane P (flow writers)

Proposed rows for `docs/05_decisions_log.md` and open questions. Not applied to the log; a human copies what is approved.

## flow_incidents.tfl (P08, 8 Dec 2026)

- **Q-P-1 · S25 "rename back" vs S34/S35.** S25 says replace `incident_zone` by `incident_zone_final` and rename it back to `incident_zone`; S34 then joins on `incident_zone_final` and S35 renames `incident_zone_final` to `incident_zone`. Both cannot hold. Built: `incident_zone_final` keeps its name until S35 (as S34 and S35 need); the keyword `incident_zone` is removed in S35. Output is the same either way. Option A: keep as built (suggested). Option B: edit the sheet. Status: WAITING (Lane C, Saneha).
- **Q-P-2 · S12 removes `last_seq`, which does not exist in that branch.** `last_seq` stays on the S07/S08 branch; S10 brings only S09's fields. A Remove of a missing field may raise an alert in Prep, so it is left out. S12 also removes `update_no-1` and `page-1` (brought by the S10 join; the sheet would drop them at S35). Option A: as built (suggested). Status: WAITING.
- **Q-P-3 · Extra fields removed early.** S09 gets a `(fields)` step removing `update_no-1`, so that the S10 join can name the fragment cells `<cell>-1` without a clash. Lookup tables get a Clean step `<table> fields` between their Input and the Join that keeps only the fields the sheet names (the sheet says to do it in the Input step; the generator never changes an Input node). Duplicate join keys `<key>-1` are removed directly after each join. No row or output value changes. Option A: as built (suggested). Status: WAITING.
- **Q-P-4 · S14b fallback not built.** S14 is built with `\s+`. If line breaks remain on screen, the S14b pattern has to be typed into the six S14 fields in Prep (or the writer changed). Status: check on screen.
- **Q-P-5 · Fallbacks in S02, S23, I2 not built.** Only the main formulas are written; the fallbacks are used only if Prep refuses them on screen. Status: check on screen.
- **Proposed log row:** `D-P-x | 8 Dec 2026 | flow_incidents.tfl built by P08 from build_sheet_incidents.md; deviations Q-P-1..Q-P-3 | Saneha | R`.

## flow_ports.tfl (P07, 8 Dec 2026)

- **Q-P-6 · Column order.** To get the sheet's order, the writer changes the profile ordinals of the dim_port Input fields `port_name_std`, `zone`, `dist_hormuz_km`, `context_only` in `displaySettings` (the Input node itself is unchanged), gives `port_id` (renamed) the ordinal of `portid`, and places the five flags after `context_only`. Whether a joined field keeps its Input key is not confirmed. If the CSV comes out in another order, the reference comparison is by name, so values are unaffected. Status: check on screen.
- **Proposed log row:** `D-P-y | 8 Dec 2026 | flow_ports.tfl built by P07 from build_sheet_ports.md; steps 18 and 19 each two Clean steps, step 26 a filter Clean step plus an Aggregate | Fatima | R`.
