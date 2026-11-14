"""Partial feed sensitivities from the existing compatible Sobol sweep; no simulations."""
import os
for _key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_key] = '1'

import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.metrics import r2_score
from sklearn.model_selection import KFold

from mobo_dataset import encode
from mobo_sobol_explore import NAMES

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results/mobo_sobol_20261030'
REFERENCE = ROOT / 'results/low_cost_sbm_confirmation_20261106'
OUT = ROOT / 'docs/report/feed-sweep-partial-sensitivity-2026-11-12'
FEATURES = NAMES[:17] + ['algorithmic_share', 'foryou_share']
OUTCOMES = ['neutral_activity', 'left_extreme_activity', 'right_extreme_activity',
            'left_extreme_over_neutral', 'right_extreme_over_neutral']
BOOT_LINEAR = 1500
BOOT_TREE = 120


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load():
    manifest = {str(p.relative_to(SOURCE)): sha(p) for p in (SOURCE / 'source').rglob('*.java')}
    assert manifest and all((REFERENCE / p).exists() and sha(REFERENCE / p) == h for p, h in manifest.items())
    assert sha(SOURCE / 'calibration_metrics.py') == sha(REFERENCE / 'calibration_metrics.py')
    records = []
    for path in sorted((SOURCE / 'jobs').glob('*.json')):
        j = json.loads(path.read_text())
        assert j['status'] == 'ok' and j['steps'] == 20000
        p = j['params']
        a = np.asarray(j['all_rates'])
        assert np.all(a[[0, 3, 6]] > 0)
        record = dict(network=j['network'], point=j['point_index'], seed=j['seed'],
                      valid=j['valid'], left_rate=a[0], neutral_rate=a[3], right_rate=a[6],
                      **dict(zip(NAMES[:17], encode(p)[:17])),
                      algorithmic_share=np.sqrt(p['feed_u']),
                      foryou_share=np.sqrt(p['feed_u'])*p['feed_v'], capacity=p['feed_capacity'],
                      nonfeed_signature=json.dumps({k: p[k] for k in NAMES[:17]}, sort_keys=True))
        records.append(record)
    raw = pd.DataFrame(records)
    assert len(raw) == 2304 and not raw.duplicated(['network', 'point', 'seed']).any()
    assert raw.groupby(['network', 'point']).size().eq(3).all()
    mean = raw.groupby(['network', 'point']).mean(numeric_only=True).reset_index()
    mean['nonfeed_signature'] = raw.groupby(['network', 'point']).nonfeed_signature.first().values
    pairs = []
    for (net, signature), g in mean.groupby(['network', 'nonfeed_signature']):
        if len(g) > 1:
            pairs.append(dict(network=net, settings=len(g), points=g.point.tolist()))
    raw.to_csv(OUT / 'per_seed_input.csv', index=False)
    mean.to_csv(OUT / 'per_setting_input.csv', index=False)
    (OUT / 'provenance.json').write_text(json.dumps(dict(source=str(SOURCE.relative_to(ROOT)),
        reference=str(REFERENCE.relative_to(ROOT)), source_java_sha256=manifest,
        measurement_sha256=sha(SOURCE / 'calibration_metrics.py'),
        jobs=2304, settings=768, distinct_parameter_vectors=256, seeds_per_setting=3,
        all_successful=True, calibration_invalid=int((~raw.valid).sum()),
        exact_nonfeed_matched_groups=pairs,
        recent_matched_experiment_excluded_from_training=True,
        adaptive_BO_and_confirmation_runs_excluded_from_primary_analysis=True), indent=2)+'\n')
    return mean


def transform_y(d):
    # Joint targets ensure activity and relative-advantage sensitivities are algebraically consistent.
    neutral = np.log(d.neutral_rate.to_numpy())
    return np.column_stack([neutral,
        np.log(d.left_rate.to_numpy())-neutral,
        np.log(d.right_rate.to_numpy())-neutral])


def expand(a):
    return np.column_stack([a[:, 0], a[:, 0]+a[:, 1], a[:, 0]+a[:, 2], a[:, 1], a[:, 2]])


def fit_tree(x, y, seed, trees=300):
    mu, sd = y.mean(0), y.std(0)
    model = ExtraTreesRegressor(n_estimators=trees, min_samples_leaf=4,
                               max_features=1., random_state=seed, n_jobs=1)
    model.fit(x, (y-mu)/sd)
    return model, mu, sd


def predict(model, mu, sd, x):
    return model.predict(x)*sd+mu


