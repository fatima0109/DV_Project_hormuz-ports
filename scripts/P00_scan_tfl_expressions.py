"""P00 · List the expression syntax in a .tfl and mark what neither template contains.

Usage: P00_scan_tfl_expressions.py <flow.tfl> [<flow2.tfl> ...]
Reference: prep/template.tfl, template_lod.tfl and template_union.tfl (read-only).
Checks per expression: stored brace form (escape rule), functions, LOD keywords,
operators, literal kinds. Prints a table; writes nothing.
"""
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = [ROOT / 'prep' / 'template.tfl', ROOT / 'prep' / 'template_lod.tfl',
             ROOT / 'prep' / 'template_union.tfl']
# Flows confirmed to open and run in Prep (user report, logged in reports/agent_log_P.md).
# flow_events (7 Dec 2026) confirmed: inner joins on a key, renames, ISNULL, < and >, #date# literals.
CONFIRMED = [ROOT / 'prep' / 'flow_dim_date.tfl', ROOT / 'prep' / 'flow_dim_port.tfl',
             ROOT / 'prep' / 'flow_events.tfl']

STR_RE = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')
FIELD_RE = re.compile(r'\[[^\]]*\]')


def expressions(path):
    """Yield (step, column/name, stored expression) for every expression in the flow."""
    flow = json.loads(zipfile.ZipFile(path).read('flow'))

    def inner_nodes(n):
        yield from n.get('loomContainer', {}).get('nodes', {}).values()
        for a in n.get('beforeActionAnnotations', []) + n.get('afterActionAnnotations', []):
            yield a['annotationNode']
        if n.get('actionNode'):
            yield n['actionNode']
        yield from n.get('actions', [])

    for n in flow['nodes'].values():
        for i in [n, *inner_nodes(n)]:
            for key in ('expression', 'filterExpression'):
                if i.get(key):
                    yield n['name'], i.get('columnName') or i.get('name'), i[key]
            for c in i.get('conditions', []):
                yield n['name'], 'join', c['leftExpression'] + ' ' + c['comparator'] + ' ' + c['rightExpression']


def constructs(path):
    """Step types, join types / comparators and aggregate functions used in a flow."""
    flow = json.loads(zipfile.ZipFile(path).read('flow'))
    found = set()

    def visit(n):
        if n.get('baseType') not in ('input', 'output'):
            found.add('node:' + n['nodeType'])
        if n.get('joinType'):
            found.add('join type:' + n['joinType'])
        for c in n.get('conditions', []):
            found.add('join comparator:' + c['comparator'])
        for a in n.get('aggregateFields', []):
            found.add('aggregate:' + a['function'])
        for child in n.get('loomContainer', {}).get('nodes', {}).values():
            visit(child)
        for a in n.get('beforeActionAnnotations', []) + n.get('afterActionAnnotations', []):
            visit(a['annotationNode'])
        if n.get('actionNode'):
            visit(n['actionNode'])

    for n in flow['nodes'].values():
        visit(n)
    return found


def unescape(e):
    return e[1:-1] if e.startswith('{{') and e.endswith('}}') else e


def tokens(stored):
    e = unescape(stored)
    toks = set()
    for s in STR_RE.findall(e):
        toks.add('literal:double-quoted' if s[0] == '"' else 'literal:single-quoted')
    rest = FIELD_RE.sub(' [f] ', STR_RE.sub(' S ', e))
    if re.search(r'#[^#\[\]]+#', rest):
        toks.add('literal:#date#')
        rest = re.sub(r'#[^#\[\]]+#', ' D ', rest)
    if FIELD_RE.search(e):
        toks.add('field:[name]')
    for w in re.findall(r'[A-Za-z_][A-Za-z_0-9]*(?=\s*\()', rest):
        if w.upper() not in ('IF', 'THEN', 'ELSE', 'ELSEIF', 'END', 'AND', 'OR', 'NOT'):
            toks.add('function:' + w.upper())
    for w in re.findall(r'\b(FIXED|ORDERBY|PARTITION|ASC|DESC|AND|OR|NOT|IF|THEN|ELSE|ELSEIF|END|TRUE|FALSE|NULL)\b', rest, re.I):
        toks.add('keyword:' + w.upper())
    for op in re.findall(r'<=|>=|<>|!=|==|[=<>+\-*/%]', rest):
        toks.add('operator:' + op)
    if re.search(r'(?<![\w.])-?\d+(?![\w.])', rest):
        toks.add('literal:integer')
    if re.search(r'\d+\.\d+', rest):
        toks.add('literal:decimal')
    if '{' in e:
        toks.add('lod:{...}')
        if re.search(r'\{[^{}]*\{', e):
            toks.add('lod:nested')
    return toks


