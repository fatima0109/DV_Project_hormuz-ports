"""F21 · Write prep/flow_climate.tfl and prep/flow_straits.tfl (Lane F2) with scripts/P_tfl_lib.py.

Build sheets: prep/build_sheet_climate.md, prep/build_sheet_straits.md.
Reference counts: data/interim/F/p2_reference_2/expected_counts.json (scripts/F20_...).

Skeleton. If a person has saved prep/skeleton_climate.tfl / prep/skeleton_straits.tfl in Prep
(Inputs + Outputs only, tfl_format_notes §7), that file is used, unchanged. Otherwise a synthetic
skeleton is built in the scratch folder from Input/Output nodes that Prep itself saved:
  * each Input is a copy of the Prep-saved `.v1.LoadCsv` node of prep/skeleton_chokepoints.tfl
    (same keys, sampling = Use all data, textQualifier, locale); only id, name, connection and
    `fields` change. Field types follow what Prep detected for the same kind of column in the
    other skeletons (strings LEN_RUS, decimals `real`, whole numbers `integer`, date-only text
    `date`); the inputs of DCOILBRENTEU.csv and dim_port(_typed).csv copy the fields Prep saved
    for those files (skeleton_brent, skeleton_dim_port).
  * each Output is a copy of the Prep-saved WriteToCsv / WriteToHyper node (Hyper keeps a
    tdsOutput next to the .hyper, the cause of the earlier hand-written failure).
All paths are this laptop's: D:\\DV_Project_hormuz-ports-main. Nothing is written to data/.

    .venv\\Scripts\\python.exe -I scripts\\F21_write_flows_F2.py
"""
import copy
import json
import ntpath
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

BASE = r'D:\DV_Project_hormuz-ports-main'
PREP = T.ROOT / 'prep'
SCRATCH = Path(tempfile.gettempdir()) / 'F21_skeletons'
SCRATCH.mkdir(exist_ok=True)


def win(rel):
    return BASE + '\\' + rel.replace('/', '\\')


def _load(name):
    z = zipfile.ZipFile(PREP / name)
    return z, json.loads(z.read('flow'))


def _prep_input(skel, file_name):
    z, f = _load(skel)
    for n in f['nodes'].values():
        if n['baseType'] == 'input' and ntpath.basename(
                f['connections'][n['connectionId']]['connectionAttributes']['filename']) == file_name:
            return n
    raise SystemExit(f'{skel}: no input {file_name}')


def S(name):
    return {'name': name, 'type': 'string', 'collation': 'LEN_RUS'}


def R(name):
    return {'name': name, 'type': 'real', 'collation': None}


def I(name):
    return {'name': name, 'type': 'integer', 'collation': None}


def fields(specs):
    return [dict(s, caption=None, ordinal=None, isGenerated=False, prettifiedName=None) for s in specs]


# Field lists (column order of the files; checked against the CSV headers below)
F_CLIMATE = fields([S('portid'), S('portname'), S('country'), S('ISO3'), R('lat'), R('lon'), S('scenario'),
                    S('unit'), S('measure'), R('value'), S('hazard'), I('ObjectId')])
# timestamp_iso is kept as TEXT on purpose (no time-zone conversion; R-F11 takes the UTC day from the text)
F_OIL = fields([S('timestamp_iso'), R('brent_usd'), R('wti_usd'), S('brent_symbol'), S('wti_symbol')])
F_EVENTS = fields([S('occurred_at_iso'), S('type'), S('severity'), S('title'), S('description'),
                   S('lat'), S('lng'), S('source_name'), S('source_url')])
F_DIMPORT = copy.deepcopy(_prep_input('skeleton_dim_port.tfl', 'dim_port.csv')['fields'])
F_FRED = copy.deepcopy(_prep_input('skeleton_brent.tfl', 'DCOILBRENTEU.csv')['fields'])


def check_header(rel, flds):
    head = (T.ROOT / rel).open(encoding='utf-8-sig').readline().strip().split(',')
    if head != [f['name'] for f in flds]:
        raise SystemExit(f'{rel}: header {head} differs from the declared fields')