def perturb(x, capacities):
    capacity = np.asarray(capacities, dtype=int)
    f, a = x[:, -1], x[:, -2]
    fy = np.floor(f*capacity+1e-12).astype(int)
    trend = np.floor((a-f)*capacity+1e-12).astype(int)
    step = np.maximum(1, np.rint(.05*capacity).astype(int))
    lo_slots = np.maximum(0, fy-step)
    hi_slots = np.minimum(fy+trend, fy+step)
    keep = hi_slots > lo_slots
    lo, hi = x.copy(), x.copy()
    # Integer shifts retain the original fractional slot remainders, preserving chronology exactly.
    lo[:, -1] += (lo_slots-fy)/capacity
    hi[:, -1] += (hi_slots-fy)/capacity
    for xx in (lo, hi):
        assert np.all(xx[:, -1] >= -1e-12) and np.all(xx[:, -1] <= xx[:, -2]+1e-12)
        new_fy = np.floor(xx[:, -1]*capacity+1e-10).astype(int)
        new_trend = np.floor((xx[:, -2]-xx[:, -1])*capacity+1e-10).astype(int)
        assert np.all(new_fy+new_trend == fy+trend)
    return lo[keep], hi[keep], keep, (hi[keep, -1]-lo[keep, -1])


def collect_effect(records, network, method, values, boots):
    for k, outcome in enumerate(OUTCOMES):
        lower, upper = np.quantile(boots[:, k], [.025, .975])
        records.append(dict(network=network, method=method, outcome=outcome,
                            log_change_per_10pp=.1*values[k],
                            percent_change=100*np.expm1(.1*values[k]),
                            bootstrap_low=100*np.expm1(.1*lower),
                            bootstrap_high=100*np.expm1(.1*upper)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = load()
    effects, quality, local_rows, subgroup_rows, oof_rows = [], [], [], [], []
    for network, g in d.groupby('network'):
        g = g.reset_index(drop=True)
        x = g[FEATURES].to_numpy()
        y = transform_y(g)
        observed = expand(y)
        design = np.column_stack([np.ones(len(g)), x])
        coeff = np.linalg.lstsq(design, y, rcond=None)[0]
        linear_effect = expand(coeff[-1:])[0]
        rng = np.random.default_rng(20261112)
        linear_boot = []
        for _ in range(BOOT_LINEAR):
            idx = rng.integers(0, len(g), len(g))
            b = np.linalg.lstsq(design[idx], y[idx], rcond=None)[0]
            linear_boot.append(expand(b[-1:])[0])
        collect_effect(effects, network, 'adjusted_linear', linear_effect, np.asarray(linear_boot))

        pred_linear, pred_tree = np.zeros_like(y), np.zeros_like(y)
        for fold, (train, test) in enumerate(KFold(5, shuffle=True, random_state=20261112).split(x)):
            b = np.linalg.lstsq(design[train], y[train], rcond=None)[0]
            pred_linear[test] = design[test]@b
            m, mu, sd = fit_tree(x[train], y[train], 100+fold)
            pred_tree[test] = predict(m, mu, sd, x[test])
        for method, pred in [('adjusted_linear', pred_linear), ('nonlinear_finite_difference', pred_tree)]:
            for k, outcome in enumerate(OUTCOMES):
                quality.append(dict(network=network, method=method, outcome=outcome,
                                    held_out_R2=r2_score(observed[:, k], expand(pred)[:, k])))
            for k in range(len(g)):
                oof_rows.append(dict(network=network, point=int(g.iloc[k].point), method=method,
                                     **{f'observed_{outcome}': float(observed[k, j]) for j, outcome in enumerate(OUTCOMES)},
                                     **{f'predicted_{outcome}': float(expand(pred)[k, j]) for j, outcome in enumerate(OUTCOMES)}))

        lo, hi, keep, width = perturb(x, g.capacity)
        model, mu, sd = fit_tree(x, y, 20261112, trees=600)
        slopes = expand((predict(model, mu, sd, hi)-predict(model, mu, sd, lo))/width[:, None])
        tree_boot = []
        for b in range(BOOT_TREE):
            idx = rng.integers(0, len(g), len(g))
            bm, bmu, bsd = fit_tree(x[idx], y[idx], b, trees=180)
            bslope = expand((predict(bm, bmu, bsd, hi)-predict(bm, bmu, bsd, lo))/width[:, None])
            ev = rng.integers(0, len(slopes), len(slopes))
            tree_boot.append(bslope[ev].mean(0))
        collect_effect(effects, network, 'nonlinear_finite_difference', slopes.mean(0), np.asarray(tree_boot))
        active = g.loc[keep].reset_index(drop=True)
        for i, row in active.iterrows():
            local_rows.append(dict(network=network, point=int(row.point),
                                   **{outcome: float(100*np.expm1(.1*slopes[i, k])) for k, outcome in enumerate(OUTCOMES)},
                                   low_ForYou_share=float(lo[i, -1]), high_ForYou_share=float(hi[i, -1]),
                                   interval_width=float(width[i])))
        for name, mask in [('all_settings', np.ones(len(active), dtype=bool)),
                           ('recognition_weight_above_7', active.rec_fraction.to_numpy() > (0.7-.05)/.9),
                           ('recognition_weight_below_3', active.rec_fraction.to_numpy() < (.3-.05)/.9)]:
            for k, outcome in enumerate(OUTCOMES):
                subgroup_rows.append(dict(network=network, subgroup=name, outcome=outcome, n=int(mask.sum()),
                                          mean_percent_change=float(100*np.expm1(.1*slopes[mask, k].mean())),
                                          positive_slope_fraction=float((slopes[mask, k]>0).mean())))
        print(network, 'done; held-out R2', r2_score(observed, expand(pred_tree), multioutput='raw_values').round(3), flush=True)
    effects = pd.DataFrame(effects)
    quality = pd.DataFrame(quality)
    effects.to_csv(OUT / 'partial_effects.csv', index=False)
    quality.to_csv(OUT / 'cross_validation.csv', index=False)
    pd.DataFrame(local_rows).to_csv(OUT / 'local_finite_differences.csv', index=False)
    pd.DataFrame(subgroup_rows).to_csv(OUT / 'subgroup_sensitivities.csv', index=False)
    pd.DataFrame(oof_rows).to_csv(OUT / 'held_out_predictions.csv', index=False)
    plot(effects)
    report(effects, quality)
    print(effects.round(3).to_string(index=False), flush=True)


def plot(effects):
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), layout='constrained')
    for ax, outcomes, title in [(axes[0], OUTCOMES[:3], 'Absolute publication activity'),
                                (axes[1], OUTCOMES[3:], 'Extreme / neutral activity ratios')]:
        labels = {'neutral_activity': 'Neutral', 'left_extreme_activity': 'Left extreme',
                  'right_extreme_activity': 'Right extreme', 'left_extreme_over_neutral': 'Left / neutral',
                  'right_extreme_over_neutral': 'Right / neutral'}
        for j, outcome in enumerate(outcomes):
            for k, method in enumerate(['adjusted_linear', 'nonlinear_finite_difference']):
                a = effects[(effects.outcome == outcome)&(effects.method == method)].set_index('network').loc[['dcsbm','hkshuf','random']]
                pos = np.arange(3)+(j-(len(outcomes)-1)/2)*.22+(k-.5)*.075
                ax.errorbar(pos, a.percent_change, yerr=[a.percent_change-a.bootstrap_low, a.bootstrap_high-a.percent_change],
                            marker='o' if k == 0 else 's', ls='none', capsize=3, color=['#777777','#4477aa','#bb5566'][j],
                            alpha=1 if k == 0 else .6, label=labels[outcome]+(' · linear' if k==0 else ' · nonlinear'))
        ax.axhline(0, color='black', lw=.8)
        ax.set(xticks=range(3), xticklabels=['DC-SBM','HK-shuffled','Random'], ylabel='% change per +10 percentage points For You', title=title)
        ax.grid(axis='y', alpha=.15)
        ax.legend(fontsize=8)
    fig.suptitle('Existing Sobol sweep · adjusted Trend-to-For-You sensitivities\n'
                 '2,304 runs · 256 settings × 3 networks × 3 seeds · other parameters held fixed in fitted models\n'
                 'Intervals: bootstrap over settings; nonlinear estimates are slot-preserving finite differences, not exact simulator derivatives', fontsize=12)
    fig.savefig(OUT / 'feed_partial_sensitivities.png', dpi=180)
    plt.close(fig)


