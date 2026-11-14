"""Explore common features of bilaterally extreme-vocal settings in existing runs only."""
import os
for _key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_key] = '1'

import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results/mobo_sobol_20261030'
OUT = ROOT / 'docs/report/extreme-vocality-common-features-2026-11-13'
CONFIRM = ROOT / 'docs/report/low-cost-all-confirmation-2026-11-10'
PARAMS = ['beta_h', 'like_max_dist', 'q_eta', 'q_tau', 'q_eps', 'q_init', 'rec_fraction',
          'cost_post', 'cost_reshare', 'cost_rewire', 'recog_mix', 'recog_lambda', 'dead_after',
          'access_prob', 'feed_capacity', 'fy_beta', 'start_deg']
FEATURES = PARAMS + ['chrono_share', 'foryou_share', 'trend_share',
                     'expected_visits_before_unrefreshed_expiry', 'repost_to_post_cost']


def features(p):
    s = math.sqrt(p['feed_u'])
    return dict(**{k: p[k] for k in PARAMS}, chrono_share=1-s,
                foryou_share=s*p['feed_v'], trend_share=s*(1-p['feed_v']),
                expected_visits_before_unrefreshed_expiry=p['access_prob']*(p['dead_after']+1),
                repost_to_post_cost=p['cost_reshare']/p['cost_post'])


def bh(values):
    values = np.asarray(values)
    order = np.argsort(values)
    adjusted = np.minimum.accumulate((values[order]*len(values)/np.arange(1, len(values)+1))[::-1])[::-1]
    result = np.empty_like(values)
    result[order] = np.minimum(adjusted, 1)
    return result


def select(cases, threshold, seeds):
    return (cases[['left_ratio', 'right_ratio']].min(axis=1) >= threshold) & (cases.bilateral_seeds >= seeds)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    provenance = json.loads((ROOT/'docs/report/feed-sweep-partial-sensitivity-2026-11-12/provenance.json').read_text())
    for path, expected in provenance['source_java_sha256'].items():
        assert hashlib.sha256((SOURCE/path).read_bytes()).hexdigest() == expected
    rows = []
    params = {}
    for path in sorted((SOURCE/'jobs').glob('*.json')):
        j = json.loads(path.read_text())
        assert j['status'] == 'ok' and j['steps'] == 20000
        p = j['params']
        if j['point_index'] in params:
            assert params[j['point_index']] == p
        params[j['point_index']] = p
        a = np.array(j['all_rates'])
        assert a[3] > 0
        rows.append(dict(network=j['network'], point=j['point_index'], seed=j['seed'], valid=j['valid'],
                         left_ratio=a[0]/a[3], right_ratio=a[6]/a[3],
                         left_rate=a[0], neutral_rate=a[3], right_rate=a[6],
                         bilateral=bool(a[0]>a[3] and a[6]>a[3]),
                         **features(p)))
    raw = pd.DataFrame(rows)
    assert len(raw) == 2304 and len(params) == 256
    assert raw.groupby(['network','point']).size().eq(3).all()
    cases = raw.groupby(['network','point']).mean(numeric_only=True)
    cases['bilateral_seeds'] = raw.groupby(['network','point']).bilateral.sum()
    cases['selected'] = select(cases, 1.2, 2)
    cases['minimum_mean_ratio'] = cases[['left_ratio','right_ratio']].min(axis=1)
    points = pd.DataFrame([dict(point=point, **features(p)) for point,p in sorted(params.items())]).set_index('point')
    points['successful_networks'] = cases.selected.groupby('point').sum()
    points['selected'] = points.successful_networks > 0
    assert points.selected.sum() > 0
    raw.to_csv(OUT/'per_seed.csv', index=False)
    cases.reset_index().to_csv(OUT/'network_settings.csv', index=False)
    points.reset_index().to_csv(OUT/'unique_parameter_settings.csv', index=False)

    comparisons=[]
    for name in FEATURES:
        x=points.loc[points.selected, name].to_numpy()
        y=points.loc[~points.selected, name].to_numpy()
        test=mannwhitneyu(x,y,alternative='two-sided')
        comparisons.append(dict(parameter=name, selected_n=len(x), other_n=len(y),
                                 selected_median=float(np.median(x)), other_median=float(np.median(y)),
                                 selected_min=float(x.min()), selected_max=float(x.max()),
                                 cliff_delta=float(2*test.statistic/(len(x)*len(y))-1), p_value=float(test.pvalue)))
    comp=pd.DataFrame(comparisons)
    comp['BH_q']=bh(comp.p_value)
    comp=comp.sort_values('p_value')
    comp.to_csv(OUT/'feature_comparisons.csv',index=False)

    robustness=[]
    for threshold in (1.1,1.2,1.3):
        for seeds in (2,3):
            flags=select(cases,threshold,seeds)
            point_flag=flags.groupby('point').any()
            sel=points.loc[point_flag]
            rest=points.loc[~point_flag]
            robustness.append(dict(threshold=threshold, required_seeds=seeds,
                                   network_settings=int(flags.sum()), unique_points=len(sel),
                                   **{name+'_selected_median':float(sel[name].median()) for name in ['q_tau','dead_after','rec_fraction']},
                                   **{name+'_other_median':float(rest[name].median()) for name in ['q_tau','dead_after','rec_fraction']}))
    pd.DataFrame(robustness).to_csv(OUT/'threshold_robustness.csv',index=False)

    shape=pd.read_csv(CONFIRM/'bilateral_shape_summary.csv')
    design=json.loads((CONFIRM/'design.json').read_text())
    confirmed=[]
    for c in design['candidates']:
        r=shape[(shape.network==c['network'])&(shape.point_index==c['point_index'])].iloc[0]
        selected=min(r.bin_0_ratio_mean,r.bin_6_ratio_mean)>=1.2 and r.both_extremes_seeds>=7
        confirmed.append(dict(network=c['network'], point=c['point_index'], selected=selected,
                              left_ratio=r.bin_0_ratio_mean, right_ratio=r.bin_6_ratio_mean,
                              bilateral_seeds=int(r.both_extremes_seeds), **features(c['params'])))
    confirmed=pd.DataFrame(confirmed)
    confirmed.to_csv(OUT/'ten_seed_confirmation_crosscheck.csv',index=False)

    selected_cases=cases[cases.selected].reset_index()
    selected_cases.to_csv(OUT/'selected_network_settings.csv',index=False)
    selected_points=points[points.selected].reset_index()
    selected_points.to_csv(OUT/'selected_unique_parameters.csv',index=False)
    plot(points,selected_cases,confirmed)
    report(points,cases,comp,pd.DataFrame(robustness),confirmed)
    print('Network settings:',int(cases.selected.sum()),'/768; unique parameter vectors:',int(points.selected.sum()),'/256')
    print(comp[['parameter','selected_median','other_median','cliff_delta','p_value','BH_q']].round(5).to_string(index=False))
    print('Ten-seed selected:',confirmed[confirmed.selected][['network','point','left_ratio','right_ratio','bilateral_seeds','q_tau','rec_fraction','dead_after']].round(3).to_string(index=False))


