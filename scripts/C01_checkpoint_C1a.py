"""CP1-C1a: report that ukmto.org blocks scripted access. Makes no network requests.

Reads the two 403 responses saved by the probe (curl, 3 Dec 2026) and builds the checkpoint.
"""
import base64
import datetime as dt
import hashlib
import html
import io
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LISTING = ROOT / "data" / "raw" / "jmic_ukmto" / "listing"
OUT = ROOT / "reports" / "checkpoints" / "CP1-C1a.html"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
PROBES = [("ukmto_home_403.html", "https://www.ukmto.org/"),
          ("ukmto_robots_403.html", "https://www.ukmto.org/robots.txt")]

rows, excerpts = [], []
for name, url in PROBES:
    path = LISTING / name
    body = path.read_bytes()
    text = body.decode("utf-8", errors="replace")
    sha = hashlib.sha256(body).hexdigest()
    title = re.search(r"<title>(.*?)</title>", text, re.S).group(1).strip()
    headline = re.search(r'data-translate="block_headline">(.*?)<', text, re.S).group(1).strip()
    when = dt.datetime.fromtimestamp(path.stat().st_mtime, PKT).isoformat(timespec="seconds")
    meta = Path(str(path) + ".meta.json")
    if not meta.exists():
        meta.write_text(json.dumps({
            "source": "UKMTO website (blocked response)", "url": url, "download_utc": when,
            "http_status": 403, "rows": 0, "sha256": sha,
            "notes": "curl, default user agent. Cloudflare block page, not UKMTO content. "
                     "download_utc is the saved file's time (PKT offset shown)."}, indent=2),
            encoding="utf-8")
    rows.append({"url": url, "http_status": 403, "bytes": len(body), "page title": title,
                 "headline": headline, "time (PKT)": when, "sha256 (first 12)": sha[:12],
                 "file": path.relative_to(ROOT).as_posix()})
    excerpts.append(f"{url}: {title} / {headline}")
df = pd.DataFrame(rows)

fig, ax = plt.subplots(figsize=(8, 2.4))
ax.barh([r["url"] for r in rows], [r["bytes"] for r in rows], color="#cf222e")
for i, r in enumerate(rows):
    ax.text(r["bytes"], i, f"  HTTP 403, {r['bytes']} bytes", va="center", fontsize=8)
ax.set_xlim(0, max(r["bytes"] for r in rows) * 1.45)
ax.set_xlabel("bytes received (block page)")
ax.set_title("Both UKMTO requests returned a block page")
fig.tight_layout()
buf = io.BytesIO()
fig.savefig(buf, format="png", dpi=110)
png = base64.b64encode(buf.getvalue()).decode()

table = df.to_html(classes="t", index=False)
question = """<div class="q">
<b>Q-C-1: ukmto.org blocks scripted access (Cloudflare, HTTP 403). How should the index be built?</b><br>
<b>Option A: mirrors by script</b> (mscio.eu and londonpandi.com, both named in docs/02) &rarr;
url left blank unless a mirror page itself cites it; mirror_url filled. Consequence: completeness depends on the
mirrors, and neither has been tested yet. If they block too, I stop again.<br>
<b>Option B: a person saves the UKMTO listing</b> &rarr; you open the ukmto.org products page in your own browser and
save each listing page (Ctrl+S, HTML) into <code>data/raw/jmic_ukmto/listing/</code>; I parse those files.
Consequence: official URLs, but manual work, and the PDFs may also have to be downloaded by hand.<br>
<b>Option C: A now, then B as a check</b> &rarr; index from mirrors, then compare with a saved UKMTO listing to fill
url and confirm which numbers are really missing.<br>
<i>Agent's suggestion (NOT applied): C, because work can continue while the official listing stays the reference.</i><br>
Status: <b>WAITING</b></div>"""

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
page = re.sub(r"<!--\s*HOW AGENTS.*?-->", "", page, flags=re.S)
page = re.sub(r'<div class="q">.*?</div>', lambda m: question, page, flags=re.S)
page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
files = "".join(f"<tr><td>{r['file']}</td><td>0</td><td>{r['sha256 (first 12)']}</td></tr>" for r in rows)
values = {
    "CP_ID": "CP1-C1a", "TITLE": "UKMTO listing blocked: source access decision", "LANE": "C",
    "MODEL": "Claude Sonnet 5.5",
    "UTC_TIME": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "SCRIPTS": "scripts/C01_checkpoint_C1a.py", "REVIEWER": "Saneha",
    "WHAT_I_DID": "<li>Logged the GO answers (C-Q1 to C-Q3).</li>"
                  "<li>Requested the UKMTO home page and robots.txt once each with curl.</li>"
                  "<li>Both returned HTTP 403 with a Cloudflare block page, so I stopped (agreed in C-Q3).</li>"
                  "<li>Did not retry with changed headers, a browser or a mirror.</li>",
    "KEY_NUMBERS_ROWS": "<tr><td>UKMTO requests succeeded</td><td>0 of 2</td><td>2</td><td class='bad'>BLOCKED</td></tr>"
                        "<tr><td>Updates indexed</td><td>0 (index.csv not created)</td><td>not known</td><td class='bad'>WAITING</td></tr>"
                        "<tr><td>PDFs downloaded</td><td>0</td><td>up to 4 samples</td><td>not started</td></tr>",
    "CHECK_ROWS": "<tr><td>1</td><td>Listing reachable by script</td><td><span class='bad'>FAIL</span></td>"
                  "<td>HTTP 403, 'Sorry, you have been blocked'</td></tr>"
                  "<tr><td>2</td><td>Cumulative list since 28 Feb</td><td>NOT CHECKED</td><td>No PDF opened</td></tr>",
    "FIGURES": f"<h3>Request results</h3><img src='data:image/png;base64,{png}'>"
               "<p>Shows: both responses are block pages. Why it matters: no UKMTO URL or update number has been seen yet.</p>",
    "HEAD_TABLE": table, "TAIL_TABLE": "<p>Same two rows as above; there are only two.</p>",
    "PROFILE_TABLE": "<p>None: no data table yet.</p>",
    "PDF_SIDE_BY_SIDE": "<p>None: no PDF opened.</p>",
    "PROBLEMS": "".join(f"<li>{html.escape(e)}</li>" for e in excerpts)
                + "<li>Whether PDF links on ukmto.org are blocked too is not tested.</li>",
    "NEXT_STEPS": "<li>Log your answer to Q-C-1.</li><li>Build index.csv from the approved route.</li>"
                  "<li>Download up to 4 sample PDFs and check for a cumulative list.</li><li>Stop at CP1-C1.</li>",
    "FILES_ROWS": files,
}
for key, value in values.items():
    page = re.sub(r"\{\{" + key + r"\}\}", lambda m: value, page)
assert "{{" not in page, "unfilled placeholder"
OUT.write_text(page, encoding="utf-8")

stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    for r in rows:
        f.write(f"| {r['time (PKT)'][:16].replace('T', ' ')} | (curl probe) | {r['url']} | {r['file']} | 0 | HTTP 403, Cloudflare block page. |\n")
    f.write(f"| {stamp} | C01_checkpoint_C1a.py | the 2 saved responses | reports/checkpoints/CP1-C1a.html | 2 → 2 | Stopped: UKMTO blocked; Q-C-1 waiting. |\n")
print(df.to_string(index=False))
print(OUT, OUT.stat().st_size)
