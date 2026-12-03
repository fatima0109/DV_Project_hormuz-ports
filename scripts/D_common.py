"""Shared helpers for Lane D scripts."""
import datetime as dt
import hashlib
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "pakistan_official"
SAMPLES = RAW / "samples"
INTERIM = ROOT / "data" / "interim" / "D"
LOG = ROOT / "reports" / "agent_log_D.md"
PKT = dt.timezone(dt.timedelta(hours=5))
UA = {"User-Agent": "Mozilla/5.0 (compatible; student-research-fetch)"}


def log(script, inp, out, rows, notes):
    stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
    clean = [str(x).replace("|", "/").replace("\n", " ") for x in (script, inp, out, rows, notes)]
    with LOG.open("a", encoding="utf-8") as f:
        f.write("| " + stamp + " | " + " | ".join(clean) + " |\n")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fetch(url, attempts=2, timeout=60):
    """GET with TLS verification on. Returns (response or None, list of exact errors).

    At most two attempts (rule 10 and D-Q5); no bot protection is bypassed.
    """
    errors = []
    for _ in range(attempts):
        time.sleep(1.0)
        try:
            r = requests.get(url, headers=UA, timeout=timeout)
            if r.status_code == 200:
                return r, errors
            errors.append(f"HTTP {r.status_code} {r.reason}")
        except requests.RequestException as e:
            errors.append(f"{type(e).__name__}: {e}"[:400])
    return None, errors


def save_raw(path, response, source, rows, notes):
    """Write the response bytes unchanged plus the .meta.json sidecar."""
    path.write_bytes(response.content)
    meta = {
        "source": source,
        "url": response.url,
        "download_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "http_status": response.status_code,
        "rows": rows,
        "sha256": sha256(path),
        "notes": notes,
    }
    Path(str(path) + ".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
