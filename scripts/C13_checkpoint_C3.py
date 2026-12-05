"""CP1-C3 checkpoint (de-duplication proposal, nothing applied; Q-C-9 to Q-C-11 answered). No network. Run: python -I scripts/C13_checkpoint_C3.py"""
import base64
import datetime as dt
import hashlib
import html
import io
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "jmic_ukmto"
INT = ROOT / "data" / "interim" / "jmic_ukmto"
OUT = ROOT / "reports" / "checkpoints" / "CP1-C3.html"
LOG = ROOT / "reports" / "agent_log_C.md"
PKT = dt.timezone(dt.timedelta(hours=5))


def read(name):
    return pd.read_csv(INT / name, dtype=str).fillna("")


c, keys, figs = read("c3_candidate_keys.csv"), read("c3_key_summary.csv"), read("c3_imo_figures.csv")
comp, steps, gaps = read("c3_imo_comparison.csv"), read("c3_reconciliation.csv"), read("c2_gaps.csv")
window, quotes = read("c3_imo_window.csv"), read("c3_seatrade_text.csv")
absent, man, samples = read("c2_absent_refs.csv"), read("c2_manifest.csv"), read("sample_summary.csv")
man["update_no"] = man.update_no.str.zfill(3)
use = c[c.after_freeze != "yes"]
K = {r.key: r for r in keys.itertuples()}


def table(frame):
    return frame.to_html(classes="t", index=False).replace("\\n", " ")


def row(*cells):
    return "<tr>" + "".join(f"<td>{x}</td>" for x in cells) + "</tr>"


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return f"<img src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}'>"


SHOW = ["update_no", "date", "ref", "vessel_raw", "vessel_type_raw", "event_type_raw", "location_raw", "narrative_raw"]


def pick(update, ref):
    found = c[(c.update_no == update) & (c.ref == ref)]
    assert len(found), (update, ref)
    return found


# charts
fig, ax = plt.subplots(figsize=(9, 2.8))
names = list(keys.key)
folded = keys.rows_folded.astype(int)
wrong = keys.merged_groups_with_different_names.astype(int)
ax.bar(names, folded, color="#0969da", label="rows folded into another row")
ax.bar(names, wrong, width=0.35, color="#cf222e", label="merged groups naming different vessels")
for i, v in enumerate(folded):
    ax.text(i, v + 0.3, str(v), ha="center", fontsize=8)
ax.legend(fontsize=8)
ax.set_title(f"What each candidate key would fold ({len(use)} rows up to the freeze)")
fig.tight_layout()
chart_keys = png(fig)

fig, ax = plt.subplots(figsize=(9, 3.6))
x = pd.to_datetime(comp.as_of)
for column, label, color in [("K3 groups, all areas", "K3 groups, all areas", "#0969da"),
                             ("JMIC stated total", "JMIC stated total (latest update by then)", "#57606a"),
                             ("K3 groups, Hormuz/Gulf/Oman", "K3 groups, Hormuz/Gulf/Oman", "#8250df"),
                             ("of those, event text has Attack or Hijack", "... with Attack/Hijack event text", "#1a7f37")]:
    ax.plot(x, comp[column].astype(int), marker="o", label=label, color=color)
imo = figs[figs.as_of <= "2026-11-27"]
for r in imo.itertuples():
    excerpt = r.access.startswith("SEARCH")
    saved = r.access.startswith("user-saved")
    ax.scatter(pd.Timestamp(r.as_of), int(r.imo_attacks), s=90, marker="D", zorder=5,
               facecolors="none" if excerpt else "#cf222e", edgecolors="#cf222e")
    ax.annotate(("IMO " + (">" if r.qualifier == "more than" else "") + r.imo_attacks + (" (excerpt)" if excerpt else " (Seatrade)" if saved else "")),
                (pd.Timestamp(r.as_of), int(r.imo_attacks)), textcoords="offset points", xytext=(4, -12), fontsize=8, color="#cf222e")
