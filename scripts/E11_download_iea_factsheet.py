"""Q-E-36 (approved by Saneha): download the IEA Strait of Hormuz 2026 factsheet PDF with a sidecar."""
from E_common import ROOT, get, log, save_raw

URL = "https://iea.blob.core.windows.net/assets/c8248eba-8689-46d9-ae4b-b858b59c0f1c/StraitofHormuz2026-Factsheet.pdf"
out = ROOT / "data" / "raw" / "events" / "sources" / "StraitofHormuz2026-Factsheet.pdf"
if out.exists():
    print("exists, not downloaded again")
else:
    r = get(URL, {})
    save_raw(out, r, "IEA Strait of Hormuz 2026 factsheet (PDF)", None, "Q-E-36 download")
    log("scripts/E11_download_iea_factsheet.py", URL, str(out.relative_to(ROOT)), "-", f"{len(r.content)} bytes")
    print(r.status_code, len(r.content))
