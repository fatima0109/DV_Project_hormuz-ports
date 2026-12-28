"""P09 · Write prep/flow_merge.tfl (Phase 3 merge, prep/build_sheet_merge.md).

Usage: P09_write_flow_merge.py          inputs are the .hyper Prep outputs (Q-M-6 B)
       P09_write_flow_merge.py --csv    fallback if Prep refuses the .hyper Input nodes:
                                        CSV inputs, dates read as text and parsed per file.

No Prep-saved skeleton exists. Output nodes and the CSV Input node are copies of Prep-saved
nodes (skeleton_chokepoints.tfl; skeleton_dim_date.tfl for the raw ports file). The .hyper
Input node (.v1.LoadSql, relation table) follows the installed Prep's own code; it has not
been opened in Prep yet. Data files are only read (schema through A_hyper, which uses a copy).
"""
import copy
import csv
import json
import re
import sys
import zipfile
from pathlib import Path

import P_tfl_lib as T
from A_hyper import read_hyper

CSV_MODE = '--csv' in sys.argv
ROOT = T.ROOT
WIN_ROOT = r'D:\DV_Project_hormuz-ports-main'
CLEAN = ROOT / 'data' / 'clean'
OUT = ROOT / 'prep' / 'flow_merge.tfl'
EXPECTED = json.loads((ROOT / 'data/interim/M/p3_reference/P3_expected_counts.json').read_text('utf-8'))
PREP_TYPE = {'date': 'date', 'int': 'integer', 'float': 'real', 'bool': 'boolean', 'text': 'string'}

flow = T.Skeleton(ROOT / 'prep' / 'skeleton_chokepoints.tfl')
ids = T.Ids('flow_merge')
src = flow.flow['nodes']
t_in = next(n for n in src.values() if n['nodeType'] == '.v1.LoadCsv')
t_csv = next(n for n in src.values() if n['nodeType'] == '.v1.WriteToCsv')
t_hyp = next(n for n in src.values() if n['nodeType'] == '.v1.WriteToHyper')
t_conn = flow.flow['connections'][t_in['connectionId']]
t_field = t_in['fields'][0]
flow.flow.update(nodes={}, connections={}, connectionIds=[], initialNodes=[],
                 documentId=ids('documentId'), obfuscatorId=ids('obfuscatorId'))
flow.display['flowDisplaySettings']['flowNodeDisplaySettings'] = {}
flow.display['fieldOrder'] = {'fieldOrdinals': {}, 'minOrdinal': 0, 'maxOrdinal': 0}
ORDS = flow.display['fieldOrder']['fieldOrdinals']

SCHEMA = {}       # node id -> field names after that node
PARENTS = {}      # node id -> {namespace: parent node}
positions = {}
inputs = []


def field(name, ftype):
    f = copy.deepcopy(t_field)
    f.update(name=name, type=ftype, collation='LEN_RUS' if ftype == 'string' else None)
    return f


def new_connection(file_name, attrs):
    cid = ids('conn/' + file_name)
    flow.flow['connections'][cid] = {'connectionType': t_conn['connectionType'], 'id': cid,
                                     'name': file_name, 'isPackaged': False, 'connectionAttributes': attrs}
    flow.flow['connectionIds'].append(cid)
    return cid


def register_input(node, names, y):
    flow.flow['nodes'][node['id']] = node
    flow.flow['initialNodes'].append(node['id'])
    SCHEMA[node['id']] = names
    positions[node['id']] = (0, y)
    inputs.append(node)


