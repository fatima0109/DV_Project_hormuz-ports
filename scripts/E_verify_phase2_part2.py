"""Lane E, Phase 2 Part 2: verify the Prep outputs dim_port_typed, crisis_phase_typed, events_typed and re-check dim_date.

Run from the project folder:
    .venv\\Scripts\\python.exe scripts\\E_verify_phase2_part2.py                 checks only, prints the results
    .venv\\Scripts\\python.exe scripts\\E_verify_phase2_part2.py --write-pages   also rewrites the two checkpoint pages

Read-only on data/clean (hashes are compared before and after). The only other files touched are temporary copies in
data/interim/E/tmp_verify/ (made by scripts/A_hyper.py, removed at the end) and, with --write-pages,
reports/checkpoints/CP2-E-verify-dim_port.html and CP2-E-verify-events.html. Needs git on the path.
Exit code 1 if any check is FAIL. INFO lines are differences the user accepted as information on 7 Dec 2026."""
import sys

sys.dont_write_bytecode = True

import base64
import contextlib
import datetime as dt
import html
import io
import pathlib
import runpy
import shutil
import subprocess
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import A_common
from A_common import ROOT, sha256
from A_hyper import compare_hyper, read_hyper, typed

C = ROOT / "data" / "clean"
CP = ROOT / "reports" / "checkpoints"
REF = ROOT / "data" / "interim" / "E" / "p2_reference"
RAW_EVENTS = ROOT / "data" / "raw" / "events"
TMP = ROOT / "data" / "interim" / "E" / "tmp_verify"
PIN = "74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446"
GWADAR = "Context only: below 1 call/day in 2024; raw counts only (Q-E-23)"
# Commit holding dim_date.csv as it was before the re-run. Fixed on purpose: later commits contain the re-run file.
BASELINE = "ae50f0e"
INFO_DATE_ORDER = ("Row order differs from the committed file; values identical on every date; "
                   "downstream steps join on key fields, so order is not used.")
INFO_COLUMN_ORDER = ("crisis_phase_typed column order differs from the raw file; names and values identical; "
                     "later steps refer to columns by name.")
CHECKED_AT = dt.datetime.now()
WRITE = "--write-pages" in sys.argv
e = html.escape


class Page:
    def __init__(self):
        self.checks, self.examples, self.notes = [], [], []

    def check(self, group, name, passed, expected, got):
        self.checks.append((group, name, "PASS" if passed else "FAIL", str(expected), str(got)))

    def info(self, group, name, expected, got):
        self.checks.append((group, name, "INFO", str(expected), str(got)))

    def count(self, status):
        return sum(c[2] == status for c in self.checks)


def written_at(path):
    return dt.datetime.fromtimestamp(path.stat().st_mtime)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8-sig")


def raw_csv(path):
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False, na_values=[""])


def load(path, families, date_format, page=None, name=""):
    """Typed frame. Dates are parsed strictly with date_format; with a page, anything unparsed is a failed check."""
    raw = raw_csv(path)
    out = pd.DataFrame(index=raw.index)
    for col in raw.columns:
        family, s = families[col], raw[col]
        if family == "date":
            parsed = pd.to_datetime(s, format=date_format, errors="coerce")
            if page:
                shape = s.dropna().str.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}")
                bad = int((parsed.isna() & s.notna()).sum())
                page.check("Date formats", f"{name}.{col}: every value is M/D/YYYY and parses", shape.all() and bad == 0,
                           "0 unparsed", f"{bad} unparsed, {int((~shape).sum())} other form, {int(s.isna().sum())} blank")
            out[col] = parsed
        elif family == "bool":
            out[col] = typed(s.map(lambda v: v if pd.isna(v) else {"true": True, "false": False}[v.lower()]), "bool")
        else:
            out[col] = typed(s, family)
    return out


