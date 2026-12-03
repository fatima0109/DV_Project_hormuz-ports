"""D1: turn the cached PBS external-trade page into a list of file links (nothing downloaded).

Usage: D04_pbs_file_listing.py <pages_dir used by D01>
Output: data/interim/D/pbs_import_file_links.csv
"""
import csv
import hashlib
import re
import sys
from pathlib import Path

from D_common import INTERIM, log

PAGE = "https://www.pbs.gov.pk/external-trade-statistics/"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

key = hashlib.sha1(PAGE.encode()).hexdigest()[:12]
body = (Path(sys.argv[1]) / f"{key}.bin").read_text("utf-8", "replace")
rows = {}
for url in re.findall(r'https?://[^"\'<>]+?\.(?:pdf|xlsx)', body):
    name = url.rsplit("/", 1)[1]
    m = re.match(r"import[^a-z0-9]*([a-z]+)[^0-9]*(20\d\d)", name, re.I)
    if not m:
        continue
    prefix = m.group(1).lower()[:3]
    prefix = {"feb": "feb"}.get(prefix, prefix)
    if prefix not in MONTHS:
        continue
    period = f"{m.group(2)}-{MONTHS.index(prefix) + 1:02d}"
    rows[(period, url)] = name

INTERIM.mkdir(parents=True, exist_ok=True)
out = INTERIM / "pbs_import_file_links.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["period", "file_name", "url", "found_on"])
    for (period, url), name in sorted(rows.items()):
        w.writerow([period, name, url, PAGE])

summ = sorted({(u.rsplit("/", 1)[1], u) for u in re.findall(r'https?://[^"\'<>]+?\.(?:pdf|xlsx)', body)
               if re.match(r"summary_(november_2024|may_2025)", u.rsplit("/", 1)[1], re.I)})
with (INTERIM / "pbs_summary_links.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["file_name", "url", "found_on"])
    w.writerows([n, u, PAGE] for n, u in summ)
print("summary links:", [n for n, _ in summ])

periods = sorted({p for p, _ in rows if p >= "2024-01"})
wanted = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-10"]
missing = [p for p in wanted if p not in periods]
log("scripts/D04_pbs_file_listing.py", PAGE, "data/interim/D/pbs_import_file_links.csv", len(rows),
    f"2024-01..2026-10: {len(wanted) - len(missing)}/{len(wanted)} months have an Import_ file link; missing {missing}")
print(len(rows), "links; missing 2024-01..2026-10:", missing)
print("by year:", {y: sum(p.startswith(y) for p, _ in rows) for y in sorted({p[:4] for p, _ in rows})})
