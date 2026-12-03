"""D2: KPT quarterly newsletters from 2024 on, to collect official vessel-call figures (D1-A4).

No pre-2024 issue is requested. The Apr-Jun 2026 issue is already in samples/.
"""
import time
from urllib.parse import quote

from D_common import RAW, fetch, log, save_raw, sha256

OUT = RAW / "kpt_newsletters"
BASE = "https://kpt.gov.pk/uploads/NewsLetters/"
FILES = [  # (saved name, file name exactly as linked on kpt.gov.pk/newsletters/)
    ("KPT_newsletter_vol48_30-07-2024.pdf", "FINAL PDF KPT Newsletter 30-07-2024_c_a26d.pdf"),
    ("KPT_newsletter_jul-sep_2024.pdf", "Final PDF KPT Newsletter (July-Sept)_86be.pdf"),
    ("KPT_newsletter_jan-mar_2025.pdf", "KPT Newsletter (Jan-Mar 2025)_a957.pdf"),
    ("KPT_newsletter_apr-jun_2025.pdf", "KPT Newsletter (Apr-Jun 2025)_770e.pdf"),
    ("KPT_newsletter_jul-sep_2025.pdf", "jul-sep 2025_93d90d4a.pdf"),
    ("KPT_newsletter_oct-dec_2025.pdf", "oct - dec 2025_e40d3d39.pdf"),
    ("KPT_newsletter_jan-mar_2026.pdf", "jan - mar 2026_fa895b9e.pdf"),
]
OUT.mkdir(parents=True, exist_ok=True)
for name, remote in FILES:
    path = OUT / name
    url = BASE + quote(remote, safe="()")
    if path.exists():
        print("exists", name)
        continue
    r, errors = fetch(url, attempts=2, timeout=240)
    if r is None or not r.content.startswith(b"%PDF"):
        why = " ;; ".join(errors) if r is None else f"unexpected type {r.headers.get('Content-Type')}"
        log("scripts/D09_kpt_newsletters.py", url, "-", "-", "FAILED: " + why)
        print("FAILED", name, why)
        continue
    save_raw(path, r, "KPT quarterly newsletter (D1-A4)", None, "official vessel-call figures")
    log("scripts/D09_kpt_newsletters.py", url, f"data/raw/pakistan_official/kpt_newsletters/{name}", "-",
        f"{len(r.content)} bytes, sha256 {sha256(path)[:12]}")
    print("saved", name, len(r.content))
    time.sleep(3)
