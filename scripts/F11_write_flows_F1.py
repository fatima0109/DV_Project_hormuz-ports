"""F11 · Write prep/flow_disruptions.tfl and prep/flow_ports_static.tfl (Lane F1).

Build sheets: prep/build_sheet_disruptions.md, prep/build_sheet_ports_static.md.
Python reference: scripts/F10_reference_disruptions.py -> data/interim/F/p2_reference/.

There is no Prep-saved skeleton for these inputs, so the Input and Output nodes are COPIED from
the Prep-saved skeleton prep/skeleton_chokepoints.tfl (read-only) and re-pointed:
  * Input  = that skeleton's .v1.LoadCsv node: same keys and settings (Use all data
    1048576, separator ",", textQualifier "A", UTF-8, en_US); new id, name, connection and
    field list. Field types are the ones Prep is expected to detect (to confirm on open).
  * Output = its .v1.WriteToCsv / .v1.WriteToHyper nodes (Hyper with tdsOutput next to it).
  * Connection = its .v1.SqlConnection (class textscan), new id, file name and path.
Split and Pivot nodes copy the form Prep itself saved in its sample flow
help/Samples/en_US/Superstore.tflx (Split = AddColumn TRIM( SPLIT( [f], "sep", k ) );
Pivot = .v2018_2_3.SuperUnpivot / .v1.Unpivot with literal + column bindings).
prep/tfl_format_notes.md §13 records this. Paths are this laptop's (ROOT below).

    .venv\\Scripts\\python.exe -I scripts\\F11_write_flows_F1.py
    .venv\\Scripts\\python.exe -I scripts\\P00_scan_tfl_expressions.py prep\\flow_disruptions.tfl prep\\flow_ports_static.tfl
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import P_tfl_lib as T  # noqa: E402

BASE = T.ROOT / 'prep' / 'skeleton_chokepoints.tfl'
WIN_ROOT = r'D:\DV_Project_hormuz-ports-main'
N_SPLIT = 37  # max ids in one event (F10: D3_max_ids_per_event); Prep's "Split all" makes 37

# Feature entry for the Pivot step, as Prep wrote it in Superstore.tflx (English message only).
UNPIVOT_FEATURE = {
    'id': 'node.v2018_2_3.SuperUnpivot', 'featureName': '',
    'firstSoftwareVersionSupportedIn': {'year': 2018, 'quarterOfYear': 2,
                                        'versionString': '2018.2.3', 'indexOfRelease': 3},
    'notSupportedMessages': ['en_US::Actions in Pivot (supported in version 2018.2.3 and later)']}

S, I, R, B = 'string', 'integer', 'real', 'boolean'
FIELDS = {
    'disruptions_raw.csv': [
        ('eventid', I), ('eventtype', S), ('eventname', S), ('htmlname', S), ('htmldescription', S),
        ('alertlevel', S), ('country', S), ('fromdate', I), ('year', I), ('todate', I),
        ('severitytext', S), ('lat', R), ('long', R), ('editdate', I), ('affectedports', S),
        ('n_affectedports', I), ('affectedpopulation', S), ('pageid', S), ('ObjectId', I),
        ('Shape__Area', R), ('Shape__Length', R)],
    'disruption_ports_raw.csv': [
        ('portid', S), ('portname', S), ('country', S), ('lat', R), ('long', R), ('eventid', I),
        ('eventname', S), ('fromdate', I), ('todate', I), ('distance_km', R), ('ObjectId', I)],
    'ports_db.csv': [
        ('portid', S), ('portname', S), ('country', S), ('ISO3', S), ('continent', S),
        ('fullname', S), ('lat', R), ('lon', R), ('vessel_count_total', I),
        ('vessel_count_container', I), ('vessel_count_dry_bulk', I),
        ('vessel_count_general_cargo', I), ('vessel_count_RoRo', I), ('vessel_count_tanker', I),
        ('industry_top1', S), ('industry_top2', S), ('industry_top3', S),
        ('share_country_maritime_import', R), ('share_country_maritime_export', R), ('LOCODE', S),
        ('pageid', S), ('countrynoaccents', S), ('ObjectId', I)],
    'dim_port_typed.csv': [
        ('port_id', S), ('portname_raw', S), ('port_name_std', S), ('country', S), ('ISO3', S),
        ('lat', R), ('lon', R), ('zone', S), ('inside_hormuz', B), ('control_group', B),
        ('context_only', B), ('label_note', S), ('dist_hormuz_km', R)],
}
FOLDER = {'disruptions_raw.csv': r'data\raw\portwatch', 'disruption_ports_raw.csv': r'data\raw\portwatch',
          'ports_db.csv': r'data\interim', 'dim_port_typed.csv': r'data\clean'}


class Base(T.Skeleton):
    """A Skeleton whose Input/Output nodes are copies of skeleton_chokepoints.tfl's nodes."""

    def __init__(self, flow_name):
        super().__init__(BASE)
        self.ids = T.Ids(flow_name)
        src = self.flow['nodes']
        self.t_in = next(n for n in src.values() if n['nodeType'] == '.v1.LoadCsv')
        self.t_csv = next(n for n in src.values() if n['nodeType'] == '.v1.WriteToCsv')
        self.t_hyp = next(n for n in src.values() if n['nodeType'] == '.v1.WriteToHyper')
        self.t_conn = self.flow['connections'][self.t_in['connectionId']]
        self.t_field = {f['type']: f for f in self.t_in['fields']}
        self.flow['nodes'] = {}
        self.flow['connections'] = {}
        self.flow['connectionIds'] = []
        self.flow['initialNodes'] = []
        self.flow['documentId'] = self.ids('documentId')
        self.flow['obfuscatorId'] = self.ids('obfuscatorId')
        self.display['flowDisplaySettings']['flowNodeDisplaySettings'] = {}
        self.display['fieldOrder'] = {'fieldOrdinals': {}, 'minOrdinal': 0, 'maxOrdinal': 0}
        self.colour_out = {'hexCss': '#F6A035', 'rgba': ['246', '160', '53', '1']}

    def field(self, name, ftype):
        f = copy.deepcopy(self.t_field.get(ftype) or self.t_field['integer'])
        f.update({'name': name, 'type': ftype,
                  'collation': 'LEN_RUS' if ftype == 'string' else None})
        return f

    def make_input(self, file_name, name):
        cid = self.ids('conn/' + file_name)
        conn = copy.deepcopy(self.t_conn)
        conn.update({'id': cid, 'name': file_name})
        conn['connectionAttributes'] = dict(self.t_conn['connectionAttributes'])
        conn['connectionAttributes']['filename'] = '\\'.join([WIN_ROOT, FOLDER[file_name], file_name])
        self.flow['connections'][cid] = conn
        self.flow['connectionIds'].append(cid)
        n = copy.deepcopy(self.t_in)
        n.update({'id': self.ids('in/' + file_name), 'name': name, 'connectionId': cid,
                  'nextNodes': [], 'fields': [self.field(a, b) for a, b in FIELDS[file_name]]})
        self.flow['nodes'][n['id']] = n
        self.flow['initialNodes'].append(n['id'])
        ords = self.display['fieldOrder']['fieldOrdinals']
        ords[f"{n['id']}-Source Row Number"] = 0
        for i, (a, _) in enumerate(FIELDS[file_name], start=1):
            ords[f"{n['id']}-{a}"] = i * 100
        self.display['fieldOrder']['maxOrdinal'] = max(ords.values())
        return n

    def make_outputs(self, stem, name):
        path = WIN_ROOT + r'\data\clean' + '\\' + stem
        c = copy.deepcopy(self.t_csv)
        c.update({'id': self.ids('out/csv/' + stem), 'name': name + ' csv', 'nextNodes': [],
                  'csvOutputFile': path + '.csv'})
        h = copy.deepcopy(self.t_hyp)
        h.update({'id': self.ids('out/hyper/' + stem), 'name': name + ' hyper', 'nextNodes': [],
                  'hyperOutputFile': path + '.hyper', 'tdsOutput': path + '.tds'})
        for n in (c, h):
            self.flow['nodes'][n['id']] = n
        return c, h

    def freeze(self, positions):
        """Fix the copied Input/Output nodes as the 'skeleton' nodes check_untouched() guards."""
        self.original_nodes = copy.deepcopy(self.flow['nodes'])
        self._place(positions)

    def colour_outputs(self):
        disp = self.display['flowDisplaySettings']['flowNodeDisplaySettings']
        for n in self.flow['nodes'].values():
            if n['baseType'] == 'output':
                disp[n['id']]['color'] = self.colour_out

    def add_unpivot_feature(self):
        have = {f['id'] for f in self.meta['documentFeaturesUsedInDocument']}
        if UNPIVOT_FEATURE['id'] not in have:
            self.meta['documentFeaturesUsedInDocument'].append(UNPIVOT_FEATURE)