ax.legend(fontsize=7)
ax.set_title("IMO published figures against JMIC counts on the same dates")
ax.tick_params(axis="x", labelsize=8)
fig.tight_layout()
chart_imo = png(fig)

fig, ax = plt.subplots(figsize=(10, 3.6))
level = 0
labels = ["table rows", "190-26 repeat", "094 (NIL)", "178-26", "MSCIO 168/26", "080 surplus", "JMIC total"]
for i, v in enumerate(steps.rows.astype(int)):
    if i in (0, len(steps) - 1):
        ax.bar(i, v, color="#57606a")
        level = v
    else:
        level += v
        ax.bar(i, -v, bottom=level, color="#cf222e")
    ax.text(i, (level if v > 0 else level - v) + 0.4, str(v), ha="center", fontsize=8)
ax.set_ylim(190, 218)
ax.set_xticks(range(len(labels)), labels, fontsize=8)
ax.set_title("From extracted rows to JMIC's stated total up to the freeze (axis starts at 190)")
fig.tight_layout()
chart_steps = png(fig)

# merged groups under the candidate keys
merged = ""
for key in ["K1", "K2", "K3"]:
    size = use.groupby(f"group_{key}").size()
    for n, gid in enumerate(size[size > 1].index, 1):
        merged += f"<h4>{key}, merged group {n}</h4>" + table(use[use[f"group_{key}"] == gid][SHOW])
loose = ""
size = use.groupby("group_L").size()
groups = sorted(size[size > 1].index, key=lambda g: (-size[g], int(g)))[:10]
for n, gid in enumerate(groups, 1):
    loose += f"<h4>L, example {n} ({size[gid]} rows)</h4>" + table(use[use.group_L == gid][SHOW])

NEAR = [
    (("080", "UKMTO 097"), ("080", "UKMTO 098"), "Saudi-flagged tanker, Southern Red Sea, same report date; one narrative gives 24 July. Could be one event."),
    (("085", "UKMTO 113"), ("087", "UKMTO 116"), "Bulk carrier struck in Hormuz about 15 Aug in both (113: time 142000; 116: OSINT, 15 Aug, one fatality). Could be one event."),
    (("080", "UKMTO 099"), ("080", "UKMTO 100"), "Two LNG carriers at Damietta; narratives give different flags. Reads as two vessels."),
    (("085", "UKMTO 111"), ("085", "UKMTO 112"), "Identical narrative saying two tankers were attacked. Two vessels."),
    (("117", "UKMTO 220"), ("117", "UKMTO 221"), "Narratives say second and third tanker. Two vessels."),
    (("103", "UKMTO 153"), ("103", "UKMTO 155"), "Withheld LNG carrier and tanker, same date and strait, similar wording; stated attack dates differ."),
    (("080", "UKMTO 086"), ("080", "UKMTO 087"), "Same date, position and wording; different names (MOMBASA B, AL BAHYAH)."),
    (("105", "UKMTO 172"), ("105", "UKMTO 173"), "Near-identical wording; different names (GFS GISELLE, AL SAADIYAT)."),
    (("095", "UKMTO 129 BRAVO"), ("095", "UKMTO 129 DELTA"), "Same number with suffixes, same wording; different names."),
    (("080", "UKMTO 006"), ("095", "UKMTO 130"), "HERCULES STAR in March and in September. Same name, two events."),
    (("081", "UKMTO 106"), ("116", "UKMTO 213"), "DAISY in August (tanker) and November (bulk carrier), Gulf of Aden. Same name, months apart."),
]
near = ""
for n, (a, b, why) in enumerate(NEAR, 1):
    first = pick(*a)
    if a == ("080", "UKMTO 006"):
        first = first[first.name_n == "HERCULESSTAR"]
    near += f"<h4>Near-miss {n}: {a[1]} / {b[1]}</h4><p>{html.escape(why)} K3 keeps them apart.</p>" + table(pd.concat([first, pick(*b)])[SHOW])

