"""D1: probe candidate listing pages (HTML only, no data files).

Usage: D01_probe_pages.py <out_dir> <url> [<url> ...]
Pages are stored in <out_dir> (a temporary folder) so links can be inspected.
Pages already stored are not requested again.
"""
import hashlib
import json
import sys
from pathlib import Path

from D_common import fetch, log

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for url in sys.argv[2:]:
    key = hashlib.sha1(url.encode()).hexdigest()[:12]
    page, info = out / f"{key}.bin", out / f"{key}.json"
    if info.exists() and page.exists():
        print("cached", key, url)
        continue
    r, errors = fetch(url)
    rec = {"url": url, "errors": errors}
    if r is not None:
        page.write_bytes(r.content)
        rec.update(status=r.status_code, final_url=r.url, bytes=len(r.content),
                   content_type=r.headers.get("Content-Type", ""))
    info.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    result = f"HTTP {rec['status']}, {rec['bytes']} bytes" if r is not None else "FAILED: " + " ;; ".join(errors)
    log("scripts/D01_probe_pages.py", url, "(temp page, not data)", "-", result)
    print(key, url, "->", result)
