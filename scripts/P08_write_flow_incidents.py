"""P08 · Write prep/flow_incidents.tfl from prep/build_sheet_incidents.md (S01-S36, R1-R3, I1-I3).

Method: prep/tfl_format_notes.md §7; joins as §3.3 (inner / left, '==' clauses). Skeleton
prep/skeleton_incidents.tfl (saved by Prep; read-only): 11 Inputs (incidents_extracted_raw,
indicators_raw and nine lookup tables) and the Outputs incidents_clean, reconciliation_counts,
indicators_clean (CSV, Hyper). Kept as Prep wrote them; only their nextNodes are rewired.

How sheet steps map to Prep steps (same convention as P06):
- "Join + Clean" steps: the Join carries the sheet name; the Clean part follows as
  "<name> (clean)", or "<name> (fields)" when it only removes the duplicate join key "<key>-1".
- A key the sheet creates before a join (vessel_type_key, event_type_key, location_key) is a Clean
  step "<name> (key)" before the Join.
- Fields the sheet keeps / renames "in the Input step" of a lookup table are a Clean step
  "<table> fields" between that Input and the Join (the generator never changes an Input node).
- Fields removed are checked against a running field list, so a removal of a field that does not
  exist stops the script.
Output: prep/flow_incidents.tfl. Nothing is written to data/. Re-runnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

SKELETON = T.ROOT / 'prep' / 'skeleton_incidents.tfl'
OUT = T.ROOT / 'prep' / 'flow_incidents.tfl'

CELLS = ['date_raw', 'vessel_raw', 'vessel_type_raw', 'event_type_raw', 'location_raw', 'narrative_raw']
INC_FIELDS = ['update_no', 'source_pdf', 'page', 'row_in_table', *CELLS, 'table_no', 'table_type',
              'row_type', 'extraction_method', 'incident_date_check', 'after_freeze']
IND_FIELDS = ['update_no', 'date', 'indicator_text', 'value', 'indicator', 'after_freeze_update', 'found']
# lookup input -> (fields in the skeleton, fields the sheet keeps, renames)
LOOKUPS = {
    'event_type_fix.csv': (['row_id', 'event_type_restored', 'source'],
                           ['row_id', 'event_type_restored'], {}),
    'review_dates.csv': (['row_id', 'vessel', 'ukmto_ref', 'report_date', 'narrative_date_candidate',
                          'narrative_excerpt', 'decision', 'suggestion', 'reason', 'method'],
                         ['row_id', 'narrative_date_candidate', 'decision'], {}),
    'vessel_type_map.csv': (['vessel_type_key', 'vessel_type_as_extracted', 'vessel_type_cat', 'note',
                             'incident_rows'], ['vessel_type_key', 'vessel_type_cat'], {}),
    'portwatch_type_map.csv': (['vessel_type_cat', 'portwatch_type'],
                               ['vessel_type_cat', 'portwatch_type'], {}),
    'event_type_map.csv': (['event_type_key', 'event_type_as_extracted', 'event_type_cat', 'note',
                            'incident_rows'], ['event_type_key', 'event_type_cat'], {}),
    'location_zone_map.csv': (['location_key', 'location_as_extracted', 'incident_zone', 'zone_rule',
                               'incident_rows'], ['location_key', 'incident_zone', 'zone_rule'], {}),
    'review_zones.csv': (['row_id', 'location_raw', 'narrative_excerpt', 'zone', 'suggestion', 'reason',
                          'method'], ['row_id', 'zone'], {'zone': 'zone_review'}),
    'written_positions.csv': (['row_id', 'lat', 'lon', 'position_as_written', 'found_in', 'check'],
                              ['row_id', 'lat', 'lon'], {}),
    'zone_points.csv': (['incident_zone', 'zone_lat', 'zone_lon', 'source_of_point', 'reference', 'note',
                         'status'], ['incident_zone', 'zone_lat', 'zone_lon'], {}),
}
# S35: kept field -> output name
OUTPUT = [('row_id', None), ('update_no', None), ('source_pdf', None), ('page', None),
          ('row_in_table', None), ('table_no', None), ('ukmto_ref', None), ('ref_note', None),
          ('date_flat', 'date_cell_as_written'), ('report_date', None), ('incident_date', None),
          ('date_source', None), ('narrative_date_candidate', None), ('vessel_name', None),
          ('name_withheld', None), ('vessel_type_flat', 'vessel_type_raw'), ('vessel_type_cat', None),
          ('portwatch_type', None), ('event_type_src', 'event_type_raw'), ('event_type_cat', None),
          ('narrative_says_hit', None), ('location_flat', 'location_text'),
          ('incident_zone_final', 'incident_zone'), ('zone_source', None),
          ('narrative_flat', 'narrative_text'), ('k3_key', None), ('later_update_no', None),
          ('later_narrative', None), ('jmic_uncounted', None), ('lat_out', 'lat'), ('lon_out', 'lon'),
          ('coord_precision', None)]
REF_COLUMNS = ['row_id', 'update_no', 'source_pdf', 'page', 'row_in_table', 'table_no', 'ukmto_ref',
               'ref_note', 'date_cell_as_written', 'report_date', 'incident_date', 'date_source',
               'narrative_date_candidate', 'vessel_name', 'name_withheld', 'vessel_type_raw',
               'vessel_type_cat', 'portwatch_type', 'event_type_raw', 'event_type_cat',
               'narrative_says_hit', 'location_text', 'incident_zone', 'zone_source', 'narrative_text',
               'k3_key', 'later_update_no', 'later_narrative', 'jmic_uncounted', 'lat', 'lon',
               'coord_precision']


class Fields:
    """Running list of the fields after a step, to check every removal and rename."""

    def __init__(self, names):
        self.f = list(names)

    def copy(self):
        return Fields(self.f)

    def add(self, *names):
        for n in names:
            if n in self.f:
                sys.exit('field already exists: ' + n)
            self.f.append(n)

    def drop(self, names):
        missing = [n for n in names if n not in self.f]
        if missing:
            sys.exit(f'removing fields that do not exist: {missing}')
        self.f = [n for n in self.f if n not in names]
        return list(names)

    def rename(self, old, new):
        if old not in self.f or new in self.f:
            sys.exit(f'rename {old} -> {new} not possible')
        self.f[self.f.index(old)] = new

    def keep_only(self, names):
        return self.drop([n for n in self.f if n not in names])

    def join(self, right, right_keys_same=()):
        """Right fields whose name is already on the left get the suffix -1 (sheet S10)."""
        for n in right.f:
            new = n + '-1' if n in self.f else n
            if new in self.f:
                sys.exit('join name clash beyond -1: ' + new)
            self.f.append(new)


def main():
    sk = T.Skeleton(SKELETON)
    ids = T.Ids('flow_incidents')

    inc = sk.input_by_file('incidents_extracted_raw.csv')
    ind = sk.input_by_file('indicators_raw.csv')
    types = {f['name']: f['type'] for f in inc['fields']}
    if [f['name'] for f in inc['fields']] != INC_FIELDS:
        sys.exit('incidents_extracted_raw: fields differ from the build sheet')
    want = {'update_no': 'string', 'page': 'integer', 'row_in_table': 'integer', 'table_no': 'integer'}
    if any(types[k] != v for k, v in want.items()) or any(
            types[k] != 'string' for k in INC_FIELDS if k not in want):
        sys.exit(f'incidents_extracted_raw: types differ from S01: {types}')
    if [f['name'] for f in ind['fields']] != IND_FIELDS or any(f['type'] != 'string' for f in ind['fields']):
        sys.exit('indicators_raw: fields or types differ from I1')
    lk = {}
    for file_name, (have, keep, _) in LOOKUPS.items():
        node = sk.input_by_file(file_name)
        if [f['name'] for f in node['fields']] != have:
            sys.exit(f'{file_name}: fields differ: {[f["name"] for f in node["fields"]]}')
        lk[file_name.removesuffix('.csv')] = node
    for node in [inc, ind, *lk.values()]:
        if node.get('debugModeRowLimit') != 1048576:
            sys.exit(f'{node["name"]}: Data Sample is not "Use all data"')
    if {f['name']: f['type'] for f in lk['review_dates']['fields']}['narrative_date_candidate'] != 'date':
        sys.exit('review_dates.narrative_date_candidate is not Date in the skeleton')

    o = {n: sk.output_by_file(n) for n in (
        'incidents_clean.csv', 'incidents_clean.hyper', 'reconciliation_counts.csv',
        'reconciliation_counts.hyper', 'indicators_clean.csv', 'indicators_clean.hyper')}

    steps = []

    def clean(key, name, description, ops):
        s = T.clean_step(ids, key, name, description, ops)
        steps.append(s)
        return s

    def calc(F, key, col, expr):
        F.add(col)
        return T.add_column(ids, key, col, expr)

    def flt(key, expr):
        return T.filter_op(ids, key, 'Filter', expr)

    def remove(F, key, cols, label=None):
        F.drop(cols)
        return T.remove_columns(ids, key, label or 'Remove ' + ', '.join(cols), cols)

    def rename(F, key, old, new):
        F.rename(old, new)
        return T.rename_column(ids, key, old, new)

    def join(key, name, description, conditions, join_type):
        s = T.join_step(ids, key, name, description, conditions, join_type)
        steps.append(s)
        return s

    def agg(key, name, description, group_by, aggregates):
        s = T.aggregate_step(ids, key, name, description, group_by, aggregates)
        steps.append(s)
        return s

    def lookup_fields(table):
        """Clean step between a lookup Input and its Join: keep the sheet's fields, renames."""
        have, keep, renames = LOOKUPS[table + '.csv']
        F = Fields(have)
        ops = []
        if len(keep) < len(have):
            ops.append(remove(F, f'{table}/remove', [n for n in have if n not in keep],
                              'Remove fields not used'))
        for old, new in renames.items():
            ops.append(rename(F, f'{table}/rename/{old}', old, new))
        if not ops:
            return None, F
        s = clean(f'{table}/fields', f'{table} fields',
                  f'Input-step settings of the sheet for {table}.csv: keep {", ".join(keep)}'
                  + (f'; rename {", ".join(f"{a} to {b}" for a, b in renames.items())}' if renames else '')
                  + '.', ops)
        return s, F

    def dup_key(F, key, field):
        return remove(F, key, [field + '-1'])

    # ================= incidents main flow =================
    F = Fields(INC_FIELDS)
    s02 = clean('S02', 'row_id', 'row_id: update_no-p page-r row-t table. 221 distinct values. 221 rows.',
                [calc(F, 'S02/id', 'row_id', '[update_no] + "-p" + STR([page]) + "-r" + STR([row_in_table])'
                      ' + "-t" + STR([table_no])')])
    F02 = F.copy()
    s03 = clean('S03', 'R-C2 remove NSTR rows', 'R-C2: 2 rows removed. Expect 219 rows.',
                [flt('S03/filter', '[row_type] <> "no_date_text"')])
    s03b_f = clean('S03b', 'R-C2 count NSTR rows (filter)', 'Check branch. R-C2: 2 rows.',
                   [flt('S03b/filter', '[row_type] = "no_date_text"')])
    s03b = agg('S03b/agg', 'R-C2 count NSTR rows', 'Check branch. R-C2: 1 row, COUNT of row_id = 2. '
               'Rows containing NIL: 0 (wildcard filter on date_raw, on screen).', [],
               [('row_id', 'COUNT', None)])
    s04 = clean('S04', 'R-C1 row_seq', 'R-C1: row_seq = table_no x 1000 + row_in_table. 219 rows.',
                [calc(F, 'S04/seq', 'row_seq', '[table_no] * 1000 + [row_in_table]')])

    F05 = F.copy()
    s05 = clean('S05', 'R-C1 fragments',
                'R-C1: continuation rows; keep update_no, page, row_id (renamed fragment_row_id) and the '
                'six cells. Expect 4 rows.',
                [flt('S05/filter', '[row_type] = "continuation"'),
                 remove(F05, 'S05/remove', [n for n in F05.f if n not in ['update_no', 'page', 'row_id', *CELLS]],
                        'Remove fields not used'),
                 rename(F05, 'S05/rename', 'row_id', 'fragment_row_id')])
    F06 = F.copy()
    s06 = clean('S06', 'R-C1 incident rows', 'R-C1: incident rows. Expect 215 rows.',
                [flt('S06/filter', '[row_type] = "incident"')])
    s07 = agg('S07', 'R-C1 last row per page',
              'R-C1: MAX row_seq per update_no, page, named last_seq. Expect 52 rows.',
              ['update_no', 'page'], [('row_seq', 'MAX', 'last_seq')])
    F07 = Fields(['update_no', 'page', 'last_seq'])
    s08 = join('S08', 'R-C1 parent candidates',
               'R-C1: inner join S06 (left) and S07 (right) on update_no and page. 215 rows.',
               [('update_no', 'update_no'), ('page', 'page')], 'inner')
    F08 = F06.copy()
    F08.join(F07)
    s08c = clean('S08c', 'R-C1 parent candidates (clean)',
                 'R-C1: keep the last incident row of each page; page_next = page + 1; keep row_id '
                 '(renamed parent_row_id), update_no, page_next. Expect 52 rows.',
                 [flt('S08c/filter', '[row_seq] = [last_seq]'),
                  calc(F08, 'S08c/next', 'page_next', '[page] + 1'),
                  remove(F08, 'S08c/remove', [n for n in F08.f if n not in ['row_id', 'update_no', 'page_next']],
                         'Remove fields not used'),
                  rename(F08, 'S08c/rename', 'row_id', 'parent_row_id')])
    s09 = join('S09', 'R-C1 match fragments to parents',
               'R-C1: inner join S05 (left) and S08 (right) on update_no = update_no and page = '
               'page_next. Expect 4 rows, 0 unmatched on the S05 side.',
               [('update_no', 'update_no'), ('page', 'page_next')], 'inner')
    F09 = F05.copy()
    F09.join(F08)
    s09f = clean('S09f', 'R-C1 match fragments to parents (fields)',
                 'Duplicate join key update_no-1 removed, so that the S10 join can name the fragment '
                 'fields with -1. 4 rows.', [dup_key(F09, 'S09f/remove', 'update_no')])
    s10 = join('S10', 'R-C1 attach fragments',
               'R-C1: left join S06 (left) and S09 (right) on row_id = parent_row_id. 4 matched. '
               'Fragment cells arrive as <cell>-1. 215 rows.', [('row_id', 'parent_row_id')], 'left')
    F = F06.copy()
    F.join(F09)
    ops = []
    for c in CELLS:
        ops.append(calc(F, f'S11/{c}', c + '_j',
                        f'TRIM([{c}] + IIF(ISNULL([{c}-1]) OR [{c}-1] = "", "", " " + [{c}-1]))'))
    ops.append(remove(F, 'S11/remove', CELLS + [c + '-1' for c in CELLS], 'Remove original and -1 cells'))
    ops += [rename(F, f'S11/rename/{c}', c + '_j', c) for c in CELLS]
    s11 = clean('S11', 'R-C1 join text',
                'R-C1: fragment text appended to the parent cell. Check parents 080-p19-r7-t1, '
                '095-p1-r4-t1, 111-p1-r4-t2, 112-p1-r3-t2. 215 rows.', ops)
    s12 = clean('S12', 'R-C1 drop helper fields',
                'R-C1: helper fields removed (last_seq is not in this branch; update_no-1 and page-1 '
                'from the S10 join removed here). 215 rows.',
                [remove(F, 'S12/remove', ['fragment_row_id', 'parent_row_id', 'page_next', 'row_seq',
                                          'row_type', 'update_no-1', 'page-1'], 'Remove helper fields')])

    # R-C12 event type fix
    l13, L = lookup_fields('event_type_fix')
    s13 = join('S13', 'R-C12 restore ZEFYROS event type',
               'R-C12: left join on row_id. 1 matched (Update 080 PDF, page 13). 215 rows.',
               [('row_id', 'row_id')], 'left')
    F.join(L)
    s13f = clean('S13f', 'R-C12 restore ZEFYROS event type (fields)', 'Duplicate key removed. 215 rows.',
                 [dup_key(F, 'S13f/remove', 'row_id')])

    # R-C14 flatten
    ws = r'"\s+", " "'
    flat = {
        'date_flat': rf'TRIM(REGEXP_REPLACE([date_raw], {ws}))',
        'vessel_flat': rf'TRIM(REGEXP_REPLACE(REPLACE([vessel_raw], "IMPERATI" + CHAR(10) + "VE", '
                       rf'"IMPERATIVE"), {ws}))',
        'vessel_type_flat': rf'TRIM(REGEXP_REPLACE(REPLACE(REPLACE(REPLACE([vessel_type_raw], "Containe" + '
                            rf'CHAR(10) + "r", "Container"), "Unspecifie" + CHAR(10) + "d", "Unspecified"), '
                            rf'"Multipurp" + CHAR(10) + "ose", "Multipurpose"), {ws}))',
        'event_type_flat': rf'TRIM(REGEXP_REPLACE(REPLACE(REPLACE([event_type_raw], "Enforceme" + CHAR(10) + '
                           rf'"nt", "Enforcement"), "Suspiciou" + CHAR(10) + "s", "Suspicious"), {ws}))',
        'location_flat': rf'TRIM(REGEXP_REPLACE(REPLACE([location_raw], "Internation" + CHAR(10) + "al", '
                         rf'"International"), {ws}))',
        'narrative_flat': rf'TRIM(REGEXP_REPLACE(REPLACE([narrative_raw], "t a nker", "tanker"), {ws}))',
    }
    s14 = clean('S14', 'R-C14 repair split words and flatten',
                'R-C14: 8 reviewed split-word pairs repaired, line breaks and runs of spaces to one space. '
                'If line breaks remain, apply the S14b fallback pattern by hand. 215 rows.',
                [calc(F, f'S14/{k}', k, v) for k, v in flat.items()]
                + [remove(F, 'S14/remove', CELLS, 'Remove the six raw cells')])
    long_expr = ('REGEXP_MATCH([date_flat] + " " + [vessel_flat] + " " + [vessel_type_flat] + " " + '
                 '[event_type_flat] + " " + [location_flat] + " " + [narrative_flat], ".*[A-Za-z]{21,}.*")')
    s14c = clean('S14c', 'R-C14 words over 20 letters (check)',
                 'Check branch. Q-C-25: expect 0 rows.',
                 [T.add_column(ids, 'S14c/calc', 'has_long_word', long_expr),
                  flt('S14c/filter', '[has_long_word]')])
    s15 = clean('S15', 'R-C12 event type source', 'R-C12: event_type_src, no NULL. 215 rows.',
                [calc(F, 'S15/src', 'event_type_src', 'IFNULL([event_type_restored], [event_type_flat])')])

    # R-C3 dates and reference
    dpat = r'\d{1,2} ?[A-Za-z]{3,9} ?\d{4}|\d{2}/\d{2}/\d{4}'
    s16 = clean('S16', 'R-C3 date text and report date',
                'R-C3: report_date as Date, no NULL. 215 rows.',
                [calc(F, 'S16/pre', 'date_pre', 'IIF(CONTAINS([date_flat], "UKMTO"), " " + LEFT([date_flat], '
                      'FIND([date_flat], "UKMTO") - 1), "")'),
                 calc(F, 'S16/text', 'date_text',
                      rf'IFNULL(REGEXP_EXTRACT([date_pre], "^.*\D({dpat})\D*$"), '
                      rf'REGEXP_EXTRACT([date_flat], "({dpat})"))'),
                 calc(F, 'S16/date', 'report_date',
                      r'IIF(CONTAINS([date_text], "/"), MAKEDATE(INT(RIGHT([date_text], 4)), '
                      r'INT(MID([date_text], 4, 2)), INT(LEFT([date_text], 2))), MAKEDATE(INT(RIGHT([date_text], 4)), '
                      r'DIV(FIND("JANFEBMARAPRMAYJUNJULAUGSEPOCTNOVDEC", UPPER(REGEXP_EXTRACT([date_text], '
                      r'"\d{1,2} ?([A-Za-z]{3})"))) + 2, 3), INT(REGEXP_EXTRACT([date_text], "^(\d{1,2})"))))')])
    sfx = r'(ALPHA|BRAVO|CHARLIE|DELTA|[A-D])(?: |$)'
    s17 = clean('S17', 'R-C3 UKMTO reference',
                'R-C3: 211 UKMTO nnn and 4 MSCIO nnn, none blank. 215 rows.',
                [calc(F, 'S17/sq', 'date_sq', 'UPPER(REPLACE([date_flat], " ", ""))'),
                 calc(F, 'S17/u', 'ukmto_num', r'REGEXP_EXTRACT([date_sq], "UKMTO(\d{3})[-/]\d\d")'),
                 calc(F, 'S17/m', 'mscio_num', r'REGEXP_EXTRACT([date_sq], "MSCIO(\d{3})[-/]\d\d")'),
                 calc(F, 'S17/su', 'suffix_u',
                      rf'REGEXP_EXTRACT(UPPER([date_flat]), "UKMTO ?\d{{3}}[-/]\d\d ?{sfx}")'),
                 calc(F, 'S17/sm', 'suffix_m',
                      rf'REGEXP_EXTRACT(UPPER([date_flat]), "MSCIO ?\d{{3}}[-/]\d\d ?{sfx}")'),
                 calc(F, 'S17/ref', 'ukmto_ref',
                      'IIF(NOT ISNULL([ukmto_num]), "UKMTO " + [ukmto_num] + IFNULL(" " + [suffix_u], ""), '
                      'IIF(NOT ISNULL([mscio_num]), "MSCIO " + [mscio_num] + IFNULL(" " + [suffix_m], ""), ""))')])
    s18 = clean('S18', 'R-C13 reference notes', 'R-C13: 10 rows with a non-empty ref_note. 215 rows.',
                [calc(F, 'S18/p1', 'ref_p1',
                      r'IIF(REGEXP_MATCH([date_sq], ".*(UKMTO|MSCIO)\d{3}[-/]([013-9]\d|2[0-57-9]).*"), '
                      r'"year part is not 26", "")'),
                 calc(F, 'S18/p2', 'ref_p2',
                      r'IIF(REGEXP_MATCH([date_sq], ".*UKMTO\d{3}[-/]\d\d.*UKMTO\d{3}[-/]\d\d.*"), '
                      r'"two UKMTO numbers in one cell", "")'),
                 calc(F, 'S18/n', 'ref_n', '{FIXED [ukmto_ref] : COUNT([row_id])}'),
                 calc(F, 'S18/p3', 'ref_p3',
                      'IIF([ukmto_ref] <> "" AND [ref_n] > 1, "number used on " + STR([ref_n]) + " rows", "")'),
                 calc(F, 'S18/note', 'ref_note',
                      '[ref_p1] + IIF([ref_p1] <> "" AND [ref_p2] <> "", "; ", "") + [ref_p2] + '
                      'IIF(([ref_p1] <> "" OR [ref_p2] <> "") AND [ref_p3] <> "", "; ", "") + [ref_p3]')])

    # Q-C-12 review dates
    l19, L = lookup_fields('review_dates')
    s19 = join('S19', 'Q-C-12 join review_dates (filled, agent-assigned)',
               'Q-C-12: left join on row_id. 38 matched. 215 rows.', [('row_id', 'row_id')], 'left')
    F.join(L)
    s19c = clean('S19c', 'Q-C-12 join review_dates (filled, agent-assigned) (clean)',
                 'Q-C-12: 35 narrative, 2 other, 1 report; 0 waiting for review. 215 rows.',
                 [dup_key(F, 'S19c/remove', 'row_id'),
                  calc(F, 'S19c/dc', 'decision_c', 'IFNULL(TRIM([decision]), "")'),
                  calc(F, 'S19c/date', 'incident_date',
                       'IIF([decision_c] = "narrative", [narrative_date_candidate], IIF(STARTSWITH('
                       '[decision_c], "other:"), DATE(MID([decision_c], 7, 10)), [report_date]))'),
                  calc(F, 'S19c/src', 'date_source',
                       'IIF([decision_c] = "narrative", "narrative (reviewed)", IIF(STARTSWITH([decision_c], '
                       '"other:"), "other (reviewed)", IIF([decision_c] = "report", "report (reviewed)", '
                       'IIF(NOT ISNULL([narrative_date_candidate]), "report (waiting for review)", "report"))))')])

    def key_join(key, name, desc_join, desc_fields, table, kfield, expr):
        k = clean(key + 'k', name + ' (key)', f'{kfield} for the join. 215 rows.',
                  [calc(F, f'{key}/key', kfield, expr)] if expr else [])
        lf, L = lookup_fields(table)
        j = join(key, name, desc_join, [(kfield, kfield)], 'left')
        F.join(L)
        f = clean(key + 'f', name + ' (fields)', desc_fields, [dup_key(F, key + 'f/remove', kfield)])
        return k, lf, j, f

    s20k, l20, s20, s20f = key_join('S20', 'R-C4 vessel type (Q-C-13 A)',
                                    'R-C4: left join on vessel_type_key. 0 unmatched. 215 rows.',
                                    'Duplicate key removed. 215 rows.', 'vessel_type_map',
                                    'vessel_type_key', 'UPPER([vessel_type_flat])')
    l21, L = lookup_fields('portwatch_type_map')
    s21 = join('S21', 'R-C4 PortWatch type helper',
               'R-C4: left join on vessel_type_cat. 0 unmatched. Tanker 141, Dry bulk 21, Container 19, '
               'General cargo 3, Other 31. 215 rows.', [('vessel_type_cat', 'vessel_type_cat')], 'left')
    F.join(L)
    s21f = clean('S21f', 'R-C4 PortWatch type helper (fields)', 'Duplicate key removed. 215 rows.',
                 [dup_key(F, 'S21f/remove', 'vessel_type_cat')])
    s22k, l22, s22, s22f = key_join('S22', 'R-C5 event type (Q-C-14 A)',
                                    'R-C5: left join on event_type_key. 0 unmatched. 215 rows.',
                                    'Duplicate key removed. 215 rows.', 'event_type_map',
                                    'event_type_key', 'UPPER([event_type_src])')
    s23 = clean('S23', 'Q-C-15 B narrative_says_hit',
                'Q-C-15 B: true on 138 of 215 rows. If \\b is refused, use the CONTAINS fallback of the sheet.',
                [calc(F, 'S23/hit', 'narrative_says_hit',
                      r'REGEXP_MATCH(LOWER([narrative_flat]), "\b(struck|was hit|been hit|being hit|hit by|'
                      r'attacked|boarded|hijacked|fired upon)\b")')])
    s24k, l24, s24, s24f = key_join('S24', 'R-C6 zone from location (Q-C-16 B)',
                                    'R-C6: left join on location_key. 0 unmatched. 215 rows.',
                                    'Duplicate key removed. 198 rows with a zone, 17 Unknown.',
                                    'location_zone_map', 'location_key', 'UPPER([location_flat])')

    l25, L = lookup_fields('review_zones')
    s25 = join('S25', 'Q-C-16 join review_zones (filled, agent-assigned)',
               'Q-C-16: left join on row_id. 17 matched. 215 rows.', [('row_id', 'row_id')], 'left')
    F.join(L)
    s25c = clean('S25c', 'Q-C-16 join review_zones (filled, agent-assigned) (clean)',
                 'Q-C-16: 2 rows to Strait of Hormuz, 15 left Unknown. incident_zone_final keeps its '
                 'name until S35 (S34 joins on it). 215 rows.',
                 [dup_key(F, 'S25c/remove', 'row_id'),
                  calc(F, 'S25c/src', 'zone_source',
                       'IIF([incident_zone] = "Unknown", IIF(IFNULL([zone_review], "") = "", '
                       '"Unknown (waiting for review)", IIF([zone_review] = "Unknown", "review (left Unknown)", '
                       '"review")), "keyword")'),
                  calc(F, 'S25c/final', 'incident_zone_final',
                       'IIF([incident_zone] = "Unknown" AND IFNULL([zone_review], "") <> "", [zone_review], '
                       '[incident_zone])')])
    s26 = clean('S26', 'R-C15 withheld vessel names', 'R-C15: name_withheld true on 127 of 215 rows.',
                [calc(F, 'S26/sq', 'vessel_sq', 'UPPER(REGEXP_REPLACE([vessel_flat], "[^A-Za-z0-9]", ""))'),
                 calc(F, 'S26/w', 'name_withheld',
                      'REGEXP_MATCH([vessel_sq], ".*(WITHH|UNDISCL|UNKNOWN|UNIDENT|MULTIPLE).*")'),
                 calc(F, 'S26/name', 'vessel_name', 'IIF([name_withheld], NULL, [vessel_flat])')])
    s27b = clean('S27b', 'R-C9 count removed rows',
                 'Check branch. R-C9: 1 row (118-p1-r2-t2, UKMTO 225, 28 Nov 2026).',
                 [flt('S27b/filter', '[incident_date] > #2026-11-27#')])
    s27 = clean('S27', 'R-C9 incidents after the freeze', 'R-C9: 1 row removed. Expect 214 rows.',
                [flt('S27/filter', '[incident_date] <= #2026-11-27#')])
    s28 = clean('S28', 'R-C8 JMIC-uncounted flag', 'R-C8: 5 non-empty values. 214 rows.',
                [calc(F, 'S28/flag', 'jmic_uncounted',
                      'IIF([update_no] = "094", "stated: Update 094 says NIL new incidents", '
                      'IIF([update_no] = "107" AND [ukmto_ref] = "UKMTO 178", "stated: Update 107 says 178-26 '
                      'is not counted", IIF([update_no] = "111" AND [ukmto_ref] = "MSCIO 168", '
                      '"inferred: not among the six refs Update 111 lists", "")))')])
    s29 = clean('S29', 'R-C7 K3 key', 'R-C7 / Q-C-17 A: K3 key and first update per key. 214 rows.',
                [calc(F, 'S29/name', 'k3_name', 'IIF([name_withheld], "", [vessel_sq])'),
                 calc(F, 'S29/key', 'k3_key', '[ukmto_ref] + "|" + [k3_name]'),
                 calc(F, 'S29/n', 'update_n', 'INT([update_no])'),
                 calc(F, 'S29/first', 'first_update_n', '{FIXED [k3_key] : MIN([update_n])}')])
    F30 = F.copy()
    s30 = clean('S30', 'R-C7 later reports of the same incident',
                'R-C7: keep k3_key, update_no (renamed later_update_no), narrative_flat (renamed '
                'later_narrative). Expect 1 row (AZINI, Update 111).',
                [flt('S30/filter', '[update_n] > [first_update_n]'),
                 remove(F30, 'S30/remove', [n for n in F30.f if n not in ['k3_key', 'update_no', 'narrative_flat']],
                        'Remove fields not used'),
                 rename(F30, 'S30/r1', 'update_no', 'later_update_no'),
                 rename(F30, 'S30/r2', 'narrative_flat', 'later_narrative')])
    s31 = join('S31', 'R-C7 attach the later note',
               'R-C7: left join S29 (left) and S30 (right) on k3_key. 2 matched (AZINI 110 and 111). '
               '214 rows.', [('k3_key', 'k3_key')], 'left')
    F.join(F30)
    s31f = clean('S31f', 'R-C7 attach the later note (fields)', 'Duplicate key removed. 214 rows.',
                 [dup_key(F, 'S31f/remove', 'k3_key')])
    s32 = clean('S32', 'R-C7 keep the first report', 'R-C7: 1 row folded. Expect 213 rows.',
                [flt('S32/filter', '[update_n] = [first_update_n]')])
    l33, L = lookup_fields('written_positions')
    s33 = join('S33', 'R-C10 written positions (Q-C-18 A)',
               'R-C10: left join on row_id. 7 matched. 213 rows.', [('row_id', 'row_id')], 'left')
    F.join(L)
    s33f = clean('S33f', 'R-C10 written positions (Q-C-18 A) (fields)', 'Duplicate key removed. 213 rows.',
                 [dup_key(F, 'S33f/remove', 'row_id')])
    l34, L = lookup_fields('zone_points')
    s34 = join('S34', 'R-C10 zone points (Q-C-18 A, proposal)',
               'R-C10: left join incident_zone_final = incident_zone. 213 rows.',
               [('incident_zone_final', 'incident_zone')], 'left')
    F.join(L)
    s34c = clean('S34c', 'R-C10 zone points (Q-C-18 A, proposal) (clean)',
                 'R-C10: coord_precision position 7, zone 186, none 20. The zone_points copy of '
                 'incident_zone (incident_zone-1) removed. 213 rows.',
                 [remove(F, 'S34c/remove', ['incident_zone-1']),
                  calc(F, 'S34c/lat', 'lat_out', 'IFNULL([lat], [zone_lat])'),
                  calc(F, 'S34c/lon', 'lon_out', 'IFNULL([lon], [zone_lon])'),
                  calc(F, 'S34c/prec', 'coord_precision',
                       'IIF(NOT ISNULL([lat]), "position", IIF(NOT ISNULL([zone_lat]), "zone", "none"))')])
    s34b_f = clean('S34b', 'Q-C-23 incidents outside mapped zones (V4 footnote) (filter)',
                   'Check branch. Q-C-23: 20 rows.', [flt('S34b/filter', '[coord_precision] = "none"')])
    s34b = agg('S34b/agg', 'Q-C-23 incidents outside mapped zones (V4 footnote)',
               'Check branch. Q-C-23: 1 row, COUNT of row_id = 20 (V4 footnote).', [],
               [('row_id', 'COUNT', None)])
    keep = [k for k, _ in OUTPUT]
    ops = [remove(F, 'S35/remove', [n for n in F.f if n not in keep], 'Remove helper fields')]
    ops += [rename(F, f'S35/rename/{k}', k, v) for k, v in OUTPUT if v]
    s35 = clean('S35', 'Fields for output', 'Keep the 32 output fields, renamed. 213 rows.', ops)
    if sorted(F.f) != sorted(REF_COLUMNS) or len(F.f) != 32:
        sys.exit(f'incidents_clean fields differ from the reference: {sorted(set(F.f) ^ set(REF_COLUMNS))}')

    # ================= reconciliation counts =================
    r_calcs = [
        ('d27', '[incident_date] <= #2026-10-27#'),
        ('in3', '[incident_zone] = "Strait of Hormuz" OR [incident_zone] = "Arabian Gulf" OR '
                '[incident_zone] = "Gulf of Oman"'),
        ('c_a', 'IIF([d27], 1, 0)'),
        ('c_b', 'IIF([d27] AND [in3], 1, 0)'),
        ('c_c', 'IIF([d27] AND [in3] AND [event_type_cat] = "Attack", 1, 0)'),
        ('c_d', 'IIF([d27] AND [in3] AND ([event_type_cat] = "Attack" OR [event_type_cat] = '
                '"Attempted attack" OR [event_type_cat] = "Seizure/Hijack"), 1, 0)'),
        ('c_e', 'IIF([d27] AND [in3] AND ([event_type_cat] = "Attack" OR [narrative_says_hit]), 1, 0)'),
        ('c_f', 'IIF([d27] AND ([in3] OR [incident_zone] = "Unknown") AND ([event_type_cat] = "Attack" '
                'OR [narrative_says_hit]), 1, 0)'),
        ('c_g', 'IIF([d27] AND INT([update_no]) <= 108, 1, 0)'),
        ('c_h', 'IIF([d27] AND [incident_zone] = "Unknown", 1, 0)'),
        ('one', '1'),
    ]
    r1 = clean('R1', 'R-C11 definitions', 'R-C11: definitions a to h as 1/0. 213 rows.',
               [T.add_column(ids, f'R1/{c}', c, e) for c, e in r_calcs])
    r2 = agg('R2', 'R-C11 totals',
             'R-C11: 1 row. Expected a 168, b 120, c 85, d 88, e 96, f 109, g 166, h 17.', ['one'],
             [(f'c_{x}', 'SUM', None) for x in 'abcdefgh'])

    # ================= indicators =================
    i2 = clean('I2', 'R-C16 value used',
               'R-C16: Update 110 total 167 -> 166 (original kept in value); 8 blank values stay blank. '
               '111 rows, 9 fields.',
               [T.add_column(ids, 'I2/used', 'value_used',
                             'IIF([update_no] = "110" AND [indicator] = "4A total since 01 March", 166, '
                             'INT([value]))'),
                T.add_column(ids, 'I2/note', 'value_note',
                             'IIF([update_no] = "110" AND [indicator] = "4A total since 01 March", '
                             '"JMIC corrected 167 to 166; original kept in value", "")')])

    # ================= links =================
    lookups_used = [l13, l19, l20, l22, l24, l25, l33, l34]
    for s in lookups_used:
        if s is None:
            sys.exit('a lookup without a fields step was expected to have one')
    sk.wire(inc, [s02])
    sk.wire(ind, [i2])
    s02['nextNodes'] = T.to(s03, s03b_f)
    s03b_f['nextNodes'] = T.to(s03b)
    s03['nextNodes'] = T.to(s04)
    s04['nextNodes'] = T.to(s05, s06)
    s06['nextNodes'] = T.to(s07) + T.to(s08, s10, ns='Left')
    s07['nextNodes'] = T.to(s08, ns='Right')
    s08['nextNodes'] = T.to(s08c)
    s05['nextNodes'] = T.to(s09, ns='Left')
    s08c['nextNodes'] = T.to(s09, ns='Right')
    s09['nextNodes'] = T.to(s09f)
    s09f['nextNodes'] = T.to(s10, ns='Right')
    s10['nextNodes'] = T.to(s11)
    s11['nextNodes'] = T.to(s12)

    def chain(*nodes):
        for a, b in zip(nodes, nodes[1:]):
            a['nextNodes'] = T.to(b)

    def lookup_join(prev, table, lf, j, after):
        prev['nextNodes'] = T.to(j, ns='Left')
        sk.wire(lk[table], [lf] if lf else [j])
        if lf:
            lf['nextNodes'] = T.to(j, ns='Right')
        else:
            lk[table]['nextNodes'] = T.to(j, ns='Right')
        j['nextNodes'] = T.to(after)

    lookup_join(s12, 'event_type_fix', l13, s13, s13f)
    s13f['nextNodes'] = T.to(s14)
    s14['nextNodes'] = T.to(s15, s14c)
    chain(s15, s16, s17, s18)
    lookup_join(s18, 'review_dates', l19, s19, s19c)
    s19c['nextNodes'] = T.to(s20k)
    lookup_join(s20k, 'vessel_type_map', l20, s20, s20f)
    lookup_join(s20f, 'portwatch_type_map', l21, s21, s21f)
    s21f['nextNodes'] = T.to(s22k)
    lookup_join(s22k, 'event_type_map', l22, s22, s22f)
    s22f['nextNodes'] = T.to(s23)
    s23['nextNodes'] = T.to(s24k)
    lookup_join(s24k, 'location_zone_map', l24, s24, s24f)
    lookup_join(s24f, 'review_zones', l25, s25, s25c)
    s25c['nextNodes'] = T.to(s26)
    s26['nextNodes'] = T.to(s27, s27b)
    chain(s27, s28, s29)
    s29['nextNodes'] = T.to(s30) + T.to(s31, ns='Left')
    s30['nextNodes'] = T.to(s31, ns='Right')
    s31['nextNodes'] = T.to(s31f)
    s31f['nextNodes'] = T.to(s32)
    lookup_join(s32, 'written_positions', l33, s33, s33f)
    lookup_join(s33f, 'zone_points', l34, s34, s34c)
    s34c['nextNodes'] = T.to(s35, s34b_f)
    s34b_f['nextNodes'] = T.to(s34b)
    s35['nextNodes'] = T.to(o['incidents_clean.csv'], o['incidents_clean.hyper'], r1)
    r1['nextNodes'] = T.to(r2)
    r2['nextNodes'] = T.to(o['reconciliation_counts.csv'], o['reconciliation_counts.hyper'])
    i2['nextNodes'] = T.to(o['indicators_clean.csv'], o['indicators_clean.hyper'])

    # ================= canvas =================
    main_line = [s02, s03, s04, s06, s08, s08c, s10, s11, s12, s13, s13f, s14, s15, s16, s17, s18, s19,
                 s19c, s20k, s20, s20f, s21, s21f, s22k, s22, s22f, s23, s24k, s24, s24f, s25, s25c, s26,
                 s27, s28, s29, s31, s31f, s32, s33, s33f, s34, s34c, s35]
    x = {s['id']: i + 1 for i, s in enumerate(main_line)}
    pos = {inc['id']: (0, 0)}
    pos.update({s['id']: (x[s['id']], 0) for s in main_line})

    def below(node, ref, dy, dx=0):
        pos[node['id']] = (x[ref['id']] + dx, dy)

    below(s03b_f, s02, 3); below(s03b, s02, 3, 1)
    below(s05, s04, 2, 1); below(s07, s06, 3); below(s09, s08c, 2); below(s09f, s08c, 2, 1)
    below(s14c, s14, 3, 1); below(s27b, s26, 3, 1); below(s30, s29, 4)
    below(s34b_f, s34c, 3, 1); below(s34b, s34c, 3, 2)
    for table, lf, j in (('event_type_fix', l13, s13), ('review_dates', l19, s19),
                         ('vessel_type_map', l20, s20), ('portwatch_type_map', l21, s21),
                         ('event_type_map', l22, s22), ('location_zone_map', l24, s24),
                         ('review_zones', l25, s25), ('written_positions', l33, s33),
                         ('zone_points', l34, s34)):
        if lf:
            below(lf, j, 1)
            below(lk[table], j, 2)
        else:
            below(lk[table], j, 1)
    end = len(main_line) + 1
    pos[o['incidents_clean.csv']['id']] = (end, 0)
    pos[o['incidents_clean.hyper']['id']] = (end, 1)
    pos[r1['id']] = (end, 2)
    pos[r2['id']] = (end + 1, 2)
    pos[o['reconciliation_counts.csv']['id']] = (end + 2, 2)
    pos[o['reconciliation_counts.hyper']['id']] = (end + 2, 3)
    pos[ind['id']] = (0, 6)
    pos[i2['id']] = (1, 6)
    pos[o['indicators_clean.csv']['id']] = (2, 6)
    pos[o['indicators_clean.hyper']['id']] = (2, 7)
    sk.add(steps, pos)

    sk.add_features(['node.v2018_2_3.SuperJoin', 'node.v2018_2_3.SuperAggregate'])
    size = sk.write(OUT)
    print(f'wrote {OUT} ({size} bytes): {len(steps)} steps inserted; skeleton nodes unchanged')


if __name__ == '__main__':
    main()
