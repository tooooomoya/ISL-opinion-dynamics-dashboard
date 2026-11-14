#!/usr/bin/env python3
"""Prepare matched pre-event targets and a 32-setting design. Never launches simulations."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
import pandas as pd
from skopt.space import Integer
from bayesian_calibration import ROOT, BASE, REDUCED_STUDY, search_space
from calibration_metrics import equal_side_ratios, gini

START='2020-01-01'
STOP='2021-01-08'  # exclusive; identical to the declared W-profile window


def activity_targets(counts, labels):
    labels=labels.drop_duplicates('handle')
    dates=pd.to_datetime(counts.columns)
    mask=(dates>=START)&(dates<STOP)
    if not mask.any():raise ValueError('No pre-event observations')
    daily=counts.loc[:,mask].mean(axis=1)
    groups=[daily.loc[labels.loc[labels.ideological_lean_label.str.startswith(str(b)), 'handle']].to_numpy() for b in range(1,8)]
    if any(len(g)==0 or not np.isfinite(g).all() for g in groups):raise ValueError('Missing bin or invalid counts')
    means=np.array([g.mean() for g in groups]);ratios=equal_side_ratios(means)
    conditional=[gini(g) for g in groups]
    return dict(window_start=START,window_end_exclusive=STOP,days=int(mask.sum()),
                accounts=sum(len(g) for g in groups),populations=[len(g) for g in groups],
                means_daily=means.tolist(),folded_neutral_ratios=ratios.tolist(),
                symmetric_seven_bin_ratios=[*ratios[:3],1.,*ratios[2::-1]],
                within_bin_ginis=conditional,mean_within_bin_gini=float(np.mean(conditional)),
                events='Supplied collected records; original/repost/reply collection filters unresolved')


def points_from_anchors(anchors, dimensions):
    names=[d.name for d in dimensions]
    def checked(values):
        result=[]
        for d,v in zip(dimensions,values):
            if isinstance(d,Integer):v=int(round(v))
            if not d.low<=v<=d.high:raise ValueError(f'Out of range: {d.name}={v}')
            result.append(float(v) if not isinstance(v,int) else v)
        return result
    design=[]
    def add(label,family,point):design.append(dict(label=label,family=family,point=checked(point)))
    for name,point in anchors.items():add('anchor_'+name,'existing_anchor',point)
    for (left,a),(right,b) in itertools.combinations(anchors.items(),2):
        for fraction in [.25,.5,.75]:
            point=[np.exp((1-fraction)*np.log(x)+fraction*np.log(y)) if d.prior=='log-uniform' else (1-fraction)*x+fraction*y
                   for d,x,y in zip(dimensions,a,b)]
            add(f'bridge_{left}_{right}_{fraction:g}','interpolation',point)
    base=dict(zip(names,anchors['recognition_heavy']))
    for rec,eps in itertools.product([.35,.65,.90],[.005,.03,.10]):
        p=dict(base,rec_fraction=rec,q_eps=eps)
        add(f'rec_{rec:g}_eps_{eps:g}','recognition_x_exploration',[p[k] for k in names])
    for beta,cost in itertools.product([3.,6.,9.],[.25,1.5,3.75]):
        p=dict(base,beta_h=beta,cost_rewire=cost)
        add(f'beta_{beta:g}_rewirecost_{cost:g}','homophily_x_rewire_cost',[p[k] for k in names])
    for key in ['cost_post','cost_reshare']:
        p=dict(base);p[key]*=.5
        add(key+'_half','action_cost_contrast',[p[k] for k in names])
    if len(design)!=32 or len({tuple(r['point']) for r in design})!=32:
        raise ValueError('The planned 32 settings are not distinct')
    return design


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'docs/report/pre-event-exploration-design-2026-10-30')
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    source=ROOT/'results/empirical_source_audit'
    target=activity_targets(pd.read_parquet(source/'counts.parquet'),pd.read_csv(source/'libcon.csv'))
    run=ROOT/'results/calibration_raw_reduced_20261029'
    frozen=json.loads((run/'hkshuf/targets.json').read_text())
    np.testing.assert_allclose(target['means_daily'],frozen['means_daily'],atol=1e-12)
    np.testing.assert_allclose(target['folded_neutral_ratios'],frozen['symmetric_neutral']['ratios'],atol=1e-12)
    target.update(source_hashes={name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in ['counts.parquet','libcon.csv']},
                  w_profile_uncertainty=frozen['symmetric_neutral'],repost_q=frozen['repost']['q'],
                  objectives=['combined activity W profile','combined activity mean within-bin Gini','root-repost Q'],
                  gini_engineering_tolerance_primary=.05,gini_tolerance_sensitivity=.10,
                  q_engineering_tolerance=frozen['q_scale'],
                  caution='Gini tolerances are proposed engineering choices, not empirical bootstrap SDs or a likelihood. Q uses a separate 2010 network, not the survey panel.')
    (args.output/'pre_event_targets.json').write_text(json.dumps(target,indent=2)+'\n')
    conditions=pd.read_csv(ROOT/'docs/report/existing-heterogeneity-search-2026-10-30/condition_heterogeneity.csv')
    raw=conditions[(conditions.source==run.name)&(conditions.stage=='search')&(conditions.seeds>=5)&(conditions.valid_fraction==1)].copy()
    for tolerance,label in [(.05,'primary'),(.1,'sensitivity')]:
        # Average per-seed squared Gini errors, rather than squaring the seed-mean error.
        variance=raw.all_within_gini_seed_sd**2*(raw.seeds-1)/raw.seeds
        gini_loss=((raw.all_within_gini-target['mean_within_bin_gini'])**2+variance)/tolerance**2
        raw['gini_loss_'+label]=gini_loss
        raw['preview_loss_'+label]=(raw.all_activity_loss+gini_loss+raw.network_loss)/3
    raw.sort_values('preview_loss_primary').to_csv(args.output/'existing_raw_three_objective_preview.csv',index=False)
    dimensions=search_space(REDUCED_STUDY);names=[d.name for d in dimensions]
    search=json.loads((run/'hkshuf/search.json').read_text())
    winner=min(search,key=lambda r:r['loss'])['point']
    audit=ROOT/'docs/report/existing-heterogeneity-search-2026-10-30/promising_raw_conditions.json'
    candidates=json.loads(audit.read_text())
    def coordinates(tokens):
        values=dict(tokens,rec_fraction=tokens['w_rec']/10)
        return [values[k] for k in names]
    anchors=dict(w_q_best=winner,
        recognition_heavy=coordinates(next(r['tokens'] for r in candidates if r['network']=='hkshuf' and r['condition']=='178de2328e471c69')),
        gini_matching=coordinates(next(r['tokens'] for r in candidates if r['network']=='hkshuf' and r['condition']=='2ca3bfde08a2f3fa')))
    design=points_from_anchors(anchors,dimensions)
    from bayesian_calibration import REDUCED_FIXED
    reuse=[]
    search_seeds=list(range(271000,271005))
    for network in ['hkshuf','random','dcsbm']:
        lookup={}
        for f in (run/network/'jobs').glob('*.json'):
            j=json.loads(f.read_text())
            if j.get('status')=='ok' and j['steps']==20000:
                lookup[(tuple(j['point']),j['seed'])]=j['key']
        for row in design:
            keys=[lookup[(tuple(row['point']),seed)] for seed in search_seeds if (tuple(row['point']),seed) in lookup]
            reuse.append(dict(network=network,label=row['label'],existing_seeds=len(keys),job_keys=keys))
    existing=sum(r['existing_seeds'] for r in reuse)
    plan=dict(status='prepared_not_launched',model_study=REDUCED_STUDY,
              initial_opinions='iid uniform [-1,1], mu=0',identity_fit='raw mean similarity',
              network_conditions=['hkshuf','random','dcsbm'],network_policy='Categorical input; rank each condition separately and compare best confirmed fits. No cross-network averaged objective.',
              parameter_names=names,fixed_parameters=REDUCED_FIXED,anchors=anchors,settings=design,
              search_steps=20000,search_seeds=search_seeds,confirmation_steps=20000,
              finalists_per_network=1,fresh_confirmation_seed_count=10,
              paired_horizon_steps=40000,paired_horizon_seed_count=5,
              horizon_policy='Check the best confirmed candidate in every network before selecting the initial-network family.',
              workers_total=12,max_search_evaluations=32*3*5,reusable_search_evaluations=existing,
              new_search_evaluations=32*3*5-existing,confirmation_evaluations=30,horizon_evaluations=15,
              max_new_evaluations=32*3*5-existing+30+15,
              diagnostics=['separate original/repost activity and inequality','repost fraction','Rewire choices and completed swaps','initial-edge retention','original-post exploration floor'],
              notes=['No repost-dominance target','No original-only inequality target','No rewiring or initial-network-difference penalty',
                     'Existing observations reused only when the exact raw-fit configuration, horizon and seed match; historical scores remain unchanged',
                     'Prepare-only workflow; execution driver and final seed IDs must be frozen separately before launch'])
    (args.output/'exploration_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    pd.DataFrame([dict(label=r['label'],family=r['family'],**dict(zip(names,r['point']))) for r in design]).to_csv(args.output/'parameter_settings.csv',index=False)
    (args.output/'reusable_runs.json').write_text(json.dumps(reuse,indent=2)+'\n')
    print('Targets: W',target['symmetric_seven_bin_ratios'],'Gini',target['mean_within_bin_gini'],'Q',target['repost_q'])
    print('Settings',len(design),'reusable search evaluations',existing,'new evaluations',plan['max_new_evaluations'])
    for network,g in raw.groupby('network'):
        print(network,g.nsmallest(1,'preview_loss_primary')[['condition','preview_loss_primary','all_activity_loss','all_within_gini','q']].to_dict('records'))


if __name__=='__main__':main()