def pivot_step(ids, key, name, description, label_col, value_col, columns, labels):
    """Pivot columns to rows, in the form Prep saved in Superstore.tflx ('Pivot Quotas')."""
    exprs = [{'bindings': [
        {'bindingType': 'literal', 'newColumnName': label_col, 'groupName': lab},
        {'bindingType': 'column', 'newColumnName': value_col, 'columnName': col}]}
        for col, lab in zip(columns, labels)]
    return {
        'nodeType': '.v2018_2_3.SuperUnpivot', 'name': name, 'id': ids(key), 'baseType': 'superNode',
        'nextNodes': [], 'serialize': False, 'description': description,
        'beforeActionAnnotations': [], 'afterActionAnnotations': [],
        'actionNode': {'nodeType': '.v1.Unpivot', 'name': name, 'id': ids(key + '/action'),
                       'baseType': 'transform', 'nextNodes': [], 'serialize': False,
                       'description': None, 'usesSmartDefaults': False,
                       'unpivotGroups': [{'expressions': exprs}]}}


def adds(*steps):
    """The AddColumn nodes of Clean steps, in order (for Skeleton.order_fields)."""
    out = []
    for st in steps:
        nodes = st['loomContainer']['nodes']
        n = nodes[st['loomContainer']['initialNodes'][0]]
        while True:
            if n['nodeType'] == '.v1.AddColumn':
                out.append(n)
            if not n['nextNodes']:
                break
            n = nodes[n['nextNodes'][0]['nextNodeId']]
    return out