mism = pd.DataFrame([{"list": f"Update {r.update_no.zfill(3)} full list", "rows": int(r.list_rows) + (1 if int(r.update_no) == 80 else 0),
                      "stated total": r.reported_total} for r in samples.itertuples() if r.update_no.zfill(3) in ("040", "073", "080")])
mism["difference"] = mism.rows - mism["stated total"].astype(int)
interesting = gaps[(gaps.missing_updates_between != "") | (gaps.unexplained != "0") | (gaps.total_to_stated != gaps.total_to_used)]
link = figs.assign(url=figs.url.map(lambda u: f'<a href="{u}">{u.split("/")[2]}</a>'))

figures = (
    "<h3>1. Remaining gaps after the new downloads</h3>" + table(interesting[["from_update", "to_update", "total_from_used",
    "total_to_stated", "total_to_used", "increase", "incident_rows_in_to", "unexplained", "missing_updates_between"]]) +
    "<p>Only <b>084 and 088</b> are still missing. The totals on either side are fully explained by the next update's own rows, so "
    "<b>0 counted incidents</b> are unaccounted for across them. Negative values are rows that exceed the total's increase. "
    "Update 110's 167 is shown with the 166 that Updates 111 and 112 give as the correction.</p>"
    f"<p>UKMTO references 105 onward not seen in any later table: {', '.join(absent.ukmto_ref_not_in_any_later_table)}. "
    "Update 083 has two rows both numbered 109-26 and counts two new incidents; the second may be 110-26 (not verified).</p>"
    "<h3>2. Candidate keys</h3>" + table(keys) + chart_keys +
    "<p>Shows: the incident tables hardly repeat each other. Why it matters: the choice of key changes the count by at most "
    f"{max(int(K[k].rows_folded) for k in ['K1', 'K2', 'K3'])} rows, but changes <i>which</i> rows are folded. L is not a proposal.</p>"
    "<h3>3. Every group merged by K1, K2 or K3</h3><p>The task asks for 10 merged examples. The candidate keys do not produce 10; "
    "all of their merges are below, followed by 10 groups from the loose key L to show what dropping the reference would do.</p>"
    + merged + "<h3>4. Ten groups the loose key L would merge (reference ignored)</h3>" + loose +
    f"<h3>5. Near-misses ({len(NEAR)}), kept apart by K3</h3><p>The remarks are my reading of the text, not a decision.</p>" + near +
    "<h3>6. Rows against JMIC's own running total</h3>" + chart_steps + table(steps) +
    "<p>Shows: 214 rows come down to 202. Why it matters: the last step (-6) is arithmetic only; I cannot say which six rows of the "
    "080 list are the surplus. The 168/26 and 190-26 steps are inferred from the lists of references.</p>"
    "<h3>7. Row-count mismatches carried from C1 (C-ROWS)</h3>" + table(mism) +
    "<h3>8. IMO published figures</h3>" + link[["published", "as_of", "imo_attacks", "qualifier", "scope", "access", "url"]].to_html(classes="t", index=False, escape=False) +
    chart_imo + table(comp) +
    "<h4>The Seatrade article, as written (published " + quotes.page_date_published.iloc[0] + ")</h4>" + table(quotes[["text_as_written"]]) +
    "<h4>Its one period figure</h4>" + table(window) +
    "<p>Shows: K3 groups over all areas are above IMO at each date; the narrow subset (Gulf area, Attack/Hijack text) is below. "
    "Why it matters: the definitions differ (JMIC says its total includes suspicious activity and approaches), so no key can be "
    "expected to reproduce IMO. The gap is reported, not forced. Area is a keyword reading of location text used for this table only; "
    "event text is inconsistent, so the narrow column undercounts strikes labelled otherwise.</p>")

