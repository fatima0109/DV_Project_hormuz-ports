"""D2: download the approved PBS monthly import files (Q-D-4 A, Q-D-6).

  D08_pbs_download.py first     first file only (Jan 2024); stops if petroleum value/quantity is missing
  D08_pbs_download.py rest      the other Jan 2024 - Oct 2026 files and the 12 files for 2023
  D08_pbs_download.py summaries summary files for Nov 2024 and May 2025 (to be SHOWN, not used)

November 2026 is never requested. Files already saved are skipped.
"""
import csv
import sys
import time

import openpyxl
import pdfplumber

from D_common import INTERIM, RAW, fetch, log, save_raw, sha256

OUT = RAW / "pbs"
BASE = "https://www.pbs.gov.pk"


def links():
    with (INTERIM / "pbs_import_file_links.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by = {}
    for r in rows:
        if "2023-01" <= r["period"] <= "2026-10":
            by.setdefault(r["period"], []).append(r["url"])
    return by


def path_for(period, url, kind="import"):
    return OUT / f"{kind}_{period}.{url.rsplit('.', 1)[1].lower()}"


def get(period, url, kind="import"):
    path = path_for(period, url, kind)
    if path.exists():
        return path
    r, errors = fetch(url, attempts=2, timeout=120)
    if r is None or not (r.content.startswith(b"%PDF") or r.content.startswith(b"PK")):
        why = " ;; ".join(errors) if r is None else f"unexpected type {r.headers.get('Content-Type')}"
        log("scripts/D08_pbs_download.py", url, "-", "-", f"FAILED {period}: {why}")
        print("FAILED", period, url, why)
        return None
    OUT.mkdir(parents=True, exist_ok=True)
    save_raw(path, r, f"PBS external trade, {kind} file {period}", None, "approved: D1-A2, Q-D-4, Q-D-6")
    log("scripts/D08_pbs_download.py", url, path.relative_to(RAW.parents[2]).as_posix(), "-",
        f"{len(r.content)} bytes, sha256 {sha256(path)[:12]}")
    time.sleep(2)
    return path


def text_of(path):
    if path.suffix == ".pdf":
        with pdfplumber.open(path) as d:
            return "\n".join(p.extract_text() or "" for p in d.pages)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    return "\n".join(" ; ".join(str(v) for v in row if v is not None) for ws in wb.worksheets for row in ws.iter_rows(values_only=True))


mode = sys.argv[1]
by = links()
if mode == "first":
    p = get("2024-01", by["2024-01"][0])
    if p is None:
        sys.exit(1)
    t = text_of(p)
    lines = t.split("\n")
    i = next((n for n, l in enumerate(lines) if "PETROLEUM GROUP" in l.upper()), None)
    ok = i is not None and "QUANTITY" in t.upper() and ("VALUE" in t.upper() or "RUPEES" in t.upper())
    print("petroleum group found:", i is not None, "| quantity header:", "QUANTITY" in t.upper())
    print("\n".join(lines[:14]))
    if i is not None:
        print("....")
        print("\n".join(lines[i - 2:i + 14]))
    log("scripts/D08_pbs_download.py", p.name, "-", "-", "first-file check " + ("PASS" if ok else "FAIL: stop"))
    sys.exit(0 if ok else 2)
elif mode == "rest":
    if not path_for("2024-01", by["2024-01"][0]).exists():
        sys.exit("run 'first' before 'rest'")
    failed = [per for per, urls in sorted(by.items()) if get(per, urls[0]) is None]
    print("periods:", len(by), "failed:", failed, "multiple links:", {p: len(u) for p, u in by.items() if len(u) > 1})
else:
    for period, name in [("2024-11", "Summary_November_2024.pdf"), ("2024-11", "Summary_November_2024_Updated.pdf"),
                         ("2025-05", "Summary_May_2025-1.xlsx"), ("2025-05", "Summary_May_2025_Revised.xlsx")]:
        key = "summary" + ("_revised" if ("Updated" in name or "Revised" in name) else "")
        with (INTERIM / "pbs_summary_links.csv").open(encoding="utf-8") as f:
            url = next(r["url"] for r in csv.DictReader(f) if r["file_name"] == name)
        p = get(period, url, key)
        print(period, key, p)
