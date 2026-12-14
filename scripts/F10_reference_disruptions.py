"""F10 · Python reference for the Prep flows flow_disruptions.tfl and flow_ports_static.tfl (Lane F1).

Rules (docs/06_design_v2_chokepoint_shocks.md §4, all PROPOSED, none approved yet):
  R-F1 epoch-ms dates -> date-time (UTC) + date
  R-F2 todate empty -> ongoing = TRUE; duration to freeze date 2026-11-27 00:00
  R-F3 split affectedports "; " -> one row per event x id; events with none kept with portid NULL;
       compare with the 490-row disruptions-with-ports table
  R-F4 severitytext / affectedpopulation / country empty -> NULL kept (no imputation)
  R-F5 DR/WF/VO -> "Other natural"; OT -> "Geopolitical / other"
  R-F6 duration outlier: robust z as R-A7 / Q-A-10 B (median, MAD, 1.4826; MAD = 0 fallback
       1.253314 x mean abs deviation), |z| > 4, values kept. Population: all 132 events (Q-F1-4)
  R-F10 industry_top1/2/3 empty -> NULL kept; "Not reported" label fields for the treemap

Reads (read-only): data/raw/portwatch/disruptions_raw.csv, disruption_ports_raw.csv,
data/interim/ports_db.csv, data/clean/dim_port_typed.csv.
Writes: data/interim/F/p2_reference/ disruptions_clean.csv, disruption_ports_clean.csv,
ports_static_clean.csv, expected_counts.json, and the evidence page
reports/checkpoints/CP2-F1-buildsheet.html (questions from reports/pending_decisions_F1.md).
Re-runnable.

    .venv\\Scripts\\python.exe -I scripts\\F10_reference_disruptions.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw' / 'portwatch'
OUT = ROOT / 'data' / 'interim' / 'F' / 'p2_reference'
FREEZE = pd.Timestamp('2026-11-27')
N_SPLIT = 37  # number of Split columns Prep creates (max ids in one event); checked below

TYPE_GROUP = {'TC': 'Tropical cyclone', 'EQ': 'Earthquake', 'FL': 'Flood',
              'DR': 'Other natural', 'WF': 'Other natural', 'VO': 'Other natural',
              'OT': 'Geopolitical / other'}


def read(path, **kw):
    # Read as text, empty cell -> NaN (Prep shows an empty CSV cell as NULL).
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[''], **kw)


def epoch(s):
    return pd.to_datetime(pd.to_numeric(s) // 1000, unit='s')


def robust_z(x):
    med = x.median()
    dev = (x - med).abs()
    mad = dev.median()
    meanad = dev.mean()
    if mad > 0:
        z = (x - med) / (1.4826 * mad)
    elif meanad > 0:
        z = (x - med) / (1.253314 * meanad)
    else:
        z = pd.Series(np.nan, index=x.index)
    return z, dict(median=float(med), mad=float(mad), meanad=float(meanad))


def disruptions(counts):
    d = read(RAW / 'disruptions_raw.csv')
    counts['D0_input_rows'] = len(d)
    # R-F1
    d['from_dt'] = epoch(d['fromdate'])
    d['to_dt'] = epoch(d['todate'])
    d['from_date'] = d['from_dt'].dt.normalize()
    d['to_date'] = d['to_dt'].dt.normalize()
    d['from_year'] = d['from_dt'].dt.year
    d['year_matches'] = d['from_year'].astype(str) == d['year']
    counts['D1_todate_null'] = int(d['to_dt'].isna().sum())
    counts['D1_year_mismatch'] = int((~d['year_matches']).sum())
    counts['D1_from_min'] = str(d['from_dt'].min())
    counts['D1_from_max'] = str(d['from_dt'].max())
    counts['D1_to_max'] = str(d['to_dt'].max())
    # R-F2
    d['ongoing'] = d['to_dt'].isna()
    end = d['to_dt'].fillna(FREEZE)
    d['duration_days'] = (end - d['from_dt']).dt.total_seconds() / 86400
    counts['D2_ongoing_true'] = int(d['ongoing'].sum())
    counts['D2_duration_zero'] = int((d['duration_days'] == 0).sum())
    counts['D2_duration_median_closed'] = float(d.loc[~d.ongoing, 'duration_days'].median())
    counts['D2_duration_max_closed'] = float(d.loc[~d.ongoing, 'duration_days'].max())
    counts['D2_duration_ongoing'] = {r.eventname: round(r.duration_days, 4)
                                     for r in d[d.ongoing].itertuples()}
    # R-F3 event-level check
    ap = d['affectedports'].fillna('')
    d['n_ports_split'] = ap.apply(lambda s: 0 if s == '' else len(s.split(';')))
    d['n_ports_ok'] = d['n_ports_split'] == pd.to_numeric(d['n_affectedports'])
    d['n_chokepoint_ids'] = ap.str.count('chokepoint')
    counts['D3_n_ports_ok_true'] = int(d['n_ports_ok'].sum())
    counts['D3_events_with_ids'] = int((d['n_ports_split'] > 0).sum())
    counts['D3_events_without_ids'] = int((d['n_ports_split'] == 0).sum())
    counts['D3_max_ids_per_event'] = int(d['n_ports_split'].max())
    counts['D3_events_with_chokepoint_ids'] = int((d['n_chokepoint_ids'] > 0).sum())
    # R-F4
    pop = d['affectedpopulation']
    num = pd.to_numeric(pop.str.extract(r'^\s*([\d.]+)')[0], errors='coerce')
    mult = np.where(pop.str.contains('million', na=False), 1e6,
                    np.where(pop.str.contains('thousand', na=False), 1e3, 1.0))
    d['population_reported'] = pop.notna()
    d['affectedpopulation_n'] = num * mult
    d['population_basis'] = np.where(pop.str.contains('Category 1', na=False), 'TC wind Cat 1+',
                                     np.where(pop.str.contains('GDACS', na=False), 'GDACS estimate',
                                              None))
    counts['D4_severity_null'] = int(d['severitytext'].isna().sum())
    counts['D4_population_null'] = int(pop.isna().sum())
    counts['D4_country_null'] = int(d['country'].isna().sum())
    counts['D4_population_parsed'] = int(d['affectedpopulation_n'].notna().sum())
    counts['D4_population_basis'] = d['population_basis'].value_counts(dropna=False).rename(
        index=lambda k: 'NULL' if k is None or k != k else k).to_dict()
    # R-F5
    d['type_group'] = d['eventtype'].map(TYPE_GROUP).fillna('UNMAPPED')
    counts['D5_type_group'] = d['type_group'].value_counts().to_dict()
    # Pakistan
    d['pakistan_country'] = d['country'].fillna('').str.contains('Pakistan')
    counts['D5_pakistan_country_true'] = int(d['pakistan_country'].sum())
    # R-F6
    z, st = robust_z(d['duration_days'])
    d['duration_rz'] = z
    d['duration_outlier'] = z.abs().gt(4).fillna(False)
    counts['D6_duration_stats_all132'] = st
    counts['D6_duration_outlier_true'] = int(d['duration_outlier'].sum())
    counts['D6_outliers'] = d.loc[d.duration_outlier, ['eventname', 'eventtype']].assign(
        days=d.duration_days.round(2)).values.tolist()
    # alternative populations for Q-F1-4 (not applied)
    zc, stc = robust_z(d.loc[~d.ongoing, 'duration_days'])
    counts['Q4_alt_closed_only_outliers'] = int(zc.abs().gt(4).sum())
    alt = 0
    for g, sub in d.groupby('type_group'):
        zg, _ = robust_z(sub['duration_days'])
        alt += int(zg.abs().gt(4).sum())
    counts['Q4_alt_per_type_group_outliers'] = alt
    counts['D_output_rows'] = len(d)
    return d


def disruption_ports(d, counts, db, study):
    # S1 split (as Prep: IFNULL then TRIM(SPLIT(x, ";", k)) k = 1..37), S2 pivot, S3 filter
    if d['n_ports_split'].max() > N_SPLIT:
        raise SystemExit('more ids in one event than Split columns')
    rows = []
    for r in d.itertuples():
        parts = [] if pd.isna(r.affectedports) else [p.strip() for p in r.affectedports.split(';')]
        for k in range(1, N_SPLIT + 1):
            v = parts[k - 1] if k <= len(parts) else ''
            rows.append((r.eventid, k, v, r.n_affectedports))
    piv = pd.DataFrame(rows, columns=['eventid', 'port_slot', 'portid_raw', 'n_affectedports'])
    counts['S2_pivot_rows'] = len(piv)
    keep = (piv.portid_raw != '') | ((piv.n_affectedports == '0') & (piv.port_slot == 1))
    s = piv[keep].copy()
    s['portid'] = s['portid_raw'].replace('', np.nan)
    s['id_kind'] = np.where(s.portid.str.startswith('chokepoint', na=False), 'chokepoint',
                            np.where(s.portid.str.startswith('port', na=False), 'port', None))
    counts['S3_rows'] = len(s)
    counts['S3_rows_with_id'] = int(s.portid.notna().sum())
    counts['S3_rows_without_id'] = int(s.portid.isna().sum())
    counts['S3_id_kind'] = s['id_kind'].fillna('NULL').value_counts().to_dict()
    ev = d[['eventid', 'eventname', 'eventtype', 'type_group', 'alertlevel', 'from_date', 'to_date',
            'ongoing', 'duration_days', 'duration_outlier']]
    s = s.drop(columns=['portid_raw', 'n_affectedports']).merge(ev, on='eventid', how='left')
    # S4 lookups (left joins)
    look = db[['portid', 'portname', 'country', 'ISO3']].rename(
        columns={'portid': 'db_portid', 'portname': 'port_name', 'country': 'port_country',
                 'ISO3': 'port_iso3'})
    s = s.merge(look, left_on='portid', right_on='db_portid', how='left')
    s = s.merge(study[['port_id']].rename(columns={'port_id': 'study_port_id'}),
                left_on='portid', right_on='study_port_id', how='left')
    s['is_pakistan_port'] = s['port_iso3'].eq('PAK')
    s['in_study_70'] = s['study_port_id'].notna()
    counts['S4_rows'] = len(s)
    counts['S4_port_ids_not_in_ports_db'] = sorted(
        s.loc[s.portid.notna() & s.db_portid.isna(), 'portid'].unique().tolist())
    counts['S4_is_pakistan_port_true'] = int(s['is_pakistan_port'].sum())
    counts['S4_in_study_70_true'] = int(s['in_study_70'].sum())
    counts['S4_in_study_70_ports'] = sorted(s.loc[s.in_study_70, 'portid'].unique().tolist())
    s = s.drop(columns=['db_portid', 'study_port_id'])
    cols = ['eventid', 'port_slot', 'portid', 'id_kind', 'port_name', 'port_country', 'port_iso3',
            'is_pakistan_port', 'in_study_70', 'eventname', 'eventtype', 'type_group', 'alertlevel',
            'from_date', 'to_date', 'ongoing', 'duration_days', 'duration_outlier']
    return s[cols].sort_values(['eventid', 'port_slot'], key=lambda c: pd.to_numeric(c))


def check_490(s, counts):
    p = read(RAW / 'disruption_ports_raw.csv')
    counts['C0_ports_table_rows'] = len(p)
    pairs = s[s.portid.notna()][['eventid', 'portid']]
    counts['C0_split_pairs'] = len(pairs)
    pk = p[['eventid', 'portid', 'ObjectId']].rename(columns={'eventid': 'p_eventid',
                                                               'portid': 'p_portid'})
    j = pairs.merge(pk, left_on=['eventid', 'portid'], right_on=['p_eventid', 'p_portid'],
                    how='outer')
    j['match_status'] = np.where(j.eventid.isna(), 'ports table only',
                                 np.where(j.p_eventid.isna(), 'split only', 'both'))
    counts['C1_full_join_rows'] = len(j)
    counts['C2_match_status'] = j['match_status'].value_counts().to_dict()
    counts['C2_split_only'] = j.loc[j.match_status == 'split only', ['eventid', 'portid']].values.tolist()
    counts['C2_table_only'] = j.loc[j.match_status == 'ports table only',
                                    ['p_eventid', 'p_portid', 'ObjectId']].values.tolist()
    g = pk.groupby(['p_eventid', 'p_portid']).size()
    counts['C3_distinct_pairs_in_table'] = int(len(g))
    counts['C3_pairs_listed_twice'] = int((g > 1).sum())
    counts['C3_exact_duplicate_rows'] = int(p.drop(columns='ObjectId').duplicated().sum())
    counts['C3_name_variant_rows'] = int(p.duplicated(['eventid', 'portid']).sum()
                                         - counts['C3_exact_duplicate_rows'])
    # dates in the table vs the events table (informational)
    d = read(RAW / 'disruptions_raw.csv')[['eventid', 'fromdate', 'todate']]
    m = p.merge(d, on='eventid', suffixes=('', '_ev'))
    diff = m[(m.fromdate != m.fromdate_ev) | (m.todate != m.todate_ev.fillna(''))
             & ~(m.todate.isna() & m.todate_ev.isna())]
    counts['C4_rows_dates_differ_from_events'] = int(len(diff))
    counts['C4_events_dates_differ'] = sorted(diff.eventid.unique().tolist())
    return j, p


def ports_static(counts, study):
    s = read(ROOT / 'data' / 'interim' / 'ports_db.csv')
    counts['T0_input_rows'] = len(s)
    vc = ['vessel_count_total', 'vessel_count_container', 'vessel_count_dry_bulk',
          'vessel_count_general_cargo', 'vessel_count_RoRo', 'vessel_count_tanker']
    for c in vc + ['ObjectId']:
        s[c] = pd.to_numeric(s[c]).astype('int64')
    for c in ['lat', 'lon', 'share_country_maritime_import', 'share_country_maritime_export']:
        s[c] = pd.to_numeric(s[c])
    counts['T1_vessel_sum_ok'] = int((s[vc[1:]].sum(axis=1) == s.vessel_count_total).sum())
    counts['T1_vessel_total_zero'] = int((s.vessel_count_total == 0).sum())
    for k in (1, 2, 3):
        c = f'industry_top{k}'
        s[c + '_label'] = s[c].fillna('Not reported')
        counts[f'T2_{c}_null'] = int(s[c].isna().sum())
    s['industry_reported'] = s['industry_top1'].notna()
    counts['T2_industry_reported_true'] = int(s.industry_reported.sum())
    counts['T2_top1_present_top3_null'] = s.loc[s.industry_top1.notna() & s.industry_top3.isna(),
                                                 ['portid', 'portname']].values.tolist()
    counts['T2_industry_top1_label'] = s['industry_top1_label'].value_counts().to_dict()
    s['is_pakistan'] = s['ISO3'].eq('PAK')
    counts['T3_is_pakistan'] = s.loc[s.is_pakistan, ['portid', 'portname']].values.tolist()
    s = s.merge(study[['port_id']].rename(columns={'port_id': 'study_port_id'}),
                left_on='portid', right_on='study_port_id', how='left')
    s['in_study_70'] = s['study_port_id'].notna()
    s = s.drop(columns='study_port_id')
    counts['T3_in_study_70_true'] = int(s.in_study_70.sum())
    counts['T3_rows_after_join'] = len(s)
    sh = s.groupby('ISO3')[['share_country_maritime_import', 'share_country_maritime_export']].sum()
    counts['T4_countries'] = len(sh)
    counts['T4_import_share_sum_min_max'] = [round(float(sh.iloc[:, 0].min()), 4),
                                             round(float(sh.iloc[:, 0].max()), 4)]
    counts['T4_export_share_sum_min_max'] = [round(float(sh.iloc[:, 1].min()), 4),
                                             round(float(sh.iloc[:, 1].max()), 4)]
    counts['T4_share_range'] = [float(s.share_country_maritime_import.min()),
                                float(s.share_country_maritime_import.max())]
    counts['T5_portid_distinct'] = int(s.portid.nunique())
    counts['T5_locode_null'] = int(s.LOCODE.isna().sum())
    counts['T_output_rows'] = len(s)
    return s


# ---------------------------------------------------------------- checkpoint page
CP = ROOT / 'reports' / 'checkpoints' / 'CP2-F1-buildsheet.html'
QFILE = ROOT / 'reports' / 'pending_decisions_F1.md'
CSS = (
    'body{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1150px;margin:24px auto;'
    'padding:0 16px;color:#1b1f24}h1{font-size:22px;margin:0}h2{font-size:18px;border-bottom:2px '
    'solid #e4e7eb;padding-bottom:4px;margin-top:32px}h3{font-size:14px;margin:18px 0 4px}'
    '.meta{color:#57606a;font-size:13px}.stop{background:#fff4e5;border:2px solid #e8a33d;'
    'padding:12px 16px;border-radius:8px;font-weight:600}.ok{color:#1a7f37;font-weight:600}'
    '.bad{color:#cf222e;font-weight:600}table.t{border-collapse:collapse;font-size:12px;margin:8px 0;'
    'width:100%}table.t th,table.t td{border:1px solid #d0d7de;padding:3px 6px;text-align:left;'
    'vertical-align:top}table.t th{background:#f6f8fa}img{max-width:100%;border:1px solid #e4e7eb}'
    '.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media(max-width:800px){.grid{'
    'grid-template-columns:1fr}}.q{border-left:4px solid #0969da;background:#f6f8fa;'
    'padding:8px 12px;margin:12px 0}code{background:#f6f8fa;padding:1px 4px;font-size:12px}'
    '.wrap{overflow-x:auto}')


def _png(fig):
    import base64
    import io
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=110, bbox_inches='tight')
    import matplotlib.pyplot as plt
    plt.close(fig)
    return '<img alt="chart" src="data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode() + '">'


def _tbl(df, n=None):
    import html as H
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].map(lambda v: (str(v)[:60] + '…') if isinstance(v, str) and len(v) > 60 else v)
    return '<div class="wrap">' + df.to_html(classes='t', index=False, na_rep='NULL',
                                             float_format=lambda x: f'{x:,.4g}', escape=True) + '</div>'


def _profile(df):
    rows = []
    for c in df.columns:
        v = df[c]
        nn = v.dropna()
        try:
            lo, hi = (nn.min(), nn.max()) if len(nn) else ('', '')
        except TypeError:
            lo, hi = '', ''
        rows.append({'field': c, 'type': str(v.dtype), 'missing': int(v.isna().sum()),
                     'distinct': int(v.nunique()), 'min': str(lo)[:30], 'max': str(hi)[:30]})
    return _tbl(pd.DataFrame(rows))


def _md_to_html(md):
    import html as H
    import re
    out, in_list = [], False
    for line in md.splitlines():
        t = H.escape(line.strip())
        t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
        t = re.sub(r'\*(.+?)\*', r'<i>\1</i>', t)
        t = re.sub(r'`(.+?)`', r'<code>\1</code>', t)
        if t.startswith('### '):
            if in_list:
                out.append('</ul>')
                in_list = False
            out.append('</div><div class="q"><h3>' + t[4:] + '</h3>')
        elif t.startswith('- '):
            if not in_list:
                out.append('<ul>')
                in_list = True
            out.append('<li>' + t[2:] + '</li>')
        elif t:
            if in_list:
                out.append('</ul>')
                in_list = False
            out.append('<p>' + t + '</p>')
    if in_list:
        out.append('</ul>')
    html = '\n'.join(out) + '</div>'
    return html.replace('</div>', '', 1)


def checkpoint(d, s, ps, c):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    charts = {}
    # 1. duration by type group, outliers marked (3.2 preview / R-F5, R-F6)
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    order = ['Tropical cyclone', 'Earthquake', 'Flood', 'Other natural', 'Geopolitical / other']
    for i, g in enumerate(order):
        sub = d[d.type_group == g]
        y = sub.duration_days + 0.05
        jit = np.linspace(-0.25, 0.25, len(sub)) if len(sub) > 1 else [0]
        ax.scatter(np.array(jit) + i, y, s=18,
                   c=np.where(sub.duration_outlier, '#cf222e', '#0969da'), alpha=0.75)
        for r in sub[sub.ongoing].itertuples():
            ax.annotate(r.eventname + ' (ongoing)', (i, r.duration_days + 0.05), fontsize=7,
                        xytext=(6, 0), textcoords='offset points')
    ax.set_yscale('log')
    ax.set_xticks(range(len(order)), [f'{g}\n(n={int((d.type_group == g).sum())})' for g in order],
                  fontsize=8)
    ax.set_ylabel('duration_days + 0.05 (log)')
    ax.set_title('R-F5 / R-F6: duration by type group; red = duration_outlier (13)', fontsize=10)
    charts['dur'] = _png(fig)
    # 2. split vs 490 table (R-F3)
    fig, ax = plt.subplots(figsize=(6, 2.6))
    ms = c['C2_match_status']
    keys = ['both', 'split only', 'ports table only']
    ax.barh(keys, [ms.get(k, 0) for k in keys], color=['#8c959f', '#cf222e', '#cf222e'])
    for i, k in enumerate(keys):
        ax.text(ms.get(k, 0) + 3, i, str(ms.get(k, 0)), va='center', fontsize=9)
    ax.set_title('R-F3 check: full join split pairs (472) x 490-row table', fontsize=10)
    ax.invert_yaxis()
    charts['match'] = _png(fig)
    # 3. 3.3 preview
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    pts = d[d.population_reported]
    for basis, col in [('TC wind Cat 1+', '#0969da'), ('GDACS estimate', '#bf8700')]:
        sub = pts[pts.population_basis == basis]
        ax.scatter(pd.to_numeric(sub.n_affectedports), sub.affectedpopulation_n / 1e6, s=20,
                   c=col, label=f'{basis} ({len(sub)})', alpha=0.8,
                   edgecolors=np.where(sub.alertlevel == 'ORANGE', 'k', 'none'))
    ax.set_yscale('log')
    ax.set_xlabel('n_affectedports')
    ax.set_ylabel('affectedpopulation_n (million, log)')
    ax.set_title(f'3.3 preview: {len(pts)} events with a population; 62 not reported', fontsize=10)
    ax.legend(fontsize=8)
    charts['pop'] = _png(fig)
    # 4. treemap counts (R-F10)
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    vc = ps.industry_top1_label.value_counts()
    ax.barh(vc.index, vc.values, color=['#cf222e' if k == 'Not reported' else '#0969da' for k in vc.index])
    ax.invert_yaxis()
    ax.tick_params(labelsize=8)
    ax.set_title('R-F10: ports by industry_top1_label (2,071)', fontsize=10)
    charts['ind'] = _png(fig)
    # 5. share sums per country (Q-F1-7)
    sh = ps.groupby('ISO3')[['share_country_maritime_import', 'share_country_maritime_export']].sum()
    fig, ax = plt.subplots(figsize=(6, 2.8))
    ax.hist([sh.iloc[:, 0], sh.iloc[:, 1]], bins=np.arange(99.955, 100.06, 0.01),
            label=['import', 'export'], color=['#0969da', '#bf8700'])
    ax.set_xlabel('sum of port shares within a country')
    ax.set_ylabel('countries')
    ax.legend(fontsize=8)
    ax.set_title('Q-F1-7: shares add up to 100 per country (180 countries)', fontsize=10)
    charts['share'] = _png(fig)

    steps = pd.DataFrame([
        ('D0 input disruptions_raw', '132'), ('D1 R-F1 dates', '132'), ('D2 R-F2 ongoing and duration', '132'),
        ('D3 R-F3 id count check', '132'), ('D4 R-F4 not reported kept NULL', '132'),
        ('D5 R-F5 type group and Pakistan', '132'), ('D6–D9 R-F6 median, deviation, MAD, flag', '132'),
        ('D10 output fields → disruptions_clean', '132 × 39'), ('E2 check events', '1'),
        ('E3 check type groups', '7'), ('S1 R-F3 split (37 fields)', '132'), ('S2 R-F3 pivot', '4,884'),
        ('S3 R-F3 keep ids + empty events', '516'), ('S4 / S5 left joins (ports_db, study ports)', '516'),
        ('S6 flags → disruption_ports_clean', '516 × 18'), ('C0 split pairs', '472'),
        ('P1 ports table keys', '490'), ('C1 full join', '492'), ('C3 match status', '3'),
        ('C4 pairs in table / C5 listed twice', '474 / 16'), ('T0 input ports_db', '2,071'),
        ('T1 types, T2 R-F10 labels', '2,071'), ('T3 left join study ports, T4 flags → ports_static_clean', '2,071 × 29'),
        ('Q2 check ports', '1'), ('Q3/Q4 share check', '180'), ('Q5 treemap counts', '12')],
        columns=['step', 'expected rows'])
    raw = read(RAW / 'disruptions_raw.csv')
    ex1 = raw.head(5)[['eventid', 'eventname', 'fromdate', 'todate']].merge(
        d[['eventid', 'from_dt', 'to_dt', 'from_date', 'duration_days']], on='eventid')
    ex2 = d[d.ongoing | (~d.year_matches)][['eventid', 'eventname', 'todate', 'year', 'from_year',
                                             'ongoing', 'duration_days']]
    ex3 = d[d.n_ports_split.between(2, 4)].head(2)[['eventid', 'eventname', 'affectedports']].merge(
        s[['eventid', 'port_slot', 'portid', 'id_kind', 'port_name', 'in_study_70']], on='eventid')
    ex3b = s[s.portid.isna()].head(3).merge(d[['eventid', 'affectedports', 'n_affectedports']], on='eventid')[
        ['eventid', 'eventname', 'affectedports', 'n_affectedports', 'port_slot', 'portid']]
    ex4 = d[d.population_reported].groupby('population_basis').head(3)[
        ['eventid', 'eventtype', 'affectedpopulation', 'affectedpopulation_n', 'population_basis']]
    ex4b = d[d.severitytext.isna() | d.country.isna()].head(5)[
        ['eventid', 'eventtype', 'eventname', 'country', 'severitytext', 'affectedpopulation']]
    ex5 = d.groupby('eventtype').head(1)[['eventid', 'eventtype', 'eventname', 'type_group']]
    ex6 = d.sort_values('duration_rz', ascending=False).head(15)[
        ['eventid', 'eventtype', 'eventname', 'duration_days', 'duration_rz', 'duration_outlier']]
    ex10 = ps[ps.is_pakistan | ps.industry_top1.isna()].head(6)[
        ['portid', 'portname', 'ISO3', 'industry_top1', 'industry_top1_label', 'industry_top3',
         'industry_top3_label', 'share_country_maritime_import', 'share_country_maritime_export',
         'is_pakistan', 'in_study_70']]
    p = read(RAW / 'disruption_ports_raw.csv')
    dup = p[p.duplicated(['eventid', 'portid'], keep=False)].sort_values(['eventid', 'portid'])[
        ['ObjectId', 'eventid', 'eventname', 'portid', 'portname', 'fromdate', 'distance_km']]
    qhtml = _md_to_html(QFILE.read_text(encoding='utf-8').split('## Open questions', 1)[1])
    ok = c['D3_n_ports_ok_true'] == 132 and c['S3_rows'] == 516 and c['T_output_rows'] == 2071

    parts = [f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CP2-F1-buildsheet · F1 · Checkpoint</title><style>{CSS}</style></head><body>
<h1>CP2-F1-buildsheet · Disruptions and ports static: build sheets, reference, Prep flows</h1>
<p class="meta">Lane F1 · Agent Claude Opus 5.5 · Generated 8 Dec 2026 · Scripts: <code>F10_reference_disruptions.py</code>,
<code>F11_write_flows_F1.py</code> · Reviewer: Saneha (Q-F1-7, Q-F1-9 to the group sync)</p>
<div class="stop">⏸ STOPPED: waiting for approval. Flows are written, not run. Nothing written to data/clean.
Rules R-F1–R-F6 and R-F10 are the design-v2 proposals. <span class="bad">STOP item: the R-F3 split (472 pairs) does not equal the
490-row table</span> (Q-F1-1). Q-F1-1 … Q-F1-9 are open.</div>
<h2>1. What I did</h2>
<ul>
<li>Profiled <code>disruptions_raw.csv</code> (132 × 21), <code>disruption_ports_raw.csv</code> (490 × 11), <code>ports_db.csv</code> (2,071 × 23) and
<code>dim_port_typed.csv</code> (70) and wrote a Python reference that mirrors each Prep step: <code>data/interim/F/p2_reference/</code>
(<code>disruptions_clean.csv</code> 132 × 39, <code>disruption_ports_clean.csv</code> 516 × 18, <code>ports_static_clean.csv</code> 2,071 × 29, <code>expected_counts.json</code>).</li>
<li>Wrote <code>prep/build_sheet_disruptions.md</code> and <code>prep/build_sheet_ports_static.md</code> (Brent-sheet format; feasibility tag per rule).</li>
<li>Generated <code>prep/flow_disruptions.tfl</code> (4 inputs, 4 outputs, 28 steps) and <code>prep/flow_ports_static.tfl</code> (2 inputs, 2 outputs, 10 steps)
with <code>P_tfl_lib.py</code>. No skeleton existed, so Input/Output nodes are copies of the Prep-saved nodes in <code>skeleton_chokepoints.tfl</code>,
and Split / Pivot copy the form Prep saved in its own sample <code>Superstore.tflx</code> (<code>prep/tfl_format_notes.md</code> §13).
Both pass <code>P00_scan_tfl_expressions.py</code> (exit 0). Reference self-check: <span class="{'ok' if ok else 'bad'}">{'counts as expected' if ok else 'COUNT MISMATCH'}</span>.</li>
</ul>
<h3>Expected rows after every step</h3>{_tbl(steps)}
<h2>2. Rules: before / after</h2>
<h3>R-F1 epoch ms → date-time (UTC) and date (5 examples)</h3>{_tbl(ex1)}
<h3>R-F2 ongoing events and the one wrong <code>year</code> (Q-F1-3, Q-F1-6)</h3>{_tbl(ex2)}
<h3>R-F3 split: one row per listed id (2 events)</h3>{_tbl(ex3)}
<h3>R-F3 events with no id kept once, portid NULL (3 of 44)</h3>{_tbl(ex3b)}
<div class="grid"><div>{charts['match']}</div><div><p>Split: <b>472</b> pairs (88 events) + 44 events without ids = <b>516</b> rows.
490-row table: <b>474</b> distinct pairs + <b>16</b> repeated rows. Split only: {c['C2_split_only']}. Table only: event 1548473
(4 ports × 2 rows), not in the 132-event table. 49 table rows (events {', '.join(c['C4_events_dates_differ'])}) carry other dates than the events table.</p></div></div>
<h3>The 32 rows of the 490-row table that repeat an event × port pair</h3>{_tbl(dup)}
<h3>R-F4 NULL kept (severity 21, population 62, country 4) and the population parse (Q-F1-5)</h3>{_tbl(ex4b)}{_tbl(ex4)}
<h3>R-F5 type group (one example per code)</h3>{_tbl(ex5)}
<h3>R-F6 duration outlier: top 15 by robust z (median 5.5, MAD 4.5; Q-F1-4)</h3>{_tbl(ex6)}
<div class="grid"><div>{charts['dur']}</div><div>{charts['pop']}</div></div>
<h3>R-F10 industries not reported, Pakistan flags (examples)</h3>{_tbl(ex10)}
<div class="grid"><div>{charts['ind']}</div><div>{charts['share']}</div></div>
<h2>3. Output tables (reference): profile, first and last 10 rows</h2>''']
    for name, df in [('disruptions_clean', d), ('disruption_ports_clean', s), ('ports_static_clean', ps)]:
        parts.append(f'<h3>{name}: {len(df):,} rows × {df.shape[1]} fields</h3>{_profile(df)}'
                     f'<p>First 10 rows</p>{_tbl(df.head(10))}<p>Last 10 rows</p>{_tbl(df.tail(10))}')
    parts.append(f'''<h2>4. Feasibility</h2>
<table class="t"><tr><th>Rule</th><th>Tag</th><th>Note</th></tr>
<tr><td>R-F1</td><td>Prep, confirm on screen</td><td><code>DATEADD('second', INT([ms] / 1000), #1970-01-01#)</code>; not yet run in this project.</td></tr>
<tr><td>R-F2</td><td>Prep</td><td><code>DATEDIFF('second', …)</code> to <code>#2026-11-27#</code>.</td></tr>
<tr><td>R-F3</td><td>Prep, confirm on screen</td><td>Custom Split (37 fields) + Pivot columns to rows, in the form Prep saved in its sample flow. Comparison with the 490 table done in Prep (C0–C5).</td></tr>
<tr><td>R-F4</td><td>Prep + Desktop</td><td>NULL kept in Prep; "not reported" label in Desktop.</td></tr>
<tr><td>R-F5, R-F6</td><td>Prep</td><td>IF/ELSEIF; FIXED MEDIAN/AVG as in the ports and chokepoints flows.</td></tr>
<tr><td>R-F10</td><td>Prep + Desktop</td><td>NULL kept; <code>_label</code> fields for the treemap; the treemap is Desktop.</td></tr></table>
<p>Not feasible in Prep: none. Risk: the copied Input nodes are not Prep-saved for these files; if Prep shows 0 fields, the fallback is a skeleton saved in Prep (notes §13).</p>
<h2>5. Open questions</h2>{qhtml}
<h2>6. Files</h2><ul>
<li><code>prep/build_sheet_disruptions.md</code>, <code>prep/build_sheet_ports_static.md</code></li>
<li><code>prep/flow_disruptions.tfl</code>, <code>prep/flow_ports_static.tfl</code> (<code>scripts/F11_write_flows_F1.py</code>)</li>
<li><code>scripts/F10_reference_disruptions.py</code> → <code>data/interim/F/p2_reference/</code></li>
<li><code>reports/pending_decisions_F1.md</code>; notes appended to <code>prep/tfl_format_notes.md</code> §13</li></ul>
</body></html>''')
    CP.write_text('\n'.join(parts), encoding='utf-8')
    counts_path = CP
    print('wrote', counts_path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    counts = {}
    db = read(ROOT / 'data' / 'interim' / 'ports_db.csv')
    study = read(ROOT / 'data' / 'clean' / 'dim_port_typed.csv', encoding='utf-8-sig')
    d = disruptions(counts)
    s = disruption_ports(d, counts, db, study)
    check_490(s, counts)
    ps = ports_static(counts, study)

    out_cols = [c for c in d.columns]
    d[out_cols].to_csv(OUT / 'disruptions_clean.csv', index=False, date_format='%Y-%m-%d %H:%M:%S')
    s.to_csv(OUT / 'disruption_ports_clean.csv', index=False, date_format='%Y-%m-%d')
    ps.to_csv(OUT / 'ports_static_clean.csv', index=False)
    counts['_files'] = {'disruptions_clean.csv': list(d.shape),
                        'disruption_ports_clean.csv': list(s.shape),
                        'ports_static_clean.csv': list(ps.shape)}
    (OUT / 'expected_counts.json').write_text(json.dumps(counts, indent=1, default=str),
                                              encoding='utf-8')
    checkpoint(d, s, ps, counts)
    for k, v in counts.items():
        print(k, '=', v)


if __name__ == '__main__':
    main()
