"""Shared helpers for writing Tableau Prep flows (.tfl) by inserting steps into a skeleton.

Method (prep/tfl_format_notes.md §7): a skeleton .tfl saved by Prep holds the real Input and
Output nodes. Those nodes, their connections, ids and output settings are kept byte-for-byte as
values; only the build-sheet steps are inserted between them and the links are rewired.
Skeleton and template files are opened read-only.
"""
import copy
import json
import uuid
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'prep' / 'template.tfl'
TEMPLATE_UNION = ROOT / 'prep' / 'template_union.tfl'
COLOUR = {'hexCss': '#3D7FA6', 'rgba': ['61', '127', '166', '1']}


class Ids:
    """Fixed ids (uuid5) so re-runs write the same file."""

    def __init__(self, flow_name):
        self.ns = uuid.uuid5(uuid.NAMESPACE_URL, 'hormuz-ports/prep/' + flow_name)

    def __call__(self, key):
        return str(uuid.uuid5(self.ns, key))


def escape_expr(expr):
    """Prep stores a formula that starts with '{' and ends with '}' inside one extra pair of
    braces (template_lod.tfl; Prep's escapeOldParameterSyntax). Any other formula unchanged."""
    if expr.startswith('{') and expr.endswith('}'):
        return '{' + expr + '}'
    return expr


def link(node_id, next_ns='Default'):
    return {'namespace': 'Default', 'nextNodeId': node_id, 'nextNamespace': next_ns}


# ---------- transform nodes inside a Clean step ----------
def _transform(ids, key, node_type, name, **props):
    n = {'nodeType': node_type}
    n.update(props)
    n.update({'name': name, 'id': ids(key), 'baseType': 'transform', 'nextNodes': [],
              'serialize': False, 'description': None})
    return n


def add_column(ids, key, col, expr):
    return _transform(ids, key, '.v1.AddColumn', 'Add ' + col, columnName=col,
                      expression=escape_expr(expr))


def filter_op(ids, key, name, expr):
    n = _transform(ids, key, '.v1.FilterOperation', name)
    n['filterExpression'] = escape_expr(expr)
    return n


def change_type(ids, key, col, ftype):
    return _transform(ids, key, '.v1.ChangeColumnType', 'Change Type ' + col,
                      fields={col: {'type': ftype, 'calc': None}})


def rename_column(ids, key, old, new):
    """.v1.RenameColumn {columnName, rename}. Confirmed in a run (flow_events, 7 Dec 2026)."""
    return _transform(ids, key, '.v1.RenameColumn', 'Rename ' + old, columnName=old, rename=new)


def remove_columns(ids, key, name, cols):
    n = _transform(ids, key, '.v1.RemoveColumns', name)
    n['columnNames'] = list(cols)
    return n


# ---------- top-level steps ----------
def clean_step(ids, key, name, description, inner):
    """Clean step in the container form of template.tfl."""
    for a, b in zip(inner, inner[1:]):
        a['nextNodes'] = [link(b['id'])]
    return {
        'nodeType': '.v1.Container', 'name': name, 'id': ids(key), 'baseType': 'container',
        'nextNodes': [], 'serialize': False, 'description': description,
        'loomContainer': {
            'parameters': {'parameters': {}},
            'initialNodes': [inner[0]['id']],
            'nodes': {n['id']: n for n in inner},
            'connections': {}, 'dataConnections': {}, 'connectionIds': [],
            'dataConnectionIds': [], 'nodeProperties': {}, 'extensibility': None,
        },
        'namespacesToInput': {'Default': {'nodeId': inner[0]['id'], 'namespace': 'Default'}},
        'namespacesToOutput': {'Default': {'nodeId': inner[-1]['id'], 'namespace': 'Default'}},
        'providedParameters': None,
    }


def aggregate_step(ids, key, name, description, group_by, aggregates=()):
    """aggregates: [(column, FUNCTION, new name or None)]."""
    return {
        'nodeType': '.v2018_2_3.SuperAggregate', 'name': name, 'id': ids(key),
        'baseType': 'superNode', 'nextNodes': [], 'serialize': False, 'description': description,
        'beforeActionAnnotations': [], 'afterActionAnnotations': [],
        'actionNode': {
            'nodeType': '.v1.Aggregate', 'name': name, 'id': ids(key + '/action'),
            'baseType': 'transform', 'nextNodes': [], 'serialize': False, 'description': None,
            'groupByFields': [{'columnName': c, 'function': 'GroupBy', 'newColumnName': None,
                               'specialFieldType': None} for c in group_by],
            'aggregateFields': [{'columnName': c, 'function': f, 'newColumnName': nn,
                                 'specialFieldType': None} for c, f, nn in aggregates],
        },
    }