def plot(points,cases,confirmed):
    fig,axes=plt.subplots(2,2,figsize=(14,10),layout='constrained')
    labels={False:'Other parameter vectors', True:'Extreme-vocal in ≥1 network'}
    rng=np.random.default_rng(20261113)
    for ax,name,title,scale in [(axes[0,0],'q_tau','Action-selection temperature','log'),
                                (axes[0,1],'dead_after','Post inactivity lifetime (steps)','log'),
                                (axes[1,0],'rec_fraction','Recognition fraction of reward weight','linear')]:
        for i,flag in enumerate([False,True]):
            vals=points.loc[points.selected==flag,name]
            ax.scatter(i+rng.uniform(-.15,.15,len(vals)),vals,s=14 if not flag else 35,
                       color='#bbbbbb' if not flag else '#a8404c',alpha=.55)
            ax.plot([i-.2,i+.2],[vals.median()]*2,color='black',lw=2)
        ax.set(xticks=[0,1],xticklabels=['Other (243)','Selected (13)'],yscale=scale,title=title)
        ax.grid(axis='y',alpha=.15)
    ax=axes[1,1]
    for net,color in [('dcsbm','#7b62a3'),('hkshuf','#427ea8'),('random','#d89131')]:
        a=cases[cases.network==net]
        ax.scatter(a.left_ratio,a.right_ratio,label=net,color=color,s=40,alpha=.8)
    ax.axvline(1.2,color='.6',ls='--');ax.axhline(1.2,color='.6',ls='--')
    ax.set(xlabel='Left extreme / neutral',ylabel='Right extreme / neutral',title='Selected settings · three-seed means')
    ax.legend();ax.grid(alpha=.15)
    fig.suptitle('Common features of extreme-vocal settings · existing Sobol sweep only\n'
                 'Both extreme/neutral means ≥1.2 and bilateral elevation in ≥2 of 3 seeds\n'
                 'Parameter comparisons use 256 unique vectors; repeated network evaluations are not independent samples',fontsize=13)
    fig.savefig(OUT/'common_features.png',dpi=180)
    plt.close(fig)


