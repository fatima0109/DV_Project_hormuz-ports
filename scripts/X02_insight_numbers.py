"""X02 · Recompute the View 1 and View 3 insight numbers (docs/phases/phase6_insights_v2.md) from the
frozen Phase 3 outputs in data/clean (.hyper, read through A_hyper on a copy). Prints only.
View 2 and 3.2/3.3 numbers come from Phase 2 clean files the merge did not change."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from A_hyper import read_hyper

CLEAN = Path(__file__).resolve().parents[1] / 'data' / 'clean'
cd = read_hyper(CLEAN / 'chokepoint_day.hyper')[2]
inc = read_hyper(CLEAN / 'incidents_clean.hyper')[2]
SHOCK = pd.Timestamp('2026-02-28')
cd['period'] = pd.cut(cd['date'], [pd.Timestamp('2024-12-31'), SHOCK - pd.Timedelta(days=1), pd.Timestamp('2026-11-27')],
                      labels=['base', 'after'])

print('I-1.1 mean transits/day, base = 1 Jan 2025 - 27 Feb 2026, after = 28 Feb - 27 Nov 2026')
m = cd.dropna(subset=['period']).groupby(['choke_name', 'period'], observed=True)['n_total'].mean().unstack()
m['change_%'] = (m['after'] / m['base'] - 1) * 100
print(m.round(1).to_string())

h = cd[cd.choke_name == 'Strait of Hormuz'].copy()
print('\nI-1.2 Hormuz quarterly means 2026')
q = h[h.date.dt.year == 2026].groupby(h.date.dt.quarter)['n_total'].mean().round(1)
print(q.to_string())
print('by phase:', h[h.date >= SHOCK].groupby('crisis_phase')['n_total'].mean().round(1).to_dict())

print('\nI-1.3 Hormuz tanker share of transits')
for lab, d in (('2025', h[h.date.dt.year == 2025]), ('after', h[h.date >= SHOCK])):
    print(f'  {lab}: {100 * d.n_tanker.sum() / d.n_total.sum():.1f}%')

print('\nI-1.4 Hormuz daily distribution')
for lab, d in (('2025', h[h.date.dt.year == 2025]), ('after', h[h.date >= SHOCK])):
    s = d.n_total
    print(f'  {lab}: median {s.median():.0f}, IQR {s.quantile(.25):.0f}-{s.quantile(.75):.0f}, '
          f'min {s.min()}, max {s.max()}, low_confidence days {int(d.low_confidence.sum())} of {len(d)}')

print('\nI-3.1 Hormuz weekly transits vs Brent (2026, Brent on trading days only)')
y = h[h.date.dt.year == 2026].copy()
y['week'] = y.date.dt.to_period('W-SUN')
w = pd.DataFrame({'transits': y.groupby('week').n_total.mean(),
                  'brent': y[~y.brent_imputed.astype(bool)].groupby('week').brent_usd.mean()}).dropna()
print(f'  weeks {len(w)}, r = {w.transits.corr(w.brent):.2f}')
top = y.loc[y.brent_usd.idxmax()]
print(f'  Brent max {top.brent_usd:.2f} USD on {top.date.date()}')

print('\nI-3.4 incidents')
print(f'  total {len(inc)}; zones {inc.incident_zone.value_counts().head(4).to_dict()}')
print(f'  event types {inc.event_type_cat.value_counts().head(3).to_dict()}')
print(f'  vessel types {inc.vessel_type_cat.value_counts().head(3).to_dict()}')
