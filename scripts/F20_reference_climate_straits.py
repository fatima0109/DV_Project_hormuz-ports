"""F20 · Python reference for Lane F2: climate scenarios (R-F7, R-F8, R-F9) and the two
straits.live files (R-F11, R-F12). Design v2 visuals 2.4, 3.1, 3.4.

Mirrors prep/build_sheet_climate.md and prep/build_sheet_straits.md step by step. Reads data/raw
and data/clean (dim_port_typed) and Lane B's FRED reference; writes ONLY to
data/interim/F/p2_reference_2/. Python is the reference for verification, not the cleaning route.

    .venv\\Scripts\\python.exe -I scripts\\F20_reference_climate_straits.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'interim' / 'F' / 'p2_reference_2'
OUT.mkdir(parents=True, exist_ok=True)
FREEZE = '2026-11-27'
steps = {}
facts = {}

# =========================================================================================
# Climate (R-F7, R-F8, R-F9)
# =========================================================================================
clim = pd.read_csv(ROOT / 'data/raw/portwatch/climate_scenarios_raw.csv')
dim = pd.read_csv(ROOT / 'data/clean/dim_port_typed.csv', encoding='utf-8-sig')
steps['C0a input climate_scenarios_raw'] = len(clim)
steps['C0b input dim_port_typed'] = len(dim)

# C1 check: measure <-> unit one to one (R-F8)
pairs = clim.groupby(['measure', 'unit']).size().reset_index(name='rows')
facts['climate_measure_unit_pairs'] = pairs.to_dict('records')
assert len(pairs) == 2 and pairs.measure.is_unique and pairs.unit.is_unique
assert not clim.duplicated(['portid', 'scenario', 'measure', 'hazard']).any()
facts['climate_value_le_0'] = int((clim.value <= 0).sum())
facts['climate_value_null'] = int(clim.value.isna().sum())

# C2 R-F8: one column per unit; damage to USD million. Units never in the same column.
c = clim.copy()
dmg = (c.measure == 'Physical asset damages') & (c.unit == 'USD per year')
dwn = (c.measure == 'Port downtime') & (c.unit == 'Days per year')
c['damage_usd_m'] = np.where(dmg, c.value / 1e6, np.nan)
c['downtime_days'] = np.where(dwn, c.value, np.nan)
steps['C2 R-F8 split by unit'] = len(c)
facts['climate_rows_damage'] = int(dmg.sum())
facts['climate_rows_downtime'] = int(dwn.sum())

KEYS = ['portid', 'portname', 'country', 'ISO3', 'lat', 'lon', 'scenario', 'hazard']


def pivot(frame):
    """R-F7: rows to columns. Same as Prep Aggregate: group by KEYS, MAX of each measure column
    (each key has at most one non-null value per column, so MAX = the value)."""
    g = frame.groupby(KEYS, as_index=False, dropna=False).agg(
        damage_usd_m=('damage_usd_m', 'max'), downtime_days=('downtime_days', 'max'))
    return g.sort_values(['portid', 'scenario', 'hazard']).reset_index(drop=True)


# C3 R-F7 filter to our ports (inner join portid = port_id)
ours = c.merge(dim[['port_id']], left_on='portid', right_on='port_id', how='inner').drop(columns='port_id')
steps['C3 R-F7 join to our ports (inner)'] = len(ours)
missing_ports = dim[~dim.port_id.isin(clim.portid)][['port_id', 'port_name_std', 'country', 'zone']]
missing_ports.to_csv(OUT / 'climate_ports_absent.csv', index=False)
facts['climate_our_ports_present'] = int(ours.portid.nunique())
facts['climate_our_ports_absent'] = missing_ports.to_dict('records')

# C4 R-F7 pivot (aggregate)
cp = pivot(ours)
steps['C4 R-F7 pivot measure to columns (ours)'] = len(cp)
cp.to_csv(OUT / 'climate_ports_ref.csv', index=False)

# C5 (pending Q-F2-1) all 1,332 ports with in_study flag
ca = pivot(c)
ca['in_study'] = ca.portid.isin(dim.port_id)
steps['C5 R-F7 pivot measure to columns (all ports)'] = len(ca)
ca.to_csv(OUT / 'climate_all_ports_ref.csv', index=False)

# R-F9 evidence: missing hazards stay NULL
facts['climate_ours_damage_null'] = int(cp.damage_usd_m.isna().sum())
facts['climate_ours_downtime_null'] = int(cp.downtime_days.isna().sum())
facts['climate_ours_both_null'] = int((cp.damage_usd_m.isna() & cp.downtime_days.isna()).sum())
facts['climate_all_damage_null'] = int(ca.damage_usd_m.isna().sum())
facts['climate_all_downtime_null'] = int(ca.downtime_days.isna().sum())
cov = (ours.assign(m=np.where(ours.damage_usd_m.notna(), 'damage', 'downtime'))
       .groupby(['portid', 'portname', 'm']).hazard.nunique().unstack(fill_value=0).reset_index())
cov['scenarios'] = ours.groupby('portid').scenario.nunique().reindex(cov.portid).values
cov.to_csv(OUT / 'climate_ours_hazard_coverage.csv', index=False)
grid = (ours.assign(m=np.where(ours.damage_usd_m.notna(), 'damage', 'downtime'))
        .groupby(['hazard', 'm']).portid.nunique().unstack(fill_value=0))
grid.to_csv(OUT / 'climate_ours_ports_per_hazard.csv')
# Scenario coverage per port x measure x hazard (are all 4 scenarios always present?)
sc = ours.groupby(['portid', 'measure', 'hazard']).scenario.nunique()
facts['climate_ours_hazard_series_not_4_scenarios'] = int((sc != 4).sum())

# "All hazards total" vs sum of single hazards (is the total a sum? shown, not used to fill)
single = ours[ours.hazard != 'All hazards total']
tot = ours[ours.hazard == 'All hazards total']
cmp_ = (single.groupby(['portid', 'scenario', 'measure']).value.sum().rename('sum_hazards').reset_index()
        .merge(tot[['portid', 'scenario', 'measure', 'value']].rename(columns={'value': 'total'}),
               on=['portid', 'scenario', 'measure'], how='outer'))
cmp_['ratio'] = cmp_.total / cmp_.sum_hazards
cmp_.to_csv(OUT / 'climate_total_vs_sum.csv', index=False)
facts['climate_total_vs_sum'] = {
    m: {'n': int(len(g)), 'within_1pct': int(((g.ratio - 1).abs() <= 0.01).sum()),
        'total_missing': int(g.total.isna().sum()), 'ratio_min': float(g.ratio.min()),
        'ratio_median': float(g.ratio.median()), 'ratio_max': float(g.ratio.max())}
    for m, g in cmp_.groupby('measure')}

# Check (Prep check branch): one row = n rows, n non-null damage, n non-null downtime
facts['climate_check_ours'] = {'rows': len(cp), 'damage_not_null': int(cp.damage_usd_m.notna().sum()),
                               'downtime_not_null': int(cp.downtime_days.notna().sum()),
                               'both_null': facts['climate_ours_both_null'],
                               'ports': int(cp.portid.nunique())}
pak = cp[cp.country == 'Pakistan']
facts['climate_pakistan_all_hazards'] = (pak[pak.hazard == 'All hazards total']
                                         [['portname', 'scenario', 'damage_usd_m', 'downtime_days']]
                                         .round(4).to_dict('records'))

# =========================================================================================
# straits.live oil (R-F11)
# =========================================================================================
oil = pd.read_csv(ROOT / 'data/raw/straits_live/oil.csv', dtype={'brent_symbol': str, 'wti_symbol': str})
steps['O0 input oil'] = len(oil)
assert oil.timestamp_iso.str.len().eq(24).all() and oil.timestamp_iso.str.endswith('Z').all()
assert oil.timestamp_iso.is_unique
# O1 day key: UTC day = first 10 characters of the ISO text (no time-zone conversion)
oil['day_utc'] = oil.timestamp_iso.str[:10]
steps['O1 R-F11 UTC day'] = len(oil)
# O2 last snapshot per UTC day (ISO text of one length sorts as time)
oil['last_ts'] = oil.groupby('day_utc').timestamp_iso.transform('max')
d = oil[oil.timestamp_iso == oil.last_ts].copy()
steps['O2 R-F11 keep last snapshot per day'] = len(d)
facts['oil_snapshots_per_day'] = oil.groupby('day_utc').size().describe().round(2).to_dict()
facts['oil_days'] = int(oil.day_utc.nunique())
cal = pd.date_range(oil.day_utc.min(), oil.day_utc.max(), freq='D').strftime('%Y-%m-%d')
facts['oil_calendar_days_without_snapshot'] = int((~cal.isin(oil.day_utc)).sum())
# O3 basis + rolls
def basis(s):
    return np.where(s.fillna('').eq(''), 'unlabelled', 'futures (contract)')
d = d.sort_values('day_utc').reset_index(drop=True)
d['brent_basis'] = basis(d.brent_symbol)
d['wti_basis'] = basis(d.wti_symbol)
prev = d.brent_symbol.shift(1)
d['brent_roll'] = d.brent_symbol.notna() & prev.notna() & (d.brent_symbol != prev)
prevw = d.wti_symbol.shift(1)
d['wti_roll'] = d.wti_symbol.notna() & prevw.notna() & (d.wti_symbol != prevw)
d['after_freeze'] = d.day_utc > FREEZE
steps['O3 R-F11 basis and rolls'] = len(d)
oil_daily = d[['day_utc', 'timestamp_iso', 'brent_usd', 'brent_symbol', 'brent_basis', 'brent_roll',
               'wti_usd', 'wti_symbol', 'wti_basis', 'wti_roll', 'after_freeze']].rename(
    columns={'timestamp_iso': 'close_ts_utc'})
oil_daily.to_csv(OUT / 'oil_daily_ref.csv', index=False)
facts['oil_daily_basis'] = oil_daily.brent_basis.value_counts().to_dict()
facts['oil_daily_after_freeze'] = int(oil_daily.after_freeze.sum())
facts['oil_brent_rolls'] = oil_daily[oil_daily.brent_roll][['day_utc', 'brent_symbol', 'brent_usd']].to_dict('records')
facts['oil_wti_rolls'] = oil_daily[oil_daily.wti_roll][['day_utc', 'wti_symbol', 'wti_usd']].to_dict('records')
# intraday symbol changes (evidence for the 26 Nov flicker)
multi = oil.groupby('day_utc').brent_symbol.nunique()
facts['oil_days_with_2_brent_symbols'] = multi[multi > 1].index.tolist()
mixed = oil.groupby('day_utc').brent_symbol.apply(lambda s: bool(s.isna().any() and s.notna().any()))
facts['oil_days_unlabelled_and_labelled'] = mixed[mixed].index.tolist()

# Snapshots that are a different contract than both neighbours (flicker)
o2 = oil.sort_values('timestamp_iso').reset_index(drop=True)
flick = o2[(o2.brent_symbol.notna()) & (o2.brent_symbol != o2.brent_symbol.shift(1))
           & (o2.brent_symbol != o2.brent_symbol.shift(-1)) & o2.brent_symbol.shift(1).notna()]
facts['oil_single_snapshot_flicker'] = flick[['timestamp_iso', 'brent_symbol', 'brent_usd']].to_dict('records')

# FRED comparison (overlapping days; FRED trading days only)
fred = pd.read_csv(ROOT / 'data/interim/B/p2_reference/brent_filled.csv')
fred = fred[~fred.brent_imputed.astype(str).str.lower().eq('true')][['date', 'brent_usd']].rename(
    columns={'date': 'day_utc', 'brent_usd': 'fred_brent_usd'})
cmpf = oil_daily.merge(fred, on='day_utc', how='inner')
cmpf['gap_usd'] = cmpf.brent_usd - cmpf.fred_brent_usd
cmpf['gap_pct'] = 100 * cmpf.gap_usd / cmpf.fred_brent_usd
cmpf.to_csv(OUT / 'oil_vs_fred.csv', index=False)
def gstats(g):
    return {'days': int(len(g)), 'mean_gap_usd': round(float(g.gap_usd.mean()), 3),
            'median_gap_usd': round(float(g.gap_usd.median()), 3),
            'mean_abs_gap_usd': round(float(g.gap_usd.abs().mean()), 3),
            'max_abs_gap_usd': round(float(g.gap_usd.abs().max()), 3),
            'mean_abs_gap_pct': round(float(g.gap_pct.abs().mean()), 3),
            'corr': round(float(g.brent_usd.corr(g.fred_brent_usd)), 4)}
facts['oil_vs_fred_all'] = gstats(cmpf)
facts['oil_vs_fred_by_basis'] = {k: gstats(g) for k, g in cmpf.groupby('brent_basis')}
facts['oil_vs_fred_largest'] = (cmpf.reindex(cmpf.gap_usd.abs().sort_values(ascending=False).index)
                                .head(5)[['day_utc', 'brent_symbol', 'brent_usd', 'fred_brent_usd', 'gap_usd']]
                                .round(3).to_dict('records'))
facts['oil_overlap_window'] = [cmpf.day_utc.min(), cmpf.day_utc.max()]
# Same comparison as the Prep check branch X1-X4 (raw FRED file, no freeze cut)
fr = pd.read_csv(ROOT / 'data/raw/fred/DCOILBRENTEU.csv', dtype=str, keep_default_na=False)
fr['fred_brent_usd'] = pd.to_numeric(fr.DCOILBRENTEU.replace('', np.nan))
fr = fr[fr.fred_brent_usd.notna()]
steps['X1 FRED trading days'] = len(fr)
xj = oil_daily.merge(fr.rename(columns={'observation_date': 'day_utc'})[['day_utc', 'fred_brent_usd']], on='day_utc')
steps['X2 join FRED (inner)'] = len(xj)
xj['gap_usd'] = xj.brent_usd - xj.fred_brent_usd
facts['X4_gap_by_basis'] = {k: {'n_days': int(len(g)), 'avg_gap_usd': round(float(g.gap_usd.mean()), 4),
                                'avg_abs_gap_usd': round(float(g.gap_usd.abs().mean()), 4),
                                'max_abs_gap_usd': round(float(g.gap_usd.abs().max()), 4)}
                            for k, g in xj.groupby('brent_basis')}
steps['X4 gap by basis'] = len(facts['X4_gap_by_basis'])
facts['oil_days_not_in_fred_trading'] = int((~oil_daily.day_utc.isin(fred.day_utc)).sum())

# =========================================================================================
# straits.live headlines (R-F12)
# =========================================================================================
ev = pd.read_csv(ROOT / 'data/raw/straits_live/events.csv')
steps['E0 input events'] = len(ev)
ev['day_utc'] = ev.occurred_at_iso.str[:10]
# Keyword rule (first match wins; LOWER(title), CONTAINS). Same order as build sheet E2.
RULES = [
    ('LNG', 'LNG carrier struck and on fire', ['lng', 'qatari']),
    ('SINOKOR', 'Sinokor tanker drone attack', ['sinokor', 'drone attack']),
    ('PROJECTILE', 'Tanker hit by projectile (Khor Fakkan / Fujairah)', ['projectile', 'khor fakkan', 'fujairah', 'struck in']),
    ('MINES', 'Tankers hit naval mines, fires', ['mine', 'fire', 'exploded', 'explosions']),
    ('US_MIL', 'US-Iran military actions (drones, F-16, strikes)', ['drone', 'f-16', 'u.s. strikes']),
    ('POLICY', 'Closure, market, sanctions, diplomacy', ['closure', 'oil prices', 'blocked', 'reopen', 'sanctions', 'shares']),
]
def classify(t):
    t = t.lower()
    for code, label, kws in RULES:
        if any(k in t for k in kws):
            return code
    return 'OTHER'
import sys  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from F21_write_flows_F2 import KW  # noqa: E402  (the keyword list written into the Prep flow)
assert [(c, k) for c, _, k in RULES] == KW, 'F20 RULES and F21 KW differ'
ev['incident_class'] = ev.title.map(classify)
ev['incident_group'] = ev.day_utc + ' ' + ev.incident_class
steps['E2 R-F12 keyword class and group'] = len(ev)
ev.to_csv(OUT / 'straits_events_grouped_ref.csv', index=False)
grp = (ev.groupby(['incident_group', 'day_utc', 'incident_class'], as_index=False)
       .agg(n_headlines=('title', 'count'), first_seen=('occurred_at_iso', 'min'),
            last_seen=('occurred_at_iso', 'max'), n_sources=('source_name', 'nunique'),
            n_high=('severity', lambda s: int((s == 'high').sum()))))
steps['E3 R-F12 incident groups'] = len(grp)
grp.to_csv(OUT / 'straits_incident_groups_ref.csv', index=False)
facts['events_class_counts'] = ev.incident_class.value_counts().to_dict()
facts['events_groups'] = grp.to_dict('records')
# keyword hits that a different, earlier rule took (shows where order matters)
over = []
for _, r in ev.iterrows():
    hits = [code for code, _, kws in RULES if any(k in r.title.lower() for k in kws)]
    if len(hits) > 1:
        over.append({'title': r.title, 'hits': hits, 'chosen': r.incident_class})
facts['events_multi_rule_hits'] = over
facts['events_lat_lng_all_null'] = bool(ev.lat.isna().all() and ev.lng.isna().all())
facts['events_description_null'] = int(ev.description.isna().sum())
facts['events_day_range'] = [ev.day_utc.min(), ev.day_utc.max()]

json.dump({'steps': steps, 'facts': facts}, open(OUT / 'expected_counts.json', 'w', encoding='utf-8'),
          indent=2, ensure_ascii=False, default=str)
for k, v in steps.items():
    print(f'{k:55s} {v:>7,}')
print('written to', OUT)


# =========================================================================================
# Checkpoint page reports/checkpoints/CP2-F2-buildsheet.html (evidence; nothing decided)
# =========================================================================================
def build_page():
    import base64
    import html
    import io
    import subprocess
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    esc = html.escape

    def png(fig):
        b = io.BytesIO()
        fig.savefig(b, format='png', dpi=110, bbox_inches='tight')
        plt.close(fig)
        return '<img src="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '">'

    def table(df, n=None):
        if n:
            df = pd.concat([df.head(n), df.tail(n)]) if len(df) > 2 * n else df
        return df.to_html(index=False, classes='t', na_rep='NULL', float_format=lambda v: f'{v:,.4f}')

    def profile(df):
        rows = []
        for col in df.columns:
            s = df[col]
            num = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
            rows.append({'field': col, 'dtype': str(s.dtype), 'null': int(s.isna().sum()),
                         'distinct': int(s.nunique()),
                         'min': (f'{s.min():,.4f}' if num else str(s.dropna().min())) if s.notna().any() else '',
                         'max': (f'{s.max():,.4f}' if num else str(s.dropna().max())) if s.notna().any() else ''})
        return pd.DataFrame(rows).to_html(index=False, classes='t')

    # --- charts
    tot = cp[cp.hazard == 'All hazards total'].copy()
    order = ['Present', 'RCP2.6', 'RCP4.5', 'RCP8.5']
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, col, lab in [(axes[0], 'damage_usd_m', 'Damage, USD million per year'),
                         (axes[1], 'downtime_days', 'Downtime, days per year')]:
        for sc_i, sc_ in enumerate(order):
            v = tot[tot.scenario == sc_]
            ax.scatter(np.full(len(v), sc_i) + np.random.default_rng(1).uniform(-.15, .15, len(v)), v[col],
                       s=12, color='#9aa4ae')
            pk = v[v.country == 'Pakistan']
            ax.scatter(np.full(len(pk), sc_i), pk[col], s=40, color='#d1495b', zorder=3)
        ax.set_xticks(range(4), order); ax.set_yscale('log'); ax.set_title(lab + ' (All hazards total, log)')
    axes[0].scatter([], [], color='#d1495b', label='Karachi, Muhammad Bin Qasim'); axes[0].legend(fontsize=8)
    ch_clim = png(fig)

    cov_grid = ours.assign(m=np.where(ours.damage_usd_m.notna(), 'damage', 'downtime'))
    hz = [h for h in clim.hazard.unique() if h != 'All hazards total']
    gport = cov_grid.groupby(['portname', 'm']).hazard.apply(set).unstack()
    fig, ax = plt.subplots(figsize=(12, 9))
    mat = np.array([[(h in (gport.loc[p, 'damage'] if isinstance(gport.loc[p, 'damage'], set) else set())) * 1
                     + (h in (gport.loc[p, 'downtime'] if isinstance(gport.loc[p, 'downtime'], set) else set())) * 2
                     for h in hz] for p in gport.index])
    from matplotlib.colors import ListedColormap
    ax.imshow(mat, aspect='auto', cmap=ListedColormap(['#ffffff', '#7fb3d5', '#f5b041', '#1f618d']), vmin=0, vmax=3)
    ax.set_xticks(range(len(hz)), hz, rotation=30, ha='right', fontsize=8)
    ax.set_yticks(range(len(gport.index)), gport.index, fontsize=6)
    ax.set_title('Hazards modelled per port (our 63): white none, light blue damage only, orange downtime only, dark both')
    ch_cov = png(fig)

    od = oil_daily.copy(); od['d'] = pd.to_datetime(od.day_utc)
    fr2 = fred.copy(); fr2['d'] = pd.to_datetime(fr2.day_utc); fr2 = fr2[fr2.d >= od.d.min()]
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True, gridspec_kw={'height_ratios': [3, 1.3]})
    ax = axes[0]
    ax.plot(fr2.d, fr2.fred_brent_usd, color='#333', lw=1.2, label='FRED Brent spot (trading days, to 27 Nov)')
    for b_, colr in [('unlabelled', '#f39c12'), ('futures (contract)', '#2471a3')]:
        v = od[od.brent_basis == b_]
        ax.scatter(v.d, v.brent_usd, s=9, color=colr, label=f'straits.live Brent close: {b_}')
    ax.plot(od.d, od.wti_usd, color='#7d3c98', lw=.8, alpha=.6, label='straits.live WTI close')
    for _, r in od[od.brent_roll].iterrows():
        ax.axvline(r.d, color='#2471a3', ls=':', lw=.8)
        ax.text(r.d, 0.98, r.brent_symbol.split('.')[0], rotation=90, fontsize=7, transform=ax.get_xaxis_transform(),
                va='top', ha='right', color='#2471a3')
    ax.axvline(pd.Timestamp(FREEZE), color='#c0392b', lw=1); ax.legend(fontsize=7, loc='lower left')
    ax.set_ylabel('USD per barrel'); ax.set_title('Daily close per UTC day (R-F11); dotted = Brent contract roll; red = freeze')
    cm = cmpf.copy(); cm['d'] = pd.to_datetime(cm.day_utc)
    axes[1].bar(cm.d, cm.gap_usd, color=np.where(cm.brent_basis == 'unlabelled', '#f39c12', '#2471a3'))
    axes[1].axhline(0, color='#333', lw=.6); axes[1].set_ylabel('close − FRED, USD')
    ch_oil = png(fig)

    evp = ev.copy(); evp['t'] = pd.to_datetime(evp.occurred_at_iso)
    classes = [c for c, _, _ in RULES] + ['OTHER']
    fig, ax = plt.subplots(figsize=(12, 3.6))
    for i, cl in enumerate(classes):
        v = evp[evp.incident_class == cl]
        ax.scatter(v.t, np.full(len(v), i), s=30, alpha=.7)
    ax.axvline(pd.Timestamp('2026-12-08', tz='UTC'), color='#999', ls='--', lw=.8)
    ax.set_yticks(range(len(classes)), classes); ax.set_title('52 headlines by incident_class; dashed = UTC midnight (splits groups)')
    ch_ev = png(fig)

    # --- flow scans
    scans = {}
    for fl in ['flow_climate.tfl', 'flow_straits.tfl']:
        r = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts/P00_scan_tfl_expressions.py'),
                            str(ROOT / 'prep' / fl)], capture_output=True, text=True, encoding='utf-8')
        scans[fl] = (r.returncode, r.stdout.split('== ', 1)[-1])

    groups_html = ''
    for _, g in grp.iterrows():
        hs = ev[ev.incident_group == g.incident_group]
        groups_html += (f'<h3>{esc(g.incident_group)} · {g.n_headlines} headlines · {g.n_sources} sources · '
                        f'{g.first_seen[11:16]}–{g.last_seen[11:16]} UTC</h3>'
                        + hs[['occurred_at_iso', 'severity', 'source_name', 'title']].to_html(index=False, classes='t'))
    multi_html = pd.DataFrame([{'title': m['title'], 'classes matched': ', '.join(m['hits']),
                                'chosen': m['chosen']} for m in facts['events_multi_rule_hits']]).to_html(
        index=False, classes='t')

    steps_html = pd.DataFrame([{'step': k, 'rows': f'{v:,}'} for k, v in steps.items()]).to_html(index=False, classes='t')
    tvs = pd.DataFrame([dict(measure=k, **v) for k, v in facts['climate_total_vs_sum'].items()]).to_html(index=False, classes='t')
    x4 = pd.DataFrame([dict(brent_basis=k, **v) for k, v in facts['X4_gap_by_basis'].items()]).to_html(index=False, classes='t')
    rolls = pd.DataFrame(facts['oil_brent_rolls']).to_html(index=False, classes='t')
    largest = pd.DataFrame(facts['oil_vs_fred_largest']).to_html(index=False, classes='t')
    absent = missing_ports.to_html(index=False, classes='t')
    a_all = facts['oil_vs_fred_all']

    qs = [
        ('Q-F2-1', 'Climate scope for 2.4: our ports only, or also all 1,332 PortWatch ports for a regional/world comparison?',
         ['A · Our 63 ports only (`climate_ports_clean`, 1,352 rows). Delete C6–C7f and the two all-ports outputs.',
          'B · Also `climate_all_ports_clean` (26,954 rows, `in_study` flag) so 2.4 can place Karachi and Qasim against the regional or world median.',
          'C · All ports only, filtered in Tableau.'],
         'B: costs two outputs; the comparison is what makes "how exposed is Pakistan" readable.'),
        ('Q-F2-2', 'Port names in the climate output: PortWatch spelling (`Bamdar-E Shahid Reajie`, `Muhamamad Bin Qasim`) or our `port_name_std`?',
         ['A · Keep `portname` as in the raw file (join by `portid` in Tableau to show `port_name_std`).',
          'B · Bring `port_name_std` (and `zone`) from `dim_port_typed` in step D1/C3 (D1 keeps 3 fields instead of 1); 63 ports affected.'],
         'B for the 63-port output; the raw `portname` stays next to it.'),
        ('Q-F2-3', 'Output file names in data/clean.',
         ['A · `climate_ports_clean`, `climate_all_ports_clean`, `oil_daily_clean`, `straits_headlines_grouped`, `straits_incident_groups` (as written).',
          'B · Other names (say which); F21 changes one line each.'],
         'A.'),
        ('Q-F2-4', 'straits.live oil after the 27 Nov freeze (9 daily closes, 29 Nov – 8 Dec; also all 52 headlines are 7–8 Dec).',
         ['A · Keep all 193 days with `after_freeze` flag (as written); Tableau filters.',
          'B · Cut oil at 27 Nov like every other series (D-09): 184 days; headlines kept (they are the dedup demo).',
          'C · Cut both (the headline file would be empty).'],
         'A: the flag keeps the freeze visible without losing the 3.4 demo; B if the group wants one rule for all.'),
        ('Q-F2-5', 'Daily close on a roll-flicker day: 26 Nov closes on a single BZG27 snapshot (91.67) between BZF27 snapshots (~96); 27 Aug closes on a single early BZX26 snapshot.',
         ['A · Keep the last snapshot as R-F11 says; annotate the 26–27 Nov dip in 3.1 (`brent_roll` shows it).',
          'B · Daily close = last snapshot of the day whose symbol is the day\'s most frequent symbol (26 Nov → 96.12 BZF27; 27 Aug → 89.59 BZV26; also 28 Aug and 30 Nov, where most snapshots are still the old contract, so those rolls move one day later). Changes 4 closes; adds an aggregate + join in Prep.',
          'C · Drop the two days from the Brent line (2 rows).'],
         'A (no rows changed, rule stays simple); B if the line is shown at daily resolution in late November.'),
        ('Q-F2-6', 'Headline grouping key (R-F12).',
         ['A · UTC date + keyword class (as written): 11 groups; the mine and LNG stories each split at midnight UTC.',
          'B · Keyword class only: 7 groups (one per story across 7–8 Dec).',
          'C · A, plus a reviewer pass on the 8 multi-match titles (table below) with a small override file.'],
         'A as R-F12 is worded; B reads better in 3.4 because each story is one incident.'),
        ('Q-F2-7', 'Empty columns in events.csv: `lat`, `lng` empty in all 52 rows; `description` empty in 43.',
         ['A · Keep all fields (as written).', 'B · Remove `lat`, `lng` in E2 (always empty); keep `description`.'],
         'B (no information lost).'),
    ]
    q_html = ''.join(
        f'<div class="q"><b>{q}: {esc(t)}</b><ul>' + ''.join(f'<li>{esc(o_)}</li>' for o_ in opts)
        + f'</ul><i>Agent\'s suggestion (not applied): {esc(s)}</i><br>Status: WAITING</div>'
        for q, t, opts, s in qs)

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>CP2-F2-buildsheet · F2 · Checkpoint</title>
<style>
body{{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1150px;margin:24px auto;padding:0 16px;color:#1b1f24}}
h1{{font-size:22px;margin:0}} h2{{font-size:18px;border-bottom:2px solid #e4e7eb;padding-bottom:4px;margin-top:32px}} h3{{font-size:14px;margin:18px 0 4px}}
.meta{{color:#57606a;font-size:13px}}
.stop{{background:#fff4e5;border:2px solid #e8a33d;padding:12px 16px;border-radius:8px;font-weight:600}}
table.t{{border-collapse:collapse;font-size:12px;margin:8px 0;width:100%}}
table.t th,table.t td{{border:1px solid #d0d7de;padding:3px 6px;text-align:left;vertical-align:top}}
table.t th{{background:#f6f8fa}} img{{max-width:100%;border:1px solid #e4e7eb}}
.q{{border-left:4px solid #0969da;background:#f6f8fa;padding:8px 12px;margin:12px 0}}
code,pre{{background:#f6f8fa;padding:1px 4px;font-size:12px}} pre{{padding:8px;overflow-x:auto;white-space:pre-wrap}}
</style></head><body>
<h1>CP2-F2-buildsheet · Climate scenarios and straits.live: build sheets, reference, Prep flows</h1>
<p class="meta">Lane F2 · Agent Claude Opus 5.5 · Generated 8 Dec 2026 · Scripts: <code>F20_reference_climate_straits.py, F21_write_flows_F2.py</code> · Reviewer: Saneha</p>
<div class="stop">⏸ STOPPED: waiting for approval. Flows are written, not run. Nothing written to data/clean. Rules R-F7–R-F9, R-F11, R-F12 are the design-v2 proposals; Q-F2-1 … Q-F2-7 are open.</div>

<h2>1. What I did</h2>
<ul>
<li>Profiled the three raw files and wrote a Python reference that mirrors each Prep step (<code>data/interim/F/p2_reference_2/</code>, counts in <code>expected_counts.json</code>).</li>
<li>Wrote <code>prep/build_sheet_climate.md</code> and <code>prep/build_sheet_straits.md</code> (step tables in the Brent-sheet format, feasibility tag per rule).</li>
<li>Generated <code>prep/flow_climate.tfl</code> (11 steps) and <code>prep/flow_straits.tfl</code> (17 steps) with <code>P_tfl_lib.py</code>; both pass <code>P00_scan_tfl_expressions.py</code> (exit {scans['flow_climate.tfl'][0]} / {scans['flow_straits.tfl'][0]}).</li>
</ul>
<h3>Expected row count after every step</h3>{steps_html}

<h2>2. Climate (R-F7, R-F8, R-F9) → visual 2.4</h2>
<ul>
<li><code>measure</code> and <code>unit</code> are one to one (damages ↔ USD per year 22,318 rows; downtime ↔ Days per year 18,707). The pivot puts each unit in its own column: <code>damage_usd_m</code> (÷ 1,000,000) and <code>downtime_days</code>.</li>
<li><b>63 of our 70 ports</b> are in the file. Absent (no rows at all, so no climate value in 2.4):</li></ul>{absent}
<ul><li>Missing hazards stay NULL (R-F9): of 1,352 rows, damage NULL 200, downtime NULL 492, never both. No hazard series lacks a scenario.</li>
<li><code>All hazards total</code> = sum of the single hazards in every case (so 2.4 can use the total row as is):</li></ul>{tvs}
{ch_clim}{ch_cov}
<h3>climate_ports_clean (reference): profile, first and last 10 rows</h3>{profile(cp)}{table(cp, 10)}
<h3>climate_all_ports_clean (reference, pending Q-F2-1): profile</h3>{profile(ca)}

<h2>3. straits.live oil (R-F11, C-6) → visual 3.1</h2>
<ul>
<li>3,687 snapshots on 193 UTC days (1–24 per day, median 24); 25 calendar days in 5 May – 8 Dec have none (nothing filled). Daily close = last snapshot per UTC day, taken from the ISO <b>text</b> (no time-zone conversion).</li>
<li><code>brent_basis</code>: 116 days <code>futures (contract)</code>, 77 days <code>unlabelled</code> (5 May – 29 Jul). WTI the same days.</li>
<li>Brent contract rolls in the daily closes (7), incl. a <b>one-snapshot flicker</b> on 26 Nov (Q-F2-5):</li></ul>{rolls}
<ul><li><b>Gap to FRED Brent spot</b>, overlapping FRED trading days up to the freeze: {a_all['days']} days, mean {a_all['mean_gap_usd']} USD, mean |gap| {a_all['mean_abs_gap_usd']} USD ({a_all['mean_abs_gap_pct']} %), max |gap| {a_all['max_abs_gap_usd']}, correlation {a_all['corr']}. Unlabelled months track FRED (mean |gap| 2.58); futures months sit far below spot (backwardation during the crisis). The Prep check branch X1–X4 (raw FRED, no cut, 144 days):</li></ul>{x4}
<p>Largest gaps:</p>{largest}
{ch_oil}
<h3>oil_daily_clean (reference): profile, first and last 10 rows</h3>{profile(oil_daily)}{table(oil_daily, 10)}

<h2>4. straits.live headlines (R-F12) → visual 3.4</h2>
<p>52 headlines, 7 Dec 15:46 → 8 Dec 08:30 UTC. Keyword rule (first match wins) in <code>build_sheet_straits.md</code> step E2. Classes: {esc(json.dumps(facts['events_class_counts']))}.</p>
{ch_ev}
<h3>Titles that match more than one class (order decides)</h3>{multi_html}
<h3>Every incident group with its headlines (11 groups)</h3>{groups_html}

<h2>5. Prep flow format notes (for <code>tfl_format_notes.md</code>; not edited there)</h2>
<ul>
<li><b>No skeleton.</b> No <code>skeleton_climate.tfl</code> / <code>skeleton_straits.tfl</code> exists, so F21 builds a <i>synthetic</i> skeleton: Input nodes are copies of the Prep-saved <code>.v1.LoadCsv</code> node of <code>skeleton_chokepoints.tfl</code> (sampling Use all data, <code>textQualifier "A"</code>, locale, charset kept) with new id, connection and <code>fields</code>; Output nodes are copies of Prep-saved <code>WriteToCsv</code>/<code>WriteToHyper</code> (Hyper with <code>tdsOutput</code>). The DCOILBRENTEU and dim_port fields are copied from the Prep-saved skeletons. §7 records that hand-written Inputs once showed 0 fields; this build follows a Prep-saved node key for key, but <b>it is not proven</b>.</li>
<li><b>Fallback:</b> if a step shows 0 fields or Prep refuses an Input, open Prep, make a flow with only the Inputs (3 for straits, 2 for climate; Use all data; <code>timestamp_iso</code>/<code>occurred_at_iso</code> as String) and the Outputs with the build sheet paths, save it as <code>prep/skeleton_climate.tfl</code> / <code>prep/skeleton_straits.tfl</code>, and re-run <code>F21_write_flows_F2.py</code>: it uses a saved skeleton when one exists. Output node names must keep the file names (the script finds outputs by file name).</li>
<li>Field types declared: strings <code>LEN_RUS</code>, decimals <code>real</code>, <code>ObjectId</code> <code>integer</code>, <code>timestamp_iso</code>/<code>occurred_at_iso</code> <b>string</b> on purpose (a date-time would be shifted to UTC+5), <code>lat</code>/<code>lng</code> of events string (always empty). Headers are checked against the CSVs before writing.</li>
<li><b>Pivot step not used.</b> The installed Prep stores Rows-to-Columns as <code>.v2018_3_3.SuperPivot</code> → <code>.v2018_3_3.Pivot</code> with <code>pivotColumnName</code>, <code>aggregateColumnName</code>, <code>defaultAggregation</code>, <code>newPivotColumns</code> (entries with <code>newColumnName</code>), <code>pivotGroupingColumns</code>; the value key of a <code>newPivotColumns</code> entry is a <code>StringParameter</code> whose JSON shape was not readable. So R-F7 is built as Clean (IF per unit) + Aggregate MAX; the sheet's P-alt gives the clicks for the Pivot step.</li>
<li>Joins: inputs link with <code>Left</code>/<code>Right</code>; D1 (port key) feeds two joins as Right. Duplicate field names after a join are avoided by reducing <code>dim_port_typed</code> to <code>port_id</code> first.</li>
<li>Each FIXED / LOOKUP field is alone in its own Clean step (O2, O5, O6), as in the Brent flow.</li>
<li>New syntax for our flows (P00 lists it): <code>LEFT</code>, <code>LOWER</code>, <code>CONTAINS</code>, <code>IF/ELSEIF/ELSE/END</code>, <code>IFNULL</code>, <code>FLOAT</code>, <code>ABS</code>, <code>NOT</code>, <code>/</code>; aggregates MAX, MIN, AVG, COUNTD; MAX/MIN of a String inside FIXED and in Aggregate (confirm on screen).</li>
</ul>
<h3>P00 scan output</h3><pre>{esc(scans['flow_climate.tfl'][1])}</pre><pre>{esc(scans['flow_straits.tfl'][1])}</pre>

<h2>6. Open questions</h2>{q_html}
<h2>7. Files</h2>
<ul><li><code>prep/build_sheet_climate.md</code>, <code>prep/build_sheet_straits.md</code></li>
<li><code>prep/flow_climate.tfl</code>, <code>prep/flow_straits.tfl</code></li>
<li><code>data/interim/F/p2_reference_2/</code>: {', '.join(sorted(p.name for p in OUT.iterdir()))}</li>
<li><code>reports/pending_decisions_F2.md</code>, <code>reports/agent_log_F2.md</code></li></ul>
</body></html>"""
    out = ROOT / 'reports' / 'checkpoints' / 'CP2-F2-buildsheet.html'
    out.write_text(page, encoding='utf-8')
    print('wrote', out)


if (ROOT / 'prep' / 'flow_climate.tfl').exists() and (ROOT / 'prep' / 'flow_straits.tfl').exists():
    build_page()