def csv_date_order(path, cols):
    """(day part, month part) of a file's slash dates, read from all its date columns together
    (a column such as month_start cannot tell on its own); None = ISO."""
    first_max = second_max = 0
    with open(path, encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            for v in (row[c] for c in cols if row[c]):
                if '-' in v:
                    return None
                a, b, _ = v.split('/')
                first_max, second_max = max(first_max, int(a)), max(second_max, int(b))
    if first_max > 12 and second_max <= 12:
        return 1, 2
    if second_max > 12 and first_max <= 12:
        return 2, 1
    raise SystemExit(f'STOP: cannot tell day from month in {path.name}')


def make_input(stem, y):
    """Returns the node whose output is the typed table (the Input, or its date-parsing step)."""
    _, columns, _, _ = read_hyper(CLEAN / f'{stem}.hyper')
    names = [c[0] for c in columns]
    types = {c[0]: PREP_TYPE[c[1]] for c in columns}
    dates = [c for c in names if types[c] == 'date']
    n = copy.deepcopy(t_in)
    n.update(id=ids('in/' + stem), name='Input ' + stem, nextNodes=[], actions=[],
             debugModeRowLimit=1048576)
    if CSV_MODE:
        csv_path = CLEAN / f'{stem}.csv'
        with open(csv_path, encoding='utf-8-sig', newline='') as f:
            names = next(csv.reader(f))
        if sorted(names) != sorted(types):
            raise SystemExit(f'STOP: {stem}.csv and .hyper have different columns')
        n['connectionId'] = new_connection(f'{stem}.csv', {
            'filename': rf'{WIN_ROOT}\data\clean\{stem}.csv', 'class': 'textscan'})
        n['fields'] = [field(c, 'string' if c in dates else types[c]) for c in names]
        n['textQualifier'] = '"'
    else:
        for k in ('separator', 'locale', 'charSet', 'containsHeaders', 'textQualifier'):
            del n[k]
        n['nodeType'] = '.v1.LoadSql'
        n['connectionId'] = new_connection(f'{stem}.hyper', {
            'class': 'hyper', 'dbname': rf'{WIN_ROOT}\data\clean\{stem}.hyper',
            'username': 'tableau_internal_user', 'password': '', 'default-settings': 'yes'})
        n['connectionAttributes'] = {'schema': 'Extract'}
        n['relation'] = {'type': 'table', 'table': '[Extract].[Extract]'}
        n['fields'] = [field(c, types[c]) for c in names]
    register_input(n, names, y)
    KEY.update({(stem, c): n['id'] for c in names})
    if not (CSV_MODE and dates):
        return n
    ops = []
    order = csv_date_order(CLEAN / f'{stem}.csv', dates)
    for c in dates:
        if order is None:
            y_, m_, d_ = (f'INT(SPLIT([{c}], "-", {i}))' for i in (1, 2, 3))
        else:
            d_, m_ = (f'INT(SPLIT([{c}], "/", {i}))' for i in order)
            y_ = f'INT(SPLIT([{c}], "/", 3))'
        ren = T.rename_column(ids, f'{stem}/dates/ren/{c}', c + '_parsed', c)
        ops += [T.add_column(ids, f'{stem}/dates/add/{c}', c + '_parsed', f'MAKEDATE({y_}, {m_}, {d_})'),
                T.remove_columns(ids, f'{stem}/dates/rm/{c}', 'Remove ' + c, [c]), ren]
        KEY[(stem, c)] = ren['id']
    return clean(f'{stem}/dates', f'{stem} dates', n, ops, (1, y), 'CSV fallback: text -> Date')


KEY = {}          # (input stem, field) -> id of the node that creates the field (for ordinals)


# ---------- steps (each tracks its field list) ----------
def place(step, pos):
    flow.add([step], {step['id']: pos})


def attach(parent, child, ns='Default'):
    parent['nextNodes'].append(T.link(child['id'], ns))


def apply_ops(names, ops, where):
    names = list(names)
    for o in ops:
        kind = o['nodeType']
        if kind == '.v1.AddColumn':
            for ref in re.findall(r'\[([^\]]+)\]', o['expression']):
                if ref not in names:
                    raise SystemExit(f'{where}: formula uses missing field {ref}')
            names.append(o['columnName'])
        elif kind == '.v1.RemoveColumns':
            for c in o['columnNames']:
                if c not in names:
                    raise SystemExit(f'{where}: remove of missing field {c}')
                names.remove(c)
        elif kind == '.v1.RenameColumn':
            names[names.index(o['columnName'])] = o['rename']
        elif kind == '.v1.FilterOperation':
            for ref in re.findall(r'\[([^\]]+)\]', o['filterExpression']):
                if ref not in names:
                    raise SystemExit(f'{where}: filter uses missing field {ref}')
    if len(set(names)) != len(names):
        raise SystemExit(f'{where}: duplicate field name')
    return names


def clean(key, name, parent, ops, pos, description):
    step = T.clean_step(ids, key, name, description, ops)
    place(step, pos)
    attach(parent, step)
    SCHEMA[step['id']] = apply_ops(SCHEMA[parent['id']], ops, name)
    return step


def add(key, col, expr):
    return T.add_column(ids, f'{key}/{col}', col, expr)


def rm(key, cols):
    return T.remove_columns(ids, key + '/rm', 'Remove fields', cols)


def join(key, name, left, right, conditions, how, pos, description):
    step = T.join_step(ids, key, name, description, conditions, how)
    place(step, pos)
    attach(left, step, 'Left')
    attach(right, step, 'Right')
    lf, rf = SCHEMA[left['id']], SCHEMA[right['id']]
    for a, b in conditions:
        if a not in lf or b not in rf:
            raise SystemExit(f'{name}: join clause {a} = {b} uses a missing field')
    SCHEMA[step['id']] = lf + [c + '-1' if c in lf else c for c in rf]
    return step


def agg(key, name, parent, group_by, aggregates, pos, description):
    step = T.aggregate_step(ids, key, name, description, group_by, aggregates)
    place(step, pos)
    attach(parent, step)
    for c in list(group_by) + [a[0] for a in aggregates]:
        if c not in SCHEMA[parent['id']]:
            raise SystemExit(f'{name}: aggregate of missing field {c}')
    SCHEMA[step['id']] = list(group_by) + [nn or c for c, _, nn in aggregates]
    return step


def grp(key, name, parent, pos, extra=()):
    """Clean step creating grp1 = 1 plus the check's calculated fields."""
    ops = [add(key, 'grp1', '1')] + [add(key, c, e) for c, e in extra]
    return clean(key, name, parent, ops, pos, None)


ORDER_STEPS = []


def order_step(stem, parent, pos):
    """Final Clean step that re-creates every output field (copy, remove, rename back) so each
    field gets an AddColumn/RenameColumn ordinal key; Prep honoured AddColumn keys in run 1,
    but not input keys of fields that came through joins or a union."""
    ops = []
    for c in EXPECTED[stem]['columns']:
        a = T.add_column(ids, f'order/{stem}/add/{c}', c + '__o', f'[{c}]')
        r = T.rename_column(ids, f'order/{stem}/ren/{c}', c + '__o', c)
        ops += [a, T.remove_columns(ids, f'order/{stem}/rm/{c}', 'Remove ' + c, [c]), r]
        ORDER_STEPS.append((a, r, c))
    return clean(f'order/{stem}', f'{stem} field order', parent, ops, pos, 'Output column order')


def outputs(stem, parent, y):
    path = rf'{WIN_ROOT}\data\clean\{stem}'
    c = copy.deepcopy(t_csv)
    c.update(id=ids('out/csv/' + stem), name=f'Output {stem} csv', nextNodes=[], csvOutputFile=path + '.csv')
    h = copy.deepcopy(t_hyp)
    h.update(id=ids('out/hyper/' + stem), name=f'Output {stem} hyper', nextNodes=[],
             hyperOutputFile=path + '.hyper', tdsOutput=path + '.tds')
    for i, n in enumerate((c, h)):
        flow.flow['nodes'][n['id']] = n
        positions[n['id']] = (14, y + i)
        attach(parent, n)
    got, want = SCHEMA[parent['id']], EXPECTED[stem]['columns']
    if sorted(got) != sorted(want):
        raise SystemExit(f'{stem}: missing {set(want) - set(got)}, extra {set(got) - set(want)}')


# ================= calendar branch =================
i3 = make_input('dim_date', 0)
i4 = make_input('crisis_phase_typed', 1)
i5 = make_input('brent_filled', 2)
i6 = make_input('incidents_clean', 3)

c1 = clean('C1', 'phase key on dim_date', i3, [add('C1', 'one', '1')], (2, 0), 'C1: 2,888')
c2 = clean('C2', 'phase key on crisis_phase', i4, [add('C2', 'one', '1')], (2, 1), 'C2: 5')
c3 = join('C3', 'phase cross join', c1, c2, [('one', 'one')], 'inner', (3, 0), 'C3: 14,440')
c4 = clean('C4', 'phase date filter', c3, [T.filter_op(
    ids, 'C4/f', 'Keep dates inside the phase', '[date] >= [start_date] AND [date] <= [end_date]')],
    (4, 0), 'C4: 2,888')
phase_ren = T.rename_column(ids, 'C5/ren', 'phase', 'crisis_phase')
c5 = clean('C5', 'phase fields', c4, [rm('C5', ['one', 'one-1', 'start_date', 'end_date', 'days',
           'start_event_id', 'start_event_confidence']), phase_ren], (5, 0), 'C5: 2,888, 9 fields')
agg('C6', 'check phases', c5, ['crisis_phase'], [('date', 'COUNT', None)], (6, 1),
    'C6: 2,615 / 44 / 66 / 27 / 136')
c7 = join('C7', 'brent join', c5, i5, [('date', 'date')], 'left', (6, 0), 'C7: 2,888; 0 excluded')
c7f = clean('C7f', 'brent join (fields)', c7, [rm('C7f', ['date-1'])], (7, 0), '12 fields')
c8 = grp('C8', 'check brent (calc)', c7f, (8, 1), [
    ('null_b', 'IIF(ISNULL([brent_usd]), 1, 0)'), ('imp', 'IIF([brent_imputed], 1, 0)')])
agg('C8a', 'check brent', c8, ['grp1'], [('null_b', 'SUM', None), ('imp', 'SUM', None),
    ('date', 'COUNT', None)], (9, 1), 'C8: 0 / 882 / 2,888')
n1 = agg('N1', 'incidents aggregate FIRST', i6, ['incident_date'], [('row_id', 'COUNT', 'n_incidents')],
         (6, 3), 'N1: 122')
n2 = join('N2', 'incidents join', c7f, n1, [('date', 'incident_date')], 'left', (8, 0),
          'N2: 2,888; 0 excluded on the incidents side')
inc_day = add('N3', 'incidents_day', 'IF [date] >= MAKEDATE(2026,3,1) THEN IFNULL([n_incidents], 0) END')
n3 = clean('N3', 'incidents_day', n2, [rm('N3a', ['incident_date']), inc_day, rm('N3b', ['n_incidents'])],
           (9, 0), 'N3: 2,888, 13 fields')
n4 = grp('N4', 'check incidents_day (calc)', n3, (10, 1))
agg('N4a', 'check incidents_day', n4, ['grp1'], [('incidents_day', 'SUM', 'sum_inc'),
    ('incidents_day', 'COUNT', 'n_covered_days'), ('date', 'COUNT', None)], (11, 1), 'N4: 213 / 272 / 2,888')
clean('N5', 'check incident dates', i6, [T.filter_op(ids, 'N5/f', 'Outside coverage',
      '[incident_date] < MAKEDATE(2026,3,1) OR [incident_date] > MAKEDATE(2026,11,27)')], (2, 3),
      'N5: expect 0 rows')

# ================= port branch =================
i1 = make_input('ports_clean', 5)
i2 = make_input('dim_port_typed', 6)
agg('X1', 'check spine', i1, ['port_id'], [('date', 'COUNT', None)], (2, 8), 'X1: 70 rows, each 2,888')
agg('X2', 'check key unique', i1, ['port_id', 'date'], [('portcalls', 'COUNT', None)], (2, 9),
    'X2: 202,160; count is always 1')
p2 = join('P2', 'join dim_port', i1, i2, [('port_id', 'port_id')], 'left', (3, 5),
          'P2: 202,160; 0 excluded both sides')
clean('X3', 'check dim_port agrees', p2, [add('X3', 'dim_agree',
      '[port_name_std] = [port_name_std-1] AND [country] = [country-1] AND [ISO3] = [ISO3-1] AND '
      '[zone] = [zone-1] AND [dist_hormuz_km] = [dist_hormuz_km-1] AND [context_only] = [context_only-1]')],
      (4, 6), 'X3: True = 202,160')
p3 = clean('P3', 'dim_port fields', p2, [rm('P3', ['port_id-1', 'port_name_std-1', 'country-1', 'ISO3-1',
           'zone-1', 'dist_hormuz_km-1', 'context_only-1', 'portname_raw'])], (4, 5), 'P3: 202,160, 39 fields')
p4 = join('P4', 'join calendar', p3, n3, [('date', 'date')], 'left', (10, 5), 'P4: 202,160; 0 excluded')
p4f = clean('P4f', 'join calendar (fields)', p4, [rm('P4f', ['date-1', 'last_trading_date'])], (11, 5),
            '50 fields')
# Column order is set with fieldOrdinals below, so P5 is the P4 clean step.
p5 = p4f
p5['name'] = 'master field order'

x4 = grp('X4', 'check master key and brent (calc)', p5, (12, 7), [
    ('pk', '[port_id] + "|" + STR([date])'), ('null_b', 'IIF(ISNULL([brent_usd]), 1, 0)'),
    ('n_lc', 'IIF([low_confidence], 1, 0)'), ('n_out', 'IIF([outlier_flag], 1, 0)'),
    ('n_zr', 'IIF([zero_run], 1, 0)')])
agg('X4a', 'check master key and brent', x4, ['grp1'], [('date', 'COUNT', None), ('pk', 'COUNTD', None),
    ('null_b', 'SUM', None), ('n_lc', 'SUM', None), ('n_out', 'SUM', None), ('n_zr', 'SUM', None)], (13, 7),
    'X4: 202,160 / 202,160 / 0 / 11,406 / 964 / 535')
x5 = agg('X5', 'check incidents per date', p5, ['date'], [('incidents_day', 'AVG', 'inc_avg')], (12, 8),
         'X5: 2,888')
x5c = grp('X5c', 'check incidents per date (key)', x5, (13, 8))
agg('X5a', 'check incidents over distinct dates', x5c, ['grp1'], [('inc_avg', 'SUM', None)], (14, 8), 'X5: 213')
agg('X6', 'check phase rows', p5, ['crisis_phase'], [('date', 'COUNT', None)], (12, 9),
    'X6: 183,050 / 3,080 / 4,620 / 1,890 / 9,520')

# X7: raw ports file (CSV, read-only), node copied from the Prep-saved dim_date skeleton.
with zipfile.ZipFile(ROOT / 'prep' / 'skeleton_dim_date.tfl') as z:
    raw_flow = json.loads(z.read('flow'))
raw = copy.deepcopy(next(n for n in raw_flow['nodes'].values() if n['baseType'] == 'input'))
raw.update(id=ids('in/raw'), name='Input ports_daily_raw', nextNodes=[], debugModeRowLimit=1048576)
raw['connectionId'] = new_connection('ports_daily_raw.csv', {
    'filename': rf'{WIN_ROOT}\data\raw\portwatch\ports_daily_raw.csv', 'class': 'textscan'})
register_input(raw, [f['name'] for f in raw['fields']], 10)
x7a = agg('X7a', 'raw calls per port-year', raw, ['portid', 'year'], [('portcalls', 'SUM', None)], (2, 10), '560')
x7b = agg('X7b', 'master calls per port-year', p5, ['port_id', 'year'], [('portcalls', 'SUM', None)],
          (12, 10), '560')
x7j = join('X7j', 'join raw and master calls', x7a, x7b, [('portid', 'port_id'), ('year', 'year')], 'inner',
           (13, 10), '560; 0 excluded')
clean('X7', 'check calls per port-year vs raw', x7j, [add('X7', 'calls_diff', '[portcalls] - [portcalls-1]'),
      T.filter_op(ids, 'X7/f', 'Differences', '[calls_diff] <> 0')], (14, 10), 'X7: expect 0 rows')
outputs('port_day_master', order_step('port_day_master', p5, (12, 5)), 5)

# ================= chokepoint branch =================
i7 = make_input('chokepoints_clean', 12)
k1 = join('K1', 'chokepoints join calendar', i7, n3, [('date', 'date')], 'left', (10, 12),
          'K1: 11,552; 0 excluded')
k2 = clean('K2', 'chokepoint_day field order', k1, [rm('K2', ['date-1'])], (11, 12), 'K2: 11,552, 31 fields')
x8 = grp('X8', 'check chokepoint_day (calc)', k2, (12, 13), [
    ('pk', '[choke_id] + "|" + STR([date])'), ('null_b', 'IIF(ISNULL([brent_usd]), 1, 0)'),
    ('n_lc', 'IIF([low_confidence], 1, 0)'), ('n_out', 'IIF([outlier_flag], 1, 0)'),
    ('n_carry', 'IIF([last_trading_date] <> [date], 1, 0)')])
agg('X8a', 'check chokepoint_day', x8, ['grp1'], [('date', 'COUNT', None), ('pk', 'COUNTD', None),
    ('null_b', 'SUM', None), ('n_lc', 'SUM', None), ('n_out', 'SUM', None), ('incidents_day', 'COUNT', None),
    ('n_carry', 'SUM', None)], (13, 13), 'X8: 11,552 / 11,552 / 0 / 273 / 58 / 1,088 / 3,528')
x9 = agg('X9', 'check chokepoint incidents per date', k2, ['date'], [('incidents_day', 'AVG', 'inc_avg')],
         (12, 14), 'X9: 2,888')
x9c = grp('X9c', 'check chokepoint incidents (key)', x9, (13, 14))
agg('X9a', 'check chokepoint incidents over distinct dates', x9c, ['grp1'], [('inc_avg', 'SUM', None)],
    (14, 14), 'X9: 213')
outputs('chokepoint_day', k2, 12)

# ================= undated figures + validation =================
i9 = make_input('official_clean', 16)
i8 = make_input('validation_periods', 17)
VAL15 = EXPECTED['validation_v12']['columns'][1:16]
u1 = clean('U1', 'undated ship calls', i9, [T.filter_op(ids, 'U1/f', 'Undated ship calls',
           '[unit_std] = "ship calls" AND (ISNULL([period_start]) OR ISNULL([period_end]))')], (2, 16), 'U1: 4')
u2 = clean('U2', 'dup_key', u1, [add('U2', 'dup_key',
           '[port_or_country] + "~" + [metric] + "~" + [value_as_written] + "~" + [source_class]')], (3, 16), 'U2: 4')
u2b = clean('U2b', 'dup_rank, n_sources', u2, [
    add('U2b', 'dup_rank', '{PARTITION [dup_key]: {ORDERBY [source_url] ASC: ROW_NUMBER()}}'),
    add('U2b', 'n_sources', '{FIXED [dup_key] : COUNT([source_url])}')], (4, 16), 'U2: 4')
u3 = clean('U3', 'keep dup_rank 1', u2b, [T.filter_op(ids, 'U3/f', 'First source', '[dup_rank] = 1')],
           (5, 16), 'U3: 2')
u4_ops = [T.rename_column(ids, 'U4/ren1', 'value_std', 'calls_reported'),
          T.rename_column(ids, 'U4/ren2', 'source_class', 'v12_class'),
          add('U4', 'days', "DATEDIFF('day', [period_start], [period_end]) + 1"),
          add('U4', 'source_rank_v12',
              'IF [v12_class] = "official" THEN IFNULL([source_rank], 1) ELSE [source_rank] END')]
u4_all = apply_ops(SCHEMA[u3['id']], u4_ops, 'U4')
u4 = clean('U4', 'validation fields', u3, u4_ops + [rm('U4', [c for c in u4_all if c not in VAL15])],
           (6, 16), 'U4: 2, 15 fields')

u5, spaces = T.union_step(ids, 'U5', 'union validation + undated', 'U5: 21', 2)
place(u5, (7, 17))
attach(i8, u5, spaces[0])
attach(u4, u5, spaces[1])
if sorted(SCHEMA[i8['id']]) != sorted(SCHEMA[u4['id']]):
    raise SystemExit('U5: union inputs have different fields')
SCHEMA[u5['id']] = SCHEMA[i8['id']] + ['Table Names']
u5f = clean('U5f', 'union validation + undated (fields)', u5, [rm('U5f', ['Table Names'])], (8, 17), '15 fields')
val_row = add('V1', 'val_row', '{ORDERBY [port_id] ASC, [period_start] ASC, [period_end] ASC, '
              '[v12_class] ASC, [calls_reported] ASC, [source_rank_v12] ASC : ROW_NUMBER()}')
v1 = clean('V1', 'val_row', u5f, [val_row], (9, 17), 'V1: 21 rows, val_row 1 to 21')
v1b = clean('V1b', 'master slim', p5, [rm('V1b', [c for c in SCHEMA[p5['id']]
            if c not in ('port_id', 'date', 'portcalls')])], (12, 16), 'V1b: 202,160, 3 fields')
v2 = join('V2', 'validation x master', v1, v1b, [('port_id', 'port_id')], 'left', (10, 18), 'V2: 60,648')
v3 = clean('V3', 'calls_in and day_in', v2, [
    add('V3', 'calls_in', 'IIF([date] >= [period_start] AND [date] <= [period_end], [portcalls], 0)'),
    add('V3', 'day_in', 'IIF([date] >= [period_start] AND [date] <= [period_end], 1, 0)')], (11, 18), 'V3: 60,648')
v4 = agg('V4', 'AIS sum per period', v3, ['val_row'], [('calls_in', 'SUM', 'ais_calls'),
         ('day_in', 'SUM', 'ais_days')], (12, 18), 'V4: 21')
v5 = join('V5', 'join back', v1, v4, [('val_row', 'val_row')], 'left', (12, 17), 'V5: 21')
v6 = clean('V6', 'ratio, abs_diff, match_status', v5, [
    rm('V6', ['val_row-1']),
    add('V6', 'ratio_ais_to_official', 'IF [calls_reported] > 0 THEN [ais_calls] / [calls_reported] END'),
    add('V6', 'abs_diff', 'ABS([ais_calls] - [calls_reported])'),
    add('V6', 'match_status',
        'IF ISNULL([period_start]) OR ISNULL([period_end]) THEN "no_dates" '
        'ELSEIF [period_start] < MAKEDATE(2019,1,1) OR [period_end] > MAKEDATE(2026,11,27) THEN "outside_ais" '
        'ELSEIF ISNULL([ais_days]) OR [ais_days] = 0 THEN "no_ais" ELSE "both" END')], (13, 17),
    'V6: both 19, no_dates 2')
outputs('validation_v12', order_step('validation_v12', v6, (14, 16)), 17)

# ================= wrong-join demo and separate tables (no outputs) =================
w1 = join('W1', 'WRONG join incidents not aggregated', p5, i6, [('date', 'incident_date')], 'left', (12, 3),
          'W1: 208,530 rows. Demo only, never output')
w2 = grp('W2', 'WRONG join totals (calc)', w1, (13, 3))
agg('W2a', 'WRONG join totals', w2, ['grp1'], [('date', 'COUNT', None), ('portcalls', 'SUM', None)], (14, 3),
    'W2: 208,530 rows, 1,570,590 calls')
s1 = grp('S1', 'check incidents_clean (key)', i6, (2, 4))
agg('S1a', 'check incidents_clean', s1, ['grp1'], [('row_id', 'COUNT', 'n_rows'), ('row_id', 'COUNTD', 'n_ids'),
    ('incident_date', 'MIN', 'first_date'), ('incident_date', 'MAX', 'last_date')], (3, 4),
    'S1: 213 / 213 / 2026-03-01 / 2026-11-26')
s2in = make_input('events_typed', 20)
clean('S2', 'check events_typed', s2in, [T.filter_op(ids, 'S2/f', 'Outside window',
      '[event_date] < MAKEDATE(2019,1,1) OR [event_date] > MAKEDATE(2026,11,27)')], (2, 20), 'S2: expect 0 rows')


# ================= column order (profile / output) =================
def order(node_id, name, value):
    ORDS[f'{node_id}-{name}'] = value


def added(step, name):
    return next(n['id'] for n in step['loomContainer']['nodes'].values() if n.get('columnName') == name)


MASTER = EXPECTED['port_day_master']['columns']
CHOKE = EXPECTED['chokepoint_day']['columns']
DIM_PORT = ('lat', 'lon', 'inside_hormuz', 'control_group', 'label_note')
for i, c in enumerate(CHOKE[:19], start=1):
    order(KEY[('chokepoints_clean', c)], c, i * 100)
CAL = CHOKE[19:]      # year ... brent_imputed, last_trading_date, incidents_day
for i, c in enumerate(CAL):
    node_id = (phase_ren['id'] if c == 'crisis_phase' else inc_day['id'] if c == 'incidents_day'
               else KEY[('brent_filled', c)] if c in ('brent_usd', 'brent_imputed', 'last_trading_date')
               else KEY[('dim_date', c)])
    order(node_id, c, 10000 + i * 100)
for n, (a, r, c) in enumerate(ORDER_STEPS):
    order(a['id'], c + '__o', 30000 + n * 100)
    order(r['id'], c, 30000 + n * 100)
flow.display['fieldOrder'].update(minOrdinal=min(ORDS.values()), maxOrdinal=max(ORDS.values()))

# ================= write =================
flow._place(positions)
for n in flow.flow['nodes'].values():
    if n['baseType'] == 'output':
        flow.display['flowDisplaySettings']['flowNodeDisplaySettings'][n['id']]['color'] = {
            'hexCss': '#F6A035', 'rgba': ['246', '160', '53', '1']}
flow.add_features(['node.v2018_2_3.SuperJoin', 'node.v2018_2_3.SuperAggregate', 'node.v2018_2_3.SuperUnion'])
flow.original_nodes = {}

nodes = flow.flow['nodes']
into = {}
for n in nodes.values():
    for l in n['nextNodes']:
        if l['nextNodeId'] not in nodes:
            raise SystemExit('broken link from ' + n['name'])
        into.setdefault(l['nextNodeId'], []).append(l['nextNamespace'])
for n in nodes.values():
    if n['baseType'] != 'input' and n['id'] not in into:
        raise SystemExit('unreachable: ' + n['name'])
    if n['nodeType'] == '.v2018_2_3.SuperJoin' and sorted(into[n['id']]) != ['Left', 'Right']:
        raise SystemExit('join inputs wrong: ' + n['name'])

size = flow.write(OUT)
kinds = [n['baseType'] for n in nodes.values()]
print(f'{OUT.name} ({"CSV" if CSV_MODE else ".hyper"} inputs): {kinds.count("input")} inputs, '
      f'{kinds.count("output")} outputs, {len(kinds) - kinds.count("input") - kinds.count("output")} steps, '
      f'{size:,} bytes')
