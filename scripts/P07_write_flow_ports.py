"""P07 · Write prep/flow_ports.tfl from prep/build_sheet_ports.md (steps 1-36).

Method: prep/tfl_format_notes.md §7. Skeleton prep/skeleton_ports.tfl (saved by Prep; read-only):
Inputs ports_daily_raw.csv and dim_port.csv, Outputs ports_clean.csv / .hyper. Kept as Prep wrote
them; only their nextNodes are rewired.

  ports_daily_raw -> 4 -> 5 -> 6 -> 10 (Left) -> 11 -> 12 ... 19b -> 22 -> 23 -> 24 -> 25 -> 27 ... 34 -> 35 -> Outputs
  dim_port -> 3 -> 10 (Right)
  checks: 6 -> 7, 8, 9;  19b -> 20 -> 21;  25 -> 26 -> 26 (count);  31 -> 32
Every calculation the sheet puts in a "new Clean step" is its own Clean step. Steps 18 and 19 are two
Clean steps each (sheet: "then in a new Clean step"), suffixed "a"/"b".
Output: prep/flow_ports.tfl. Nothing is written to data/. Re-runnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

SKELETON = T.ROOT / 'prep' / 'skeleton_ports.tfl'
OUT = T.ROOT / 'prep' / 'flow_ports.tfl'

CALLS = ['portcalls_container', 'portcalls_dry_bulk', 'portcalls_general_cargo', 'portcalls_roro',
         'portcalls_tanker', 'portcalls_cargo', 'portcalls']
TONNES = [f'{d}_{t}' for d in ('import', 'export')
          for t in ('container', 'dry_bulk', 'general_cargo', 'roro', 'tanker', 'cargo')]
TONNES = TONNES[:6] + ['import'] + TONNES[6:] + ['export']
RAW_FIELDS = ['date', 'year', 'month', 'day', 'portid', 'portname', 'country', 'ISO3', *CALLS,
              *TONNES, 'ObjectId']
DIM_FIELDS = ['port_id', 'portname_raw', 'port_name_std', 'country', 'ISO3', 'lat', 'lon', 'zone',
              'inside_hormuz', 'control_group', 'context_only', 'label_note', 'dist_hormuz_km']
OUTPUT_FIELDS = ['date', 'port_id', 'port_name_std', 'country', 'ISO3', *CALLS, *TONNES, 'zone',
                 'dist_hormuz_km', 'context_only', 'lc_region', 'lc_day', 'zero_run',
                 'low_confidence', 'outlier_flag']
PART = '{PARTITION [port_id] : {ORDERBY [date] ASC : %s}}'


def main():
    sk = T.Skeleton(SKELETON)
    ids = T.Ids('flow_ports')
    raw = sk.input_by_file('ports_daily_raw.csv')
    dim = sk.input_by_file('dim_port.csv')
    out_csv = sk.output_by_file('ports_clean.csv')
    out_hyp = sk.output_by_file('ports_clean.hyper')
    for node, want in ((raw, RAW_FIELDS), (dim, DIM_FIELDS)):
        have = [f['name'] for f in node['fields']]
        if have != want:
            sys.exit(f'{node["name"]}: fields differ from the build sheet: {sorted(set(have) ^ set(want))}')
        if node.get('debugModeRowLimit') != 1048576:
            sys.exit(f'{node["name"]}: Data Sample is not "Use all data"')
    dim_types = {f['name']: f['type'] for f in dim['fields']}
    if dim_types['context_only'] != 'boolean':
        sys.exit('dim_port.context_only is not Boolean in the skeleton: step 3 needs the fallback')
    if len(OUTPUT_FIELDS) != 34:
        sys.exit(f'output field list has {len(OUTPUT_FIELDS)} fields, sheet 34')

    def clean(key, name, description, ops):
        return T.clean_step(ids, key, name, description, ops)

    def calc(key, col, expr):
        return T.add_column(ids, key, col, expr)

    def one_calc(key, name, description, col, expr):
        node = calc(key + '/' + col, col, expr)
        return clean(key, name, description, [node]), node

    # ---- dim_port branch ----
    s3 = clean('3', 'R-A12 dim_port types',
               'R-A12: lat, lon, dist_hormuz_km as Number (decimal); context_only is Boolean in the '
               'Input (no fallback). 70 rows.',
               [T.change_type(ids, '3/' + c, c, 'real') for c in ('lat', 'lon', 'dist_hormuz_km')])

    # ---- main line ----
    s4 = clean('4', 'R-A1 date',
               'R-A1: date as Date. 0 null dates; 2019-01-01 to 2026-11-27. 202,160 rows.',
               [T.change_type(ids, '4/date', 'date', 'date')])
    s5 = clean('5', 'R-A2 types',
               'R-A2: 7 call fields Whole number; 14 tonnage fields Number (decimal). No value '
               'changes. 202,160 rows.',
               [T.change_type(ids, '5/' + c, c, 'integer') for c in CALLS]
               + [T.change_type(ids, '5/' + c, c, 'real') for c in TONNES])
    s6 = clean('6', 'R-A10 window guard', 'R-A10: keep 2019-01-01 to 2026-11-27. 0 rows removed. '
               '202,160 rows.',
               [T.filter_op(ids, '6/filter', 'Window guard',
                            '[date] >= MAKEDATE(2019,1,1) AND [date] <= MAKEDATE(2026,11,27)')])
    s7 = T.aggregate_step(ids, '7', 'R-A6 check duplicates',
                          'Check branch. R-A6: COUNT portcalls by portid, date. 202,160 groups, '
                          'every count 1.', ['portid', 'date'], [('portcalls', 'COUNT', None)])
    s8 = clean('8', 'R-A4 check calls sum', 'Check branch. R-A4: calls_bad False 202,160, True 0.',
               [calc('8/sum', 'calls_sum', '[portcalls_container]+[portcalls_dry_bulk]'
                     '+[portcalls_general_cargo]+[portcalls_roro]+[portcalls_tanker]'),
                calc('8/bad', 'calls_bad', '[calls_sum] <> [portcalls]')])
    s9 = clean('9', 'R-A5 R-A9 checks (no action)',
               'Check branch. R-A5 / R-A9: bad_value True 0. The 6,656 port-days with calls > 0 and '
               'zero tonnes stay as they are (R-A5 A).',
               [calc('9/bad', 'bad_value', '[portcalls] < 0 OR [import] < 0 OR [export] < 0 '
                     'OR ISNULL([import]) OR ISNULL([export])')])
    s10 = T.join_step(ids, '10', 'R-A3 join dim_port',
                      'R-A3: left join, ports (left) portid = dim_port (right) port_id. 202,160 rows; '
                      '0 unmatched on either side.', [('portid', 'port_id')], 'left')
    r_id = T.rename_column(ids, '11/rename', 'portid', 'port_id')
    s11 = clean('11', 'R-A3 fields',
                'R-A3: dim_port fields not kept removed (country-1, ISO3-1 are the dim_port copies), '
                'right-hand port_id removed, portid renamed port_id. 202,160 rows.',
                [T.remove_columns(ids, '11/remove', 'Remove dim_port fields not kept',
                                  ['portname', 'portname_raw', 'country-1', 'ISO3-1', 'lat', 'lon',
                                   'inside_hormuz', 'control_group', 'label_note', 'port_id']),
                 r_id])
    s12, lc_region = one_calc('12', 'Q-A-6 region rule', 'Q-A-6 A (X = 300 km): lc_region True 8,190.',
                              'lc_region', '([zone] = "Z1" OR [dist_hormuz_km] <= 300) '
                              'AND [date] >= MAKEDATE(2026,2,28)')
    s13, _ = one_calc('13', 'Q-A-7 row number', 'Q-A-7: row_n per port by date; min 1, max 2,888.',
                      'row_n', PART % 'ROW_NUMBER()')
    s14, _ = one_calc('14', 'Q-A-7 running sum', 'Q-A-7: running sum of portcalls per port.',
                      'cum_calls', PART % 'RUNNING_SUM([portcalls])')
    s15 = clean('15', 'Q-A-7 lag 1 and lag 31',
                'Q-A-7: cum_prev1 70 nulls; cum_prev31 2,170 nulls (31 per port). row_n max 2,888 for '
                'every port = no gaps.',
                [calc('15/p1', 'cum_prev1', PART % 'LOOKUP([cum_calls], -1)'),
                 calc('15/p31', 'cum_prev31', PART % 'LOOKUP([cum_calls], -31)')])
    s16, _ = one_calc('16', 'Q-A-7 sum of the 30 days before',
                      'Q-A-7: sum30_prior 2,100 nulls (first 30 days of each port).', 'sum30_prior',
                      'IF [row_n] >= 31 THEN [cum_prev1] - ZN([cum_prev31]) END')
    s17, lc_day = one_calc('17', 'Q-A-7 day rule',
                           'Q-A-7 A: lc_day True 3,395 (2,924 before 28 Feb 2026, 471 from 28 Feb 2026).',
                           'lc_day', '[portcalls] = 0 AND IFNULL([sum30_prior], 0) >= 60')
    s18a, _ = one_calc('18a', 'Q-A-8 zero flag and rank', 'Q-A-8: is_zero = 1 on 26,098 rows.',
                       'is_zero', 'IIF([portcalls] = 0, 1, 0)')
    s18b, _ = one_calc('18b', 'Q-A-8 zero flag and rank (rank)',
                       'Q-A-8: rank of each day within port and zero state.', 'rn_zero',
                       '{PARTITION [port_id], [is_zero] : {ORDERBY [date] ASC : ROW_NUMBER()}}')
    s19a, _ = one_calc('19a', 'Q-A-8 run key and length', 'Q-A-8: run_key, one value per run of '
                       'same-state days within a port.', 'run_key', '[row_n] - [rn_zero]')
    s19b = clean('19b', 'Q-A-8 run key and length (length)',
                 'Q-A-8: run length and first row of each run (one FIXED field each).',
                 [calc('19b/len', 'run_len', '{FIXED [port_id], [is_zero], [run_key] : COUNT([date])}'),
                  calc('19b/start', 'run_start_row',
                       '{FIXED [port_id], [is_zero], [run_key] : MIN([row_n])}')])
    s20 = clean('20', 'Q-A-8 check runs of 14 days or more',
                'Check branch. Q-A-8: 3,970 rows = days inside a zero-run of 14 days or more.',
                [T.filter_op(ids, '20/filter', 'Zero runs of 14 days or more',
                             '[is_zero] = 1 AND [run_len] >= 14')])
    s21 = T.aggregate_step(ids, '21', 'Q-A-8 check count runs',
                           'Check branch. Q-A-8: 88 runs, 15 ports.', ['port_id', 'run_key'],
                           [('date', 'COUNT', None)])
    s22, _ = one_calc('22', 'Q-A-8 lag 91', 'Q-A-8: cum_prev91 6,370 nulls (91 per port).',
                      'cum_prev91', PART % 'LOOKUP([cum_calls], -91)')
    s23 = clean('23', 'Q-A-8 mean over the 90 days before',
                'Q-A-8 A: mean >= 1 call per day over the days before, as sum >= number of days. '
                'n90 = 0 on the 70 first rows.',
                [calc('23/sum', 'sum90_prior', 'ZN([cum_prev1]) - ZN([cum_prev91])'),
                 calc('23/n', 'n90', 'IF [row_n] - 1 > 90 THEN 90 ELSE [row_n] - 1 END'),
                 calc('23/act', 'active_at_row', 'IIF([n90] > 0 AND [sum90_prior] >= [n90], 1, 0)'),
                 calc('23/start', 'start_active',
                      'IIF([row_n] = [run_start_row], [active_at_row], NULL)')])
    s24, _ = one_calc('24', 'Q-A-8 run was active',
                      'Q-A-8: copies the first day\'s value to every day of the run.', 'run_active',
                      '{FIXED [port_id], [is_zero], [run_key] : MAX([start_active])}')
    s25, zero_run = one_calc('25', 'Q-A-9 zero_run flag', 'Q-A-9 B: zero_run True 535.', 'zero_run',
                             '[is_zero] = 1 AND [run_len] >= 14 AND [run_active] = 1')
    s26f = clean('26f', 'Q-A-9 check qualifying runs (filter)',
                 'Check branch. Q-A-9: 535 rows with zero_run.',
                 [T.filter_op(ids, '26f/filter', 'zero_run', '[zero_run]')])
    s26 = T.aggregate_step(ids, '26', 'Q-A-9 check qualifying runs',
                           'Check branch. Q-A-9: 15 runs, 12 ports; counts add up to 535. Compare '
                           'with zero_runs_ge14_ref.csv (qualifies = True).', ['port_id', 'run_key'],
                           [('date', 'COUNT', None)])
    s27, low = one_calc('27', 'Q-A-9 low_confidence',
                        'Q-A-9: low_confidence True 11,406 (11,233 region or day rule + 173 run days). '
                        'Rows stay (D-06a).', 'low_confidence', '[lc_region] OR [lc_day] OR [zero_run]')
    s28, _ = one_calc('28', 'Q-A-11 year group', 'Q-A-11 B: 9 values (2019 to 2025, 2026, 2026b).',
                      'yr_grp', 'IF YEAR([date]) = 2026 AND [date] >= MAKEDATE(2026,2,28) '
                      'THEN "2026b" ELSE STR(YEAR([date])) END')
    s29, _ = one_calc('29', 'Q-A-10 median', 'Q-A-10: median portcalls per port and year group. '
                      'Confirm MEDIAN of an even count = mean of the two middle values (Q-A-16).',
                      'med_calls', '{FIXED [port_id], [yr_grp] : MEDIAN([portcalls])}')
    s30, _ = one_calc('30', 'Q-A-10 deviation', 'Q-A-10: absolute deviation from the median.',
                      'dev_calls', 'ABS([portcalls] - [med_calls])')
    s31 = clean('31', 'Q-A-10 MAD and mean deviation',
                'Q-A-10: MAD and mean absolute deviation per port and year group.',
                [calc('31/mad', 'mad_calls', '{FIXED [port_id], [yr_grp] : MEDIAN([dev_calls])}'),
                 calc('31/mean', 'meanad_calls', '{FIXED [port_id], [yr_grp] : AVG([dev_calls])}')])
    s32 = T.aggregate_step(ids, '32', 'Q-A-10 check MAD groups',
                           'Check branch. 630 groups (70 x 9); mad_calls = 0 in 35 groups, 1 of them '
                           'also meanad_calls = 0.', ['port_id', 'yr_grp', 'mad_calls', 'meanad_calls'])
    s33, _ = one_calc('33', 'Q-A-10 robust z',
                      'Q-A-10 B: robust z; MAD = 0 falls back to 1.253314 x mean deviation.', 'z_calls',
                      'IF [mad_calls] > 0 THEN ([portcalls] - [med_calls]) / (1.4826 * [mad_calls]) '
                      'ELSEIF [meanad_calls] > 0 THEN ([portcalls] - [med_calls]) / '
                      '(1.253314 * [meanad_calls]) END')
    s34, flag = one_calc('34', 'R-A7 outlier_flag',
                         'R-A7: |z| > 4, values kept. True 964 (700 in 2019-2025, 37 in 2026 before '
                         '28 Feb, 227 from 28 Feb 2026).', 'outlier_flag',
                         'IFNULL(ABS([z_calls]) > 4, FALSE)')
    helpers = ['year', 'month', 'day', 'ObjectId', 'row_n', 'cum_calls', 'cum_prev1', 'cum_prev31',
               'cum_prev91', 'sum30_prior', 'sum90_prior', 'n90', 'active_at_row', 'start_active',
               'is_zero', 'rn_zero', 'run_key', 'run_len', 'run_start_row', 'run_active', 'yr_grp',
               'med_calls', 'dev_calls', 'mad_calls', 'meanad_calls', 'z_calls']
    s35 = clean('35', 'Output fields', 'Helper and unused fields removed. 34 fields, 202,160 rows.',
                [T.remove_columns(ids, '35/remove', 'Remove helper fields', helpers)])

    # fields reaching the outputs must be the sheet's 34
    fields = set(RAW_FIELDS) | set(DIM_FIELDS)
    fields = (fields - {'portname', 'portname_raw', 'lat', 'lon', 'inside_hormuz', 'control_group',
                        'label_note', 'portid'}) | {'port_id'}
    calcs = ['lc_region', 'row_n', 'cum_calls', 'cum_prev1', 'cum_prev31', 'sum30_prior', 'lc_day',
             'is_zero', 'rn_zero', 'run_key', 'run_len', 'run_start_row', 'cum_prev91', 'sum90_prior',
             'n90', 'active_at_row', 'start_active', 'run_active', 'zero_run', 'low_confidence',
             'yr_grp', 'med_calls', 'dev_calls', 'mad_calls', 'meanad_calls', 'z_calls',
             'outlier_flag']
    left = (fields | set(calcs)) - set(helpers)
    if left != set(OUTPUT_FIELDS):
        sys.exit(f'output fields differ: {sorted(left ^ set(OUTPUT_FIELDS))}')

    main_line = [s4, s5, s6, s10, s11, s12, s13, s14, s15, s16, s17, s18a, s18b, s19a, s19b, s22,
                 s23, s24, s25, s27, s28, s29, s30, s31, s33, s34, s35]
    checks = [s7, s8, s9, s20, s21, s26f, s26, s32]
    x = {s['id']: i + 1 for i, s in enumerate(main_line)}
    pos = {raw['id']: (0, 0), dim['id']: (x[s10['id']] - 2, 2), s3['id']: (x[s10['id']] - 1, 2)}
    pos.update({s['id']: (x[s['id']], 0) for s in main_line})
    pos.update({s7['id']: (x[s6['id']] + 1, 3), s8['id']: (x[s6['id']] + 1, 4),
                s9['id']: (x[s6['id']] + 1, 5)})
    pos.update({s20['id']: (x[s19b['id']] + 1, 2), s21['id']: (x[s19b['id']] + 2, 2),
                s26f['id']: (x[s25['id']] + 1, 2), s26['id']: (x[s25['id']] + 2, 2),
                s32['id']: (x[s31['id']] + 1, 2)})
    pos[out_csv['id']] = (len(main_line) + 1, 0)
    pos[out_hyp['id']] = (len(main_line) + 1, 1)
    sk.add([s3, *main_line, *checks], pos)

    # ---- links ----
    sk.wire(raw, [s4])
    sk.wire(dim, [s3])
    for a, b in zip(main_line, main_line[1:]):
        a['nextNodes'] = T.to(b)
    s6['nextNodes'] = T.to(s10, ns='Left') + T.to(s7, s8, s9)
    s3['nextNodes'] = T.to(s10, ns='Right')
    s19b['nextNodes'] = T.to(s22, s20)
    s20['nextNodes'] = T.to(s21)
    s25['nextNodes'] = T.to(s27, s26f)
    s26f['nextNodes'] = T.to(s26)
    s31['nextNodes'] = T.to(s33, s32)
    s35['nextNodes'] = T.to(out_csv, out_hyp)

    # ---- column order of the sheet (profile order; to confirm on screen) ----
    # port_id takes portid's place. The kept dim_port fields are moved by their Input ordinals:
    # port_name_std after port_id, zone / dist_hormuz_km / context_only after export, then the flags.
    ords = sk.display['fieldOrder']['fieldOrdinals']
    sk.carry_ordinal(raw['id'], 'portid', r_id['id'], 'port_id')
    base_pid, base_exp = ords[f"{raw['id']}-portid"], ords[f"{raw['id']}-export"]
    ords[f"{dim['id']}-port_name_std"] = base_pid + 50
    for i, f in enumerate(['zone', 'dist_hormuz_km', 'context_only'], start=1):
        ords[f"{dim['id']}-{f}"] = base_exp + i * 10
    for i, n in enumerate([lc_region, lc_day, zero_run, low, flag], start=4):
        ords[f"{n['id']}-{n['columnName']}"] = base_exp + i * 10
    sk.display['fieldOrder']['minOrdinal'] = min(ords.values())
    sk.display['fieldOrder']['maxOrdinal'] = max(ords.values())

    sk.add_features(['node.v2018_2_3.SuperJoin', 'node.v2018_2_3.SuperAggregate'])
    size = sk.write(OUT)
    print(f'wrote {OUT} ({size} bytes): {1 + len(main_line) + len(checks)} steps inserted; '
          'skeleton nodes unchanged')


if __name__ == '__main__':
    main()
