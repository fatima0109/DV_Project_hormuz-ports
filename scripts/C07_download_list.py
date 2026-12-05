"""Q-C-6: build reports/checkpoints/C2_download_list.html (updates 081-118). No network requests."""
import datetime as dt
import html
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
OUT = ROOT / "reports" / "checkpoints" / "C2_download_list.html"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))
SAVED = {117: "JMIC_Advisory_Update_117_26 Nov.pdf"}  # already in samples/

idx = pd.read_csv(BASE / "index.csv", dtype=str).fillna("")
upd = idx[idx.doc_type == "update"].set_index(idx[idx.doc_type == "update"].update_no.astype(int))
missing = pd.read_csv(BASE / "missing_numbers.csv").update_no.astype(int).tolist()
assert (BASE / "samples" / SAVED[117]).exists()


def link(url, text):
    return f'<a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">{html.escape(text)}</a>'


rows, counts = [], {"download": 0, "saved": 0, "post": 0, "none": 0}
for n in range(81, 119):
    number = f"{n:03d}"
    if n not in upd.index:
        assert n in missing, n
        counts["none"] += 1
        rows.append(f'<tr class="none"><td></td><td>{number}</td><td></td><td><b>no link known</b></td><td></td>'
                    "<td>Not found in any listing or search. If you see it on UKMTO, save it too.</td></tr>")
        continue
    r = upd.loc[n]
    mirrors = [u for u in r.mirror_url.split(" ; ") if u]
    best = r.url or mirrors[0]
    others = [u for u in mirrors if u != best]
    notes = []
    box = f'<input type="checkbox" id="u{number}">'
    if "x.com/" in best:
        kind = "X post, not a PDF"
        counts["post"] += 1
        notes.append("Open the post and follow its link to the advisory, or find 082 on the UKMTO advisories page.")
    else:
        kind = "UKMTO (official)" if r.url else "mirror"
        if n in SAVED:
            counts["saved"] += 1
            box = f'<input type="checkbox" checked disabled>'
            notes.append(f"Already saved as {SAVED[n]}; no need to download.")
        else:
            counts["download"] += 1
    if n == 118:
        notes.append("Dated 29 Nov: use only incidents dated on or before 2026-11-27 (Q-C-5).")
    if n == 105:
        notes.append("A search result labelled this copy DRAFT. If UKMTO shows a final version, save that one too.")
    if not r.date_in_title:
        notes.append("No date in the file name.")
    name = "open post" if "x.com/" in best else best.split("?")[0].rsplit("/", 1)[1]
    cell = link(best, name) + "".join(f"<br><small>alternative: {link(u, u.split('/')[2])}</small>" for u in others)
    rows.append(f"<tr><td>{box}</td><td>{number}</td><td>{r.date_in_title or 'unknown'}</td><td>{cell}</td>"
                f"<td>{kind}</td><td>{html.escape(' '.join(notes))}</td></tr>")

in_range = [f"{n:03d}" for n in missing if n >= 81]
before = [f"{n:03d}" for n in missing if n < 81]
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>C2 download list, updates 081-118</title>
<style>
body{{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1050px;margin:24px auto;padding:0 16px;color:#1b1f24;background:#fff}}
table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{border:1px solid #d0d7de;padding:5px 7px;text-align:left;vertical-align:top}}
th{{background:#f6f8fa}} tr.none{{background:#ffebe9}} input{{width:18px;height:18px}}
</style></head><body>
<h1>C2 download list: updates 081-118</h1>
<p>Q-C-6 option C (approved by Saneha): incident rows come from Update 080 (full list to 3 Aug, already saved) plus the
"since last report" table of each update below. Monthly reports are for count cross-checks only.</p>
<p><b>To download:</b> {counts['download']} PDFs. <b>Already saved:</b> {counts['saved']}. <b>Only an X post:</b> {counts['post']}.
<b>No link known:</b> {counts['none']} ({', '.join(in_range)}).</p>
<p>Save into <code>C:\\Users\\Shining star\\Desktop\\Data Visualization</code> and keep the original file names.
The links come from web search results and have not been opened by the agent; tick a box only after the PDF opens and
shows the right update number. If a link fails, note the number.</p>
<p id="count"></p>
<table><tr><th>Done</th><th>Update</th><th>Date (from file name)</th><th>Link</th><th>Source</th><th>Notes</th></tr>
{''.join(rows)}</table>
<h2>All {len(missing)} numbers with no known link</h2>
<table><tr><th>Range</th><th>Numbers</th><th>Effect</th></tr>
<tr class="none"><td>081-118 ({len(in_range)})</td><td>{', '.join(in_range)}</td><td><b>no link known.</b> Incidents that appear only in
their "since last report" tables would be missing from the data.</td></tr>
<tr class="none"><td>before 080 ({len(before)})</td><td>{', '.join(before)}</td><td><b>no link known.</b> Not needed for incident rows:
this range is covered by the Update 080 list.</td></tr></table>
<script>
const boxes=[...document.querySelectorAll('input[id]')];
function show(){{document.getElementById('count').textContent='Ticked: '+boxes.filter(b=>b.checked).length+' of '+boxes.length;}}
for(const b of boxes){{try{{b.checked=localStorage.getItem('c2'+b.id)==='1'}}catch(e){{}}
b.addEventListener('change',()=>{{try{{localStorage.setItem('c2'+b.id,b.checked?'1':'0')}}catch(e){{}}show()}})}}
show();
</script></body></html>"""
OUT.write_text(page, encoding="utf-8")
stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C07_download_list.py | index.csv, missing_numbers.csv | reports/checkpoints/C2_download_list.html "
            f"| 38 numbers | {counts}. Nothing downloaded. Stopped. |\n")
print(counts, in_range, before)
print(page.count("<tr"), page.count('href="https://www.ukmto.org'))