def synthetic_skeleton(flow_name, inputs, outputs):
    """inputs: [(node name, relative path, fields)]; outputs: [(node name, relative path)]."""
    z, f = _load('skeleton_chokepoints.tfl')
    disp = json.loads(z.read('displaySettings'))
    meta = json.loads(z.read('maestroMetadata'))
    tin = next(n for n in f['nodes'].values() if n['baseType'] == 'input')
    tconn = f['connections'][tin['connectionId']]
    tcsv = next(n for n in f['nodes'].values() if n['nodeType'] == '.v1.WriteToCsv')
    thyp = next(n for n in f['nodes'].values() if n['nodeType'] == '.v1.WriteToHyper')
    ids = T.Ids(flow_name + '/skeleton')
    nodes, conns, ords, pos = {}, {}, {}, {}
    for i, (name, rel, flds) in enumerate(inputs):
        check_header(rel, flds)
        cid = ids('conn/' + rel)
        conn = copy.deepcopy(tconn)
        conn.update(id=cid, name=ntpath.basename(win(rel)))
        conn['connectionAttributes'] = dict(tconn['connectionAttributes'], filename=win(rel))
        conns[cid] = conn
        n = copy.deepcopy(tin)
        n.update(id=ids('in/' + rel), name=name, connectionId=cid, nextNodes=[], fields=copy.deepcopy(flds))
        nodes[n['id']] = n
        ords[f"{n['id']}-Source Row Number"] = 0
        for k, fl in enumerate(flds, start=1):
            ords[f"{n['id']}-{fl['name']}"] = 100 * k
        pos[n['id']] = (0, 2 * i)
    for j, (name, rel) in enumerate(outputs):
        if rel.endswith('.csv'):
            n = copy.deepcopy(tcsv)
            n['csvOutputFile'] = win(rel)
        else:
            n = copy.deepcopy(thyp)
            n['hyperOutputFile'] = win(rel)
            n['tdsOutput'] = win(rel[:-6] + '.tds')
        n.update(id=ids('out/' + rel), name=name, nextNodes=[])
        nodes[n['id']] = n
        pos[n['id']] = (20, j)
    f.update(initialNodes=[nodes[ids('in/' + r)]['id'] for _, r, _ in inputs], nodes=nodes,
             connections=conns, connectionIds=list(conns), documentId=ids('documentId'),
             obfuscatorId=ids('obfuscatorId'))
    disp['fieldOrder'] = {'fieldOrdinals': ords, 'minOrdinal': 0, 'maxOrdinal': max(ords.values())}
    disp['flowDisplaySettings']['flowNodeDisplaySettings'] = {
        nid: {'color': T.COLOUR, 'position': {'x': x, 'y': y}, 'size': {'width': 1, 'height': 1}}
        for nid, (x, y) in pos.items()}
    path = SCRATCH / f'synthetic_{flow_name}.tfl'
    data = {n: z.read(n) for n in z.namelist()}
    data['flow'] = json.dumps(f, indent=2).encode()
    data['displaySettings'] = json.dumps(disp, indent=2).encode()
    data['maestroMetadata'] = json.dumps(meta, indent=2).encode()
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as out:
        for n in z.namelist():
            out.writestr(n, data[n])
    return path


def skeleton(flow_name, inputs, outputs):
    saved = PREP / f'skeleton_{flow_name}.tfl'
    if saved.exists():
        print('using Prep-saved', saved)
        return T.Skeleton(saved), 'prep-saved'
    return T.Skeleton(synthetic_skeleton(flow_name, inputs, outputs)), 'synthetic'