def chain(*steps):
    for a, b in zip(steps, steps[1:]):
        a['nextNodes'] = T.to(b)


# ======================================================================================
def write_disruptions():
    sk = Base('flow_disruptions')
    ids = sk.ids
    A, F, X = T.add_column, T.filter_op, T.remove_columns
    d0 = sk.make_input('disruptions_raw.csv', 'D0 disruptions_raw')
    p0 = sk.make_input('disruption_ports_raw.csv', 'P0 disruption_ports_raw')
    l0 = sk.make_input('ports_db.csv', 'L0 ports_db')
    k0 = sk.make_input('dim_port_typed.csv', 'K0 dim_port_typed')
    o1c, o1h = sk.make_outputs('disruptions_clean', 'D11 Output disruptions_clean')
    o2c, o2h = sk.make_outputs('disruption_ports_clean', 'S7 Output disruption_ports_clean')
    sk.freeze({d0['id']: (0, 0), p0['id']: (0, 6), l0['id']: (0, 3), k0['id']: (0, 4)})

    # ---- event table ----
    d1 = T.clean_step(ids, 'D1', 'R-F1 dates',
                      'R-F1: epoch ms -> date-time (UTC) and date. to_dt NULL on 2 rows. '
                      'year_matches False 1 (HORMUZ-26: year 2019, fromdate 2026). 132 rows.', [
        A(ids, 'D1/fdt', 'from_dt', "DATEADD('second', INT([fromdate] / 1000), #1970-01-01#)"),
        A(ids, 'D1/tdt', 'to_dt', "DATEADD('second', INT([todate] / 1000), #1970-01-01#)"),
        A(ids, 'D1/fd', 'from_date', 'DATE([from_dt])'),
        A(ids, 'D1/td', 'to_date', 'DATE([to_dt])'),
        A(ids, 'D1/fy', 'from_year', 'YEAR([from_dt])'),
        A(ids, 'D1/ym', 'year_matches', '[from_year] = [year]')])
    d2 = T.clean_step(ids, 'D2', 'R-F2 ongoing and duration',
                      'R-F2: ongoing True 2 (RED SEA TENSIONS 1,077 d, HORMUZ-26 271 d to the freeze '
                      'date 2026-11-27 00:00). duration_days 0 on 33 rows; closed events median 5.25, '
                      'max 520.69. 132 rows.', [
        A(ids, 'D2/on', 'ongoing', 'ISNULL([todate])'),
        A(ids, 'D2/dur', 'duration_days',
          "IF ISNULL([to_dt]) THEN FLOAT(DATEDIFF('second', [from_dt], #2026-11-27#)) / 86400 "
          "ELSE FLOAT(DATEDIFF('second', [from_dt], [to_dt])) / 86400 END")])
    d3 = T.clean_step(ids, 'D3', 'R-F3 id count check',
                      'R-F3: ids counted in affectedports equal n_affectedports on all 132 rows; '
                      '88 events with ids, 44 without, max 37; 3 events list chokepoint ids.', [
        A(ids, 'D3/n', 'n_ports_split',
          'IF ISNULL([affectedports]) THEN 0 '
          'ELSE LEN([affectedports]) - LEN(REPLACE([affectedports], ";", "")) + 1 END'),
        A(ids, 'D3/ok', 'n_ports_ok', '[n_ports_split] = [n_affectedports]'),
        A(ids, 'D3/ck', 'n_chokepoint_ids',
          'IF ISNULL([affectedports]) THEN 0 '
          'ELSE INT((LEN([affectedports]) - LEN(REPLACE([affectedports], "chokepoint", ""))) / 10) END')])
    d4 = T.clean_step(ids, 'D4', 'R-F4 not reported kept NULL',
                      'R-F4: no imputation. NULL severitytext 21, affectedpopulation 62, country 4. '
                      'affectedpopulation_n parsed on 70 rows; population_basis Cat 1+ 49, GDACS 21.', [
        A(ids, 'D4/pr', 'population_reported', 'NOT ISNULL([affectedpopulation])'),
        A(ids, 'D4/pn', 'affectedpopulation_n',
          'FLOAT(SPLIT([affectedpopulation], " ", 1)) * (IF CONTAINS([affectedpopulation], "million") '
          'THEN 1000000 ELSEIF CONTAINS([affectedpopulation], "thousand") THEN 1000 ELSE 1 END)'),
        A(ids, 'D4/pb', 'population_basis',
          'IF CONTAINS([affectedpopulation], "Category 1") THEN "TC wind Cat 1+" '
          'ELSEIF CONTAINS([affectedpopulation], "GDACS") THEN "GDACS estimate" END')])
    d5 = T.clean_step(ids, 'D5', 'R-F5 type group and Pakistan',
                      'R-F5: TC 72, EQ 32, FL 14, Other natural 9 (DR 4, WF 3, VO 2), '
                      'Geopolitical / other 5; UNMAPPED 0. pakistan_country True 1.', [
        A(ids, 'D5/tg', 'type_group',
          'IF [eventtype] = "TC" THEN "Tropical cyclone" ELSEIF [eventtype] = "EQ" THEN "Earthquake" '
          'ELSEIF [eventtype] = "FL" THEN "Flood" '
          'ELSEIF [eventtype] = "DR" OR [eventtype] = "WF" OR [eventtype] = "VO" THEN "Other natural" '
          'ELSEIF [eventtype] = "OT" THEN "Geopolitical / other" ELSE "UNMAPPED" END'),
        A(ids, 'D5/pk', 'pakistan_country', 'IFNULL(CONTAINS([country], "Pakistan"), FALSE)')])
    d6 = T.clean_step(ids, 'D6', 'R-F6 median', 'R-F6: median duration over all 132 events = 5.5.',
                      [A(ids, 'D6/med', 'dur_med', '{FIXED : MEDIAN([duration_days])}')])
    d7 = T.clean_step(ids, 'D7', 'R-F6 deviation', 'R-F6: absolute deviation from the median.',
                      [A(ids, 'D7/dev', 'dur_dev', 'ABS([duration_days] - [dur_med])')])
    d8 = T.clean_step(ids, 'D8', 'R-F6 MAD and mean deviation',
                      'R-F6: MAD = 4.5 (not 0, so the Q-A-10 B fallback is not used); mean abs dev 25.58.', [
        A(ids, 'D8/mad', 'dur_mad', '{FIXED : MEDIAN([dur_dev])}'),
        A(ids, 'D8/mean', 'dur_meanad', '{FIXED : AVG([dur_dev])}')])
    d9 = T.clean_step(ids, 'D9', 'R-F6 robust z and flag',
                      'R-F6 (as R-A7 / Q-A-10 B): |z| > 4 flagged, values kept. duration_outlier True 13.', [
        A(ids, 'D9/z', 'duration_rz',
          'IF [dur_mad] > 0 THEN ([duration_days] - [dur_med]) / (1.4826 * [dur_mad]) '
          'ELSEIF [dur_meanad] > 0 THEN ([duration_days] - [dur_med]) / (1.253314 * [dur_meanad]) END'),
        A(ids, 'D9/f', 'duration_outlier', 'IFNULL(ABS([duration_rz]) > 4, FALSE)')])
    d10 = T.clean_step(ids, 'D10', 'Output fields events',
                       'Remove the 4 helper fields. 39 fields (21 raw + 18 derived), 132 rows.',
                       [X(ids, 'D10/rm', 'Remove helper fields',
                          ['dur_med', 'dur_dev', 'dur_mad', 'dur_meanad'])])
    # event check branch
    e1 = T.clean_step(ids, 'E1', 'R-F check events (calc)', 'Check branch: 0/1 counters.', [
        A(ids, 'E1/g', 'grp1', '1'),
        A(ids, 'E1/on', 'n_ongoing', 'IIF([ongoing], 1, 0)'),
        A(ids, 'E1/ok', 'n_ok', 'IIF([n_ports_ok], 1, 0)'),
        A(ids, 'E1/sv', 'n_sev_null', 'IIF(ISNULL([severitytext]), 1, 0)'),
        A(ids, 'E1/pp', 'n_pop_null', 'IIF(ISNULL([affectedpopulation]), 1, 0)'),
        A(ids, 'E1/ct', 'n_country_null', 'IIF(ISNULL([country]), 1, 0)'),
        A(ids, 'E1/ol', 'n_outlier', 'IIF([duration_outlier], 1, 0)'),
        A(ids, 'E1/um', 'n_unmapped', 'IIF([type_group] = "UNMAPPED", 1, 0)'),
        A(ids, 'E1/yb', 'n_year_bad', 'IIF([year_matches], 0, 1)')])
    e2 = T.aggregate_step(ids, 'E2', 'R-F check events',
                          'Expect one row: 132 / 2 / 132 / 21 / 62 / 4 / 13 / 0 / 1.', ['grp1'], [
        ('eventid', 'COUNT', 'n_events'), ('n_ongoing', 'SUM', None), ('n_ok', 'SUM', None),
        ('n_sev_null', 'SUM', None), ('n_pop_null', 'SUM', None), ('n_country_null', 'SUM', None),
        ('n_outlier', 'SUM', None), ('n_unmapped', 'SUM', None), ('n_year_bad', 'SUM', None)])
    e3 = T.aggregate_step(ids, 'E3', 'R-F5 check type groups',
                          'Expect 7 rows: TC 72, EQ 32, FL 14, OT 5, DR 4, WF 3, VO 2.',
                          ['eventtype', 'type_group'], [('eventid', 'COUNT', 'n_events')])

    # ---- event x port table ----
    keep_ev = ['eventid', 'eventname', 'eventtype', 'type_group', 'alertlevel', 'from_date', 'to_date',
               'ongoing', 'duration_days', 'duration_outlier', 'n_affectedports']
    all_ev = [a for a, _ in FIELDS['disruptions_raw.csv']] + [
        'from_dt', 'to_dt', 'from_date', 'to_date', 'from_year', 'year_matches', 'ongoing',
        'duration_days', 'n_ports_split', 'n_ports_ok', 'n_chokepoint_ids', 'population_reported',
        'affectedpopulation_n', 'population_basis', 'type_group', 'pakistan_country', 'duration_rz',
        'duration_outlier']
    split_cols = [f'ports_list - Split {k}' for k in range(1, N_SPLIT + 1)]
    s1 = T.clean_step(ids, 'S1', 'R-F3 split affectedports',
                      'R-F3: ports_list = affectedports with NULL as empty text; Custom Split on ";" '
                      f'all -> {N_SPLIT} fields (TRIM removes the space). Event fields not needed '
                      'in the port table removed. 132 rows.',
                      [A(ids, 'S1/pl', 'ports_list', 'IFNULL([affectedports], "")')]
                      + [A(ids, f'S1/sp{k}', split_cols[k - 1], f'TRIM( SPLIT( [ports_list], ";", {k} ) )')
                         for k in range(1, N_SPLIT + 1)]
                      + [X(ids, 'S1/rm', 'Remove event-only fields',
                           [c for c in all_ev if c not in keep_ev] + ['ports_list'])])
    s2 = pivot_step(ids, 'S2', 'R-F3 pivot ids to rows',
                    f'R-F3: Pivot columns to rows, the {N_SPLIT} split fields -> slot (1..{N_SPLIT}) and '
                    f'portid_raw. 132 x {N_SPLIT} = 4,884 rows.',
                    'slot', 'portid_raw', split_cols, [str(k) for k in range(1, N_SPLIT + 1)])
    s3 = T.clean_step(ids, 'S3', 'R-F3 keep ids and empty events',
                      'R-F3: keep rows with an id, plus slot 1 of the 44 events with none (portid NULL). '
                      '516 rows: 472 with an id (467 port, 5 chokepoint), 44 without.', [
        F(ids, 'S3/f', 'Keep ids and one row per empty event',
          '[portid_raw] <> "" OR ([n_affectedports] = 0 AND [slot] = "1")'),
        A(ids, 'S3/pid', 'portid', 'IF [portid_raw] <> "" THEN [portid_raw] END'),
        A(ids, 'S3/ps', 'port_slot', 'INT([slot])'),
        A(ids, 'S3/ik', 'id_kind',
          'IF STARTSWITH([portid], "chokepoint") THEN "chokepoint" '
          'ELSEIF STARTSWITH([portid], "port") THEN "port" END'),
        X(ids, 'S3/rm', 'Remove pivot helpers', ['portid_raw', 'slot', 'n_affectedports'])])
    l1 = T.clean_step(ids, 'L1', 'Lookup ports_db keys',
                      'Keep portid, portname, country, ISO3 renamed for the lookup. 2,071 rows.', [
        T.rename_column(ids, 'L1/r1', 'portid', 'db_portid'),
        T.rename_column(ids, 'L1/r2', 'portname', 'port_name'),
        T.rename_column(ids, 'L1/r3', 'country', 'port_country'),
        T.rename_column(ids, 'L1/r4', 'ISO3', 'port_iso3'),
        X(ids, 'L1/rm', 'Remove other fields',
          [a for a, _ in FIELDS['ports_db.csv'] if a not in ('portid', 'portname', 'country', 'ISO3')])])
    s4 = T.join_step(ids, 'S4', 'Pakistan lookup join ports_db',
                     'Left join on portid = db_portid. 516 rows; the 5 chokepoint ids find no port '
                     '(chokepoint1, 2, 4, 6, 7).', [('portid', 'db_portid')], 'left')
    k1 = T.clean_step(ids, 'K1', 'Lookup study ports keys', 'Keep port_id as study_port_id. 70 rows.', [
        T.rename_column(ids, 'K1/r', 'port_id', 'study_port_id'),
        X(ids, 'K1/rm', 'Remove other fields',
          [a for a, _ in FIELDS['dim_port_typed.csv'] if a != 'port_id'])])
    s5 = T.join_step(ids, 'S5', 'Study port lookup join',
                     'Left join on portid = study_port_id. 516 rows.', [('portid', 'study_port_id')], 'left')
    s6 = T.clean_step(ids, 'S6', 'Pakistan and study flags',
                      'is_pakistan_port True 0 (no disruption lists a Pakistani port, C-4); '
                      'in_study_70 True 14 (8 ports). 18 fields, 516 rows.', [
        A(ids, 'S6/pk', 'is_pakistan_port', 'IFNULL([port_iso3] = "PAK", FALSE)'),
        A(ids, 'S6/st', 'in_study_70', 'NOT ISNULL([study_port_id])'),
        X(ids, 'S6/rm', 'Remove lookup keys', ['db_portid', 'study_port_id'])])
    # ---- check against the 490-row table ----
    c0 = T.clean_step(ids, 'C0', 'R-F3 check split pairs', 'Rows with an id only; keep eventid, portid. 472 rows.', [
        F(ids, 'C0/f', 'Rows with an id', 'NOT ISNULL([portid])'),
        X(ids, 'C0/rm', 'Keep eventid and portid',
          ['port_slot', 'id_kind', 'eventname', 'eventtype', 'type_group', 'alertlevel', 'from_date',
           'to_date', 'ongoing', 'duration_days', 'duration_outlier'])])
    p1 = T.clean_step(ids, 'P1', 'R-F3 check ports table keys',
                      'Rename eventid, portid to p_eventid, p_portid; keep ObjectId. 490 rows.', [
        T.rename_column(ids, 'P1/r1', 'eventid', 'p_eventid'),
        T.rename_column(ids, 'P1/r2', 'portid', 'p_portid'),
        X(ids, 'P1/rm', 'Remove other fields',
          ['portname', 'country', 'lat', 'long', 'eventname', 'fromdate', 'todate', 'distance_km'])])
    c1 = T.join_step(ids, 'C1', 'R-F3 check full join', 'Full join on eventid and portid. 492 rows.',
                     [('eventid', 'p_eventid'), ('portid', 'p_portid')], 'full')
    c2 = T.clean_step(ids, 'C2', 'R-F3 check status (calc)', 'match_status per row.', [
        A(ids, 'C2/m', 'match_status',
          'IF ISNULL([eventid]) THEN "ports table only" '
          'ELSEIF ISNULL([p_eventid]) THEN "split only" ELSE "both" END'),
        A(ids, 'C2/o', 'one', '1')])
    c3 = T.aggregate_step(ids, 'C3', 'R-F3 check match status',
                          'Expect 3 rows: both 482, ports table only 8 (event 1548473, not in the '
                          'events table), split only 2 (10000004 chokepoint6, 1001072 port541).',
                          ['match_status'], [('one', 'SUM', 'n_rows')])
    c4 = T.aggregate_step(ids, 'C4', 'R-F3 check ports table pairs',
                          'Group by p_eventid, p_portid: 474 distinct pairs.',
                          ['p_eventid', 'p_portid'], [('ObjectId', 'COUNT', 'n_rows')])
    c5 = T.clean_step(ids, 'C5', 'R-F3 check pairs listed twice',
                      'Filter n_rows > 1: 16 pairs (8 exact repeats, 8 spelling variants).',
                      [F(ids, 'C5/f', 'Pairs listed more than once', '[n_rows] > 1')])

    steps = [d1, d2, d3, d4, d5, d6, d7, d8, d9, d10, e1, e2, e3, s1, s2, s3, l1, s4, k1, s5, s6,
             c0, p1, c1, c2, c3, c4, c5]
    pos = {s['id']: (i + 1, 0) for i, s in enumerate([d1, d2, d3, d4, d5, d6, d7, d8, d9, d10])}
    pos.update({e1['id']: (10, 1), e2['id']: (11, 1), e3['id']: (11, 2),
                s1['id']: (11, 3), s2['id']: (12, 3), s3['id']: (13, 3), l1['id']: (13, 4),
                s4['id']: (14, 3), k1['id']: (14, 5), s5['id']: (15, 3), s6['id']: (16, 3),
                c0['id']: (14, 6), p1['id']: (13, 7), c1['id']: (15, 6), c2['id']: (16, 6),
                c3['id']: (17, 6), c4['id']: (14, 8), c5['id']: (15, 8),
                o1c['id']: (11, 0), o1h['id']: (12, 0), o2c['id']: (17, 3), o2h['id']: (17, 4)})
    sk.add(steps, pos)
    sk.wire(d0, [d1])
    chain(d1, d2, d3, d4, d5, d6, d7, d8, d9, d10)
    d10['nextNodes'] = T.to(o1c, o1h, e1, e3, s1)
    e1['nextNodes'] = T.to(e2)
    chain(s1, s2, s3)
    s3['nextNodes'] = T.to(s4, ns='Left') + T.to(c0)
    sk.wire(l0, [l1])
    l1['nextNodes'] = T.to(s4, ns='Right')
    s4['nextNodes'] = T.to(s5, ns='Left')
    sk.wire(k0, [k1])
    k1['nextNodes'] = T.to(s5, ns='Right')
    s5['nextNodes'] = T.to(s6)
    s6['nextNodes'] = T.to(o2c, o2h)
    c0['nextNodes'] = T.to(c1, ns='Left')
    sk.wire(p0, [p1])
    p1['nextNodes'] = T.to(c1, ns='Right') + T.to(c4)
    chain(c1, c2, c3)
    chain(c4, c5)
    sk.add_features(['node.v2018_2_3.SuperJoin', 'node.v2018_2_3.SuperAggregate'])
    sk.add_unpivot_feature()
    sk.colour_outputs()
    # event output: derived fields after the 21 input fields, in build-sheet order
    sk.order_fields(d0['id'], 'Shape__Length', adds(d1, d2, d3, d4, d5, d9))
    out = T.ROOT / 'prep' / 'flow_disruptions.tfl'
    size = sk.write(out)
    print(f'wrote {out} ({size} bytes); {len(steps)} steps; copied Input/Output nodes unchanged')