def report(points,cases,comp,robustness,confirmed):
    sel=points[points.selected]
    lines=['# Common features of settings with elevated activity at both extremes','',
           'Existing-run analysis dated 2026-11-13. No simulations, reoptimization, model changes or parameter interventions were performed. '
           'This addresses the first hypothesis only: which parameter features are shared by extreme-vocal settings. '
           'It does not assume that For You favors neutrals in every such setting.', '',
           '## Screening definition and units','',
           'Primary screen: each extreme-bin/neutral mean activity ratio is at least 1.2, and both extreme bins exceed neutral within at least two of the three seeds. '
           'Activity is per-person original-plus-repost publication rate, final 10,000 steps of a 20,000-step run; ratios are calculated separately per seed and then averaged. '
           'No mirror pooling or inner-trough requirement is imposed. The 20% cutoff is an exploratory practical-effect screen, not an empirical confidence threshold. '
           'Sensitivity checks use 10%, 20% and 30% cutoffs and require either two or all three seeds.', '',
           'Primary dataset: all 2,304 completed Sobol runs, 256 parameter vectors × three initial networks × three seeds. '
           'All frozen Java source file hashes match the compatible sweep provenance; all successful runs are retained regardless of the earlier calibration realism screen. '
           'These are three-seed screening results, not ten-seed confirmations.', '',
           f'The primary screen selects **{int(cases.selected.sum())} of 768 network/parameter conditions**, corresponding to **{len(sel)} distinct parameter vectors**. '
           f'{int((sel.successful_networks>=2).sum())} qualify in at least two networks and {int((sel.successful_networks==3).sum())} in all three. '
           'Feature comparisons count each parameter vector once: 13 selected versus 243 other vectors, avoiding pseudoreplication across networks.', '',
           '## Main finding','',
           '**Low action-selection temperature is the clearest common feature.** '
           'Selected-vector median q_tau is 0.0557 versus 0.2245 elsewhere; 11/13 selected vectors have q_tau<0.1, versus 79/243 others. '
           'All 13 selected vectors have q_tau between 0.0228 and 0.1598. '
           'Only q_tau passes the exploratory 5% Benjamini–Hochberg screen across the 22 inspected features. '
           'The lower-temperature association survives all six alternative outcome screens below. This is an association, not a necessity or sufficiency result.', '',
           'Longer post inactivity lifetimes are a secondary enrichment: median 173 versus 60 steps. '
           'Expected visits before an unrefreshed post expires, defined as access_prob × (dead_after+1), are also higher (14.68 versus 4.71). '
           'Their adjusted q values are above 0.05, and short-lifetime counterexamples exist. '
           'These observations suggest testing persistence of reward opportunities, but do not establish that persistence causes extreme vocality.', '',
           '**Recognition dominance, strong behavioral homophily, and a particular feed mixture are not universal features.** '
           'The selected recognition fractions range from 0.0538 to 0.8797 (recognition weights 0.538 to 8.797 out of total reward weight 10); '
           'beta_h ranges from 0.802 to 11.970. '
           'Both identity-fit-dominated/high-For-You and recognition-dominated/low-For-You examples qualify. '
           'Neither recognition fraction nor beta_h shows a reliable univariate enrichment under this screen.', '',
           '## Parameter comparisons','',
           'Mann–Whitney rank comparisons and Benjamini–Hochberg correction are exploratory association diagnostics across 22 parameters/derived quantities. '
           'The Sobol design is space-filling rather than an independent population sample, and selecting outcomes does not create a causal experiment. '
           'Cliff’s delta is positive when selected settings tend to have higher values and negative when they tend to have lower values.', '',
           '| Feature | Selected median | Other median | Cliff’s delta | Raw p | Adjusted q |',
           '|---|---:|---:|---:|---:|---:|']
    for _,r in comp.iterrows():
        lines.append(f'| {r.parameter} | {r.selected_median:.4g} | {r.other_median:.4g} | {r.cliff_delta:+.3f} | {r.p_value:.4g} | {r.BH_q:.4g} |')
    lines+=['','## Three parameter vectors qualifying in every network','',
            '| Sobol point | Recognition / identity reward weights | For You / Trend share | beta_h | q_tau | dead_after | Left/right extreme ratios by network |',
            '|---|---|---|---:|---:|---:|---|']
    for point in sel[sel.successful_networks==3].index:
        r=points.loc[point];a=cases.xs(point,level='point')
        ratios='; '.join(f'{net}: {a.loc[net,"left_ratio"]:.2f}/{a.loc[net,"right_ratio"]:.2f}' for net in ['dcsbm','hkshuf','random'])
        lines.append(f'| {point} | {10*r.rec_fraction:.2f} / {10*(1-r.rec_fraction):.2f} | {100*r.foryou_share:.1f}% / {100*r.trend_share:.1f}% | {r.beta_h:.3f} | {r.q_tau:.4f} | {r.dead_after:.0f} | {ratios} |')
    lines+=['','All nine network/parameter conditions in this table have bilateral elevation in all three seeds. '
            'The shared parameters work across initial-network families, but they remain three-seed results. '
            'Point 236 is especially useful as a counterexample to a universal strong-homophily/recognition-dominance account. '
            'These examples establish alternative compatible regimes, not complete mechanisms.', '',
            '## Threshold robustness','',
            '| Minimum mean ratio at each end | Required bilateral seeds | Network settings | Distinct vectors | Selected / other median q_tau | Selected / other median lifetime |',
            '|---|---:|---:|---:|---|---|']
    for _,r in robustness.iterrows():
        lines.append(f'| {r.threshold:.1f} | {int(r.required_seeds)}/3 | {int(r.network_settings)} | {int(r.unique_points)} | {r.q_tau_selected_median:.4f} / {r.q_tau_other_median:.4f} | {r.dead_after_selected_median:.0f} / {r.dead_after_other_median:.0f} |')
    lines+=['','## Ten-seed lower-cost confirmation cross-check','',
            'This is a separate, adaptively selected set of 18 candidates, not an unbiased extension of the Sobol frequency comparison. '
            'Apply the same 1.2 mean-ratio screen and require bilateral elevation in at least 7/10 seeds. '
            'All 18 candidates, including those not selected, are retained in ten_seed_confirmation_crosscheck.csv.', '',
            '| Network / point | Left / neutral | Right / neutral | Bilateral seeds | q_tau | Lifetime | Recognition weight | For You share |',
            '|---|---:|---:|---:|---:|---:|---:|---:|']
    for _,r in confirmed[confirmed.selected].iterrows():
        lines.append(f'| {r.network} / {int(r.point)} | {r.left_ratio:.3f} | {r.right_ratio:.3f} | {int(r.bilateral_seeds)}/10 | {r.q_tau:.4f} | {r.dead_after:.0f} | {10*r.rec_fraction:.3f} | {100*r.foryou_share:.1f}% |')
    lines+=['','The ten-seed examples retain low temperatures while spanning very different reward balances and lifetimes. '
            'DC-SBM 2 is a short-lifetime recognition-dominated example; HK-shuffled 1 is identity-fit-dominated. '
            'Thus the long-lifetime enrichment in the broad sweep must not be described as a necessary condition.', '',
            '## Mechanistic implications and limits','',
            'The implementation chooses actions with epsilon-softmax. Conditional on exploitation, lower q_tau makes a given action-value difference translate into a larger choice-probability difference. '
            'For example, a Q gap of 0.1 gives a pairwise odds ratio exp(0.1/0.0557)≈6.0 at the selected median temperature, versus exp(0.1/0.2245)≈1.56 at the other median. '
            'The epsilon exploration mixture, available actions, learned Q gaps and changing rewards still matter. '
            'A plausible hypothesis is that selective exploitation converts opinion-dependent reward opportunities into distinct producer/resharer roles. '
            'It does not explain on its own why those opportunities favor extremes.', '',
            'The longer-lifetime association suggests another possible reinforcement channel: under stock credit, likes on surviving own posts contribute to reward after subsequent actions. '
            'Longer persistence can change how often that recognition stock is sampled. '
            'But identity-fit-dominated examples and short-lifetime confirmations rule out treating this as one universal recognition-only mechanism. '
            'The next causal tests would vary q_tau and reward persistence within fixed successful settings; none were launched here.', '',
            'Files: selected_network_settings.csv and selected_unique_parameters.csv provide the exact shortlist; '
            'feature_comparisons.csv and threshold_robustness.csv preserve all screening results; '
            'common_features.png visualizes temperature, lifetime, reward balance and bilateral outcomes. '
            'Reproduce with `venv/bin/python scripts/analyze_extreme_vocality_features.py`.', '']
    (OUT/'results.md').write_text('\n'.join(lines))


if __name__=='__main__':
    main()
