"""P03 · Write prep/flow_events.tfl from prep/build_sheet_events.md.

Method: prep/tfl_format_notes.md §7. Skeleton prep/skeleton_events.tfl (saved by Prep;
read-only): Inputs crisis_phase.csv, events_final.csv, dim_date.csv; Outputs
crisis_phase_typed.csv/.hyper and events_typed.csv/.hyper. Kept as Prep wrote them.

  crisis_phase -> P2 -> P3 -> P4 -> Outputs crisis_phase_typed (CSV, Hyper)
                                  -> K1 key -> K3 join (Left) ... W2 join (Right)
  dim_date     -> K2 key -> K3 join (Right) -> K4 filter -> K5 per day -> K6 verdict
                                                         -> K7 days per phase
  events_final -> V2 -> Outputs events_typed (CSV, Hyper)
                     -> V3 range check
                     -> W1 key -> W2 join (Left) -> W3 filter -> W4 calc -> W4 aggregate
Output: prep/flow_events.tfl. Nothing is written to data/. Re-runnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

SKELETON = T.ROOT / 'prep' / 'skeleton_events.tfl'
OUT = T.ROOT / 'prep' / 'flow_events.tfl'


def main():
    sk = T.Skeleton(SKELETON)
    ids = T.Ids('flow_events')

    in_phase = sk.input_by_file('crisis_phase.csv')
    in_events = sk.input_by_file('events_final.csv')
    in_date = sk.input_by_file('dim_date.csv')
    o_phase_csv = sk.output_by_file('crisis_phase_typed.csv')
    o_phase_hyp = sk.output_by_file('crisis_phase_typed.hyper')
    o_ev_csv = sk.output_by_file('events_typed.csv')
    o_ev_hyp = sk.output_by_file('events_typed.hyper')

    def ftypes(n):
        return {f['name']: f['type'] for f in n['fields']}
    tp, te, td = ftypes(in_phase), ftypes(in_events), ftypes(in_date)
    if len(tp) != 6 or len(te) != 17 or 'date' not in td:
        sys.exit(f'skeleton field counts: crisis_phase {len(tp)} (6), events_final {len(te)} (17), '
                 f'dim_date has date: {"date" in td}')

    # ---- phases ----
    p2 = T.clean_step(ids, 'P2', 'R-E3 date types',
                      'R-E3: start_date and end_date as Date. Pre-war start_date stays NULL here. 5 rows.',
                      [T.change_type(ids, 'P2/start', 'start_date', 'date'),
                       T.change_type(ids, 'P2/end', 'end_date', 'date')])
    p3 = T.clean_step(ids, 'P3', 'Q-E-40 Pre-war start',
                      'Q-E-40 A: Pre-war start_date = 2019-01-01; other four unchanged. 5 rows.',
                      [T.add_column(ids, 'P3/calc', 'start_date_filled',
                                    'IIF(ISNULL([start_date]) AND [phase] = "Pre-war", '
                                    '#2019-01-01#, [start_date])'),
                       T.remove_columns(ids, 'P3/remove', 'Remove start_date', ['start_date']),
                       T.rename_column(ids, 'P3/rename', 'start_date_filled', 'start_date')])
    p4 = T.clean_step(ids, 'P4', 'R-E3 days',
                      'R-E3: days = end - start + 1. Expect 2615 / 44 / 66 / 27 / 136. 5 rows.',
                      [T.add_column(ids, 'P4/calc', 'days_calc',
                                    "DATEDIFF('day', [start_date], [end_date]) + 1"),
                       T.remove_columns(ids, 'P4/remove', 'Remove days', ['days']),
                       T.rename_column(ids, 'P4/rename', 'days_calc', 'days')])

    # ---- coverage check ----
    k1 = T.clean_step(ids, 'K1', 'R-E3 key phases', 'Check branch. Key one = 1. 5 rows.',
                      [T.add_column(ids, 'K1/one', 'one', '1')])
    k2 = T.clean_step(ids, 'K2', 'R-E3 input dim_date',
                      'Check branch. Key one = 1 on dim_date. Expect 2,888 rows, 2019-01-01 to 2026-11-27.',
                      [T.add_column(ids, 'K2/one', 'one', '1')])
    k3 = T.join_step(ids, 'K3', 'R-E3 cross join',
                     'Check branch. Inner join one = one (phases x days). Expect 14,440 rows.',
                     [('one', 'one')])
    k4 = T.clean_step(ids, 'K4', 'R-E3 date in phase',
                      'Check branch. Keep days inside their phase. Expect 2,888 rows.',
                      [T.filter_op(ids, 'K4/filter', 'Date in phase',
                                   '[date] >= [start_date] AND [date] <= [end_date]')])
    k5 = T.aggregate_step(ids, 'K5', 'R-E3 phases per day',
                          'Check branch. Group by date; COUNT phase as n_phases. Every row 1; 2,888 rows.',
                          ['date'], [('phase', 'COUNT', 'n_phases')])
    k6 = T.aggregate_step(ids, 'K6', 'R-E3 verdict',
                          'Check branch. Group by n_phases; COUNT date. Expect 1 row: n_phases 1, 2,888.',
                          ['n_phases'], [('date', 'COUNT', None)])
    k7 = T.aggregate_step(ids, 'K7', 'R-E3 days per phase',
                          'Check branch. Group by phase; COUNT date. Expect Pre-war 2615, Shock 44, '
                          'Blockade 66, MoU window 27, Renewed conflict 136.',
                          ['phase'], [('date', 'COUNT', None)])

    # ---- events ----
    v2 = T.clean_step(ids, 'V2', 'R-E3 event_date',
                      'R-E3: event_date as Date; other fields String (date_alternative is free text). '
                      'No NULL. 17 rows.',
                      [T.change_type(ids, 'V2/type', 'event_date', 'date')])
    v3 = T.clean_step(ids, 'V3', 'R-E3 check date range',
                      'Check branch. Events outside 2019-01-01 to 2026-11-27. Expect 0 rows.',
                      [T.filter_op(ids, 'V3/filter', 'Outside window',
                                   '[event_date] < #2019-01-01# OR [event_date] > #2026-11-27#')])
    w1 = T.clean_step(ids, 'W1', 'R-E3 key events', 'Check branch. Key one = 1. 17 rows.',
                      [T.add_column(ids, 'W1/one', 'one', '1')])
    w2 = T.join_step(ids, 'W2', 'R-E3 events x phases',
                     'Check branch. Inner join one = one (events x phases). Expect 85 rows.',
                     [('one', 'one')])
    w3 = T.clean_step(ids, 'W3', 'R-E3 event in phase',
                      'Check branch. Keep the phase that contains the event date. Expect 17 rows.',
                      [T.filter_op(ids, 'W3/filter', 'Event in phase',
                                   '[event_date] >= [start_date] AND [event_date] <= [end_date]')])
    w4a = T.clean_step(ids, 'W4a', 'R-E3 phase agrees (calc)',
                       'Check branch. phase_ok = crisis_phase equals the phase found by date.',
                       [T.add_column(ids, 'W4a/ok', 'phase_ok', '[crisis_phase] = [phase]')])
    w4 = T.aggregate_step(ids, 'W4', 'R-E3 phase agrees',
                          'Check branch. Group by phase_ok; COUNT event_id. Expect 1 row: true, 17.',
                          ['phase_ok'], [('event_id', 'COUNT', None)])

    new = [p2, p3, p4, k1, k2, k3, k4, k5, k6, k7, v2, v3, w1, w2, w3, w4a, w4]
    pos = {
        in_phase['id']: (0, 0), p2['id']: (1, 0), p3['id']: (2, 0), p4['id']: (3, 0),
        o_phase_csv['id']: (4, 0), o_phase_hyp['id']: (4, 1),
        k1['id']: (4, 2), in_date['id']: (3, 3), k2['id']: (4, 3), k3['id']: (5, 2),
        k4['id']: (6, 2), k5['id']: (7, 2), k6['id']: (8, 2), k7['id']: (7, 3),
        in_events['id']: (0, 5), v2['id']: (1, 5), o_ev_csv['id']: (2, 5), o_ev_hyp['id']: (2, 6),
        v3['id']: (2, 7), w1['id']: (4, 5), w2['id']: (5, 5), w3['id']: (6, 5),
        w4a['id']: (7, 5), w4['id']: (8, 5),
    }
    sk.add(new, pos)

    sk.wire(in_phase, [p2])
    p2['nextNodes'] = T.to(p3)
    p3['nextNodes'] = T.to(p4)
    p4['nextNodes'] = T.to(o_phase_csv, o_phase_hyp, k1)
    k1['nextNodes'] = T.to(k3, ns='Left') + T.to(w2, ns='Right')
    sk.wire(in_date, [k2])
    k2['nextNodes'] = T.to(k3, ns='Right')
    k3['nextNodes'] = T.to(k4)
    k4['nextNodes'] = T.to(k5, k7)
    k5['nextNodes'] = T.to(k6)

    sk.wire(in_events, [v2])
    v2['nextNodes'] = T.to(o_ev_csv, o_ev_hyp, v3, w1)
    w1['nextNodes'] = T.to(w2, ns='Left')
    w2['nextNodes'] = T.to(w3)
    w3['nextNodes'] = T.to(w4a)
    w4a['nextNodes'] = T.to(w4)

    sk.add_features(['node.v2018_2_3.SuperJoin', 'node.v2018_2_3.SuperAggregate'])
    size = sk.write(OUT)
    print(f'wrote {OUT} ({size} bytes): {len(new)} steps inserted; skeleton nodes unchanged')


if __name__ == '__main__':
    main()