# ======================================================================================
def write_ports_static():
    sk = Base('flow_ports_static')
    ids = sk.ids
    A, F, X = T.add_column, T.filter_op, T.remove_columns
    t0 = sk.make_input('ports_db.csv', 'T0 ports_db')
    k0 = sk.make_input('dim_port_typed.csv', 'K0 dim_port_typed')
    oc, oh = sk.make_outputs('ports_static_clean', 'T6 Output ports_static_clean')
    sk.freeze({t0['id']: (0, 0), k0['id']: (0, 2)})
    vc = ['vessel_count_total', 'vessel_count_container', 'vessel_count_dry_bulk',
          'vessel_count_general_cargo', 'vessel_count_RoRo', 'vessel_count_tanker']
    t1 = T.clean_step(ids, 'T1', 'R-F10 types',
                      'Share fields as decimal (0-100, percent of the country\'s maritime trade), '
                      'vessel counts as whole number, lat/lon decimal. 2,071 rows.',
                      [T.change_type(ids, 'T1/' + c, c, 'real') for c in
                       ('share_country_maritime_import', 'share_country_maritime_export', 'lat', 'lon')]
                      + [T.change_type(ids, 'T1/' + c, c, 'integer') for c in vc])
    t2 = T.clean_step(ids, 'T2', 'R-F10 industries not reported',
                      'R-F10: industry_top1/2/3 stay NULL (698 / 698 / 699). Label fields show '
                      '"Not reported" for the treemap. industry_reported True 1,373.', [
        A(ids, f'T2/l{k}', f'industry_top{k}_label', f'IFNULL([industry_top{k}], "Not reported")')
        for k in (1, 2, 3)] + [A(ids, 'T2/r', 'industry_reported', 'NOT ISNULL([industry_top1])')])
    k1 = T.clean_step(ids, 'K1', 'Lookup study ports keys', 'Keep port_id as study_port_id. 70 rows.', [
        T.rename_column(ids, 'K1/r', 'port_id', 'study_port_id'),
        X(ids, 'K1/rm', 'Remove other fields',
          [a for a, _ in FIELDS['dim_port_typed.csv'] if a != 'port_id'])])
    t3 = T.join_step(ids, 'T3', 'Study port lookup join', 'Left join on portid = study_port_id. 2,071 rows.',
                     [('portid', 'study_port_id')], 'left')
    t4 = T.clean_step(ids, 'T4', 'Pakistan and study flags',
                      'is_pakistan True 3 (Gwadar port431, Karachi port543, Muhammad Bin Qasim port775); '
                      'in_study_70 True 70. 29 fields, 2,071 rows.', [
        A(ids, 'T4/pk', 'is_pakistan', '[ISO3] = "PAK"'),
        A(ids, 'T4/st', 'in_study_70', 'NOT ISNULL([study_port_id])'),
        X(ids, 'T4/rm', 'Remove lookup key', ['study_port_id'])])
    q1 = T.clean_step(ids, 'Q1', 'R-F10 check ports (calc)', 'Check branch: 0/1 counters.', [
        A(ids, 'Q1/g', 'grp1', '1'),
        A(ids, 'Q1/vs', 'n_vessel_sum_ok',
          'IIF([vessel_count_container] + [vessel_count_dry_bulk] + [vessel_count_general_cargo] '
          '+ [vessel_count_RoRo] + [vessel_count_tanker] = [vessel_count_total], 1, 0)'),
        A(ids, 'Q1/z', 'n_total_zero', 'IIF([vessel_count_total] = 0, 1, 0)'),
        A(ids, 'Q1/i1', 'n_ind1_null', 'IIF(ISNULL([industry_top1]), 1, 0)'),
        A(ids, 'Q1/i2', 'n_ind2_null', 'IIF(ISNULL([industry_top2]), 1, 0)'),
        A(ids, 'Q1/i3', 'n_ind3_null', 'IIF(ISNULL([industry_top3]), 1, 0)'),
        A(ids, 'Q1/pk', 'n_pakistan', 'IIF([is_pakistan], 1, 0)'),
        A(ids, 'Q1/st', 'n_study', 'IIF([in_study_70], 1, 0)')])
    q2 = T.aggregate_step(ids, 'Q2', 'R-F10 check ports',
                          'Expect one row: 2,071 / 2,071 distinct / 2,071 / 93 / 698 / 698 / 699 / 3 / 70.',
                          ['grp1'], [('portid', 'COUNT', 'n_ports'), ('portid', 'COUNTD', 'n_portid_distinct'),
                                     ('n_vessel_sum_ok', 'SUM', None), ('n_total_zero', 'SUM', None),
                                     ('n_ind1_null', 'SUM', None), ('n_ind2_null', 'SUM', None),
                                     ('n_ind3_null', 'SUM', None), ('n_pakistan', 'SUM', None),
                                     ('n_study', 'SUM', None)])
    q3 = T.aggregate_step(ids, 'Q3', 'Share check per country',
                          'Group by ISO3, SUM of both share fields: 180 rows, sums 99.96-100.05 '
                          '(shares are each port\'s % of its country\'s maritime trade).',
                          ['ISO3'], [('share_country_maritime_import', 'SUM', 'import_share_sum'),
                                     ('share_country_maritime_export', 'SUM', 'export_share_sum')])
    q4 = T.clean_step(ids, 'Q4', 'Share check verdict', 'share_sum_ok True on all 180 rows.', [
        A(ids, 'Q4/ok', 'share_sum_ok',
          'ABS([import_share_sum] - 100) <= 0.051 AND ABS([export_share_sum] - 100) <= 0.051')])
    q5 = T.aggregate_step(ids, 'Q5', 'R-F10 treemap counts top1',
                          'Group by industry_top1_label: 12 rows; Mineral Products 1,126, Not reported 698.',
                          ['industry_top1_label'], [('portid', 'COUNT', 'n_ports')])
    steps = [t1, t2, k1, t3, t4, q1, q2, q3, q4, q5]
    pos = {t1['id']: (1, 0), t2['id']: (2, 0), k1['id']: (1, 2), t3['id']: (3, 0), t4['id']: (4, 0),
           q1['id']: (5, 1), q2['id']: (6, 1), q3['id']: (5, 2), q4['id']: (6, 2), q5['id']: (5, 3),
           oc['id']: (5, 0), oh['id']: (6, 0)}
    sk.add(steps, pos)
    sk.wire(t0, [t1])
    chain(t1, t2)
    t2['nextNodes'] = T.to(t3, ns='Left')
    sk.wire(k0, [k1])
    k1['nextNodes'] = T.to(t3, ns='Right')
    t3['nextNodes'] = T.to(t4)
    t4['nextNodes'] = T.to(oc, oh, q1, q3, q5)
    q1['nextNodes'] = T.to(q2)
    q3['nextNodes'] = T.to(q4)
    sk.add_features(['node.v2018_2_3.SuperJoin', 'node.v2018_2_3.SuperAggregate'])
    sk.colour_outputs()
    sk.order_fields(t0['id'], 'ObjectId', adds(t2, t4))
    out = T.ROOT / 'prep' / 'flow_ports_static.tfl'
    size = sk.write(out)
    print(f'wrote {out} ({size} bytes); {len(steps)} steps; copied Input/Output nodes unchanged')


