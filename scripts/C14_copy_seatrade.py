"""Q-C-11 B: copy the browser-saved Seatrade article (original left) and read the 121 figure as written.

The saved page is untrusted data: it is only parsed as text. No network. The _files folder (scripts,
images) is not copied. Usage: python -I scripts/C14_copy_seatrade.py "<downloads folder>"
"""
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "data" / "raw" / "jmic_ukmto" / "imo"
INT = ROOT / "data" / "interim" / "jmic_ukmto"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
URL = "https://www.seatrade-maritime.com/security/iran-war-8-months-on-121-vessels-attacked-24-seafarers-killed"

found = sorted(Path(sys.argv[1]).glob("Iran war 8 months on*121 vessels*.html"))
assert len(found) == 1, found
src = found[0]
DEST.mkdir(exist_ok=True)
dst = DEST / "seatrade_iran_war_8_months_on.html"
if not dst.exists():
    shutil.copy2(src, dst)
digest = hashlib.sha256(dst.read_bytes()).hexdigest()
assert digest == hashlib.sha256(src.read_bytes()).hexdigest()


class Text(HTMLParser):
    """Visible text, one entry per block element; links stay inside their sentence."""
    BLOCK = {"p", "h1", "h2", "h3", "h4", "li", "div", "br", "figcaption", "time", "title"}

    def __init__(self):
        super().__init__()
        self.blocks, self.buf, self.skip = [], [], 0

    def flush(self):
        s = " ".join("".join(self.buf).split())
        if s:
            self.blocks.append(s)
        self.buf = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.skip += 1
        elif tag in self.BLOCK:
            self.flush()

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self.skip -= 1
        elif tag in self.BLOCK:
            self.flush()

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data)


page = dst.read_text(encoding="utf-8", errors="replace")
parser = Text()
parser.feed(page)
parser.flush()
hits = [b for b in dict.fromkeys(parser.blocks) if re.search(r"\b121\b|\b24 seafarers|\b34\b.*attack", b)]
dates = sorted(set(re.findall(r'"datePublished"\s*:\s*"([^"]+)"', page)))
saved_from = re.search(r"<!-- saved from url=\(\d+\)(\S+) -->", page)

side = Path(str(dst) + ".meta.json")
if not side.exists():
    side.write_text(json.dumps({
        "source": "Seatrade Maritime News article, saved by the user in a browser", "url": URL,
        "saved_from_comment": saved_from[1] if saved_from else "", "http_status": None, "rows": None, "sha256": digest,
        "download_utc": dt.datetime.fromtimestamp(src.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds"),
        "notes": "Q-C-11 B. HTML only; the _files folder was not copied. Original left in Downloads."}, indent=2), encoding="utf-8")
pd.DataFrame({"page_date_published": "; ".join(dates), "text_as_written": hits}).to_csv(INT / "c3_seatrade_text.csv", index=False)
stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C14_copy_seatrade.py | {src.parent.as_posix()}: saved Seatrade article | data/raw/jmic_ukmto/imo/, "
            f"c3_seatrade_text.csv | {len(hits)} text blocks with the figures | Original left. No network. |\n")
print("date", dates, "saved from", saved_from[1] if saved_from else None)
for h in hits:
    print("-", h)