def report(effects, quality):
    lines = ['# Existing sweep: partial sensitivity to For You', '',
             '## Finding', '',
             'The existing sweep is directionally consistent with the DC-SBM 2 matched experiment, but does not establish the same result as a general rule. '
             'Both adjusted models estimate positive average absolute-activity responses for neutrals and extremes, with a larger neutral response in all three networks. '
             'However, every network’s left/right extreme-to-neutral effect interval includes zero, and the linear and nonlinear models differ substantially in effect magnitude. '
             'Held-out ratio prediction is weak (R² about 0.16–0.19). The conclusion is therefore a tentative broad tendency; the strong causal result remains specific to the tested matched setting.', '',
             'Analysis of existing runs only; no simulation was launched. Primary data: 2,304 successful Sobol runs, '
             '256 shared parameter vectors × three networks × three seeds, 20,000 steps. '
             'All frozen Java source files and calibration measurement code match the DC-SBM 2 confirmation. '
             'All successful runs are retained, including 11 failing the old calibration realism screen. '
             'Adaptive BO, confirmation repeats and the recent matched experiment are excluded from model fitting.', '',
             '## What the partial effect means', '',
             'Increase the nominal For You share by ten percentage points while reducing Trend by the same amount, '
             'holding total algorithmic share and the other 17 searched parameters fixed. Outcomes use final-10k original-plus-repost publications per person. '
             'Rates are averaged over the three seeds at a setting before logging. The independent analysis unit is a parameter setting, not a simulation seed.', '',
             'For each network separately, the linear model controls all 17 nonfeed search coordinates plus total algorithmic share. '
             'Coordinates follow the original search transformations (e.g. log-scaled learning rate). '
             'Its coefficient is a partial derivative of the fitted conditional log activity, not of the simulator. '
             'The nonlinear cross-check uses extra randomized trees with equal standardized weight on log neutral activity and the two log extreme/neutral ratios. '
             'Absolute extreme effects are reconstructed by adding neutral and ratio log sensitivities, ensuring consistency.', '',
             'Nonlinear finite differences alter one or two integer For You slots and oppositely alter Trend slots, preserving each evaluated setting’s chronological slot allocation exactly. '
             'The original fractional slot remainders and nominal total algorithmic share are preserved. '
             'Differences are divided by their actual share span and scaled to a ten-percentage-point sensitivity. '
             'This is not an exact infinitesimal derivative: the simulator allocates integer slots, and the tree model is piecewise constant. '
             'Settings with no replaceable algorithmic slots are excluded from that local averaging.', '',
             'Linear intervals use 1,500 setting bootstrap fits; nonlinear intervals use 120 bootstrap refits and resampled evaluation settings. '
             'They describe fitted-model/design sensitivity and do not include all model misspecification or establish causal effects. '
             'Five-fold held-out evaluation keeps all three seeds of a setting together by aggregating first. '
             'There are no exact nonfeed-matched feed-only pairs within the primary Sobol design. '
             'Thus the recently completed matched intervention remains the stronger local causal evidence.', '',
             '## Estimated percent changes per +10 percentage points For You', '',
             '| Network | Model | Neutral | Left extreme | Right extreme | Left / neutral | Right / neutral |',
             '|---|---|---:|---:|---:|---:|---:|']
    for network in ['dcsbm','hkshuf','random']:
        for method in ['adjusted_linear','nonlinear_finite_difference']:
            a = effects[(effects.network==network)&(effects.method==method)].set_index('outcome')
            cells=[]
            for outcome in OUTCOMES:
                r=a.loc[outcome]
                cells.append(f'{r.percent_change:+.2f}% [{r.bootstrap_low:+.2f}, {r.bootstrap_high:+.2f}]')
            lines.append('| '+network+' | '+method+' | '+' | '.join(cells)+' |')
    lines += ['', '## Held-out predictive R²', '', '| Network | Model | Neutral | Left extreme | Right extreme | Left / neutral | Right / neutral |', '|---|---|---:|---:|---:|---:|---:|']
    for network in ['dcsbm','hkshuf','random']:
        for method in ['adjusted_linear','nonlinear_finite_difference']:
            a=quality[(quality.network==network)&(quality.method==method)].set_index('outcome')
            lines.append('| '+network+' | '+method+' | '+' | '.join(f'{a.loc[o,"held_out_R2"]:.3f}' for o in OUTCOMES)+' |')
    lines += ['', 'Low or negative held-out R² for an extreme/neutral ratio limits inference about local relative-advantage derivatives even if absolute activity is predicted well. '
              'The 19-dimensional sweep is sparse near any single fitted optimum; these global adjusted slopes must not replace the direct DC-SBM 2 feed intervention.', '',
              '## Files', '', '`per_seed_input.csv`, `per_setting_input.csv` and `provenance.json` preserve the dataset and source audit. '
              '`partial_effects.csv` reports averages/intervals, `local_finite_differences.csv` retains setting-level sensitivities, '
              '`subgroup_sensitivities.csv` describes recognition-weight regimes without causal claims, and `held_out_predictions.csv` supports the reported predictive checks. '
              '`feed_partial_sensitivities.png` visualizes both models.', '',
              'Method documentation: [scikit-learn partial dependence and ICE](https://scikit-learn.org/stable/modules/partial_dependence.html) '
              'warns against changing correlated features to impossible values; this analysis respects the feed-share simplex and fixes total algorithmic allocation. '
              '[ExtraTreesRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.ExtraTreesRegressor.html) documents the nonlinear estimator. '
              'Installed scikit-learn version is 1.6.1; no library installation or update was performed.', '']
    (OUT / 'results.md').write_text('\n'.join(lines))


if __name__ == '__main__':
    main()