JOIN_TYPES = ('inner', 'left', 'right', 'leftOnly', 'rightOnly', 'full', 'notInner')
COMPARATORS = ('==', '!=', '>=', '>', '<=', '<')


def join_step(ids, key, name, description, conditions, join_type='inner'):
    """conditions: [(left field, right field)] for '==', or [(left field, comparator, right field)].
    Inputs link to it with nextNamespace 'Left' / 'Right' (template.tfl).
    Confirmed in a run: inner join with '==' (flow_events, 7 Dec 2026). Join type and comparator
    codes are those of the installed Prep."""
    conds = [(c[0], '==', c[1]) if len(c) == 2 else c for c in conditions]
    if join_type not in JOIN_TYPES or any(c[1] not in COMPARATORS for c in conds):
        raise SystemExit('unknown join type or comparator')
    return {
        'nodeType': '.v2018_2_3.SuperJoin', 'name': name, 'id': ids(key),
        'baseType': 'superNode', 'nextNodes': [], 'serialize': False, 'description': description,
        'beforeActionAnnotations': [], 'afterActionAnnotations': [],
        'actionNode': {
            'nodeType': '.v1.SimpleJoin', 'name': name, 'id': ids(key + '/action'),
            'baseType': 'transform', 'nextNodes': [], 'serialize': False, 'description': None,
            'conditions': [{'leftExpression': f'[{l}]', 'rightExpression': f'[{r}]',
                            'comparator': op} for l, op, r in conds],
            'joinType': join_type,
        },
    }


def union_step(ids, key, name, description, n_inputs):
    """Union in the form of template_union.tfl. Returns (node, [namespace per input]); each
    input links to the node with nextNamespace = its namespace. Fields are matched by name."""
    spaces = ['Union-Namespace-' + ids(f'{key}/ns{i}') for i in range(n_inputs)]
    node = {
        'nodeType': '.v2018_2_3.SuperUnion', 'name': name, 'id': ids(key),
        'baseType': 'superNode', 'nextNodes': [], 'serialize': False, 'description': description,
        'beforeActionAnnotations': [], 'afterActionAnnotations': [],
        'actionNode': {
            'nodeType': '.v1.SimpleUnion', 'name': name, 'id': ids(key + '/action'),
            'baseType': 'transform', 'nextNodes': [], 'serialize': False, 'description': None,
            'namespaceFieldMappings': [{'namespaceName': s, 'fieldMappings': {}} for s in spaces],
        },
    }
    return node, spaces


def to(*targets, ns=None):
    """nextNodes entries; ns='Left'/'Right' when the targets are joins."""
    return [link(t['id'], ns or 'Default') for t in targets]


