"""M02 · Compare the three merge outputs of Prep with the Python references (PASS/FAIL, writes nothing).

Usage: M02_verify_merge.py [--csv] [--dir <folder>]
  default  reads data/clean/<table>.hyper (through A_hyper, which works on a copy)
  --csv    reads data/clean/<table>.csv with dd/mm/yyyy dates
References: data/interim/M/p3_reference/<table>_ref.csv. Rows are matched on a key, never on
position. validation_v12.val_row is only checked to be 1..n (build sheet V1).
Exit code 1 if anything fails. Column order differences are a WARN, not a FAIL.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'data' / 'interim' / 'M' / 'p3_reference'
EXPECTED = json.loads((REF / 'P3_expected_counts.json').read_text('utf-8'))
KEYS = {'port_day_master': ['port_id', 'date'],
        'chokepoint_day': ['choke_id', 'date'],
        'validation_v12': ['port_id', 'period_start', 'period_end', 'v12_class', 'calls_reported']}
DATES = {'date', 'month_start', 'last_trading_date', 'period_start', 'period_end'}
BOOLS = {'inside_hormuz', 'control_group', 'context_only', 'lc_region', 'lc_day', 'zero_run',
         'low_confidence', 'outlier_flag', 'is_weekend', 'brent_imputed'}
TEXT = {'port_id', 'choke_id', 'choke_name', 'port_name_std', 'country', 'ISO3', 'zone', 'label_note',
        'year_month', 'weekday_name', 'crisis_phase', 'entity', 'v12_class', 'metric', 'unit_std',
        'source_name', 'page_or_table', 'source_url', 'check_flag', 'match_status'}


def normalise(df, date_format):
    """Same types on both sides: dates, booleans, text (empty = NULL), everything else a number."""
    out = {}
    for c in df.columns:
        s = df[c].astype(object).where(df[c].notna(), None)
        s = s.map(lambda v: None if v is None or str(v) == '' else str(v))
        if c in DATES:
            out[c] = pd.to_datetime(s, format=date_format)
        elif c in BOOLS:
            out[c] = s.str.lower().map({'true': 1.0, 'false': 0.0}) if s.notna().any() else s.astype(float)
        elif c in TEXT:
            out[c] = s.astype('string')
        else:
            out[c] = pd.to_numeric(s).astype('float64')
    return pd.DataFrame(out)


def load_output(table, folder, use_csv):
    """Returns (DataFrame, {column: stored family} or None)."""
    if use_csv:
        raw = pd.read_csv(folder / f'{table}.csv', dtype=str, keep_default_na=False, encoding='utf-8-sig')
        return normalise(raw, '%d/%m/%Y'), None
    from A_hyper import read_hyper
    _, columns, df, _ = read_hyper(folder / f'{table}.hyper')
    return normalise(df, 'ISO8601'), {c[0]: c[1] for c in columns}


def main():
    use_csv = '--csv' in sys.argv
    folder = Path(sys.argv[sys.argv.index('--dir') + 1]) if '--dir' in sys.argv else ROOT / 'data' / 'clean'
    failed_tables = []
    for table, keys in KEYS.items():
        print(f'\n== {table} ({"CSV" if use_csv else "hyper"})')
        results = []

        def check(name, ok, detail=''):
            results.append(ok)
            print(f'  {"PASS" if ok else "FAIL"}  {name}{"  " + detail if detail else ""}')

        path = folder / f'{table}.{"csv" if use_csv else "hyper"}'
        if not path.exists():
            check('file exists', False, str(path))
            failed_tables.append(table)
            continue
        got, stored = load_output(table, folder, use_csv)
        ref = normalise(pd.read_csv(REF / f'{table}_ref.csv', dtype=str, keep_default_na=False), '%Y-%m-%d')
        want = EXPECTED[table]
        check('row count', len(got) == want['rows'], f'expected {want["rows"]:,}, got {len(got):,}')
        missing = [c for c in want['columns'] if c not in got]
        extra = [c for c in got if c not in want['columns']]
        check('column names', not missing and not extra,
              f'missing {missing}, extra {extra}' if missing or extra else f'{want["cols"]} columns')
        if not missing and not extra and list(got.columns) != want['columns']:
            print('  WARN  column order differs from the build sheet')
        if any(k not in got for k in keys):
            check('key columns present', False, str(keys))
            failed_tables.append(table)
            continue
        dup = int(got.duplicated(keys).sum())
        check('key unique', dup == 0, f'{dup} duplicates' if dup else ' + '.join(keys))
        m = ref.merge(got, on=keys, how='outer', suffixes=('_ref', '_got'), indicator=True)
        only_ref, only_got = int((m._merge == 'left_only').sum()), int((m._merge == 'right_only').sum())
        check('keys match', not only_ref and not only_got,
              f'only in reference {only_ref}, only in output {only_got}')
        both = m[m._merge == 'both']
        for c in want['columns']:
            if c not in got:
                check(c, False, 'column missing')
                continue
            if stored is not None:
                family = stored[c]
                wrong = ((c in DATES and family != 'date') or (c in BOOLS and family != 'bool')
                         or (c in TEXT and family != 'text'))
                if wrong:
                    check(c, False, f'stored type is {family}')
                    continue
            if c in keys:
                check(c, not only_ref and not only_got, 'key')
                continue
            if c == 'val_row':
                values = sorted(got[c].dropna())
                check(c, values == list(range(1, want['rows'] + 1)), f'1..{want["rows"]}')
                continue
            a, b = both[c + '_ref'], both[c + '_got']
            if a.dtype == 'float64':
                equal = pd.Series(np.isclose(a, b, rtol=1e-9, atol=1e-9), index=a.index)
            else:
                equal = (a == b).fillna(False).astype(bool)
            bad = both[~(equal | (a.isna() & b.isna()))]
            detail = ''
            if len(bad):
                first = bad.iloc[0]
                detail = (f'{len(bad):,} differ; first {[str(first[k]) for k in keys]}: '
                          f'reference {first[c + "_ref"]!r}, output {first[c + "_got"]!r}')
            check(c, len(bad) == 0 and len(both) > 0, detail)
        if not all(results):
            failed_tables.append(table)
    print('\nSUMMARY')
    for table in KEYS:
        print(f'  {"FAIL" if table in failed_tables else "PASS"}  {table}')
    sys.exit(1 if failed_tables else 0)


if __name__ == '__main__':
    main()
