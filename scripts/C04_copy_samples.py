"""Copy the 5 browser-saved sample PDFs and the saved UKMTO listing page into data/raw/.

Originals are left in place. Existing copies are skipped. No network requests.
Usage: python -I scripts/C04_copy_samples.py "<folder holding the saved files>"
"""
import datetime as dt
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
LOG = ROOT / "reports" / "agent_log_C.md"
SRC = Path(sys.argv[1])
PKT = dt.timezone(dt.timedelta(hours=5))
INDEX_URLS = {  # links given to the user, taken from index.csv; the browser download itself was not observed
    "040": "Update_040_JMIC_Advisory_Note_03_May.pdf",
    "053": "Update_053_JMIC_Advisory_Note_02_June.pdf",
    "073": "Update 073 JMIC Advisory Note 19 July.pdf",
    "080": "Update 080 JMIC Advisory Note 04 August.pdf",
    "117": "JMIC_Advisory_Update_117_26 Nov.pdf",
}

import pandas as pd
index = pd.read_csv(BASE / "index.csv", dtype=str).fillna("")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(src, dst, meta):
    new = not dst.exists()
    if new:
        shutil.copy2(src, dst)
    assert sha(src) == sha(dst), f"copy differs: {dst}"
    side = Path(str(dst) + ".meta.json")
    if not side.exists():
        meta.update(sha256=sha(dst), download_utc=dt.datetime.fromtimestamp(
            src.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds"))
        side.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return "copied" if new else "skipped (exists)"


for number, name in INDEX_URLS.items():
    src, dst = SRC / name, BASE / "samples" / name
    assert src.read_bytes()[:5] == b"%PDF-", f"not a PDF: {src}"
    with pdfplumber.open(src) as pdf:
        pages = len(pdf.pages)
    r = index[index.update_no == number].iloc[0]
    state = copy(src, dst, {
        "source": "JMIC advisory note, saved by the user in a browser", "url": r.url or r.mirror_url,
        "http_status": None, "rows": pages,
        "notes": "rows = PDF pages. url is the index.csv link given to the user; HTTP status not observed. "
                 "download_utc = saved file's modification time."})
    print(number, state, pages, "pages", dst.stat().st_size, sha(dst)[:12])

page, folder = SRC / "JMIC Products.html", SRC / "JMIC Products_files"
state = copy(page, BASE / "listing" / page.name, {
    "source": "UKMTO JMIC products page, saved by the user in a browser",
    "url": "https://www.ukmto.org/partner-products/jmic-products", "http_status": None, "rows": None,
    "notes": "url is the link given to the user. download_utc = saved file's modification time."})
if folder.is_dir() and not (BASE / "listing" / folder.name).exists():
    shutil.copytree(folder, BASE / "listing" / folder.name)
print("listing", state, page.stat().st_size, "folder files:", sum(1 for _ in folder.rglob("*")))

stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C04_copy_samples.py | {SRC.as_posix()} | samples/ (5 PDFs), listing/JMIC Products.html + _files "
            "| 6 -> 6 | Copied, sha256 equal to originals; originals left. Files saved by the user in a browser. |\n")