# ---------- skeleton handling ----------
class Skeleton:
    def __init__(self, path):
        self.path = Path(path)
        with zipfile.ZipFile(self.path) as z:
            self.names = z.namelist()
            self.raw = {n: z.read(n) for n in self.names}
        self.flow = json.loads(self.raw['flow'])
        self.display = json.loads(self.raw['displaySettings'])
        self.meta = json.loads(self.raw['maestroMetadata'])
        self.original_nodes = copy.deepcopy(self.flow['nodes'])

    def nodes_of(self, base_type):
        return [n for n in self.flow['nodes'].values() if n['baseType'] == base_type]

    def input_by_file(self, file_name):
        hits = []
        for n in self.nodes_of('input'):
            conn = self.flow['connections'][n['connectionId']]
            if Path(conn['connectionAttributes']['filename'].replace('\\', '/')).name == file_name:
                hits.append(n)
        if len(hits) != 1:
            raise SystemExit(f'skeleton: expected 1 input for {file_name}, found {len(hits)}')
        return hits[0]

    def output_by_file(self, file_name):
        hits = [n for n in self.nodes_of('output')
                if Path((n.get('csvOutputFile') or n.get('hyperOutputFile') or '')
                        .replace('\\', '/')).name == file_name]
        if len(hits) != 1:
            raise SystemExit(f'skeleton: expected 1 output writing {file_name}, found {len(hits)}')
        return hits[0]

    def add(self, nodes, positions):
        """Add new top-level steps (unlinked) and their canvas positions."""
        for s in nodes:
            if s['id'] in self.flow['nodes']:
                raise SystemExit('id clash ' + s['id'])
            self.flow['nodes'][s['id']] = s
        self._place(positions)

    def wire(self, src, targets):
        """src.nextNodes = targets (in order). src may be a skeleton input or a new step;
        skeleton outputs are only ever targets."""
        if src['id'] in self.original_nodes and src['baseType'] != 'input':
            raise SystemExit('only skeleton inputs may be rewired: ' + src['name'])
        src['nextNodes'] = [link(t['id']) for t in targets]

    def _place(self, positions):
        disp = self.display['flowDisplaySettings']['flowNodeDisplaySettings']
        for nid, (x, y) in positions.items():
            entry = disp.setdefault(nid, {'color': COLOUR, 'size': {'width': 1, 'height': 1}})
            entry['position'] = {'x': x, 'y': y}

    def splice(self, chain_from, steps, chain_to, positions):
        """Rewire: chain_from (skeleton input) -> steps[0] -> ... -> steps[-1] -> chain_to (outputs).

        Only the input's nextNodes and the new steps are written; output nodes are untouched.
        positions: {node id: (x, y)} for new steps and for moved skeleton nodes.
        """
        chain_from['nextNodes'] = [link(steps[0]['id'])]
        for a, b in zip(steps, steps[1:]):
            a['nextNodes'] = [link(b['id'])]
        steps[-1]['nextNodes'] = [link(o['id']) for o in chain_to]
        for s in steps:
            if s['id'] in self.flow['nodes']:
                raise SystemExit('id clash ' + s['id'])
            self.flow['nodes'][s['id']] = s
        disp = self.display['flowDisplaySettings']['flowNodeDisplaySettings']
        for nid, (x, y) in positions.items():
            entry = disp.setdefault(nid, {'color': COLOUR, 'size': {'width': 1, 'height': 1}})
            entry['position'] = {'x': x, 'y': y}

    def order_fields(self, anchor_node_id, anchor_field, add_column_nodes, step=10):
        """Place new calculated fields right after an existing field in the profile/output order.

        displaySettings.fieldOrder.fieldOrdinals keys are '<id of the node that creates the
        field>-<field>' (template.tfl: an AddColumn field is keyed by the AddColumn node id).
        """
        fo = self.display['fieldOrder']
        ords = fo['fieldOrdinals']
        base = ords[f'{anchor_node_id}-{anchor_field}']
        later = sorted(v for v in ords.values() if v > base)
        room = (later[0] - base) if later else None
        if room is not None and room <= step * len(add_column_nodes):
            step = max(1, room // (len(add_column_nodes) + 1))
        for i, n in enumerate(add_column_nodes, start=1):
            ords[f"{n['id']}-{n['columnName']}"] = base + i * step
        fo['minOrdinal'] = min(ords.values())
        fo['maxOrdinal'] = max(ords.values())

    def carry_ordinal(self, from_node_id, from_field, new_node_id, new_field):
        """Give a renamed field the position of the field it replaces."""
        ords = self.display['fieldOrder']['fieldOrdinals']
        ords[f'{new_node_id}-{new_field}'] = ords[f'{from_node_id}-{from_field}']

    def add_features(self, feature_ids):
        have = {f['id'] for f in self.meta['documentFeaturesUsedInDocument']}
        tfeat = []
        for template in (TEMPLATE, TEMPLATE_UNION):
            with zipfile.ZipFile(template) as tz:
                tfeat += json.loads(tz.read('maestroMetadata'))['documentFeaturesUsedInDocument']
        for fid in feature_ids:
            if fid in have:
                continue
            match = [f for f in tfeat if f['id'] == fid]
            if not match:
                raise SystemExit('feature not in template: ' + fid)
            self.meta['documentFeaturesUsedInDocument'].append(match[0])

    def check_untouched(self):
        """Every skeleton node is unchanged except the inputs' nextNodes."""
        for nid, orig in self.original_nodes.items():
            now = copy.deepcopy(self.flow['nodes'][nid])
            if orig['baseType'] == 'input':
                now['nextNodes'] = orig['nextNodes']
            if now != orig:
                raise SystemExit('skeleton node changed: ' + orig['name'])

    def write(self, out_path):
        self.check_untouched()
        out = dict(self.raw)
        out['flow'] = json.dumps(self.flow, ensure_ascii=False, indent=2).encode('utf-8')
        out['displaySettings'] = json.dumps(self.display, ensure_ascii=False, indent=2).encode('utf-8')
        out['maestroMetadata'] = json.dumps(self.meta, ensure_ascii=False, indent=2).encode('utf-8')
        with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as z:
            for n in self.names:  # same entries, same order as Prep wrote them
                z.writestr(n, out[n])
        return Path(out_path).stat().st_size
