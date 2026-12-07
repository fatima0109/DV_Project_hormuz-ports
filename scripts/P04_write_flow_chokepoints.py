"""P04 · Write prep/flow_chokepoints.tfl from prep/build_sheet_chokepoints.md (steps 1-16).

Method: prep/tfl_format_notes.md §7. Skeleton prep/skeleton_chokepoints.tfl (saved by Prep;
read-only): Input chokepoints_daily_raw.csv, Outputs chokepoints_clean.csv / .hyper. Kept as
Prep wrote them.

  Input -> 2 -> 3 -> 4 -> 8 -> 9 -> 10 -> 11 -> 12 -> 13 -> 14 -> 15 -> Outputs
                     4 -> 5 (check), 6 (check), 7 (check)
Output: prep/flow_chokepoints.tfl. Nothing is written to data/. Re-runnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

SKELETON = T.ROOT / 'prep' / 'skeleton_chokepoints.tfl'
OUT = T.ROOT / 'prep' / 'flow_chokepoints.tfl'

NUMERIC = ['n_container', 'n_dry_bulk', 'n_general_cargo', 'n_roro', 'n_tanker', 'n_cargo',
           'n_total', 'capacity_container', 'capacity_dry_bulk', 'capacity_general_cargo',
           'capacity_roro', 'capacity_tanker', 'capacity_cargo', 'capacity']


def main():
    sk = T.Skeleton(SKELETON)
    ids = T.Ids('flow_chokepoints')
    inp = sk.input_by_file('chokepoints_daily_raw.csv')
    out_csv = sk.output_by_file('chokepoints_clean.csv')
    out_hyp = sk.output_by_file('chokepoints_clean.hyper')
    have = {f['name'] for f in inp['fields']}
    need = {'date', 'year', 'month', 'day', 'portid', 'portname', 'ObjectId', *NUMERIC}
    if have != need:
        sys.exit(f'skeleton fields differ from the build sheet: {sorted(have ^ need)}')

    s2 = T.clean_step(ids, '2', 'R-K1 date', 'R-K1: date as Date. 0 null dates. 11,560 rows.',
                      [T.change_type(ids, '2/date', 'date', 'date')])
    s3 = T.clean_step(ids, '3', 'R-K2 types',
                      'R-K2 A: 14 count and capacity fields as whole number. 11,560 rows.',
                      [T.change_type(ids, '3/' + c, c, 'integer') for c in NUMERIC])
    s4 = T.clean_step(ids, '4', 'R-K10 cut after freeze',
                      'R-K10 / D-09: keep 2019-01-01 to 2026-11-27; removes 8 rows. Expect 11,552 rows.',
                      [T.filter_op(ids, '4/filter', 'Freeze cut',
                                   '[date] >= MAKEDATE(2019,1,1) AND [date] <= MAKEDATE(2026,11,27)')])
    s5 = T.aggregate_step(ids, '5', 'R-K6 check duplicates',
                          'Check branch. R-K6: COUNT n_total by portid, date. 11,552 groups, every count 1.',
                          ['portid', 'date'], [('n_total', 'COUNT', None)])
    s6 = T.clean_step(
        ids, '6', 'R-K4 check totals',
        'Check branch. R-K4: n_bad True 0; cap_diff True 11,112 (capacity kept as reported, Q-A-3).',
        [T.add_column(ids, '6/n_sum', 'n_sum',
                      '[n_container]+[n_dry_bulk]+[n_general_cargo]+[n_roro]+[n_tanker]'),
         T.add_column(ids, '6/n_bad', 'n_bad', '[n_sum] <> [n_total]'),
         T.add_column(ids, '6/cap_sum', 'cap_sum',
                      '[capacity_container]+[capacity_dry_bulk]+[capacity_general_cargo]'
                      '+[capacity_roro]+[capacity_tanker]'),
         T.add_column(ids, '6/cap_diff', 'cap_diff', '[cap_sum] <> [capacity]')])
    s7 = T.clean_step(ids, '7', 'R-K5 check negatives', 'Check branch. R-K5: bad_value True 0.',
                      [T.add_column(ids, '7/bad', 'bad_value',
                                    '[n_total] < 0 OR [capacity] < 0 OR [n_tanker] < 0 '
                                    'OR [capacity_tanker] < 0')])

    low = T.add_column(ids, '8/low', 'low_confidence',
                       '[portid] = "chokepoint6" AND [date] >= MAKEDATE(2026,2,28)')
    s8 = T.clean_step(ids, '8', 'R-K8 Hormuz low_confidence',
                      'R-K8 / Q-A-2: Hormuz days from 2026-02-28. low_confidence True 273.', [low])
    s9 = T.clean_step(ids, '9', 'Q-A-11 year group',
                      'Q-A-11 B: 2026 split at 28 Feb. 9 values; 36 chokepoint-year groups.',
                      [T.add_column(ids, '9/yr', 'yr_grp',
                                    'IF YEAR([date]) = 2026 AND [date] >= MAKEDATE(2026,2,28) '
                                    'THEN "2026b" ELSE STR(YEAR([date])) END')])
    s10 = T.clean_step(ids, '10', 'R-K7 median', 'R-K7: median n_total per chokepoint and year group.',
                       [T.add_column(ids, '10/med', 'med_n',
                                     '{FIXED [portid], [yr_grp] : MEDIAN([n_total])}')])
    s11 = T.clean_step(ids, '11', 'R-K7 deviation', 'R-K7: absolute deviation from the median.',
                       [T.add_column(ids, '11/dev', 'dev_n', 'ABS([n_total] - [med_n])')])
    s12 = T.clean_step(ids, '12', 'R-K7 MAD', 'R-K7: median absolute deviation. No group has MAD 0.',
                       [T.add_column(ids, '12/mad', 'mad_n',
                                     '{FIXED [portid], [yr_grp] : MEDIAN([dev_n])}')])
    s13 = T.clean_step(ids, '13', 'R-K7 robust z', 'R-K7: robust z score.',
                       [T.add_column(ids, '13/z', 'z_n',
                                     'IF [mad_n] > 0 THEN ([n_total] - [med_n]) / (1.4826 * [mad_n]) END')])
    flag = T.add_column(ids, '14/flag', 'outlier_flag', 'IFNULL(ABS([z_n]) > 4, FALSE)')
    s14 = T.clean_step(ids, '14', 'R-K7 outlier_flag',
                       'R-K7: |z| > 4, values kept. True 58 (31 in 2019-2025, 1 in 2026 before '
                       '28 Feb, 26 from 28 Feb 2026).', [flag])
    r_id = T.rename_column(ids, '15/id', 'portid', 'choke_id')
    r_name = T.rename_column(ids, '15/name', 'portname', 'choke_name')
    s15 = T.clean_step(
        ids, '15', 'Output fields',
        'Rename portid, portname to choke_id, choke_name; remove helper fields. 19 fields, 11,552 rows.',
        [r_id, r_name,
         T.remove_columns(ids, '15/remove', 'Remove helper fields',
                          ['year', 'month', 'day', 'ObjectId', 'yr_grp', 'med_n', 'dev_n',
                           'mad_n', 'z_n'])])

    main_line = [s2, s3, s4, s8, s9, s10, s11, s12, s13, s14, s15]
    checks = [s5, s6, s7]
    pos = {inp['id']: (0, 0)}
    pos.update({s['id']: (i + 1, 0) for i, s in enumerate(main_line)})
    pos.update({s['id']: (4, i + 2) for i, s in enumerate(checks)})
    pos[out_csv['id']] = (len(main_line) + 1, 0)
    pos[out_hyp['id']] = (len(main_line) + 1, 1)
    sk.add(main_line + checks, pos)

    sk.wire(inp, [s2])
    for a, b in zip(main_line, main_line[1:]):
        a['nextNodes'] = T.to(b)
    s4['nextNodes'] = T.to(s8, s5, s6, s7)
    s15['nextNodes'] = T.to(out_csv, out_hyp)

    # Column order of the build sheet: renamed fields take the old positions, the two flags
    # follow capacity.
    sk.carry_ordinal(inp['id'], 'portid', r_id['id'], 'choke_id')
    sk.carry_ordinal(inp['id'], 'portname', r_name['id'], 'choke_name')
    sk.order_fields(inp['id'], 'capacity', [low, flag])

    sk.add_features(['node.v2018_2_3.SuperAggregate'])
    size = sk.write(OUT)
    print(f'wrote {OUT} ({size} bytes); skeleton nodes unchanged')


if __name__ == '__main__':
    main()
