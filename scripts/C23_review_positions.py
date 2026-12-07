"""Phase 2 Part 2 (Lane C), Q-C-24: add the 7 parsed written positions to Saneha's review as a 4th file.
Writes data/interim/jmic_ukmto/p2/review_positions.csv and adds a section to reports/checkpoints/CP2-C-review.html.
Reads prep/mappings/written_positions.csv and the reference output. Applies nothing.
Run: .venv/Scripts/python.exe -I -X utf8 scripts/C23_review_positions.py
"""
import csv
import datetime as dt
import html
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P2 = ROOT / "data" / "interim" / "jmic_ukmto" / "p2"
wp = pd.read_csv(ROOT / "prep" / "mappings" / "written_positions.csv", dtype=str, keep_default_na=False)
ref = pd.read_csv(ROOT / "data" / "interim" / "jmic_ukmto" / "p2_reference" / "incidents_typed.csv", dtype=str, keep_default_na=False).set_index("row_id")
assert len(wp) == 7


def locate(row):
    r = ref.loc[row.row_id]
    text = r.location_text if row.found_in == "location" else r.narrative_text
    norm = text.replace("’", "'").replace("′", "'")
    i = norm.find(row.position_as_written)
    assert i >= 0, row.row_id
    n = len(row.position_as_written)
    return text[i:i + n], text[max(0, i - 110): i + n + 60]  # exactly as it appears in the (flattened) text


loc = [locate(r) for r in wp.itertuples()]
out = pd.DataFrame({"row_id": wp.row_id, "text_as_written": [x[0] for x in loc], "parsed_lat": wp.lat, "parsed_lon": wp.lon,
                    "context": [x[1] for x in loc], "check": ""})
path = P2 / "review_positions.csv"
if path.exists():
    old = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if (old["check"] != "").any():
        raise SystemExit("review_positions.csv already has answers; not overwriting. Stop.")
out.to_csv(path, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL)

page_path = ROOT / "reports" / "checkpoints" / "CP2-C-review.html"
h = page_path.read_text(encoding="utf-8")
if "review_positions.csv" not in h:
    def rep(a, b):
        global h
        assert h.count(a) == 1, a[:60]
        h = h.replace(a, b)
    rep("How to fill the three review files", "How to fill the four review files")
    rep("<b>about 1 to 1.5 hours</b>", "<b>about 1 to 1.5 hours</b>") if "<b>about 1 to 1.5 hours</b>" in h else None
    rep("All three files are in", "All four files are in")
    sec = """<h2>4) review_positions.csv · check column · Q-C-24 (7 rows)</h2>
<p>Seven incidents have a position written in the text (for example <code>2619N 05633E</code>). A script turned each into decimal degrees
(<code>parsed_lat</code>, <code>parsed_lon</code>); <code>context</code> shows the words around it. Read the written text, work out the position yourself
(degrees and minutes, or degrees, minutes and seconds) and type in <code>check</code>: <code>ok</code>, or <code>wrong</code> followed by a note
(for example <code>wrong: lat should be 26.40</code>). Also say in the note if the position is where the vessel was <i>stopped</i> and not where it was hit
(row <code>092-p1-r2-t1</code> is such a case). Rows marked wrong are corrected in <code>prep/mappings/written_positions.csv</code> by Lane C.</p>
"""
    rep("<h2>When you are done</h2>", sec + "<h2>When you are done</h2>")
    rep("Review files filled (dates, zones, spotcheck).", "Review files filled (dates, zones, spotcheck, positions).")
    page_path.write_text(h, encoding="utf-8")
with (ROOT / "reports" / "agent_log_C.md").open("a", encoding="utf-8") as f:
    f.write(f"| {dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime('%Y-%m-%d %H:%M')} | C23_review_positions.py | prep/mappings/written_positions.csv, p2_reference (read only) | "
            "p2/review_positions.csv, CP2-C-review.html | 7 | Q-C-24: 4th review file for Saneha; nothing applied |\n")
print(out.to_string(max_colwidth=90))
