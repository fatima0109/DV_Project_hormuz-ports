"""Verify the Tableau Prep outputs of branch dim_port (CSV and Hyper) against the Python reference.

Read-only on data/. Writes reports/checkpoints/CP2-E-verify-dim_port.html and one line in reports/agent_log_E.md."""
import base64
import datetime as dt
import html
import io
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from A_common import PKT, ROOT, sha256
from A_hyper import compare_hyper, read_hyper, typed

INPUT = ROOT / "data" / "clean" / "dim_port.csv"
CSV = ROOT / "data" / "clean" / "dim_port_typed.csv"
HYPER = ROOT / "data" / "clean" / "dim_port_typed.hyper"
REF = ROOT / "data" / "interim" / "E" / "p2_reference" / "dim_port_typed.csv"
OUT = ROOT / "reports" / "checkpoints" / "CP2-E-verify-dim_port.html"
INPUT_SHA = "74d4dea1087b11c9ccb323a4627326c83c6a397816d708c0a880278f4735c446"
GWADAR = "Context only: below 1 call/day in 2024; raw counts only (Q-E-23)"
KEY = ["port_id"]
ORDER = ["port_id", "portname_raw", "port_name_std", "country", "ISO3", "lat", "lon", "zone",
         "inside_hormuz", "control_group", "context_only", "label_note", "dist_hormuz_km"]
FAM = {c: "text" for c in ORDER}
FAM.update({c: "float" for c in ("lat", "lon", "dist_hormuz_km")})
FAM.update({c: "bool" for c in ("inside_hormuz", "control_group", "context_only")})
FLAGS = {"inside_hormuz": 27, "control_group": 13, "context_only": 2}

checks, examples = [], []


def check(group, name, passed, expected, got):
    checks.append((group, name, bool(passed), str(expected), str(got)))


def load(path):
    """CSV as text, then typed by family. A value that does not parse raises instead of becoming null."""
    raw = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False, na_values=[""])
    df = pd.DataFrame(index=raw.index)
    for c in raw.columns:
        s = raw[c]
        if FAM.get(c) == "bool":
            s = s.map(lambda v: v if pd.isna(v) else {"true": True, "false": False}[v.lower()])
        df[c] = typed(s, FAM.get(c, "text"))
    return list(raw.columns), df, raw


def col_stats(s, family):
    nn = s.dropna()
    total = float(nn.sum()) if family in ("float", "bool") else None
    lo = hi = None
    if family == "float":
        lo, hi = float(nn.min()), float(nn.max())
    elif family == "text":
        lo, hi = nn.min(), nn.max()
    return {"sum": total, "min": lo, "max": hi, "nulls": int(s.isna().sum()), "distinct": int(s.nunique())}


def same(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) < 1e-8
    return a == b


