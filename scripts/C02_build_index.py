"""C1: build data/raw/jmic_ukmto/index.csv from the mscio.eu JMIC folder page and search hits.

Makes no network requests: reads the saved mscio listing page and the search hits. No PDFs.
The listing page was saved with curl on 3 Dec 2026; python-requests got HTTP 403 from mscio.eu.
londonpandi.com and ukmto.org returned HTTP 403 and are not requested.
search_hits_20261203.csv was transcribed by the agent from web search results (URLs not fetched).
"""
import datetime as dt
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import unquote

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
LISTING = BASE / "listing"
HITS = LISTING / "search_hits_20261203.csv"
PAGE = LISTING / "mscio_jmic_advisories.html"
PAGE_URL = "https://mscio.eu/folder/documents/JMIC%20Advisories/"
LOG = ROOT / "reports" / "agent_log_C.md"
FREEZE = dt.date(2026, 11, 27)
PKT = dt.timezone(dt.timedelta(hours=5))
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def log(inp, out, rows, notes):
    stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"| {stamp} | C02_build_index.py | {inp} | {out} | {rows} | {notes} |\n")


def write_meta(path, url, status, rows, notes, when):
    Path(str(path) + ".meta.json").write_text(json.dumps({
        "source": "JMIC listing", "url": url, "download_utc": when, "http_status": status,
        "rows": rows, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "notes": notes},
        indent=2), encoding="utf-8")


def now_utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def date_from_name(text):
    """Day + month name found in a file name or title. Returns (date or None, year_written)."""
    s = unquote(text.split("?")[0]).lower()
    m = re.search(r"(?<!\d)(\d{1,2})[ _\-]*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
                  r"(?:[ _\-]*(20\d\d))?", s)
    if not m:
        return None, False
    year = int(m.group(3)) if m.group(3) else 2026
    return dt.date(year, MONTHS[m.group(2)], int(m.group(1))), bool(m.group(3))


if not PAGE.exists():
    raise SystemExit(f"Missing saved listing page {PAGE}. mscio.eu refused python-requests (HTTP 403); not re-requested.")

text = PAGE.read_text(encoding="utf-8")
entries = re.findall(r'<td><a title="([^"]*)"[^>]*href="([^"]+\.pdf)"[^>]*>.*?</td>\s*<td>(.*?)</td>',
                     text, re.S)
assert len(entries) == len(re.findall(r'href="[^"]*\.pdf"', text)), "unparsed PDF links"

mscio, excluded = [], []
for title, href, uploaded in entries:
    title, name = html.unescape(title), href.rsplit("/", 1)[1]
    url = "https://mscio.eu" + href
    upd = re.match(r"Update_(\d{3})", name)
    note26 = re.match(r"JMIC_Advisory_Note_(\d{3})-?26", name)
    if name.startswith("JMIC_Advisory_Note_Update_01_"):
        kind, number = "update", "001"
    elif upd:
        kind, number = "update", upd.group(1)
    elif note26:
        kind, number = "advisory_note", note26.group(1) + "-26"
    elif name.startswith("001_JMIC_Advisory_Note_28_FEB_2026"):
        kind, number = "base_note", "001-26"
    else:
        excluded.append({"file": name, "uploaded": uploaded.strip(),
                         "reason": "older series (2025) or not a 2026 JMIC advisory note/update"})
        continue
    mscio.append({"doc_type": kind, "number": number, "url": url, "title": title,
                  "uploaded": uploaded.strip()})

hits = pd.read_csv(HITS, dtype=str)
hits["number"] = [n.zfill(3) if t == "update" else n for t, n in zip(hits.doc_type, hits.number)]
if not Path(str(HITS) + ".meta.json").exists():
    write_meta(HITS, "web search (several queries, 3 Dec 2026)", 200, len(hits),
               "Hand-transcribed by the agent from search result links. None of these URLs was fetched.",
               now_utc())

keys = {(r["doc_type"], r["number"]) for r in mscio} | set(zip(hits.doc_type, hits.number))
rows = []
for kind, number in keys:
    m = [r for r in mscio if (r["doc_type"], r["number"]) == (kind, number)]
    h = hits[(hits.doc_type == kind) & (hits.number == number)]
    official = h[h.url.str.startswith("https://www.ukmto.org/")].url.tolist()
    other = h[~h.url.str.startswith("https://www.ukmto.org/")].url.tolist()
    mirrors = [r["url"] for r in m] + other
    found = []
    if m:
        found.append("mscio.eu JMIC folder listing")
    if len(h):
        found.append("web search result (URL not fetched)")
    date, source = None, ""
    candidates = ([(r["title"], "title") for r in m] + [(r["url"].rsplit("/", 1)[1], "filename (mirror)") for r in m]
                  + [(u.rsplit("/", 1)[1], "filename (UKMTO url)") for u in official]
                  + [(u.rsplit("/", 1)[1], "filename (other mirror url)") for u in other])
    for value, label in candidates:
        d, has_year = date_from_name(value)
        if d:
            date, source = d, label + ("" if has_year else "; year 2026 not written")
            break
    rows.append({
        "update_no": number if kind == "update" else "",
        "date_in_title": date.isoformat() if date else "",
        "url": official[0] if official else "",
        "mirror_url": " ; ".join(mirrors),
        "found_on": " + ".join(found),
        "after_freeze": ("yes" if date > FREEZE else "no") if date else "unknown",
        "date_source": source,
        "doc_type": kind,
        "note_no": "" if kind == "update" else number,
    })

df = pd.DataFrame(rows).sort_values(["doc_type", "update_no", "note_no"],
                                    key=lambda s: s.map({"base_note": "0", "update": "1", "advisory_note": "2"}).fillna(s))
df.to_csv(BASE / "index.csv", index=False)
have = {int(x) for x in df.update_no if x}
missing = [n for n in range(1, max(have) + 1) if n not in have]
pd.DataFrame({"update_no": [f"{n:03d}" for n in missing]}).to_csv(BASE / "missing_numbers.csv", index=False)
pd.DataFrame(excluded).to_csv(BASE / "listing_excluded.csv", index=False)
log("mscio listing page + search_hits_20261203.csv", "index.csv, missing_numbers.csv, listing_excluded.csv",
    f"{len(entries)} links + {len(hits)} hits -> {len(df)} index rows",
    f"updates indexed {len(have)}, missing numbers {len(missing)}, {len(excluded)} listing links not indexed. No PDFs.")
print(df[["doc_type", "update_no", "note_no", "date_in_title", "after_freeze", "found_on"]].to_string(index=False))
print("missing", missing)
print("excluded", len(excluded))
for e in excluded:
    print(" ", e["file"])