sides = ""
for update, ref in [("110", "UKMTO 190"), ("111", "UKMTO 190"), ("080", "UKMTO 021")]:
    sub = pick(update, ref)
    for page_no in sorted({int(r.split("-")[1][1:]) for r in sub.row_id}):
        doc = pdfium.PdfDocument(BASE / "pdf" / man.loc[man.update_no == update, "file"].iloc[0])
        buf = io.BytesIO()
        doc[page_no - 1].render(scale=100 / 72).to_pil().save(buf, format="PNG")
        doc.close()
        shown = sub[sub.row_id.str.contains(f"-p{page_no}-")]
        sides += (f"<div><b>Update {update}, page {page_no}</b><br><img src='data:image/png;base64,"
                  f"{base64.b64encode(buf.getvalue()).decode()}'></div><div>{table(shown[SHOW])}</div>")

numbers = "".join(row(*r) for r in [
    ("PDFs in the set (080-118)", len(man), "39", "<span class='bad'>084, 088 missing</span>"),
    ("Incident rows, all / up to the freeze", f"{len(c)} / {len(use)}", "-", "none removed"),
    ("Groups under K1 / K2 / K3", f"{K['K1'].groups} / {K['K2'].groups} / {K['K3'].groups}", "about 150-250", ""),
    ("JMIC stated total up to the freeze", steps.rows.iloc[-1], "-", "201 (to 26 Nov) + 1 row of Update 118"),
    ("K3 groups minus rows JMIC does not appear to count", int(K["K3"].groups) - int((use.counted_by_jmic.str.contains("094|178|six refs")).sum()),
     steps.rows.iloc[-1], "difference 6 = Update 080 surplus"),
    ("Nearest IMO figure read on IMO's site", "more than 130 (11 Nov)", "-", f"K3 all areas that day: {comp['K3 groups, all areas'].iloc[-1]}")])

ok, bad = "<span class='ok'>PASS</span>", "<span class='bad'>FAIL</span>"
checks = "".join(row(*r) for r in [
    (1, "no row removed or merged", ok if len(c) == int((read("incidents_extracted_raw.csv").row_type == "incident").sum()) else bad, f"{len(c)} rows"),
    (2, "every incident row has a reference", ok if (c.ref != "").all() else bad, "UKMTO first, else MSCIO"),
    (3, "every incident row has a date", ok if (c.date != "").all() else bad, "first date written in the row"),
    (4, "no merged group names different vessels (K3)", ok if K["K3"].merged_groups_with_different_names == "0" else bad,
     f"K1: {K['K1'].merged_groups_with_different_names}, K2: {K['K2'].merged_groups_with_different_names}, K3: {K['K3'].merged_groups_with_different_names}"),
    (5, "increase across missing updates explained", ok if (gaps[gaps.missing_updates_between != ""].unexplained == "0").all() else bad, "084, 088"),
    (6, "list rows = stated total (040, 073, 080)", bad, "; ".join(f"{r.list}: {r.difference:+d}" for r in mism.itertuples())),
    (7, "10 merged examples from the proposed key", bad, "the key merges 1 group; see sections 3 and 4"),
    (8, "every compared IMO figure read from a page", ok if (~figs[figs.as_of <= "2026-11-27"].access.str.startswith("SEARCH")).all() else bad,
     "121 from the user-saved Seatrade page; 150 (after freeze, not compared) is a search excerpt")])

profile = pd.DataFrame([{"column": col, "% blank": round(100 * (c[col] == "").mean(), 1), "distinct": c[col].nunique(),
                         "min": c.loc[c[col] != "", col].min() if col in ("update_no", "date") else "",
                         "max": c.loc[c[col] != "", col].max() if col in ("update_no", "date") else "",
                         "top values": "; ".join(f"{k!r} ({v})" for k, v in c[col].value_counts().head(3).items())
                         if col in ("vessel_type_raw", "event_type_raw", "area_for_comparison", "counted_by_jmic") else ""}
                        for col in c.columns if not col.startswith("group_")])