def fmt(v):
    return "n/a" if v is None else (f"{v:.8f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v))


input_before = sha256(INPUT)
check("Inputs", "Approved dim_port.csv unchanged (sha256)", input_before == INPUT_SHA, INPUT_SHA[:16], input_before[:16])
csv_sha = sha256(CSV)

ref_cols, ref, _ = load(REF)
csv_cols, csv, csv_raw = load(CSV)

g = "CSV output"
check(g, "Row count", len(csv) == 70 == len(ref), 70, len(csv))
check(g, "Column count", len(csv_cols) == 13, 13, len(csv_cols))
check(g, "Column names and order", csv_cols == ref_cols == ORDER, ", ".join(ORDER), ", ".join(csv_cols))
for c in ORDER:
    note = "parsed as " + FAM[c]
    check(g, f"{c}: every value parses as {FAM[c]}", c in csv, FAM[c], note if c in csv else "missing")
for c in [c for c in ORDER if c in csv]:
    a, b = col_stats(csv[c], FAM[c]), col_stats(ref[c], FAM[c])
    check(g, f"{c}: sum / min / max / nulls / distinct", all(same(a[k], b[k]) for k in a),
          " / ".join(fmt(b[k]) for k in b), " / ".join(fmt(a[k]) for k in a))
check(g, "port_id unique", not csv.port_id.duplicated().any(), 0, int(csv.port_id.duplicated().sum()))
m = csv.merge(ref, on=KEY, how="outer", suffixes=("_prep", "_ref"), indicator=True)
only_p, only_r = m[m._merge == "left_only"], m[m._merge == "right_only"]
check(g, "Keys only in Prep CSV / only in reference", not len(only_p) and not len(only_r), "0 / 0", f"{len(only_p)} / {len(only_r)}")
for title, d in (("CSV: keys only in Prep", only_p), ("CSV: keys only in reference", only_r)):
    if len(d):
        examples.append((title, d.head(10)))
both = m[m._merge == "both"]
for c in [c for c in ORDER if c not in KEY and c in csv]:
    a, b = both[f"{c}_prep"], both[f"{c}_ref"]
    equal = ((a - b).abs() < 1e-9) if FAM[c] == "float" else (a == b)
    diff = both[~(equal.fillna(False).astype(bool) | (a.isna() & b.isna()))]
    check(g, f"Full-key diff: {c}", not len(diff), 0, len(diff))
    if len(diff):
        examples.append((f"CSV vs reference: {c}", diff[KEY + [f"{c}_prep", f"{c}_ref"]].head(10)))

info, hyper_examples = compare_hyper(HYPER, {"Python reference": ref, "Prep CSV": csv}, FAM, ORDER, KEY, check)
examples += hyper_examples
check("Hyper extract", "Row count is 70", info["rows"] == 70, 70, info["rows"])
check("Hyper extract", "Column count is 13", len(info["columns"]) == 13, 13, len(info["columns"]))
hyp = read_hyper(HYPER)[2]

sources = {"Python reference": ref, "Prep CSV": csv, "Prep Hyper": hyp}
for label, df in sources.items():
    for flag, n in FLAGS.items():
        got = int(df[flag].fillna(False).sum())
        check("Flags and Gwadar note", f"{label}: {flag} true", got == n, n, got)
    note = df.loc[df.port_id == "port431", "label_note"].tolist()
    check("Flags and Gwadar note", f"{label}: Gwadar (port431) label_note exact text", note == [GWADAR], GWADAR, note[0] if note else "no port431")
    n_notes = int(df.label_note.notna().sum())
    check("Flags and Gwadar note", f"{label}: rows with a label_note", n_notes == 5, 5, n_notes)

check("Inputs", "Prep CSV unchanged while being read", sha256(CSV) == csv_sha, csv_sha[:16], sha256(CSV)[:16])
check("Inputs", "Approved dim_port.csv unchanged after the run", sha256(INPUT) == input_before, input_before[:16], sha256(INPUT)[:16])

passed = sum(c[2] for c in checks)
failed = len(checks) - passed


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


COLORS = ["#2a78d6", "#1baf7a", "#eda100"]


def grouped(categories, values, title):
    fig, ax = plt.subplots(figsize=(8, 3.4))
    top = max(max(v) for v in values.values())
    for i, (label, v) in enumerate(values.items()):
        bars = ax.bar([x + (i - 1) * 0.27 for x in range(len(categories))], v, 0.25, label=label, color=COLORS[i])
        ax.bar_label(bars, fontsize=8, padding=2)
    ax.set_xticks(range(len(categories)), categories)
    ax.set_ylim(0, top * 1.18)
    ax.set_title(title, loc="left", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    return png(fig)


fig1 = grouped(list(FLAGS), {k: [int(d[f].fillna(False).sum()) for f in FLAGS] for k, d in sources.items()}, "Ports with each flag true")
zones = sorted(ref.zone.dropna().unique())
fig2 = grouped(zones, {k: [int((d.zone == z).sum()) for z in zones] for k, d in sources.items()}, "Ports by zone")

e = html.escape


def table(df):
    return df.astype(object).where(df.notna(), "").to_html(index=False, border=0)


def check_table(group):
    rows = "".join(
        f"<tr class='{'ok' if p else 'bad'}'><td>{'PASS' if p else 'FAIL'}</td><td>{e(n)}</td><td>{e(x)}</td><td>{e(y)}</td></tr>"
        for gr, n, p, x, y in checks if gr == group)
    n = sum(c[0] == group for c in checks)
    ok = sum(c[0] == group and c[2] for c in checks)
    return f"<h3>{e(group)}: {ok} of {n} green</h3><table><tr><th>Result</th><th>Check</th><th>Expected</th><th>Got</th></tr>{rows}</table>"


groups = list(dict.fromkeys(c[0] for c in checks))
reordered = csv.port_id.tolist() != ref.port_id.tolist()
bom = CSV.read_bytes().startswith(b"\xef\xbb\xbf")
sample_ids = ["port106", "port107", "port431"]
samples = "".join(f"<h3>{e(k)}</h3>{table(d[d.port_id.isin(sample_ids)])}{table(d.head(10))}" for k, d in sources.items())
mismatch = "".join(f"<h3>{e(t)}</h3>{table(d)}" for t, d in examples) or "<p>No mismatching rows, so there are no examples to show.</p>"
page = f"""<!doctype html><meta charset="utf-8"><title>CP2-E-verify-dim_port</title>
<style>body{{font:14px system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 12px;color:#222;background:#fff}}
table{{border-collapse:collapse;margin:8px 0 16px;font-size:12px;display:block;overflow-x:auto}}td,th{{border:1px solid #ccc;padding:3px 6px;text-align:left;vertical-align:top}}
tr.ok td:first-child{{background:#d5f0d5;color:#145214;font-weight:700}}tr.bad td:first-child{{background:#f7d4d4;color:#8a1010;font-weight:700}}
.banner{{padding:10px 14px;font-weight:700;background:{'#d5f0d5' if not failed else '#f7d4d4'}}}img{{max-width:100%}}</style>
<h1>CP2-E-verify · branch dim_port</h1>
<p class="banner">{passed} of {len(checks)} checks green, {failed} red. STOPPED, waiting for approval.</p>
<p>Built {dt.datetime.now(PKT):%Y-%m-%d %H:%M} by scripts/E18_verify_dim_port.py. Read-only on data/.</p>
<h2>Files</h2><table><tr><th>File</th><th>sha256</th></tr>
<tr><td>data/clean/dim_port.csv (flow input)</td><td>{input_before}</td></tr>
<tr><td>data/clean/dim_port_typed.csv</td><td>{csv_sha}</td></tr>
<tr><td>data/clean/dim_port_typed.hyper</td><td>{info['sha256']}</td></tr>
<tr><td>data/interim/E/p2_reference/dim_port_typed.csv</td><td>{sha256(REF)}</td></tr></table>
<h2>Normalisation and notes</h2><ul>
<li>Rows are matched on port_id. Prep CSV row order differs from the reference: {'yes' if reordered else 'no'}.</li>
<li>The branch has no date column, so no M/D/YYYY conversion was needed.</li>
<li>Booleans are read case-insensitively; numbers are compared as numbers (tolerance 1e-9 per value).</li>
<li>Prep CSV starts with a UTF-8 byte-order mark: {'yes' if bom else 'no'}.</li>
<li>CSV types are checked by parsing; stored types are checked in the Hyper extract (table {e(info['table'])}).</li></ul>
<h2>Charts</h2><img src="{fig1}" alt="Flag counts in reference, CSV and Hyper"><img src="{fig2}" alt="Ports per zone in reference, CSV and Hyper">
<h2>Checks</h2>{''.join(check_table(gr) for gr in groups)}
<h2>Mismatch examples (up to 10 rows each)</h2>{mismatch}
<h2>Sample rows</h2><p>For each source: ports port106, port107, port431, then the first 10 rows.</p>{samples}
<h2>Screenshots (prep/screens/)</h2><ul>{''.join(f'<li><a href="../../prep/screens/{p.name}">{p.name}</a></li>' for p in sorted((ROOT / 'prep' / 'screens').glob('dim_port_*.png')))}</ul>
"""
OUT.write_text(page, encoding="utf-8")

with (ROOT / "reports" / "agent_log_E.md").open("a", encoding="utf-8") as f:
    f.write(f"| {dt.datetime.now(PKT):%Y-%m-%d %H:%M} | scripts/E18_verify_dim_port.py | data/clean/dim_port.csv, dim_port_typed.csv, "
            f"dim_port_typed.hyper, p2_reference/dim_port_typed.csv (read only); 9 screenshots copied to prep/screens/ | "
            f"reports/checkpoints/CP2-E-verify-dim_port.html, prep/screens/captions.md | {len(csv)} | "
            f"{passed} of {len(checks)} checks pass; no data changed; not committed |\n")

print(json.dumps({"checks": len(checks), "passed": passed, "failed": [c for c in checks if not c[2]], "reordered": reordered, "bom": bom}, indent=1))