def diff(page, group, a, b, key, families, la, lb):
    page.check(group, f"Row count {la} = {lb}", len(a) == len(b), len(b), len(a))
    page.check(group, f"{key} unique in both", not a[key].duplicated().any() and not b[key].duplicated().any(),
               "0 duplicates", f"{int(a[key].duplicated().sum())} / {int(b[key].duplicated().sum())}")
    m = a.merge(b, on=key, how="outer", suffixes=("_a", "_b"), indicator=True)
    page.check(group, f"Keys only in {la} / only in {lb}", (m._merge == "both").all(), "0 / 0",
               f"{int((m._merge == 'left_only').sum())} / {int((m._merge == 'right_only').sum())}")
    m = m[m._merge == "both"]
    total = n = 0
    for col in a.columns:
        if col == key or col not in b:
            continue
        x, y = m[col + "_a"], m[col + "_b"]
        equal = ((x - y).abs() < 1e-9) if families[col] == "float" else (x == y)
        bad = m[~(equal.fillna(False).astype(bool) | (x.isna() & y.isna()))]
        total, n = total + len(bad), n + 1
        if len(bad):
            page.examples.append((f"{group}: {col} ({la} vs {lb})", bad[[key, col + "_a", col + "_b"]].head(10)))
    page.check(group, f"Values that differ, {n} non-key columns", total == 0, 0, total)


def hyper_vs_csv(page, stem, families, csv, key):
    group = f"{stem}.hyper vs CSV"
    info, examples = compare_hyper(C / f"{stem}.hyper", {"CSV": csv}, families, list(csv.columns), [key],
                                   lambda g, n, p, x, y: page.check(group, n, p, x, y))
    page.examples += examples
    h = read_hyper(C / f"{stem}.hyper")[2]
    same = h[key].tolist() == csv[key].tolist()
    expected, got = "same sequence of " + key, "same" if same else "different order"
    values_identical = all(c[2] == "PASS" for c in page.checks if c[0] == group)
    if stem == "dim_date" and not same and values_identical:
        page.info(group, f"Same row order (row for row). {INFO_DATE_ORDER} (This line compares dim_date.hyper with dim_date.csv.)",
                  expected, got)
    else:
        page.check(group, "Same row order (row for row)", same, expected, got)
    return h


def png(labels, series, title):
    fig, ax = plt.subplots(figsize=(8, 3.4))
    n = len(series)
    width = 0.8 / n
    top = max(max(v) for v in series.values())
    for i, (label, values) in enumerate(series.items()):
        bars = ax.bar([x + (i - (n - 1) / 2) * width for x in range(len(labels))], values, width * 0.93, label=label,
                      color=["#2a78d6", "#1baf7a", "#eda100"][i])
        ax.bar_label(bars, fontsize=8, padding=2)
    ax.set_xticks(range(len(labels)), labels, fontsize=8)
    ax.set_ylim(0, top * 1.18)
    ax.set_title(title, loc="left", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, ncol=n, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    return f'<img alt="{e(title)}" src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'


def tbl(df):
    return df.astype(object).where(df.notna(), "").to_html(index=False, border=0)


def render(page, out, title, files, numbers, charts, samples):
    n_pass, n_info, n_fail = (page.count(s) for s in ("PASS", "INFO", "FAIL"))
    css = {"PASS": "ok", "INFO": "info", "FAIL": "bad"}
    body = ""
    for group in dict.fromkeys(c[0] for c in page.checks):
        rows = [c for c in page.checks if c[0] == group]
        tally = ", ".join(f"{sum(c[2] == s for c in rows)} {s}" for s in ("PASS", "INFO", "FAIL") if any(c[2] == s for c in rows))
        body += f"<h3>{e(group)}: {tally}</h3><table><tr><th>Result</th><th>Check</th><th>Expected</th><th>Found</th></tr>"
        body += "".join(f"<tr class='{css[c[2]]}'><td>{c[2]}</td><td>{e(c[1])}</td><td>{e(c[3])}</td><td>{e(c[4])}</td></tr>" for c in rows)
        body += "</table>"
    items = "".join(f"<li>{c[2]}: {e(c[0])}: {e(c[1])} (expected {e(c[3])}, found {e(c[4])})</li>" for c in page.checks if c[2] != "PASS")
    items += "".join(f"<li>{e(n)}</li>" for n in page.notes)
    examples = "".join(f"<h3>{e(t)}</h3>{tbl(d)}" for t, d in page.examples) or "<p>No mismatching values.</p>"
    nums = "".join(f"<tr><td>{e(k)}</td><td>{e(str(v))}</td></tr>" for k, v in numbers)
    rows = "".join(f"<tr><td>{e(p.relative_to(ROOT).as_posix())}</td><td>{written_at(p):%Y-%m-%d %H:%M:%S}</td><td>{sha256(p)}</td></tr>" for p in files)
    out.write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(out.stem)}</title>