def stored_form_ok(stored):
    """Prep refuses an expression that starts with '{' and ends with '}' unless doubled."""
    if stored.startswith('{') and stored.endswith('}'):
        return stored.startswith('{{') and stored.endswith('}}')
    return True


# Functions whose result is a date-time, not a Date (flow_brent B5: "the fields in the join clause
# must have the same data type ... datetime ... date"; flow_dim_date month_start).
DATETIME_FUNCS = ('DATEADD', 'DATETRUNC', 'DATEPARSE', 'DATETIME', 'MAKEDATETIME', 'NOW')
DT_CALL_RE = re.compile(r'\b(' + '|'.join(DATETIME_FUNCS) + r')\s*\(', re.I)
COMPARE_RE = re.compile(r'<=|>=|<>|!=|==|[=<>]')


def _wrapped_in_date(e, start):
    """True if the call at e[start:] sits directly inside DATE( ... )."""
    return re.search(r'\bDATE\s*\(\s*$', e[:start], re.I) is not None


def datetime_findings(path):
    """Date-time results (DATEADD, DATETRUNC, ...) not wrapped in DATE(...) that reach a join
    clause or a comparison. Returns [(step, text)]."""
    rows = list(expressions(path))
    dt_cols = {}
    for step, col, e in rows:
        if col == 'join':
            continue
        u = unescape(e)
        for m in DT_CALL_RE.finditer(u):
            if not _wrapped_in_date(u, m.start()):
                dt_cols[col] = (step, m.group(1).upper())
    found = []
    for step, col, e in rows:
        u = unescape(e)
        fields = set(re.findall(r'\[([^\]]+)\]', u))
        hit = sorted(fields & set(dt_cols))
        if col == 'join' and hit:
            found.append((step, f'join clause uses date-time field(s) {hit} '
                                f'(made with {", ".join(dt_cols[h][1] for h in hit)} without DATE)'))
        elif col != 'join' and COMPARE_RE.search(STR_RE.sub('', u)):
            if hit:
                found.append((step, f'{col}: compares date-time field(s) {hit}'))
            for m in DT_CALL_RE.finditer(u):
                if not _wrapped_in_date(u, m.start()):
                    found.append((step, f'{col}: compares {m.group(1).upper()}(...) without DATE'))
    return found


def main():
    known = set()
    for t in TEMPLATES:
        for _, _, e in expressions(t):
            known |= tokens(e)
    print('Template syntax:', ', '.join(sorted(known)))
    confirmed = set()
    for t in CONFIRMED:
        if t.exists():
            for _, _, e in expressions(t):
                confirmed |= tokens(e)
    confirmed -= known
    print('Also run in confirmed flows:', ', '.join(sorted(confirmed)))
    known |= confirmed
    known_constructs = set()
    for t in TEMPLATES + CONFIRMED:
        if t.exists():
            known_constructs |= constructs(t)
    bad = 0
    for path in sys.argv[1:]:
        print(f'\n== {path}')
        flow = json.loads(zipfile.ZipFile(path).read('flow'))
        kinds = [n['baseType'] for n in flow['nodes'].values()]
        steps = len(kinds) - kinds.count('input') - kinds.count('output')
        print(f'nodes: {len(kinds)} (inputs {kinds.count("input")}, outputs {kinds.count("output")}, '
              f'steps {steps}); expressions: {sum(1 for _ in expressions(path))}')
        print('unconfirmed constructs:', ', '.join(sorted(constructs(path) - known_constructs)) or 'none')
        for step, col, e in expressions(path):
            new = sorted(tokens(e) - known)
            ok = stored_form_ok(e)
            bad += not ok
            print(f'{step:30} | {col:22} | brace form {"ok " if ok else "BAD"} | stored: {e}')
            if new:
                print(f'{"":30} |   not in templates or confirmed flows: {", ".join(new)}')
        dt = datetime_findings(path)
        print('date-time vs date:', 'none' if not dt else '')
        for step, text in dt:
            print(f'  DATETIME {step}: {text}')
        bad += len(dt)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
