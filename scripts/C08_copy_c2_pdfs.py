"""C2: copy the approved, browser-downloaded PDFs into data/raw/jmic_ukmto/pdf/ (originals left).

Document set (Q-C-6 C): Update 080 + Updates 081-118. No network requests.
Usage: python -I scripts/C08_copy_c2_pdfs.py "<downloads folder>"
"""
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import pandas as pd
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
PDF, LISTING, SAMPLES = BASE / "pdf", BASE / "listing", BASE / "samples"
LOG = ROOT / "reports" / "agent_log_C.md"
SRC = Path(sys.argv[1])
PKT = dt.timezone(dt.timedelta(hours=5))
idx = pd.read_csv(BASE / "index.csv", dtype=str).fillna("")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def number_of(name):
    m = (re.match(r"Update[ _](\d{3})", name) or re.match(r"JMIC_Advisory_Update_(\d{3})", name)
         or re.match(r"JMIC Advisory Update (\d{3})", name))
    return int(m[1]) if m else None


def copy(src, dst, source, url, rows, notes):
    if not dst.exists():
        shutil.copy2(src, dst)
    assert sha(src) == sha(dst), f"copy differs: {dst}"
    side = Path(str(dst) + ".meta.json")
    if not side.exists():
        side.write_text(json.dumps({
            "source": source, "url": url, "http_status": None, "rows": rows, "sha256": sha(dst),
            "download_utc": dt.datetime.fromtimestamp(src.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds"),
            "notes": notes}, indent=2), encoding="utf-8")


found = {}
for folder in (SAMPLES, SRC):
    for p in sorted(folder.glob("*.pdf")):
        n = number_of(p.name)
        if n and 80 <= n <= 118:
            if n in found and sha(found[n]) != sha(p):
                raise SystemExit(f"two different files for update {n}: {found[n]} / {p}")
            found.setdefault(n, p)

PDF.mkdir(exist_ok=True)
manifest = []
for n, src in sorted(found.items()):
    assert src.read_bytes()[:5] == b"%PDF-", src
    with pdfplumber.open(src) as pdf:
        pages = len(pdf.pages)
        cover = re.sub(r"\s+", " ", pdf.pages[0].extract_text() or "")[:400]
    shown = re.search(r"Update\s*#?\s*0?(\d{2,3})", cover, re.I)
    date = re.search(r"(?:0?1\s*(?:March|Mar))\W+(\d{1,2}\s*[A-Z][a-z]+\s*2026)", cover)
    r = idx[(idx.doc_type == "update") & (idx.update_no == f"{n:03d}")]
    url = (r.url.iloc[0] or r.mirror_url.iloc[0]) if len(r) else ""
    copy(src, PDF / src.name, "JMIC advisory note, downloaded by the user in a browser", url, pages,
         "rows = PDF pages. url is the index.csv link; the browser download itself was not observed.")
    manifest.append({"update_no": f"{n:03d}", "file": src.name, "pages": pages,
                     "cover_number": shown[1].zfill(3) if shown else "", "cover_end_date": date[1] if date else "",
                     "index_date": r.date_in_title.iloc[0] if len(r) else "", "bytes": src.stat().st_size,
                     "sha256": sha(src)})
manifest = pd.DataFrame(manifest)
(ROOT / "data" / "interim" / "jmic_ukmto").mkdir(exist_ok=True)
manifest.to_csv(ROOT / "data" / "interim" / "jmic_ukmto" / "c2_manifest.csv", index=False)

page = SRC / "UKMTO.html"
copy(page, LISTING / "UKMTO_advisories.html", "UKMTO JMIC advisories page, saved by the user",
     "https://www.ukmto.org/partner-products/jmic-products/jmic-advisories", None,
     "Saved as UKMTO.html; renamed on copy. Year sections collapsed: report counts only.")
post = SRC / "2086455851116638398.htm"
if post.exists():
    copy(post, LISTING / post.name, "X post by UKMTO about advisory 082, saved by the user",
         "https://x.com/UK_MTO/status/2086455851116638398", None, "Saved page; contains the 082 PDF link.")

missing = [f"{n:03d}" for n in range(80, 119) if n not in found]
stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C08_copy_c2_pdfs.py | {SRC.as_posix()} + samples/ | pdf/, listing/, c2_manifest.csv | "
            f"{len(manifest)} PDFs | Missing from 080-118: {', '.join(missing)}. Originals left. No network. |\n")
print(manifest.drop(columns=["sha256"]).to_string(index=False))
print("missing", missing)
print("duplicate content:", manifest[manifest.sha256.duplicated(keep=False)].update_no.tolist())
