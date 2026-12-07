"""P01 · Write prep/flow_dim_date.tfl from prep/build_sheet_dim_date.md.

Method: prep/tfl_format_notes.md §7. The skeleton prep/skeleton_dim_date.tfl (saved by Prep;
read-only) holds the Input (ports_daily_raw.csv) and the two Outputs (dim_date.csv,
dim_date.hyper). They are kept as Prep wrote them; build-sheet steps 2-7 are inserted between
them and the links rewired.
Output: prep/flow_dim_date.tfl. Nothing is written to data/. Re-runnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

SKELETON = T.ROOT / 'prep' / 'skeleton_dim_date.tfl'
OUT = T.ROOT / 'prep' / 'flow_dim_date.tfl'


def main():
    sk = T.Skeleton(SKELETON)
    ids = T.Ids('flow_dim_date')

    inp = sk.input_by_file('ports_daily_raw.csv')
    out_csv = sk.output_by_file('dim_date.csv')
    out_hyper = sk.output_by_file('dim_date.hyper')
    if 'date' not in [f['name'] for f in inp['fields']]:
        sys.exit('skeleton input has no date field')

    steps = [
        T.clean_step(ids, 's2', 'R-A1 date',
                     'R-A1: date as Date type. Expected 202,160 rows, 0 null dates.',
                     [T.change_type(ids, 's2/type', 'date', 'date')]),
        T.aggregate_step(ids, 's3', 'dim_date distinct days',
                         'Group by date, no aggregated fields: one row per day. Expected 2,888 rows.',
                         ['date']),
        T.clean_step(ids, 's4', 'R-A10 window guard',
                     'R-A10 / D-09: keep 2019-01-01 to 2026-11-27. Guard: 0 rows removed. '
                     'Expected 2,888 rows.',
                     [T.filter_op(ids, 's4/filter', 'R-A10 window filter',
                                  '[date] >= MAKEDATE(2019,1,1) AND [date] <= MAKEDATE(2026,11,27)')]),
        T.clean_step(ids, 's5', 'dim_date check no gaps',
                     'Gap check: calendar_ok must be True on all 2,888 rows; '
                     'first_d 2019-01-01, last_d 2026-11-27, n_days 2,888.',
                     [T.add_column(ids, 's5/first', 'first_d', '{FIXED : MIN([date])}'),
                      T.add_column(ids, 's5/last', 'last_d', '{FIXED : MAX([date])}'),
                      T.add_column(ids, 's5/n', 'n_days', '{FIXED : COUNT([date])}'),
                      T.add_column(ids, 's5/ok', 'calendar_ok',
                                   "DATEDIFF('day', [first_d], [last_d]) + 1 = [n_days]")]),
        T.clean_step(ids, 's6', 'dim_date attributes',
                     'Calendar fields. Expected: is_weekend True = 824; year_month 95 values; '
                     'year 2019-2026.',
                     [T.add_column(ids, 's6/year', 'year', 'YEAR([date])'),
                      T.add_column(ids, 's6/month', 'month', 'MONTH([date])'),
                      T.add_column(ids, 's6/day', 'day', 'DAY([date])'),
                      T.add_column(ids, 's6/ym', 'year_month',
                                   'STR(YEAR([date])) + "-" + RIGHT("0" + STR(MONTH([date])), 2)'),
                      # DATETRUNC returns a date-time in Prep; DATE() keeps a plain date as in
                      # data/interim/A/p2_reference/dim_date_ref.csv (2019-01-01).
                      T.add_column(ids, 's6/ms', 'month_start', "DATE(DATETRUNC('month', [date]))"),
                      T.add_column(ids, 's6/wd', 'weekday_name', "DATENAME('weekday', [date])"),
                      T.add_column(ids, 's6/we', 'is_weekend',
                                   '[weekday_name] = "Saturday" OR [weekday_name] = "Sunday"')]),
        T.clean_step(ids, 's7', 'Output fields',
                     'Remove check fields first_d, last_d, n_days, calendar_ok. 8 fields: date, '
                     'year, month, day, year_month, month_start, weekday_name, is_weekend.',
                     [T.remove_columns(ids, 's7/remove', 'Remove check fields',
                                       ['first_d', 'last_d', 'n_days', 'calendar_ok'])]),
    ]

    pos = {inp['id']: (0, 0)}
    pos.update({s['id']: (i + 1, 0) for i, s in enumerate(steps)})
    pos[out_csv['id']] = (len(steps) + 1, 0)
    pos[out_hyper['id']] = (len(steps) + 1, 1)

    sk.splice(inp, steps, [out_csv, out_hyper], pos)
    # Build-sheet field order: date first (input field, ordinal from the skeleton), then the
    # step-6 fields in order. Check fields of step 5 go last (removed in step 7).
    calc = [n for s in (steps[4], steps[3]) for n in s['loomContainer']['nodes'].values()
            if n['nodeType'] == '.v1.AddColumn']
    sk.order_fields(inp['id'], 'date', calc)
    sk.add_features(['node.v2018_2_3.SuperAggregate'])
    size = sk.write(OUT)
    print(f'wrote {OUT} ({size} bytes): input "{inp["name"]}" -> {len(steps)} steps -> '
          f'outputs "{out_csv["name"]}", "{out_hyper["name"]}"; skeleton nodes unchanged')


if __name__ == '__main__':
    main()