# =========================================================================================
def build_climate():
    ins = [('climate_scenarios_raw', 'data/raw/portwatch/climate_scenarios_raw.csv', F_CLIMATE),
           ('dim_port_typed', 'data/clean/dim_port_typed.csv', F_DIMPORT)]
    outs = [('Output climate_ports_clean csv', 'data/clean/climate_ports_clean.csv'),
            ('Output climate_ports_clean hyper', 'data/clean/climate_ports_clean.hyper'),
            ('Output climate_all_ports_clean csv', 'data/clean/climate_all_ports_clean.csv'),
            ('Output climate_all_ports_clean hyper', 'data/clean/climate_all_ports_clean.hyper')]
    sk, kind = skeleton('climate', ins, outs)
    ids = T.Ids('flow_climate')
    i_c = sk.input_by_file('climate_scenarios_raw.csv')
    i_d = sk.input_by_file('dim_port_typed.csv')
    o = {r.split('/')[-1]: sk.output_by_file(r.split('/')[-1]) for _, r in outs}

    c1 = T.aggregate_step(ids, 'C1', 'R-F8 check measure-unit pairs',
                          'Check branch. R-F8: group by measure, unit; COUNT ObjectId. Expect exactly 2 rows: '
                          'Physical asset damages / USD per year 22,318; Port downtime / Days per year 18,707.',
                          ['measure', 'unit'], [('ObjectId', 'COUNT', 'n_rows')])
    dmg = T.add_column(ids, 'C2/dmg', 'damage_usd_m',
                       'IF [measure] = "Physical asset damages" AND [unit] = "USD per year" '
                       'THEN [value] / 1000000 END')
    dwn = T.add_column(ids, 'C2/dwn', 'downtime_days',
                       'IF [measure] = "Port downtime" AND [unit] = "Days per year" THEN [value] END')
    c2 = T.clean_step(ids, 'C2', 'R-F8 split by unit',
                      'R-F8: one column per unit, never mixed; damages USD per year to USD million per year. '
                      'damage_usd_m not null 22,318; downtime_days not null 18,707. 41,025 rows.', [dmg, dwn])
    d1 = T.clean_step(ids, 'D1', 'R-F7 port key only',
                      'dim_port_typed: keep port_id only (avoids duplicate country/ISO3/lat/lon after the join). 70 rows.',
                      [T.remove_columns(ids, 'D1/rm', 'Keep port_id only',
                                        [f['name'] for f in i_d['fields'] if f['name'] != 'port_id'])])
    c3 = T.join_step(ids, 'C3', 'R-F7 our ports',
                     'R-F7: inner join portid = port_id. 63 of our 70 ports are in the file (7 absent, '
                     'incl. Gwadar: C-5). Expect 2,012 rows.', [('portid', 'port_id')], 'inner')
    c3f = T.clean_step(ids, 'C3f', 'R-F7 our ports (fields)', 'Remove the join key port_id. 2,012 rows.',
                       [T.remove_columns(ids, 'C3f/rm', 'Remove port_id', ['port_id'])])
    keys = ['portid', 'portname', 'country', 'ISO3', 'lat', 'lon', 'scenario', 'hazard']
    c4 = T.aggregate_step(ids, 'C4', 'R-F7 pivot measure to columns',
                          'R-F7 rows to columns: group by port, scenario, hazard; MAX of each measure column '
                          '(one value per key). R-F9: a hazard not modelled stays NULL. Expect 1,352 rows; '
                          'damage NULL 200, downtime NULL 492, both NULL 0.',
                          keys, [('damage_usd_m', 'MAX', 'damage_usd_m'), ('downtime_days', 'MAX', 'downtime_days')])
    c5c = T.clean_step(ids, 'C5c', 'R-F9 check (calc)', 'Check branch helpers.',
                       [T.add_column(ids, 'C5c/g', 'grp1', '1'),
                        T.add_column(ids, 'C5c/a', 'dmg_nn', 'IIF(ISNULL([damage_usd_m]), 0, 1)'),
                        T.add_column(ids, 'C5c/b', 'dwn_nn', 'IIF(ISNULL([downtime_days]), 0, 1)'),
                        T.add_column(ids, 'C5c/c', 'both_null',
                                     'IIF(ISNULL([damage_usd_m]) AND ISNULL([downtime_days]), 1, 0)')])
    c5 = T.aggregate_step(ids, 'C5', 'R-F9 check',
                          'Check branch. One row: n_rows 1,352 / n_ports 63 / dmg_nn 1,152 / dwn_nn 860 / both_null 0.',
                          ['grp1'], [('portid', 'COUNT', 'n_rows'), ('portid', 'COUNTD', 'n_ports'),
                                     ('dmg_nn', 'SUM', None), ('dwn_nn', 'SUM', None), ('both_null', 'SUM', None)])
    # all ports (pending Q-F2-1)
    c6 = T.aggregate_step(ids, 'C6', 'Q-F2-1 pivot all ports',
                          'PENDING Q-F2-1 (delete C6-C7f and the two climate_all_ports outputs if option A). '
                          'Same pivot as C4 for all 1,332 ports. Expect 26,954 rows.',
                          keys, [('damage_usd_m', 'MAX', 'damage_usd_m'), ('downtime_days', 'MAX', 'downtime_days')])
    c7 = T.join_step(ids, 'C7', 'Q-F2-1 in_study join',
                     'PENDING Q-F2-1. Left join portid = port_id; 26,954 rows (1,352 matched).',
                     [('portid', 'port_id')], 'left')
    c7f = T.clean_step(ids, 'C7f', 'Q-F2-1 in_study flag',
                       'PENDING Q-F2-1. in_study True 1,352, False 25,602. Remove port_id. 26,954 rows.',
                       [T.add_column(ids, 'C7f/f', 'in_study', 'NOT ISNULL([port_id])'),
                        T.remove_columns(ids, 'C7f/rm', 'Remove port_id', ['port_id'])])

    steps = [c1, c2, d1, c3, c3f, c4, c5c, c5, c6, c7, c7f]
    pos = {i_c['id']: (0, 0), i_d['id']: (0, 3), c1['id']: (1, -2), c2['id']: (1, 0), d1['id']: (1, 3),
           c3['id']: (2, 1), c3f['id']: (3, 1), c4['id']: (4, 1), c5c['id']: (5, 3), c5['id']: (6, 3),
           c6['id']: (2, 5), c7['id']: (3, 5), c7f['id']: (4, 5),
           o['climate_ports_clean.csv']['id']: (6, 0), o['climate_ports_clean.hyper']['id']: (6, 1),
           o['climate_all_ports_clean.csv']['id']: (6, 5), o['climate_all_ports_clean.hyper']['id']: (6, 6)}
    sk.add(steps, pos)
    sk.wire(i_c, [c1, c2])
    sk.wire(i_d, [d1])
    c2['nextNodes'] = T.to(c3, ns='Left') + T.to(c6)
    d1['nextNodes'] = T.to(c3, c7, ns='Right')
    c3['nextNodes'] = T.to(c3f)
    c3f['nextNodes'] = T.to(c4)
    c4['nextNodes'] = T.to(o['climate_ports_clean.csv'], o['climate_ports_clean.hyper'], c5c)
    c5c['nextNodes'] = T.to(c5)
    c6['nextNodes'] = T.to(c7, ns='Left')
    c7['nextNodes'] = T.to(c7f)
    c7f['nextNodes'] = T.to(o['climate_all_ports_clean.csv'], o['climate_all_ports_clean.hyper'])
    sk.add_features(['node.v2018_2_3.SuperAggregate', 'node.v2018_2_3.SuperJoin'])
    out = PREP / 'flow_climate.tfl'
    print(f'wrote {out} ({sk.write(out)} bytes; skeleton {kind})')


