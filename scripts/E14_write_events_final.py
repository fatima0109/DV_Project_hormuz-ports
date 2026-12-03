"""CP1-E2 answers (approved by Saneha): write data/raw/events/events_final.csv (17 events) and crisis_phase.csv.
Dates are Gulf Standard Time (UTC+4). Confidence and flags are carried over from events_candidates.csv."""
import pandas as pd

from E_common import ROOT, log

SCRIPT = "scripts/E14_write_events_final.py"
EVENTS = ROOT / "data" / "raw" / "events"
LAST = pd.Timestamp("2026-11-27")  # freeze date (amended D-09)
KEEP = ["E01", "E02", "E04", "E05", "E06", "E07", "E08", "E09", "E10",
        "E13", "E15", "E16", "E17", "E18", "E19", "E20", "E22"]
DECISION = {"E05": "Q-E-29 A", "E07": "Q-E-28 A", "E13": "Q-E-27 A", "E15": "Q-E-25 A", "E16": "Q-E-33 A",
            "E19": "Q-E-26: event on 8 Jul, not a phase boundary", "E20": "Q-E-34 B: 15 Jul in GST", "E22": "Q-E-30 A"}
ADD_NOTE = {
    "E02": "Both sources carry Reuters copy, so they are not independent.",
    "E13": "Officially launched 18 May (Jerusalem Post).",
    "E20": "Took effect 4 p.m. US Eastern on 14 Jul = 00:00 on 15 Jul GST. Both sources print 14 Jul.",
}
# phase, first day, last day, event that starts it
PHASES = [("Pre-war", None, "2026-02-27", ""), ("Shock", "2026-02-28", "2026-04-12", "E01"),
          ("Blockade", "2026-04-13", "2026-06-17", "E08"), ("MoU window", "2026-06-18", "2026-07-14", "E16"),
          ("Renewed conflict", "2026-07-15", "2026-11-27", "E20")]
EXPECTED_DAYS = [44, 66, 27, 136]

c = pd.read_csv(EVENTS / "events_candidates.csv", keep_default_na=False)
f = c[c.event_id.isin(KEEP)].copy()
assert list(f.event_id) == KEEP
i = f.event_id == "E20"
f.loc[i, "event_date"] = "2026-07-15"
f.loc[i, "date_alternative"] = "2026-07-14 (US Eastern / Iran date); 2026-07-13 (announcement)"
for k, v in ADD_NOTE.items():
    j = f.event_id == k
    f.loc[j, "note"] = (f.loc[j, "note"] + " " + v).str.strip()
f["decision"] = ["; ".join(x for x in ("Q-E-24 D", DECISION.get(e, "")) if x) for e in f.event_id]
starts = {e: p for p, _, _, e in PHASES if e}
f["starts_phase"] = f.event_id.map(starts).fillna("")
d = pd.to_datetime(f.event_date)
f["crisis_phase"] = [next(p for p, a, b, _ in PHASES if (a is None or x >= pd.Timestamp(a)) and x <= pd.Timestamp(b)) for x in d]

rows = []
for p, a, b, e in PHASES:
    days = (pd.Timestamp(b) - pd.Timestamp(a)).days + 1 if a else None
    ev = f[f.event_id == e]
    if e:
        assert ev.event_date.iloc[0] == a and ev.confidence.iloc[0] == "high", (p, e)
    rows.append({"phase": p, "start_date": a or "", "end_date": b, "days": days, "start_event_id": e,
                 "start_event_confidence": ev.confidence.iloc[0] if e else ""})
ph = pd.DataFrame(rows).astype({"days": "Int64"})
if list(ph.days.dropna()) != EXPECTED_DAYS or pd.Timestamp(PHASES[-1][2]) != LAST:
    raise SystemExit(f"STOP: phase days {list(ph.days.dropna())} differ from {EXPECTED_DAYS}; nothing written")
assert len(f) == 17 and f.event_date.is_monotonic_increasing

f.to_csv(EVENTS / "events_final.csv", index=False, encoding="utf-8")
ph.to_csv(EVENTS / "crisis_phase.csv", index=False, encoding="utf-8")
log(SCRIPT, "events_candidates.csv + CP1-E2 answers", "data/raw/events/events_final.csv, crisis_phase.csv",
    f"{len(c)} -> {len(f)}; phases {len(ph)}", "Q-E-24 D list; E20 = 15 Jul GST; days 44/66/27/136")
print(f[["event_id", "event_date", "type", "confidence", "crisis_phase", "starts_phase"]].to_string(index=False))
print(ph.to_string(index=False))
print(f.confidence.value_counts().to_dict(), f.candidate_origin.value_counts().to_dict())
