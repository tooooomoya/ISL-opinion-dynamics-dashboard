"""Assemble per-setting (mean over seeds) dataset in the 19-dim unit cube for GP fitting.

Sources: (a) results/mobo_sobol_20261030 (new Sobol, 3 seeds); (b) results/calibration_raw_reduced_20261029
(existing raw-fit 20k runs, 13 dims searched; other dims at their recorded fixed values).
Modelled metrics (smooth): log(extreme/neutral ratio), within-bin Gini (original+reshare), root Q, log W loss.
Targets are applied later: ext 1.739, Gini 0.68494, Q 0.4783.
"""
import json, glob, math
from pathlib import Path
import numpy as np, pandas as pd
import sys; sys.path.insert(0, str(Path(__file__).parent))
from mobo_sobol_explore import SPACE, NAMES

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'results/calibration_raw_reduced_20261029'
HET = ROOT / 'docs/report/existing-heterogeneity-search-2026-10-30/per_seed_heterogeneity.csv'


def encode(p):
    """Inverse of mobo_sobol_explore.decode -> unit cube."""
    u = []
    for name, lo, hi, sc in SPACE:
        x = p[name]
        if sc in ('lin', 'int'): v = (x - lo) / (hi - lo)
        elif sc == 'sq': v = math.sqrt(max(0., (x - lo) / (hi - lo)))
        else: v = (math.log(x) - math.log(lo)) / (math.log(hi) - math.log(lo))
        u.append(min(1., max(0., v)))
    return u


def old_params(t):
    p = {n: t[n] for n in NAMES if n in t}
    p['rec_fraction'] = t['w_rec'] / 10
    s = t['trend_share'] + t['foryou_share']
    p['feed_u'] = s * s; p['feed_v'] = t['foryou_share'] / s if s > 0 else .5
    return p


def load():
    rows = []
    for f in glob.glob(str(ROOT / 'results/mobo_sobol_20261030/jobs/*.json')):
        j = json.load(open(f))
        if j['status'] != 'ok': continue
        rows.append(dict(src='sobol', net=j['network'], cond=f"s{j['point_index']}", ext=j['all_neutral_ratios'][0],
            W=j['all_activity_loss'], Q=j['root']['q'], G=j['all_within_gini'], seed=j['seed'], **{f'u{i}': v for i, v in enumerate(encode(j['params']))}))
    het = pd.read_csv(HET).set_index('key')
    for net in ['hkshuf', 'random', 'dcsbm']:
        for f in glob.glob(str(OLD / net / 'jobs/*.json')):
            j = json.load(open(f))
            if j['status'] != 'ok' or j['steps'] != 20000 or j['key'] not in het.index: continue
            t = j['tokens']
            rows.append(dict(src='old', net=net, cond=het.loc[j['key'], 'condition'], ext=j['all_neutral_ratios'][0],
                W=j['all_activity_loss'], Q=j['root']['q'], G=het.loc[j['key'], 'all_within_gini'], seed=j['seed'],
                **{f'u{i}': v for i, v in enumerate(encode(old_params({**t, **{k: t.get(k, d) for k, d in dict(q_eta=.1, recog_mix=.5, recog_lambda=2., feed_capacity=10).items()}})))}))
    d = pd.DataFrame(rows)
    d['logext'] = np.log(d.ext.clip(.1, 6)); d['logW'] = np.log(d.W)
    U = [f'u{i}' for i in range(len(NAMES))]
    return d.groupby(['net', 'src', 'cond'])[U + ['logext', 'G', 'Q', 'logW']].mean().reset_index(), U


if __name__ == '__main__':
    m, U = load(); m.to_csv(ROOT / 'docs/report/2026-10-30-gp-mobo-dataset.csv', index=False)
    print(m.groupby(['net', 'src']).size().unstack()); print(m[['logext', 'G', 'Q', 'logW']].describe().round(2))
