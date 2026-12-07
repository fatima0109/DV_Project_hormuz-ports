"""Shared .hyper verification for Lane A (use it for EVERY .hyper check): read a Tableau extract and compare it with the
CSV output and the Python reference (rows, columns, column order, types, per-column statistics, full-key diff).

The original file is never opened: Hyper works on a temporary copy, the original's sha256 is checked before and after,
usage telemetry to Tableau is switched off, and Hyper's log goes to the temporary folder.
Needs tableauhyperapi in .venv (installed 7 Dec 2026)."""
import shutil
import tempfile
from pathlib import Path

import pandas as pd
from tableauhyperapi import Connection, HyperProcess, Telemetry, TypeTag

from A_common import sha256

FAMILY = {TypeTag.DATE: "date", TypeTag.SMALL_INT: "int", TypeTag.INT: "int", TypeTag.BIG_INT: "int", TypeTag.TEXT: "text",
          TypeTag.VARCHAR: "text", TypeTag.CHAR: "text", TypeTag.BOOL: "bool", TypeTag.DOUBLE: "float", TypeTag.FLOAT: "float",
          TypeTag.NUMERIC: "float", TypeTag.TIMESTAMP: "datetime", TypeTag.TIMESTAMP_TZ: "datetime"}


def typed(series, family):
    """One column as a comparable pandas type."""
    if family in ("date", "datetime"):
        return pd.to_datetime(series.map(lambda v: None if v is None or pd.isna(v) else str(v)))
    if family == "int":
        return pd.to_numeric(series).astype("Int64")
    if family == "float":
        return pd.to_numeric(series).astype("float64")
    if family == "bool":
        return series.map({True: True, False: False, "True": True, "False": False}).astype("boolean")
    return series.astype("string")


def read_hyper(path):
    """Returns (table name, [(column, family, sql type)], DataFrame, sha256 of the untouched original)."""
    path = Path(path)
    before = sha256(path)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / path.name
        shutil.copy2(path, copy)
        with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_dir": tmp}) as hyper:
            with Connection(endpoint=hyper.endpoint, database=copy) as con:
                tables = [t for s in con.catalog.get_schema_names() for t in con.catalog.get_table_names(s)]
                if len(tables) != 1:
                    raise SystemExit(f"STOP: expected one table in {path.name}, found {tables}")
                definition = con.catalog.get_table_definition(tables[0])
                columns = [(c.name.unescaped, FAMILY.get(c.type.tag, str(c.type)), str(c.type)) for c in definition.columns]
                rows = con.execute_list_query(f"SELECT * FROM {tables[0]}")
    if sha256(path) != before:
        raise SystemExit(f"STOP: {path.name} changed while being read")
    df = pd.DataFrame(rows, columns=[c[0] for c in columns])
    for name, family, _ in columns:
        df[name] = typed(df[name], family)
    return str(tables[0]), columns, df, before


def stats(s, family):
    nn = s.dropna()
    total = round(float(nn.sum()), 6) if family in ("int", "float", "bool") else "n/a"
    ordered = len(nn) and family != "bool"
    return (total, str(nn.min()) if ordered else "n/a", str(nn.max()) if ordered else "n/a", int(s.isna().sum()), int(s.nunique()))


def compare_hyper(path, others, families, order, keys, check):
    """others: {label: DataFrame already typed with `families`}. check(group, name, passed, expected, got) records a result.
    Returns (info dict, [(title, example rows)])."""
    table, columns, h, digest = read_hyper(path)
    got = {c[0]: c[1] for c in columns}
    names = [c[0] for c in columns]
    g = "Hyper extract"
    check(g, "Column names (no missing, no extra)", set(names) == set(order), ", ".join(order), ", ".join(names))
    check(g, "Column order", names == order, ", ".join(order), ", ".join(names))
    for col in order:
        check(g, f"{col}: stored type is {families[col]}", got.get(col) == families[col], families[col],
              next((c[2] for c in columns if c[0] == col), "missing"))
    examples = []
    shared = [c for c in order if c in h and got.get(c) == families[c]]
    for label, other in others.items():
        check(g, f"Row count = {label}", len(h) == len(other), f"{len(other):,}", f"{len(h):,}")
        for col in shared:
            a, b = stats(h[col], families[col]), stats(other[col], families[col])
            check(g, f"{col}: sum / min / max / nulls / distinct = {label}", a == b, " / ".join(map(str, b)), " / ".join(map(str, a)))
        m = h.merge(other, on=keys, how="outer", suffixes=("_hyper", "_other"), indicator=True)
        only_h, only_o = m[m._merge == "left_only"], m[m._merge == "right_only"]
        check(g, f"Keys only in the extract / only in {label}", len(only_h) == 0 and len(only_o) == 0, "0 / 0", f"{len(only_h)} / {len(only_o)}")
        check(g, f"Key unique in the extract", not h.duplicated(keys).any(), 0, int(h.duplicated(keys).sum()))
        both = m[m._merge == "both"]
        n_bad = 0
        for col in [c for c in shared if c not in keys]:
            a, b = both[f"{col}_hyper"], both[f"{col}_other"]
            equal = ((a - b).abs() < 1e-9) if families[col] == "float" else (a == b)
            diff = both[~(equal.fillna(False).astype(bool) | (a.isna() & b.isna()))]
            n_bad += len(diff)
            if len(diff):
                examples.append((f"{col}: extract vs {label}", diff[keys + [f"{col}_hyper", f"{col}_other"]].head(10)))
        check(g, f"Values that differ from {label} (all columns, full-key diff)", n_bad == 0, 0, n_bad)
        for title, d in ((f"Only in the extract vs {label}", only_h), (f"Only in {label}", only_o)):
            if len(d):
                examples.append((title, d.head(10)))
    return {"table": table, "columns": columns, "rows": len(h), "sha256": digest}, examples
