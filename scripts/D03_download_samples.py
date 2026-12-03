"""D1: download the small sample files approved under D-Q1 (one per source family).

Files already present are not requested again. Raw bytes are saved unchanged.
"""
from D_common import SAMPLES, fetch, log, save_raw, sha256

SAMPLE_FILES = [
    ("KPT", "KPT_newsletter_apr-jun_2026.pdf",
     "https://kpt.gov.pk/uploads/NewsLetters/apr-jun%202026_effcf56d.pdf"),
    ("PBS", "PBS_Revised_Summary_October-2026.xlsx",
     "https://www.pbs.gov.pk/wp-content/uploads/2020/07/Revised_Summary_October-2026.xlsx"),
    ("MoMA", "MoMA_yearbook_2024-25.pdf",
     "https://moma.gov.pk/SiteImage/Misc/files/YEAR%20BOOK%202024-2025.pdf"),
]

SAMPLES.mkdir(parents=True, exist_ok=True)
for family, name, url in SAMPLE_FILES:
    path = SAMPLES / name
    if path.exists():
        print("exists", name)
        continue
    # The KPT and MoMA files already failed once on HEAD (HTTP 500), so one GET each (D-Q5).
    r, errors = fetch(url, attempts=1 if family in ("KPT", "MoMA") else 2, timeout=180)
    if r is None:
        log("scripts/D03_download_samples.py", url, "-", "-", "FAILED: " + " ;; ".join(errors))
        print("FAILED", name, errors)
        continue
    magic = b"%PDF" if name.endswith(".pdf") else b"PK"
    if not r.content.startswith(magic):
        log("scripts/D03_download_samples.py", url, "-", "-",
            f"FAILED: not the expected file type ({r.headers.get('Content-Type')}), {len(r.content)} bytes, nothing saved")
        print("WRONG TYPE", name, r.headers.get("Content-Type"), len(r.content))
        continue
    save_raw(path, r, f"{family} sample (D-Q1)", None, "D1 sample to check coverage; not transcribed data")
    log("scripts/D03_download_samples.py", url, f"data/raw/pakistan_official/samples/{name}", "-",
        f"{len(r.content)} bytes, sha256 {sha256(path)[:12]}")
    print("saved", name, len(r.content))