<style>body{{font:14px system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 12px;color:#222;background:#fff}}
table{{border-collapse:collapse;margin:8px 0 16px;font-size:12px;display:block;overflow-x:auto}}td,th{{border:1px solid #ccc;padding:3px 6px;text-align:left;vertical-align:top}}
tr.ok td:first-child{{background:#d5f0d5;color:#145214;font-weight:700}}tr.bad td:first-child{{background:#f7d4d4;color:#8a1010;font-weight:700}}
tr.info td:first-child{{background:#dbe9fb;color:#123c73;font-weight:700}}
.banner{{padding:10px 14px;font-weight:700;background:{'#f7d4d4' if n_fail else '#d5f0d5'}}}img{{max-width:100%}}</style></head><body>
<h1>{e(title)}</h1><p class="banner">{n_pass} PASS, {n_info} INFO, {n_fail} FAIL (of {len(page.checks)} lines). STOPPED, waiting for approval.</p>
<p><b>Checked: {CHECKED_AT:%Y-%m-%d %H:%M:%S}</b> (local time) by scripts/E_verify_phase2_part2.py. data/clean is only read; scripts/A_hyper.py reads each extract from a temporary copy.</p>
<h2>Problems, information and observations</h2><ul>{items or '<li>None.</li>'}</ul>
<h2>Actual numbers found</h2><table><tr><th>Item</th><th>Found</th></tr>{nums}</table>
<h2>Files read, with the time each was written (file system)</h2><table><tr><th>File</th><th>Written</th><th>sha256</th></tr>{rows}</table>
<h2>Charts</h2>{charts}<h2>Checks</h2>{body}<h2>Mismatch examples (up to 10 rows each)</h2>{examples}<h2>Sample rows</h2>{samples}</body></html>""",
                   encoding="utf-8")


def check_dim_port():
    page = Page()
    families = {c: "text" for c in raw_csv(C / "dim_port.csv").columns}
    families.update({c: "float" for c in ["lat", "lon", "dist_hormuz_km"]})
    families.update({c: "bool" for c in ["inside_hormuz", "control_group", "context_only"]})
    src = load(C / "dim_port.csv", families, None)
    csv = load(C / "dim_port_typed.csv", families, None)
    h = hyper_vs_csv(page, "dim_port_typed", families, csv, "port_id")
    digest = sha256(C / "dim_port.csv")
    status = git("status", "--porcelain", "--", "data/clean/dim_port.csv").strip()
    page.check("Approved input", "data/clean/dim_port.csv sha256 unchanged", digest == PIN, PIN, digest)
    page.check("Approved input", "Not overwritten: git shows no change to it", status == "", "clean",
               status or f"clean; file last written {written_at(C / 'dim_port.csv'):%Y-%m-%d %H:%M}")
    page.check("Shape", "CSV rows / fields", csv.shape == (70, 13), "70 / 13", f"{len(csv)} / {csv.shape[1]}")
    page.check("Shape", "Hyper rows / fields", h.shape == (70, 13), "70 / 13", f"{len(h)} / {h.shape[1]}")
    page.check("Shape", "Column names and order = dim_port.csv", list(csv.columns) == list(src.columns),
               ", ".join(src.columns), ", ".join(csv.columns))
    diff(page, "CSV vs dim_port.csv", csv, src, "port_id", families, "Prep CSV", "dim_port.csv")
    diff(page, "Hyper vs dim_port.csv", h, src, "port_id", families, "Prep Hyper", "dim_port.csv")
    nine = ["port_id", "port_name_std", "lat", "lon", "zone", "inside_hormuz", "control_group", "context_only", "dist_hormuz_km"]
    flags = ["inside_hormuz", "control_group", "context_only"]
    numbers = []
    for label, d in (("CSV", csv), ("Hyper", h)):
        for col in nine:
            page.check("Completeness", f"{label}: {col} non-null", d[col].notna().sum() == 70, 70, int(d[col].notna().sum()))
        page.check("Completeness", f"{label}: label_note non-null", d.label_note.notna().sum() == 5, 5, int(d.label_note.notna().sum()))
        g = d[d.label_note == GWADAR]
        page.check("Gwadar note", f"{label}: exact note on exactly 1 row, port431", g.port_id.tolist() == ["port431"],
                   "1 row (port431)", f"{len(g)} row(s) {g.port_id.tolist()}")
        found = [int(d[c].sum()) for c in flags]
        page.check("Flags", f"{label}: inside_hormuz / control_group / context_only", found == [27, 13, 2], "27 / 13 / 2",
                   " / ".join(map(str, found)))
        numbers += [(f"{label} rows / fields", f"{len(d)} / {d.shape[1]}"),
                    (f"{label} non-null, nine fields", " / ".join(str(int(d[c].notna().sum())) for c in nine)),
                    (f"{label} label_note non-null", int(d.label_note.notna().sum())),
                    (f"{label} Gwadar note rows", len(g)), (f"{label} flags", " / ".join(map(str, found)))]

    shots = sorted((ROOT / "prep" / "screens").glob("dim_port_*.png"))
    run = written_at(C / "dim_port_typed.csv")
    flow = written_at(ROOT / "prep" / "flow_dim_port.tfl")
    flow_text = (f"flow unchanged: the flow file was last written at {flow:%H:%M}, before the current outputs" if flow < run
                 else f"the flow file was written at {flow:%H:%M}, after the current outputs")
    page.notes.append(f"The screenshots of the dim_port run (in prep/screens/, linked at the foot of this page) are from the 12:39 run; "
                      f"the current files are from the {run:%H:%M} run ({flow_text}).")
    charts = png(flags, {k: [int(d[c].sum()) for c in flags] for k, d in (("dim_port.csv", src), ("Prep CSV", csv), ("Prep Hyper", h))},
                 "Ports with each flag true")
    samples = "".join(f"<h3>{k}: port106, port107, port431 and first 10</h3>{tbl(d[d.port_id.isin(['port106', 'port107', 'port431'])])}{tbl(d.head(10))}"
                      for k, d in (("Prep CSV", csv), ("Prep Hyper", h)))
    samples += "<h2>Screenshots (prep/screens/)</h2><ul>" + "".join(f'<li><a href="../../prep/screens/{p.name}">{p.name}</a></li>' for p in shots) + "</ul>"
    files = [C / "dim_port.csv", C / "dim_port_typed.csv", C / "dim_port_typed.hyper"]
    return page, (CP / "CP2-E-verify-dim_port.html", "CP2-E-verify · dim_port", files, numbers, charts, samples)


def run_a12():
    """Run the existing dim_date check with its two writes (its HTML page and its agent-log line) switched off."""
    real_write, real_log = pathlib.Path.write_text, A_common.log
    buf = io.StringIO()
    pathlib.Path.write_text = lambda self, *a, **k: None
    A_common.log = lambda *a, **k: None
    try:
        with contextlib.redirect_stdout(buf):
            runpy.run_path(str(ROOT / "scripts" / "A12_verify_dim_date.py"), run_name="__main__")
    finally:
        pathlib.Path.write_text, A_common.log = real_write, real_log
    return buf.getvalue().splitlines()[0]


def check_events():
    page = Page()
    pf = {"phase": "text", "start_date": "date", "end_date": "date", "days": "int", "start_event_id": "text", "start_event_confidence": "text"}
    ef = {c: "text" for c in raw_csv(RAW_EVENTS / "events_final.csv").columns}
    ef["event_date"] = "date"
    df = {"date": "date", "year": "int", "month": "int", "day": "int", "year_month": "text", "month_start": "date",
          "weekday_name": "text", "is_weekend": "bool"}
    ph = load(C / "crisis_phase_typed.csv", pf, "%m/%d/%Y", page, "crisis_phase_typed")
    ev = load(C / "events_typed.csv", ef, "%m/%d/%Y", page, "events_typed")
    dd = load(C / "dim_date.csv", df, "%m/%d/%Y", page, "dim_date")
    hp = hyper_vs_csv(page, "crisis_phase_typed", pf, ph, "phase")
    he = hyper_vs_csv(page, "events_typed", ef, ev, "event_id")
    hd = hyper_vs_csv(page, "dim_date", df, dd, "date")
    for name, a, b, cols, key in (("crisis_phase_typed", ph, hp, ["start_date", "end_date"], "phase"),
                                  ("events_typed", ev, he, ["event_date"], "event_id"),
                                  ("dim_date", dd, hd, ["date", "month_start"], "date")):
        for col in cols:
            if key == col:
                n = len(set(a[col]) ^ set(b[col]))
                ok = sorted(a[col]) == sorted(b[col])
            else:
                m = a[[key, col]].merge(b[[key, col]], on=key, how="outer", suffixes=("_c", "_h"))
                n = int((m[col + "_c"] != m[col + "_h"]).sum())
                ok = n == 0
            page.check("Date formats", f"{name}.{col}: CSV M/D/YYYY parses to the Hyper date", ok, "0 differ", f"{n} differ")
    ref_ph = load(REF / "crisis_phase_typed.csv", pf, "%Y-%m-%d")
    ref_ev = load(REF / "events_typed.csv", ef, "%Y-%m-%d")
    diff(page, "Phases vs Python reference", ph, ref_ph, "phase", pf, "Prep", "reference")
    diff(page, "Events vs Python reference", ev, ref_ev, "event_id", ef, "Prep", "reference")
    diff(page, "Events vs raw events_final.csv", ev, load(RAW_EVENTS / "events_final.csv", ef, "%Y-%m-%d"), "event_id", ef, "Prep", "raw")

    expected_days = [2615, 44, 66, 27, 136]
    days_text = " / ".join(map(str, expected_days))
    for label, p, v, dates in (("CSV", ph, ev, dd["date"]), ("Hyper", hp, he, hd["date"])):
        page.check("crisis_phase", f"{label}: rows / fields", p.shape == (5, 6), "5 / 6", f"{len(p)} / {p.shape[1]}")
        s = p.sort_values("start_date")
        days = s.days.astype(int).tolist()
        page.check("crisis_phase", f"{label}: days per phase", days == expected_days, days_text, " / ".join(map(str, days)))
        calc = [(r.end_date - r.start_date).days + 1 for r in s.itertuples()]
        page.check("crisis_phase", f"{label}: days = end - start + 1", calc == days, days, calc)
        pre = p.loc[p.phase == "Pre-war", "start_date"].dt.strftime("%Y-%m-%d").tolist()
        page.check("crisis_phase", f"{label}: Pre-war start", pre == ["2019-01-01"], "2019-01-01", ", ".join(pre))
        n_ph = pd.Series([int(((p.start_date <= d) & (p.end_date >= d)).sum()) for d in dates])
        page.check("Coverage", f"{label}: dim_date dates in exactly one phase",
                   len(n_ph) == 2888 and (n_ph == 1).all() and dates.nunique() == 2888, "2,888 of 2,888",
                   f"{int((n_ph == 1).sum()):,} of {len(n_ph):,}; in none {int((n_ph == 0).sum())}, in two or more {int((n_ph > 1).sum())}")
        per = [int(((dates >= r.start_date) & (dates <= r.end_date)).sum()) for r in s.itertuples()]
        page.check("Coverage", f"{label}: dim_date dates counted per phase", per == expected_days, days_text, " / ".join(map(str, per)))
        page.check("events", f"{label}: rows / fields", v.shape == (17, 17), "17 / 17", f"{len(v)} / {v.shape[1]}")
        outside, disagree = [], []
        for r in v.itertuples():
            own = p[p.phase == r.crisis_phase]
            if len(own) != 1 or not (own.start_date.iloc[0] <= r.event_date <= own.end_date.iloc[0]):
                outside.append(r.event_id)
            if p[(p.start_date <= r.event_date) & (p.end_date >= r.event_date)].phase.tolist() != [r.crisis_phase]:
                disagree.append(r.event_id)
        page.check("events", f"{label}: events dated outside their phase's range", not outside, 0, f"{len(outside)} {outside or ''}")
        page.check("events", f"{label}: event's crisis_phase differs from the phase table by date", not disagree, 0, f"{len(disagree)} {disagree or ''}")
        bad = []
        for r in p[p.start_event_id.notna()].itertuples():
            m = v[v.event_id == r.start_event_id]
            if len(m) != 1 or m.event_date.iloc[0] != r.start_date or m.crisis_phase.iloc[0] != r.phase:
                bad.append(r.start_event_id)
        page.check("events", f"{label}: (extra) each phase's start_event_id is an event on its start date, in that phase",
                   not bad, 0, f"{len(bad)} {bad or ''}")

    old = pd.read_csv(io.StringIO(git("show", f"{BASELINE}:data/clean/dim_date.csv")), dtype=str, keep_default_na=False)
    new = pd.read_csv(C / "dim_date.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    by_date = lambda d: d.sort_values("date").reset_index(drop=True)
    same_values = list(old.columns) == list(new.columns) and by_date(old).equals(by_date(new))
    page.check("dim_date re-check", f"Rows: committed version before the re-run (commit {BASELINE}) / current",
               len(old) == len(new) == 2888, "2,888 / 2,888", f"{len(old):,} / {len(new):,}")
    page.check("dim_date re-check", f"Same columns and values as commit {BASELINE}, ignoring row order", same_values,
               "equal", "equal" if same_values else "differs")
    line = run_a12()
    page.check("dim_date re-check", "scripts/A12_verify_dim_date.py (run with its page and log writes switched off)",
               line.endswith("77/77"), "77/77", line)

    order_raw = list(raw_csv(RAW_EVENTS / "crisis_phase.csv").columns)
    names_and_values = all(c[2] == "PASS" for c in page.checks if c[0] == "Phases vs Python reference") and set(ph.columns) == set(order_raw)
    if list(ph.columns) != order_raw:
        if names_and_values:
            page.info("crisis_phase", INFO_COLUMN_ORDER, ", ".join(order_raw), ", ".join(ph.columns))
        else:
            page.check("crisis_phase", "Column order differs and names or values differ too", False, ", ".join(order_raw), ", ".join(ph.columns))
    moved = int((old.date.values != new.date.values).sum()) if len(old) == len(new) else "n/a"
    page.notes.append(f"dim_date.csv against commit {BASELINE}: {moved} of {len(new)} row positions hold a different date.")

    s = ph.sort_values("start_date")
    names = s.phase.tolist()
    numbers = [("crisis_phase rows / fields", f"{len(ph)} / {ph.shape[1]}"), ("events rows / fields", f"{len(ev)} / {ev.shape[1]}"),
               ("dim_date rows", f"{len(dd):,}")]
    numbers += [(r.phase, f"{r.start_date:%Y-%m-%d} to {r.end_date:%Y-%m-%d}, {r.days} days, {int((ev.crisis_phase == r.phase).sum())} events")
                for r in s.itertuples()]
    numbers.append(("dim_date 77/77 script result", line))
    charts = png(names, {k: [int(d.set_index("phase").days[n]) for n in names] for k, d in (("Reference", ref_ph), ("Prep CSV", ph), ("Prep Hyper", hp))},
                 "Days per phase")
    charts += png(names, {k: [int((d.crisis_phase == n).sum()) for n in names] for k, d in (("Reference", ref_ev), ("Prep CSV", ev), ("Prep Hyper", he))},
                  "Events per phase")
    samples = (f"<h3>crisis_phase_typed (all)</h3>{tbl(ph)}<h3>events_typed (all rows, key columns)</h3>"
               f"{tbl(ev[['event_id', 'event_date', 'crisis_phase', 'starts_phase', 'label']])}"
               f"<h3>events_typed (first 3 rows, all fields)</h3>{tbl(ev.head(3))}"
               f"<h3>dim_date (first 10 by date)</h3>{tbl(dd.sort_values('date').head(10))}")
    files = [C / f for f in ["crisis_phase_typed.csv", "crisis_phase_typed.hyper", "events_typed.csv", "events_typed.hyper",
                             "dim_date.csv", "dim_date.hyper"]]
    return page, (CP / "CP2-E-verify-events.html", "CP2-E-verify · crisis_phase, events, dim_date re-check", files, numbers, charts, samples)


def main():
    before = {p.name: sha256(p) for p in C.iterdir() if p.is_file()}
    TMP.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(TMP)  # keeps A_hyper's temporary copies inside the project
    try:
        results = [check_dim_port(), check_events()]
    finally:
        tempfile.tempdir = None
        shutil.rmtree(TMP, ignore_errors=True)
    totals = dict.fromkeys(("PASS", "INFO", "FAIL"), 0)
    for page, args in results:
        if WRITE:
            render(page, *args)
        print(f"{args[0].name}: " + ", ".join(f"{page.count(s)} {s}" for s in totals) + ("  (page written)" if WRITE else "  (page not written)"))
        for c in page.checks:
            if c[2] != "PASS":
                print(f"   {c[2]} | {c[0]} | {c[1]} | found: {c[4]}")
        for s in totals:
            totals[s] += page.count(s)
    print("TOTAL: " + ", ".join(f"{v} {k}" for k, v in totals.items()))
    unchanged = before == {p.name: sha256(p) for p in C.iterdir() if p.is_file()}
    print("data/clean unchanged:", unchanged)
    sys.exit(1 if totals["FAIL"] or not unchanged else 0)


main()