ANSWERS = {
    9: "A (K3). In Phase 2, show whether K3 catches the AZINI repeat; any known duplicate K3 misses goes to a manual-review list "
       "for the rules meeting.",
    10: "A (keep and flag). Column counted_by_jmic in c3_candidate_keys.csv.",
    11: "B. Done: the saved article is copied to data/raw/jmic_ukmto/imo/ and says 121 up to 27 October, with 24 seafarers killed.",
}


def question(n, text, options, suggestion):
    return (f'<div class="q"><b>Q-C-{n}: {text}</b><br>' + "".join(o + "<br>" for o in options)
            + f"<i>Agent's suggestion at the time: {suggestion}</i><br>Status: <b>ANSWERED</b> (5 Dec 2026, Saneha): {ANSWERS[n]}</div>")


questions = question(
    9, "Which de-duplication key goes to Phase 2 as the proposal? (The rule itself is decided in P2.)",
    [f"<b>Option A:</b> K3, reference + vessel name: {K['K3'].groups} groups. Folds only the repeated AZINI report; keeps shared "
     "references apart when names differ. Near-miss pairs are reviewed by hand in P2.",
     f"<b>Option B:</b> K1, the task's example (date, vessel type, reference, location): {K['K1'].groups} groups. Folds SAFESEA VISHNU "
     "into ZEFYROS (two vessels) and keeps AZINI twice.",
     f"<b>Option C:</b> K2, reference only: {K['K2'].groups} groups. Also folds 006, 021 and 109, each with different names or places."],
    "A, because it is the only candidate whose single merge is a stated update of the same report.") + question(
    10, "Five rows that JMIC's running total does not appear to count (3 in Update 094, 178-26, MSCIO 168/26): how should P2 receive them?",
    ["<b>Option A:</b> keep all, with the column counted_by_jmic (yes / no / inferred no) so P2 and the charts can choose.",
     "<b>Option B:</b> leave them out of the incident set. 5 rows; two of the reasons are inferred.",
     "<b>Option C:</b> keep all, without a flag."],
    "A, because nothing is lost and the difference from JMIC's total stays visible.") + question(
    11, "Which IMO figures are used as the validation totals?",
    ["<b>Option A:</b> only those read on IMO's own pages: at least 70 (28 Aug), 80 (15-16 Sep), more than 130 (11 Nov).",
     "<b>Option B:</b> as A, and a person opens the Seatrade article in a browser and saves it, so that 121 (27 Oct) can be confirmed.",
     "<b>Option C:</b> as A, plus 121 taken from the search excerpt, labelled as unconfirmed."],
    "B, because 121 is the figure the project documents name and it was not read here.")

problems = "".join(f"<li>{p}</li>" for p in [
    "084 and 088 are still missing. The totals show no counted incident lost; anything in them that JMIC does not count is unknown.",
    "The date used is the first date written in the row, usually the report date. Many narratives give an earlier event date. P2 must choose.",
    "Reference typos and reuse in the 080 list: 004-36, 007-36; the HERCULES STAR cell holds 006-36 and 005-26 (the key reads 006 first); "
    "021-26 is used for two vessels; 109-26 for two rows in Update 083.",
    "April 2026 monthly list names SONANGOL NAMIBE (4 Mar) and MAYUREE NAREE (11 Mar); neither is among the 080 vessel names. "
    "The 080 list also shows no reference 014 or 019. I have not established any link between these.",
    "Update 095 states 7 new incidents while its total rises by 8 and it lists 8 rows (to P2, Q-C-8).",
    "Continuation rows (page breaks) are not joined, so some narratives shown here are cut short (to P2, Q-C-8).",
    "121 is Seatrade reporting IMO verified figures, read from the copy saved by the user (the site had returned 403 to the page "
    "reader). It includes Iranian attacks and US blockade enforcement. The IMO pages were read through a page reader and are not "
    "saved in data/raw. The Al Jazeera page dropped the connection twice.",
    "The IMO figure of at least 150 (2 Dec) is after the freeze and is not compared.",
    "IMO wording changes between statements ('international shipping', 'internationally-trading commercial vessels') and the three IMO "
    "pages read do not say whether blockade enforcement is counted; the Seatrade article says its figure includes it."])