def self_check():
    """Every nextNodes target exists; every node is reachable from an input."""
    import zipfile
    for name in ('flow_disruptions.tfl', 'flow_ports_static.tfl'):
        f = json.loads(zipfile.ZipFile(T.ROOT / 'prep' / name).read('flow'))
        nodes = f['nodes']
        seen, todo = set(), list(f['initialNodes'])
        while todo:
            n = todo.pop()
            if n in seen:
                continue
            seen.add(n)
            for l in nodes[n]['nextNodes']:
                if l['nextNodeId'] not in nodes:
                    sys.exit(f'{name}: dangling link from {nodes[n]["name"]}')
                todo.append(l['nextNodeId'])
        if seen != set(nodes):
            sys.exit(f'{name}: unreachable nodes {[nodes[i]["name"] for i in set(nodes) - seen]}')
        for n in nodes.values():  # joins get exactly one Left and one Right
            if n['nodeType'] == '.v2018_2_3.SuperJoin':
                sides = sorted(l['nextNamespace'] for m in nodes.values() for l in m['nextNodes']
                               if l['nextNodeId'] == n['id'])
                if sides != ['Left', 'Right']:
                    sys.exit(f'{name}: join {n["name"]} inputs {sides}')
        print(f'{name}: {len(nodes)} nodes, all reachable, joins wired Left/Right')


if __name__ == '__main__':
    write_disruptions()
    write_ports_static()
    self_check()