# =========================================================================================
KW = [('LNG', ['lng', 'qatari']),
      ('SINOKOR', ['sinokor', 'drone attack']),
      ('PROJECTILE', ['projectile', 'khor fakkan', 'fujairah', 'struck in']),
      ('MINES', ['mine', 'fire', 'exploded', 'explosions']),
      ('US_MIL', ['drone', 'f-16', 'u.s. strikes']),
      ('POLICY', ['closure', 'oil prices', 'blocked', 'reopen', 'sanctions', 'shares'])]


def class_formula():
    parts = []
    for i, (code, kws) in enumerate(KW):
        cond = ' OR '.join(f'CONTAINS([title_lc], "{k}")' for k in kws)
        parts.append(('IF ' if i == 0 else 'ELSEIF ') + cond + f' THEN "{code}"')
    return ' '.join(parts) + ' ELSE "OTHER" END'


def build_straits():
    ins = [('oil', 'data/raw/straits_live/oil.csv', F_OIL),
           ('events', 'data/raw/straits_live/events.csv', F_EVENTS),
           ('DCOILBRENTEU', 'data/raw/fred/DCOILBRENTEU.csv', F_FRED)]
    outs = [('Output oil_daily_clean csv', 'data/clean/oil_daily_clean.csv'),
            ('Output oil_daily_clean hyper', 'data/clean/oil_daily_clean.hyper'),
            ('Output straits_headlines_grouped csv', 'data/clean/straits_headlines_grouped.csv'),
            ('Output straits_headlines_grouped hyper', 'data/clean/straits_headlines_grouped.hyper'),
            ('Output straits_incident_groups csv', 'data/clean/straits_incident_groups.csv'),
            ('Output straits_incident_groups hyper', 'data/clean/straits_incident_groups.hyper')]
    sk, kind = skeleton('straits', ins, outs)
    ids = T.Ids('flow_straits')
    i_o = sk.input_by_file('oil.csv')
    i_e = sk.input_by_file('events.csv')
    i_f = sk.input_by_file('DCOILBRENTEU.csv')
    o = {r.split('/')[-1]: sk.output_by_file(r.split('/')[-1]) for _, r in outs}

    # ---- oil
    o1 = T.clean_step(ids, 'O1', 'R-F11 UTC day',
                      'R-F11: day_utc = first 10 characters of the ISO text (UTC, no time-zone change). '
                      '193 distinct days. 3,687 rows.',
                      [T.add_column(ids, 'O1/d', 'day_utc', 'DATE(LEFT([timestamp_iso], 10))')])
    o2 = T.clean_step(ids, 'O2', 'R-F11 last snapshot time',
                      'R-F11: latest snapshot text per UTC day (ISO text of one length sorts as time). Alone.',
                      [T.add_column(ids, 'O2/l', 'last_ts', '{FIXED [day_utc] : MAX([timestamp_iso])}')])
    o3 = T.clean_step(ids, 'O3', 'R-F11 daily close',
                      'R-F11: keep the last snapshot of each UTC day; removes 3,494 rows. Expect 193 rows.',
                      [T.filter_op(ids, 'O3/f', 'Keep last snapshot', '[timestamp_iso] = [last_ts]'),
                       T.remove_columns(ids, 'O3/rm', 'Remove last_ts', ['last_ts'])])
    o4 = T.clean_step(ids, 'O4', 'R-F11 brent_basis',
                      'R-F11 / C-6: symbol present = "futures (contract)", empty = "unlabelled". '
                      'Brent: futures 116, unlabelled 77 days. Same rule for WTI.',
                      [T.add_column(ids, 'O4/b', 'brent_basis',
                                    'IIF(IFNULL([brent_symbol], "") = "", "unlabelled", "futures (contract)")'),
                       T.add_column(ids, 'O4/w', 'wti_basis',
                                    'IIF(IFNULL([wti_symbol], "") = "", "unlabelled", "futures (contract)")')])
    o5 = T.clean_step(ids, 'O5', 'R-F11 previous Brent contract', 'Previous day close symbol. Alone.',
                      [T.add_column(ids, 'O5/p', 'prev_brent_symbol',
                                    '{ORDERBY [day_utc] ASC : LOOKUP([brent_symbol], -1)}')])
    o6 = T.clean_step(ids, 'O6', 'R-F11 previous WTI contract', 'Previous day close symbol. Alone.',
                      [T.add_column(ids, 'O6/p', 'prev_wti_symbol',
                                    '{ORDERBY [day_utc] ASC : LOOKUP([wti_symbol], -1)}')])
    o7 = T.clean_step(
        ids, 'O7', 'R-F11 contract rolls and freeze flag',
        'R-F11: brent_roll True 7 (incl. the 26-27 Nov flicker), wti_roll True 4; after_freeze True 9 '
        '(Q-F2-4: flag only, nothing removed). close_ts_utc = time of the closing snapshot. 193 rows, 11 fields.',
        [T.add_column(ids, 'O7/br', 'brent_roll',
                      'IFNULL([brent_symbol], "") <> "" AND IFNULL([prev_brent_symbol], "") <> "" '
                      'AND IFNULL([brent_symbol], "") <> IFNULL([prev_brent_symbol], "")'),
         T.add_column(ids, 'O7/wr', 'wti_roll',
                      'IFNULL([wti_symbol], "") <> "" AND IFNULL([prev_wti_symbol], "") <> "" '
                      'AND IFNULL([wti_symbol], "") <> IFNULL([prev_wti_symbol], "")'),
         T.add_column(ids, 'O7/af', 'after_freeze', '[day_utc] > #2026-11-27#'),
         T.remove_columns(ids, 'O7/rm', 'Remove helpers', ['prev_brent_symbol', 'prev_wti_symbol']),
         T.rename_column(ids, 'O7/rn', 'timestamp_iso', 'close_ts_utc')])
    o8c = T.clean_step(ids, 'O8c', 'R-F11 check (calc)', 'Check branch helpers.',
                       [T.add_column(ids, 'O8c/g', 'grp1', '1'),
                        T.add_column(ids, 'O8c/b', 'n_brent_roll', 'IIF([brent_roll], 1, 0)'),
                        T.add_column(ids, 'O8c/w', 'n_wti_roll', 'IIF([wti_roll], 1, 0)'),
                        T.add_column(ids, 'O8c/a', 'n_after_freeze', 'IIF([after_freeze], 1, 0)'),
                        T.add_column(ids, 'O8c/u', 'n_unlabelled', 'IIF([brent_basis] = "unlabelled", 1, 0)')])
    o8 = T.aggregate_step(ids, 'O8', 'R-F11 check',
                          'Check branch. One row: n_days 193 / distinct days 193 / brent rolls 7 / wti rolls 4 / '
                          'after_freeze 9 / unlabelled 77.',
                          ['grp1'], [('day_utc', 'COUNT', 'n_days'), ('day_utc', 'COUNTD', 'n_distinct_days'),
                                     ('n_brent_roll', 'SUM', None), ('n_wti_roll', 'SUM', None),
                                     ('n_after_freeze', 'SUM', None), ('n_unlabelled', 'SUM', None)])
    # FRED comparison (check branch)
    x1 = T.clean_step(ids, 'X1', 'R-F11 FRED trading days',
                      'Check branch. FRED Brent spot: number, date, drop blank prices. 9,142 rows.',
                      [T.add_column(ids, 'X1/u', 'fred_brent_usd', 'FLOAT([DCOILBRENTEU])'),
                       T.add_column(ids, 'X1/d', 'fred_date', 'DATE([observation_date])'),
                       T.filter_op(ids, 'X1/f', 'Drop blank prices', 'NOT ISNULL([fred_brent_usd])'),
                       T.remove_columns(ids, 'X1/rm', 'Remove raw fields', ['observation_date', 'DCOILBRENTEU'])])
    x2 = T.join_step(ids, 'X2', 'R-F11 join FRED', 'Check branch. Inner join day_utc = fred_date. Expect 144 days '
                     '(142 up to the 27 Nov freeze + 30 Nov, 1 Dec).', [('day_utc', 'fred_date')], 'inner')
    x3 = T.clean_step(ids, 'X3', 'R-F11 gap (calc)', 'Check branch: gap = straits.live close - FRED spot.',
                      [T.add_column(ids, 'X3/g', 'gap_usd', '[brent_usd] - [fred_brent_usd]'),
                       T.add_column(ids, 'X3/a', 'abs_gap_usd', 'ABS([brent_usd] - [fred_brent_usd])')])
    x4 = T.aggregate_step(ids, 'X4', 'R-F11 gap vs FRED',
                          'Check branch. Group by brent_basis. Expect futures (contract) 88 days, avg gap -8.21, '
                          'avg abs 8.43, max abs 33.26; unlabelled 56 days, -0.58 / 2.58 / 6.39 USD.',
                          ['brent_basis'], [('day_utc', 'COUNT', 'n_days'), ('gap_usd', 'AVG', 'avg_gap_usd'),
                                            ('abs_gap_usd', 'AVG', 'avg_abs_gap_usd'),
                                            ('abs_gap_usd', 'MAX', 'max_abs_gap_usd')])

    # ---- events
    e1 = T.clean_step(ids, 'E1', 'R-F12 UTC day and lower-case title',
                      'R-F12: day_utc from the ISO text; title_lc helper. 52 rows.',
                      [T.add_column(ids, 'E1/d', 'day_utc', 'DATE(LEFT([occurred_at_iso], 10))'),
                       T.add_column(ids, 'E1/t', 'title_lc', 'LOWER([title])')])
    e2 = T.clean_step(ids, 'E2', 'R-F12 incident_group',
                      'R-F12 keyword rule, first match wins (build sheet E2). MINES 19, LNG 12, PROJECTILE 8, '
                      'OTHER 5, POLICY 4, US_MIL 3, SINOKOR 1. incident_group = UTC date + class: 11 groups. 52 rows.',
                      [T.add_column(ids, 'E2/c', 'incident_class', class_formula()),
                       T.add_column(ids, 'E2/g', 'incident_group',
                                    'LEFT([occurred_at_iso], 10) + " " + [incident_class]'),
                       T.remove_columns(ids, 'E2/rm', 'Remove title_lc', ['title_lc'])])
    e3c = T.clean_step(ids, 'E3c', 'R-F12 group helpers', 'is_high = 1 for severity high.',
                       [T.add_column(ids, 'E3c/h', 'is_high', 'IIF([severity] = "high", 1, 0)')])
    e3 = T.aggregate_step(ids, 'E3', 'R-F12 incident groups',
                          'R-F12: one row per incident_group. Expect 11 rows; largest 2026-12-07 MINES 13 headlines.',
                          ['incident_group', 'day_utc', 'incident_class'],
                          [('title', 'COUNT', 'n_headlines'), ('occurred_at_iso', 'MIN', 'first_seen'),
                           ('occurred_at_iso', 'MAX', 'last_seen'), ('source_name', 'COUNTD', 'n_sources'),
                           ('is_high', 'SUM', 'n_high')])

    steps = [o1, o2, o3, o4, o5, o6, o7, o8c, o8, x1, x2, x3, x4, e1, e2, e3c, e3]
    pos = {i_o['id']: (0, 0), i_f['id']: (0, 4), i_e['id']: (0, 7)}
    pos.update({s['id']: (k + 1, 0) for k, s in enumerate([o1, o2, o3, o4, o5, o6, o7])})
    pos.update({o8c['id']: (8, 2), o8['id']: (9, 2), x1['id']: (1, 4), x2['id']: (8, 4), x3['id']: (9, 4),
                x4['id']: (10, 4), e1['id']: (1, 7), e2['id']: (2, 7), e3c['id']: (3, 8), e3['id']: (4, 8)})
    pos.update({o['oil_daily_clean.csv']['id']: (11, 0), o['oil_daily_clean.hyper']['id']: (11, 1),
                o['straits_headlines_grouped.csv']['id']: (11, 6), o['straits_headlines_grouped.hyper']['id']: (11, 7),
                o['straits_incident_groups.csv']['id']: (11, 8), o['straits_incident_groups.hyper']['id']: (11, 9)})
    sk.add(steps, pos)
    sk.wire(i_o, [o1])
    sk.wire(i_f, [x1])
    sk.wire(i_e, [e1])
    for a, b in zip([o1, o2, o3, o4, o5, o6], [o2, o3, o4, o5, o6, o7]):
        a['nextNodes'] = T.to(b)
    o7['nextNodes'] = T.to(o['oil_daily_clean.csv'], o['oil_daily_clean.hyper'], o8c) + T.to(x2, ns='Left')
    o8c['nextNodes'] = T.to(o8)
    x1['nextNodes'] = T.to(x2, ns='Right')
    x2['nextNodes'] = T.to(x3)
    x3['nextNodes'] = T.to(x4)
    e1['nextNodes'] = T.to(e2)
    e2['nextNodes'] = T.to(o['straits_headlines_grouped.csv'], o['straits_headlines_grouped.hyper'], e3c)
    e3c['nextNodes'] = T.to(e3)
    e3['nextNodes'] = T.to(o['straits_incident_groups.csv'], o['straits_incident_groups.hyper'])
    sk.add_features(['node.v2018_2_3.SuperAggregate', 'node.v2018_2_3.SuperJoin'])
    out = PREP / 'flow_straits.tfl'
    print(f'wrote {out} ({sk.write(out)} bytes; skeleton {kind})')


if __name__ == '__main__':
    build_climate()
    build_straits()