files = "".join(row((INT / n).relative_to(ROOT).as_posix(), len(read(n)), hashlib.sha256((INT / n).read_bytes()).hexdigest()[:12])
                for n in ["incidents_extracted_raw.csv", "c2_manifest.csv", "c2_gaps.csv", "c2_absent_refs.csv", "c3_candidate_keys.csv",
                          "c3_key_summary.csv", "c3_reconciliation.csv", "c3_imo_figures.csv", "c3_imo_comparison.csv",
                          "c3_imo_window.csv", "c3_seatrade_text.csv"])

saved_page = BASE / "imo" / "seatrade_iran_war_8_months_on.html"
files += row(saved_page.relative_to(ROOT).as_posix(), "page", hashlib.sha256(saved_page.read_bytes()).hexdigest()[:12])

page = (ROOT / "docs" / "templates" / "checkpoint_report_template.html").read_text(encoding="utf-8")
page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
page = re.sub(r'<div class="q">.*?</div>', lambda m: questions, page, flags=re.S)
values = {
    "CP_ID": "CP1-C3", "TITLE": "JMIC incidents: remaining gaps and de-duplication proposal (nothing applied)", "LANE": "C",
    "MODEL": "Claude Sonnet 5.5", "UTC_TIME": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "SCRIPTS": "scripts/C08, C09 (re-run), C11_gaps.py, C12_c3_dedup.py, C13_checkpoint_C3.py, C14_copy_seatrade.py", "REVIEWER": "Saneha",
    "WHAT_I_DID": "".join(f"<li>{t}</li>" for t in [
        "Copied the seven new user-downloaded PDFs (081, 082, 107, 109, 110, 111, 115) and re-ran the extraction.",
        "Recorded the remaining gaps against JMIC's running totals.",
        "Counted groups under candidate keys; removed, merged and corrected nothing.",
        "Compared with IMO figures, each with its date and how it was read.",
        "After the answers: copied in the saved Seatrade article and confirmed the 121 figure."]),
    "KEY_NUMBERS_ROWS": numbers, "CHECK_ROWS": checks, "FIGURES": figures,
    "HEAD_TABLE": table(c[SHOW + ["group_K3", "counted_by_jmic"]].head(10)),
    "TAIL_TABLE": table(c[SHOW + ["group_K3", "counted_by_jmic"]].tail(10)), "PROFILE_TABLE": table(profile),
    "PDF_SIDE_BY_SIDE": sides, "PROBLEMS": problems,
    "NEXT_STEPS": "".join(f"<li>{t}</li>" for t in [
        "Lane C is complete (Phase 1). Nothing further runs in this lane now.",
        "P2 (Q-C-9): show whether K3 catches the AZINI repeat. In this Phase 1 count it does: one group, the 190-26 rows of Updates "
        "110 and 111. Any known duplicate K3 misses goes to a manual-review list for the rules meeting; none is confirmed. Near-misses "
        "that could be one event: 097/098 and 113/116.",
        "P2 also receives: the date choice, continuation, NSTR and NIL rows, the 094/095 mismatches, and the 040/073/080 row counts."]),
    "FILES_ROWS": files,
}
for key, value in values.items():
    page = page.replace("{{" + key + "}}", str(value))
assert not re.search(r"\{\{[A-Z_]+\}\}", page), "unfilled placeholder"
OUT.write_text(page, encoding="utf-8")
stamp = dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M")
with LOG.open("a", encoding="utf-8") as f:
    f.write(f"| {stamp} | C13_checkpoint_C3.py | C3 interim files | reports/checkpoints/CP1-C3.html | {len(c)} -> {len(c)} "
            "| Rebuilt with Q-C-9 to Q-C-11 answered. Nothing applied. Lane C complete; stopped. |\n")
print(numbers.replace("</tr>", "\n"))
print(mism.to_string(index=False))
print(OUT.stat().st_size, page.count("<img"), page.count('class="q"'))
