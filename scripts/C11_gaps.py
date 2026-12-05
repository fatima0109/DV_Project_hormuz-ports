"""Q-C-7 A: record the remaining gaps, with counts from the running totals. No network, nothing changed.

unexplained = (stated total of this update) - (stated total of previous available update) - (incident rows
in this update's table). Update 110's stated total (167) was corrected to 166 by Updates 111 and 112;
both values are kept. Run: python -I scripts/C11_gaps.py
"""
import datetime as dt
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INT = ROOT / "data" / "interim" / "jmic_ukmto"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
CORRECTED = {110: 166}  # source: section 4A note in Updates 111 and 112

rows = pd.read_csv(INT / "incidents_extracted_raw.csv", dtype=str).fillna("")
pp = pd.read_csv(INT / "c2_per_pdf.csv", dtype=str).fillna("")
pp["n"] = pp.update_no.astype(int)
count = rows[rows.row_type == "incident"].groupby(rows.update_no.astype(int)).size()
missing = [n for n in range(80, 119) if n not in set(pp.n)]

out, prev = [], None
for r in pp.sort_values("n").itertuples():
    stated = int(r.stated_total)
    used = CORRECTED.get(r.n, stated)
    if prev is not None:
        found = int(count.get(r.n, 0))
        skipped = [m for m in missing if prev[0] < m < r.n]
        out.append({"from_update": f"{prev[0]:03d}", "to_update": f"{r.n:03d}", "report_date": r.report_date,
                    "total_from_used": prev[1], "total_to_stated": stated, "total_to_used": used,
                    "increase": used - prev[1], "incident_rows_in_to": found, "unexplained": used - prev[1] - found,
                    "missing_updates_between": " ".join(f"{m:03d}" for m in skipped),
                    "stated_new": r.stated_new})
    prev = (r.n, used)
out = pd.DataFrame(out)
out.to_csv(INT / "c2_gaps.csv", index=False)

refs = set()
for s in rows[rows.table_type == "since_last_report"].date_raw:
    refs |= {int(x) for x in re.findall(r"UKMTO(?:WARNING)?(\d{3})-", re.sub(r"\s+", "", s))}
absent = [n for n in range(105, max(refs) + 1) if n not in refs]
pd.DataFrame({"ukmto_ref_not_in_any_later_table": absent}).to_csv(INT / "c2_absent_refs.csv", index=False)

stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C11_gaps.py | c2_per_pdf.csv, incidents_extracted_raw.csv | c2_gaps.csv, c2_absent_refs.csv | "
            f"{len(pp)} PDFs -> {len(out)} steps | Missing updates {', '.join(f'{m:03d}' for m in missing)}; "
            f"unexplained increase across them: {int(out[out.missing_updates_between != ''].unexplained.sum())}. |\n")
print("missing", missing)
print(out[(out.missing_updates_between != "") | (out.unexplained != 0) | (out.total_to_stated != out.total_to_used)].to_string(index=False))
print("sum increase 080->last", out.increase.sum(), "rows", out.incident_rows_in_to.sum(), "absent refs", absent)
