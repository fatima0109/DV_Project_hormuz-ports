"""P05 · Write prep/flow_brent.tfl from prep/build_sheet_brent.md.

Daily output by Method 1 (Q-B-6 A: bounded join with <= and >=, steps B1-B11); monthly output
M1-M4; cross-check branch X2-X5.
Method: prep/tfl_format_notes.md §7. Skeleton prep/skeleton_brent.tfl (saved by Prep;
read-only): Inputs DCOILBRENTEU.csv, dim_date.csv, MCOILBRENTEU.csv; Outputs brent_filled and
brent_monthly (CSV, Hyper). Kept as Prep wrote them.
Output: prep/flow_brent.tfl. Nothing is written to data/. Re-runnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

SKELETON = T.ROOT / 'prep' / 'skeleton_brent.tfl'
OUT = T.ROOT / 'prep' / 'flow_brent.tfl'


def main():
    sk = T.Skeleton(SKELETON)
    ids = T.Ids('flow_brent')
    in_d = sk.input_by_file('DCOILBRENTEU.csv')
    in_cal = sk.input_by_file('dim_date.csv')
    in_m = sk.input_by_file('MCOILBRENTEU.csv')
    o_f_csv = sk.output_by_file('brent_filled.csv')
    o_f_hyp = sk.output_by_file('brent_filled.hyper')
    o_m_csv = sk.output_by_file('brent_monthly.csv')
    o_m_hyp = sk.output_by_file('brent_monthly.hyper')

    types = {n['name']: {f['name']: f['type'] for f in n['fields']} for n in (in_d, in_cal, in_m)}
    if types[in_d['name']].get('DCOILBRENTEU') != 'real':
        sys.exit('B0a: DCOILBRENTEU is not read as a number: stop (build sheet).')
    if types[in_cal['name']].get('date') != 'date':
        sys.exit('B0b: dim_date.date is not typed Date')

    # ---- daily, Method 1 ----
    price = T.add_column(ids, 'B1/price', 'brent_usd', 'FLOAT([DCOILBRENTEU])')
    b1 = T.clean_step(ids, 'B1', 'R-B1 to number',
                      'R-B1: price as number, blank = NULL. brent_usd NULL count 1,173. 10,315 rows.',
                      [price])
    b2 = T.clean_step(ids, 'B2', 'R-B1b drop null prices',
                      'R-B1b: drop NULL prices before the join; 1,173 removed. 9,142 rows.',
                      [T.filter_op(ids, 'B2/filter', 'Drop NULL prices', 'NOT ISNULL([brent_usd])')])
    b3 = T.clean_step(ids, 'B3', 'R-B2 date',
                      'R-B2: price date. No 2019 filter here (R-B4). Range 1987-05-20 to 2026-12-01. '
                      '9,142 rows.',
                      [T.add_column(ids, 'B3/date', 'brent_date', 'DATE([observation_date])'),
                       T.remove_columns(ids, 'B3/remove', 'Remove raw fields',
                                        ['observation_date', 'DCOILBRENTEU'])])
    b4 = T.clean_step(ids, 'B4', 'R-B3 helper lower bound',
                      'R-B3: lower bound K = 7 days, as Date. First row 2019-01-01 / 2018-12-25. '
                      '2,888 rows.',
                      # DATEADD returns a date-time; the join clause needs Date on both sides.
                      [T.add_column(ids, 'B4/lb', 'date_lb', "DATE(DATEADD('day', -7, [date]))")])
    b5 = T.join_step(ids, 'B5', 'R-B3 bounded join',
                     'R-B3: left join, brent_date <= date and brent_date >= date_lb. Expect 16,030 rows.',
                     [('date', '>=', 'brent_date'), ('date_lb', '<=', 'brent_date')], 'left')
    b6 = T.aggregate_step(ids, 'B6', 'R-B3 last trading day',
                          'R-B3: latest price date per day. Expect 2,888 rows.',
                          ['date'], [('brent_date', 'MAX', 'last_trading_date')])
    b7 = T.join_step(ids, 'B7', 'R-B3 get price',
                     'R-B3: left join last_trading_date = brent_date. 2,888 rows, no NULL price; '
                     'first row 2019-01-01, 2018-12-28, 50.57.',
                     [('last_trading_date', 'brent_date')], 'left')
    imputed = T.add_column(ids, 'B8/imputed', 'brent_imputed', '[date] <> [last_trading_date]')
    b8 = T.clean_step(ids, 'B8', 'R-B3 flag + Q-B-5 columns',
                      'R-B3 / Q-B-5 B: date, brent_usd, brent_imputed, last_trading_date. '
                      'brent_imputed True 882, False 2,006. 2,888 rows.',
                      [T.remove_columns(ids, 'B8/remove', 'Remove brent_date', ['brent_date']),
                       imputed])
    b9 = T.clean_step(ids, 'B9', 'R-B4 window',
                      'R-B4: window guard; 0 rows removed. 2,888 rows.',
                      [T.filter_op(ids, 'B9/filter', 'Window guard',
                                   '[date] >= #2019-01-01# AND [date] <= #2026-11-27#')])
    b10a = T.clean_step(ids, 'B10a', 'R-B3 check (calc)', 'Check branch. Key and 1/0 fields.',
                        [T.add_column(ids, 'B10a/grp', 'grp1', '1'),
                         T.add_column(ids, 'B10a/null', 'null_price', 'IIF(ISNULL([brent_usd]), 1, 0)'),
                         T.add_column(ids, 'B10a/imp', 'imp', 'IIF([brent_imputed], 1, 0)')])
    b10 = T.aggregate_step(ids, 'B10', 'R-B3 check',
                           'Check branch. Expect 1 row: n_days 2,888, null_price 0, imp 882.',
                           ['grp1'], [('date', 'COUNT', 'n_days'), ('null_price', 'SUM', None),
                                      ('imp', 'SUM', None)])

    # ---- monthly ----
    m1 = T.clean_step(ids, 'M1', 'R-B6 trading days only',
                      'R-B6 / Q-B-4 A: trading days only. Expect 2,006 rows.',
                      [T.filter_op(ids, 'M1/filter', 'Trading days', 'NOT [brent_imputed]')])
    m2 = T.clean_step(ids, 'M2', 'R-B6 month key',
                      'R-B6: month key, 2019-01-01 to 2026-11-01. 2,006 rows.',
                      [T.add_column(ids, 'M2/month', 'month_start',
                                    'MAKEDATE(YEAR([date]), MONTH([date]), 1)')])
    m3 = T.aggregate_step(ids, 'M3', 'R-B6 monthly average',
                          'R-B6: 95 rows. Jan 2019 59.4095 (22 days); Oct 2026 123.927; '
                          'Nov 2026 20 trading days.',
                          ['month_start'], [('brent_usd', 'AVG', 'brent_usd_avg'),
                                            ('date', 'COUNT', 'n_trading_days')])

    # ---- cross-check ----
    x2 = T.clean_step(ids, 'X2', 'R-B6 monthly types',
                      'Check branch. MCOILBRENTEU month and value only. 475 rows.',
                      [T.add_column(ids, 'X2/month', 'month_start', 'DATE([observation_date])'),
                       T.add_column(ids, 'X2/mc', 'mc', 'FLOAT([MCOILBRENTEU])'),
                       T.remove_columns(ids, 'X2/remove', 'Remove raw fields',
                                        ['observation_date', 'MCOILBRENTEU'])])
    x3 = T.join_step(ids, 'X3', 'R-B6 join to monthly',
                     'Check branch. Inner join on month_start. Expect 95 rows.',
                     [('month_start', 'month_start')])
    x4 = T.clean_step(ids, 'X4', 'R-B6 within rounding',
                      'Check branch. Difference within 0.00501. 95 rows.',
                      [T.add_column(ids, 'X4/within', 'within',
                                    '([brent_usd_avg] - [mc]) <= 0.00501 AND '
                                    '([mc] - [brent_usd_avg]) <= 0.00501')])
    x5 = T.aggregate_step(ids, 'X5', 'R-B6 verdict',
                          'Check branch. Expect True 93, False 2 (Dec 2019, Nov 2026).',
                          ['within'], [('month_start', 'COUNT', None)])

    new = [b1, b2, b3, b4, b5, b6, b7, b8, b9, b10a, b10, m1, m2, m3, x2, x3, x4, x5]
    pos = {
        in_d['id']: (0, 0), b1['id']: (1, 0), b2['id']: (2, 0), b3['id']: (3, 0),
        in_cal['id']: (2, 2), b4['id']: (3, 2),
        b5['id']: (4, 1), b6['id']: (5, 1), b7['id']: (6, 1), b8['id']: (7, 1), b9['id']: (8, 1),
        o_f_csv['id']: (9, 0), o_f_hyp['id']: (9, 1), b10a['id']: (9, 2), b10['id']: (10, 2),
        m1['id']: (9, 3), m2['id']: (10, 3), m3['id']: (11, 3),
        o_m_csv['id']: (12, 3), o_m_hyp['id']: (12, 4),
        in_m['id']: (10, 5), x2['id']: (11, 5), x3['id']: (12, 5), x4['id']: (13, 5),
        x5['id']: (14, 5),
    }
    sk.add(new, pos)

    sk.wire(in_d, [b1])
    b1['nextNodes'] = T.to(b2)
    b2['nextNodes'] = T.to(b3)
    b3['nextNodes'] = T.to(b5, b7, ns='Right')
    sk.wire(in_cal, [b4])
    b4['nextNodes'] = T.to(b5, ns='Left')
    b5['nextNodes'] = T.to(b6)
    b6['nextNodes'] = T.to(b7, ns='Left')
    b7['nextNodes'] = T.to(b8)
    b8['nextNodes'] = T.to(b9)
    b9['nextNodes'] = T.to(o_f_csv, o_f_hyp, b10a, m1)
    b10a['nextNodes'] = T.to(b10)
    m1['nextNodes'] = T.to(m2)
    m2['nextNodes'] = T.to(m3)
    m3['nextNodes'] = T.to(o_m_csv, o_m_hyp) + T.to(x3, ns='Left')
    sk.wire(in_m, [x2])
    x2['nextNodes'] = T.to(x3, ns='Right')
    x3['nextNodes'] = T.to(x4)
    x4['nextNodes'] = T.to(x5)

    # date, then brent_usd and brent_imputed (the order of the aggregated field is Prep's).
    sk.order_fields(in_cal['id'], 'date', [price, imputed])

    sk.add_features(['node.v2018_2_3.SuperJoin', 'node.v2018_2_3.SuperAggregate'])
    size = sk.write(OUT)
    print(f'wrote {OUT} ({size} bytes); Method 1; skeleton nodes unchanged')


if __name__ == '__main__':
    main()
