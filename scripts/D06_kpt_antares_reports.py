"""D2: open KPT's two plain-http report links, read-only GET (approved D1-A1).

Plain http: the content cannot be authenticated. Files already saved are not requested again.
"""
from D_common import RAW, fetch, log, save_raw, sha256

OUT = RAW / "kpt_antares"
OUT.mkdir(parents=True, exist_ok=True)
for name, q in [("kpt_antares_shipcargo", "shipcargo"), ("kpt_antares_teus", "tues")]:
    url = f"http://antares.kpt.gov.pk:90/dev60cgi/rwcgi60.exe?{q}"
    done = [p for p in OUT.glob(name + ".*") if not p.name.endswith(".meta.json")]
    if done:
        print("exists", done[0].name)
        continue
    r, errors = fetch(url, attempts=2, timeout=90)
    if r is None:
        log("scripts/D06_kpt_antares_reports.py", url, "-", "-", "FAILED: " + " ;; ".join(errors))
        print("FAILED", url, errors)
        continue
    ext = ".pdf" if r.content.startswith(b"%PDF") else ".html" if b"<html" in r.content[:2000].lower() else ".bin"
    path = OUT / (name + ext)
    save_raw(path, r, "KPT report link (D1-A1), plain http, not authenticated", None,
             "Content-Type: " + r.headers.get("Content-Type", ""))
    log("scripts/D06_kpt_antares_reports.py", url, path.relative_to(RAW.parents[2]).as_posix(), "-",
        f"{len(r.content)} bytes, {r.headers.get('Content-Type')}, sha256 {sha256(path)[:12]}")
    print("saved", path.name, len(r.content), r.headers.get("Content-Type"))
