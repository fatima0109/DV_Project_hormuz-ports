"""P02 · Write prep/flow_dim_port.tfl from prep/build_sheet_dim_port.md.

Method: prep/tfl_format_notes.md §7. Skeleton prep/skeleton_dim_port.tfl (saved by Prep;
read-only): Input dim_port.csv, Outputs dim_port_typed.csv / dim_port_typed.hyper. Kept as Prep
wrote them; steps inserted and links rewired:
  Input -> R-E2 types -> Outputs (CSV, Hyper)
                      -> R-E1 check Gwadar note                         (check branch)
                      -> R-E2 check completeness (key) -> aggregate     (check branch)
                      -> R-E2 check flags (calc) -> aggregate           (check branch)
Output: prep/flow_dim_port.tfl. Nothing is written to data/. Re-runnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

SKELETON = T.ROOT / 'prep' / 'skeleton_dim_port.tfl'
OUT = T.ROOT / 'prep' / 'flow_dim_port.tfl'
GWADAR_NOTE = 'Context only: below 1 call/day in 2024; raw counts only (Q-E-23)'


def main():
    sk = T.Skeleton(SKELETON)
    ids = T.Ids('flow_dim_port')

    inp = sk.input_by_file('dim_port.csv')
    out_csv = sk.output_by_file('dim_port_typed.csv')
    out_hyper = sk.output_by_file('dim_port_typed.hyper')
    types = {f['name']: f['type'] for f in inp['fields']}
    if len(types) != 13:
        sys.exit(f'skeleton input has {len(types)} fields, build sheet says 13')
    bools = ['inside_hormuz', 'control_group', 'context_only']
    not_bool = [b for b in bools if types.get(b) != 'boolean']
    if not_bool:
        # Build-sheet fallback ([field] = "True") would be needed: not generated, ask first.
        sys.exit('skeleton reads these as non-Boolean, fallback needed: ' + ', '.join(not_bool))

    step2 = T.clean_step(
        ids, 's2', 'R-E2 types',
        'R-E2: lat, lon, dist_hormuz_km as Number (decimal); inside_hormuz, control_group, '
        'context_only Boolean (read as Boolean by the Input); other fields String. 70 rows.',
        [T.change_type(ids, 's2/' + c, c, 'real') for c in ('lat', 'lon', 'dist_hormuz_km')])

    step3 = T.clean_step(
        ids, 's3', 'R-E1 check Gwadar note',
        'Check branch (not in the output). R-E1: port431 label_note text. Expect 1 row, gwadar_ok True.',
        [T.filter_op(ids, 's3/filter', 'Keep port431', '[port_id] = "port431"'),
         T.add_column(ids, 's3/ok', 'gwadar_ok', f'[label_note] = "{GWADAR_NOTE}"')])

    count_fields = ['port_id', 'port_name_std', 'lat', 'lon', 'zone', 'inside_hormuz',
                    'control_group', 'context_only', 'dist_hormuz_km', 'label_note']
    step4a = T.clean_step(
        ids, 's4a', 'R-E2 check completeness (key)',
        'Check branch. Grouping key one = 1 for the completeness aggregate.',
        [T.add_column(ids, 's4a/one', 'one', '1')])
    step4 = T.aggregate_step(
        ids, 's4', 'R-E2 check completeness',
        'Check branch. R-E2: COUNT per field. Expect 70 for the first nine, 5 for label_note. 1 row.',
        ['one'], [(c, 'COUNT', None) for c in count_fields])

    step5a = T.clean_step(
        ids, 's5a', 'R-E2 check flags (calc)',
        'Check branch. 1/0 per Boolean flag and grouping key one = 1.',
        [T.add_column(ids, 's5a/inside', 'n_inside', 'IIF([inside_hormuz], 1, 0)'),
         T.add_column(ids, 's5a/control', 'n_control', 'IIF([control_group], 1, 0)'),
         T.add_column(ids, 's5a/context', 'n_context', 'IIF([context_only], 1, 0)'),
         T.add_column(ids, 's5a/one', 'one', '1')])
    step5 = T.aggregate_step(
        ids, 's5', 'R-E2 check flags',
        'Check branch. R-E2: SUM per flag. Expect n_inside 27, n_control 13, n_context 2. 1 row.',
        ['one'], [(c, 'SUM', None) for c in ('n_inside', 'n_control', 'n_context')])

    new = [step2, step3, step4a, step4, step5a, step5]
    pos = {inp['id']: (0, 0), step2['id']: (1, 0),
           out_csv['id']: (2, 0), out_hyper['id']: (2, 1),
           step3['id']: (2, 2),
           step4a['id']: (2, 3), step4['id']: (3, 3),
           step5a['id']: (2, 4), step5['id']: (3, 4)}
    sk.add(new, pos)
    sk.wire(inp, [step2])
    step2['nextNodes'] = [T.link(n['id']) for n in (out_csv, out_hyper, step3, step4a, step5a)]
    step4a['nextNodes'] = [T.link(step4['id'])]
    step5a['nextNodes'] = [T.link(step5['id'])]
    sk.add_features(['node.v2018_2_3.SuperAggregate'])
    size = sk.write(OUT)
    print(f'wrote {OUT} ({size} bytes): input "{inp["name"]}" -> R-E2 types -> outputs '
          f'"{out_csv["name"]}", "{out_hyper["name"]}" + 3 check branches; skeleton nodes unchanged')


if __name__ == '__main__':
    main()
