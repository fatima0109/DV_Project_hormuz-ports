"""P06 · Write prep/flow_official.tfl from prep/build_sheet_official.md (S01-S14b, K01-K04, V01-V07b).

Method: prep/tfl_format_notes.md §7; Union and left join as in prep/template_union.tfl (§9).
Skeleton prep/skeleton_official.tfl (saved by Prep; read-only): eight Inputs and the Outputs
official_clean and validation_periods (CSV, Hyper). Kept as Prep wrote them.

Remove Fields / type changes that the sheet places on a Union or Join step are a Clean step
directly after it, named "<step name> (fields)"; the Union's "Table Names" field is removed in S04.
Output: prep/flow_official.tfl. Nothing is written to data/. Re-runnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

SKELETON = T.ROOT / 'prep' / 'skeleton_official.tfl'
OUT = T.ROOT / 'prep' / 'flow_official.tfl'

RAW_FIELDS = ['port_or_country', 'metric', 'unit', 'period_label_as_written', 'value_as_written',
              'source_name', 'source_url', 'page_or_table', 'retrieved_utc', 'entered_by']
# input file -> {field: type} the build sheet needs
EXPECT = {
    'official_monthly_raw.csv': {f: 'string' for f in RAW_FIELDS},
    'pbs_gap_fill.csv': {f: 'string' for f in RAW_FIELDS + ['fill_source_file', 'fill_source_column']},
    'entity_map.csv': {'port_or_country': 'string', 'entity': 'string', 'port_id': 'string',
                       'entity_name': 'string'},
    'unit_map.csv': {'unit': 'string', 'unit_std': 'string', 'unit_multiplier': None,
                     'unit_assumption': 'string'},
    'period_map.csv': {'period_label_as_written': 'string', 'period_start': 'date',
                       'period_end': 'date', 'period_type': 'string', 'period_note': 'string'},
    'row_flags.csv': {'row_key': 'string', 'revision_note': 'string', 'check_flag': 'string',
                      'value_override': None},
    'source_rank.csv': {'row_key': 'string', 'figure_id': 'string', 'figure': 'string',
                        'source_rank': None, 'rank_reason': 'string'},
    'vcall_map.csv': {'metric': 'string', 'v12_class': 'string', 'v12_note': 'string'},
}
VALIDATION_FIELDS = ['entity', 'port_id', 'period_start', 'period_end', 'days', 'v12_class',
                     'calls_reported', 'source_rank_v12', 'n_sources', 'metric', 'unit_std',
                     'source_name', 'page_or_table', 'source_url', 'check_flag']


def main():
    sk = T.Skeleton(SKELETON)
    ids = T.Ids('flow_official')

    inputs = {}
    for file_name, want in EXPECT.items():
        node = sk.input_by_file(file_name)
        have = {f['name']: f['type'] for f in node['fields']}
        bad = [f for f, t in want.items() if f not in have or (t and have[f] != t)]
        if bad or len(have) != len(want):
            sys.exit(f'{file_name}: fields differ from the build sheet: {bad or sorted(have)}')
        if node.get('debugModeRowLimit') != 1048576:
            sys.exit(f'{file_name}: Data Sample is not "Use all data"')
        inputs[file_name.removesuffix('.csv')] = node
    raw, fill = inputs['official_monthly_raw'], inputs['pbs_gap_fill']

    o_csv = sk.output_by_file('official_clean.csv')
    o_hyp = sk.output_by_file('official_clean.hyper')
    v_csv = sk.output_by_file('validation_periods.csv')
    v_hyp = sk.output_by_file('validation_periods.hyper')

    def clean(key, name, description, ops):
        return T.clean_step(ids, key, name, description, ops)

    def calc(key, col, expr):
        return T.add_column(ids, key, col, expr)

    def keep_out(key, cols):
        return T.remove_columns(ids, key, 'Remove ' + ', '.join(cols), cols)

    def flt(key, expr):
        return T.filter_op(ids, key, 'Filter', expr)

    def join(key, name, description, field, join_type='left'):
        return T.join_step(ids, key, name, description, [(field, field)], join_type)

    # ---- main flow ----
    s03, union_ns = T.union_step(ids, 'S03', 'R-D5 Q-D-8 union gap fill',
                                 'R-D5 / Q-D-8 A: raw rows plus gap-fill rows, matched by field name. '
                                 'Expect 1,659 rows.', 2)
    s04 = clean('S04', 'R-D5 row_key and filled',
                'R-D5: join key and filled marker. Union field Table Names removed. 1,659 rows.',
                [keep_out('S04/remove', ['Table Names']),
                 calc('S04/key', 'row_key',
                      '[port_or_country] + "~" + [metric] + "~" + [period_label_as_written] + "~" '
                      '+ [page_or_table] + "~" + [source_url]'),
                 calc('S04/filled', 'filled',
                      'IF ISNULL([fill_source_file]) THEN "no" ELSE "yes" END')])
    s05 = clean('S05', 'R-D2 value_num',
                'R-D2: thousands commas and en dash removed. Expect 6 null, no 0 in their place. '
                '1,659 rows.',
                [calc('S05/num', 'value_num',
                      'FLOAT(REPLACE(REPLACE([value_as_written], ",", ""), "\u2013", ""))')])

    s06 = join('S06', 'R-D3 join entity_map', 'R-D3: left join on port_or_country. 1,659 rows.',
               'port_or_country')
    s06f = clean('S06f', 'R-D3 join entity_map (fields)',
                 'R-D3: duplicate key and entity_name removed. entity: port543 508, port775 507, '
                 'Pakistan 644, no null.',
                 [keep_out('S06f/remove', ['port_or_country-1', 'entity_name'])])
    s07 = join('S07', 'R-D2 join unit_map', 'R-D2: left join on unit. 1,659 rows.', 'unit')
    s07f = clean('S07f', 'R-D2 join unit_map (fields)',
                 'R-D2: duplicate key removed, unit_multiplier decimal. unit_std: tonnes 814, TEU 141, '
                 'ship calls 152, PKR million 276, USD thousand 276.',
                 [keep_out('S07f/remove', ['unit-1']),
                  T.change_type(ids, 'S07f/mult', 'unit_multiplier', 'real')])
    s08 = join('S08', 'R-D1 join period_map',
               'R-D1: left join on period_label_as_written. 1,659 rows.', 'period_label_as_written')
    s08f = clean('S08f', 'R-D1 join period_map (fields)',
                 'R-D1: duplicate key and period_note removed; dates as Date. period_type: month 810, '
                 'fiscal year 719, multi-month 86, rolling window 17, single day 19, month not named 8; '
                 '8 null dates.',
                 [keep_out('S08f/remove', ['period_label_as_written-1', 'period_note']),
                  T.change_type(ids, 'S08f/start', 'period_start', 'date'),
                  T.change_type(ids, 'S08f/end', 'period_end', 'date')])

    s09 = clean('S09', 'R-D5 flags',
                'R-D5: official 1,631 / press 28; within 1,623 / after freeze 19 / straddles freeze 17; '
                'pre_2024 yes 386 / no 1,273. 1,659 rows.',
                [calc('S09/class', 'source_class',
                      'IF STARTSWITH([source_name], "press") THEN "press" ELSE "official" END'),
                 calc('S09/freeze', 'freeze_status',
                      'IF ISNULL([period_start]) THEN "within" '
                      'ELSEIF [period_start] > DATE("2026-11-27") THEN "after freeze" '
                      'ELSEIF [period_end] > DATE("2026-11-27") THEN "straddles freeze" '
                      'ELSE "within" END'),
                 calc('S09/pre', 'pre_2024',
                      'IF ISNULL([period_end]) THEN "no" '
                      'ELSEIF [period_end] < DATE("2024-01-01") THEN "yes" ELSE "no" END')])
    s10 = clean('S10', 'R-D5 Q-D-10 freeze filter',
                'R-D5 / Q-D-10 A: 36 rows removed. Expect 1,623 rows.',
                [flt('S10/filter', '[freeze_status] = "within"')])
    s11 = join('S11', 'R-D4 join row_flags', 'R-D4: left join on row_key. 1,623 rows.', 'row_key')
    s11f = clean('S11f', 'R-D4 join row_flags (fields)',
                 'R-D4: duplicate key removed. Non-empty: revision_note 110, check_flag 4, '
                 'value_override 1.',
                 [keep_out('S11f/remove', ['row_key-1'])])
    s12 = join('S12', 'R-D4 join source_rank', 'R-D4: left join on row_key. 1,623 rows.', 'row_key')
    s12f = clean('S12f', 'R-D4 join source_rank (fields)',
                 'R-D4: duplicate key, figure and rank_reason removed. source_rank non-null 33.',
                 [keep_out('S12f/remove', ['row_key-1', 'figure', 'rank_reason'])])
    s13 = clean('S13', 'R-D2 value_std',
                'R-D2: value in standard unit. 6 null; 15 PQA TEUS rows x 1,000. 1,623 rows, 29 fields.',
                [calc('S13/std', 'value_std',
                      'IFNULL(FLOAT([value_override]), [value_num]) * FLOAT([unit_multiplier])'),
                 keep_out('S13/remove', ['value_num', 'value_override', 'fill_source_column'])])

    # ---- check branches ----
    k01 = clean('K01', 'R-D1 R-D2 R-D3 unmapped check', 'Check branch. Expect 0 rows.',
                [flt('K01/filter', 'ISNULL([entity]) OR ISNULL([unit_std]) OR ISNULL([period_type])')])
    k02 = clean('K02', 'R-D1 Q-D-17 unnamed months', 'Check branch. Expect 8 rows.',
                [flt('K02/filter', '[period_type] = "month not named"')])
    k03 = clean('K03', 'R-D4 Q-D-26 Q-D-27 flagged rows',
                'Check branch. Expect 4 rows; KPT DEC 25 combined Total Dry Cargo value_std 3,469,000.',
                [flt('K03/filter', '[check_flag] != ""')])
    k04 = clean('K04', 'R-D2 Q-D-20 inferred scale', 'Check branch. Expect 15 rows.',
                [flt('K04/filter', 'CONTAINS([unit_assumption], "scale inferred")')])

    # ---- validation_periods ----
    v01 = join('V01', 'R-D6 join vcall_map', 'R-D6: inner join on metric. Expect 22 rows.', 'metric',
               'inner')
    v01f = clean('V01f', 'R-D6 join vcall_map (fields)',
                 'R-D6: duplicate key and v12_note removed. v12_class official 12, press 10.',
                 [keep_out('V01f/remove', ['metric-1', 'v12_note'])])
    v02 = clean('V02', 'R-D6 period present', 'R-D6: keep rows with period_start. 22 rows.',
                [flt('V02/filter', 'NOT ISNULL([period_start])')])
    v03 = clean('V03', 'R-D6 dup_key', 'R-D6: key of port, dates, value and class. 22 rows.',
                [calc('V03/key', 'dup_key',
                      '[port_or_country] + "~" + STR([period_start]) + "~" + STR([period_end]) + "~" '
                      '+ [value_as_written] + "~" + [v12_class]')])
    v04 = clean('V04', 'R-D6 dup_rank and n_sources',
                'R-D6: rank by source_url within dup_key; number of sources. 22 rows.',
                [calc('V04/rank', 'dup_rank',
                      '{PARTITION [dup_key]: {ORDERBY [source_url] ASC: ROW_NUMBER()}}'),
                 calc('V04/n', 'n_sources', '{FIXED [dup_key] : COUNT([source_url])}')])
    v05 = clean('V05', 'R-D6 keep dup_rank 1',
                'R-D6: 3 duplicate press rows removed. Expect 19 rows: official 12, press 7.',
                [flt('V05/filter', '[dup_rank] = 1')])
    drop = ['port_or_country', 'unit', 'period_label_as_written', 'value_as_written', 'retrieved_utc',
            'entered_by', 'row_key', 'unit_multiplier', 'unit_assumption', 'period_type',
            'source_class', 'freeze_status', 'pre_2024', 'filled', 'fill_source_file', 'figure_id',
            'source_rank', 'revision_note', 'dup_key', 'dup_rank']
    v06 = clean('V06', 'R-D6 days and source_rank_v12',
                'R-D6: days, source_rank_v12 (2 on three rows), value_std renamed calls_reported. '
                '19 rows, 15 fields.',
                [calc('V06/days', 'days', "DATEDIFF('day', [period_start], [period_end]) + 1"),
                 calc('V06/rank', 'source_rank_v12',
                      'IF [v12_class] = "official" THEN IFNULL([source_rank], 1) '
                      'ELSE [source_rank] END'),
                 T.rename_column(ids, 'V06/rename', 'value_std', 'calls_reported'),
                 T.remove_columns(ids, 'V06/remove', 'Remove fields not in the output', drop)])

    # fields left for validation_periods must be exactly the 15 of the sheet
    carried = (RAW_FIELDS + ['fill_source_file', 'row_key', 'filled', 'entity', 'port_id', 'unit_std',
                             'unit_multiplier', 'unit_assumption', 'period_start', 'period_end',
                             'period_type', 'source_class', 'freeze_status', 'pre_2024',
                             'revision_note', 'check_flag', 'figure_id', 'source_rank', 'value_std'])
    if len(carried) != 29:
        sys.exit(f'official_clean: {len(carried)} fields, build sheet 29')
    left = set(carried) - {'value_std'} | {'calls_reported', 'v12_class', 'dup_key', 'dup_rank',
                                           'n_sources', 'days', 'source_rank_v12'}
    if left - set(drop) != set(VALIDATION_FIELDS) or set(drop) - left:
        sys.exit(f'validation_periods fields differ: {sorted((left - set(drop)) ^ set(VALIDATION_FIELDS))}')

    chain = [s04, s05, s06, s06f, s07, s07f, s08, s08f, s09, s10, s11, s11f, s12, s12f, s13]
    vchain = [v01, v01f, v02, v03, v04, v05, v06]
    new = [s03, *chain, k01, k02, k03, k04, *vchain]

    pos = {raw['id']: (0, 0), fill['id']: (0, 1), s03['id']: (1, 0)}
    pos.update({s['id']: (i + 2, 0) for i, s in enumerate(chain)})
    x = {s['id']: pos[s['id']][0] for s in chain}
    for name, join_node in (('entity_map', s06), ('unit_map', s07), ('period_map', s08),
                            ('row_flags', s11), ('source_rank', s12)):
        pos[inputs[name]['id']] = (x[join_node['id']] - 1, 2)
    pos[k01['id']] = (x[s08f['id']] + 1, 3)
    pos[k02['id']] = (x[s08f['id']] + 1, 4)
    end = x[s13['id']]
    pos[o_csv['id']] = (end + 1, 0)
    pos[o_hyp['id']] = (end + 1, 1)
    pos[k03['id']] = (end + 1, 2)
    pos[k04['id']] = (end + 1, 3)
    pos.update({s['id']: (end + 1 + i, 5) for i, s in enumerate(vchain)})
    pos[inputs['vcall_map']['id']] = (end, 6)
    pos[v_csv['id']] = (end + 1 + len(vchain), 5)
    pos[v_hyp['id']] = (end + 1 + len(vchain), 6)
    sk.add(new, pos)

    # ---- links ----
    raw['nextNodes'] = T.to(s03, ns=union_ns[0])
    fill['nextNodes'] = T.to(s03, ns=union_ns[1])
    s03['nextNodes'] = T.to(s04)
    s04['nextNodes'] = T.to(s05)
    s05['nextNodes'] = T.to(s06, ns='Left')
    for name, join_node in (('entity_map', s06), ('unit_map', s07), ('period_map', s08),
                            ('row_flags', s11), ('source_rank', s12), ('vcall_map', v01)):
        inputs[name]['nextNodes'] = T.to(join_node, ns='Right')
    s06['nextNodes'] = T.to(s06f)
    s06f['nextNodes'] = T.to(s07, ns='Left')
    s07['nextNodes'] = T.to(s07f)
    s07f['nextNodes'] = T.to(s08, ns='Left')
    s08['nextNodes'] = T.to(s08f)
    s08f['nextNodes'] = T.to(s09, k01, k02)
    s09['nextNodes'] = T.to(s10)
    s10['nextNodes'] = T.to(s11, ns='Left')
    s11['nextNodes'] = T.to(s11f)
    s11f['nextNodes'] = T.to(s12, ns='Left')
    s12['nextNodes'] = T.to(s12f)
    s12f['nextNodes'] = T.to(s13)
    s13['nextNodes'] = T.to(o_csv, o_hyp, k03, k04) + T.to(v01, ns='Left')
    for a, b in zip(vchain, vchain[1:]):
        a['nextNodes'] = T.to(b)
    v06['nextNodes'] = T.to(v_csv, v_hyp)

    sk.add_features(['node.v2018_2_3.SuperUnion', 'node.v2018_2_3.SuperJoin'])
    size = sk.write(OUT)
    print(f'wrote {OUT} ({size} bytes): {len(new)} steps inserted; skeleton nodes unchanged')


if __name__ == '__main__':
    main()
