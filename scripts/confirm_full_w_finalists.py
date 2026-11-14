"""Confirm one joint-fit finalist per network with ten fresh seeds (30 runs).

Selection uses largest exclusive hypervolume contribution on each network's
feasible Pareto front, considering both historical observations and the BO
pilot. Reference and objective transforms are inherited unchanged from pilot.
"""
import os
for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '2'

import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import math
import shutil
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from botorch.utils.multi_objective.box_decompositions.non_dominated import FastNondominatedPartitioning
from botorch.utils.multi_objective.pareto import is_non_dominated

import mobo_full_w_pilot as pilot
from mobo_sobol_explore import Explorer

ROOT = pilot.ROOT
OUTPUT = ROOT/'results/mobo_full_w_confirmation_20261102'
REPORT = ROOT/'docs/report/full-w-confirmation-2026-11-02'
SEEDS = list(range(720000, 720010))


def select():
    torch.set_default_dtype(torch.double)
    base = pd.read_csv(pilot.OUTPUT/'training_settings.csv')
    fresh = pd.read_csv(pilot.REPORT/'observed_vs_predicted.csv')
    fresh = fresh[fresh.valid_all].copy()
    fresh['condition'] = fresh.point_index.map(lambda i: 'bo_'+str(int(i)))
    fresh['source'] = 'bo'
    data = pd.concat([base, fresh], ignore_index=True)
    ref = torch.tensor(pilot.REF)
    chosen, fronts = [], []
    for net in pilot.NETWORKS:
        d = data[data.network == net].reset_index(drop=True)
        Y = pilot.objective(torch.tensor(d[pilot.RESPONSES].to_numpy()))
        keep = is_non_dominated(Y) & (Y > ref).all(-1)
        front = d.loc[keep.numpy()].copy()
        fy = Y[keep]
        hv = float(FastNondominatedPartitioning(ref_point=ref, Y=fy).compute_hypervolume())
        contributions = []
        for i in range(len(front)):
            rest = torch.cat([fy[:i], fy[i+1:]])
            contributions.append(hv-float(FastNondominatedPartitioning(ref_point=ref, Y=rest).compute_hypervolume()))
        front['exclusive_hypervolume_contribution'] = contributions
        fronts.append(front)
        winner = front.sort_values(['exclusive_hypervolume_contribution', 'logW'],
                                  ascending=[False, True]).iloc[0]
        if winner.source == 'bo':
            idx = int(winner.point_index)
            candidates = json.loads((pilot.OUTPUT/'proposals.json').read_text())
            p = next(p for p in candidates if p['network']==net and p['point_index']==idx)
            params = p['params']
            origin = dict(source='bo', point_index=idx)
            job_folder = pilot.OUTPUT/'jobs'
        else:
            job_folder = (pilot.FROZEN if winner.source == 'sobol' else pilot.OLD/net)/'jobs'
            params, origin = None, None
            for f in sorted(job_folder.glob('*.json')):
                j = json.loads(f.read_text())
                if j['status'] != 'ok' or j['steps'] != 20000:
                    continue
                jnet = j.get('network', net)
                jp = j['params'] if winner.source == 'sobol' else pilot.old_params(j['tokens'])
                if jnet == net and str(pilot.signature(jp)) == winner.condition:
                    params = jp
                    origin = dict(source=winner.source, point_index=j.get('point_index'), example_job=str(f.relative_to(ROOT)))
                    break
            assert params is not None, f'Cannot recover exact parameters for {net}'
        matched = []
        for f in sorted(job_folder.glob('*.json')):
            j = json.loads(f.read_text())
            if j['status'] != 'ok' or j['steps'] != 20000 or j.get('network', net) != net:
                continue
            jp = j['params'] if 'params' in j else pilot.old_params(j['tokens'])
            if pilot.signature(jp) == pilot.signature(params):
                matched.append(j)
        assert len(matched) >= 3 and all(j['valid'] for j in matched)
        assert not set(SEEDS) & {j['seed'] for j in matched}, 'Confirmation seeds overlap selection seeds'
        chosen.append(dict(network=net, point_index=len(chosen), params=params, origin=origin,
            selection_rule='largest exclusive hypervolume contribution within network, fixed pilot reference',
            selection_seed_count=len(matched), selection_seed_ids=sorted(j['seed'] for j in matched),
            selection_logW=float(winner.logW), selection_G=float(winner.G), selection_Q=float(winner.Q),
            exclusive_hypervolume_contribution=float(winner.exclusive_hypervolume_contribution),
            selection_ratios=np.mean([j['all_neutral_ratios'] for j in matched], axis=0).tolist()))
    return chosen, pd.concat(fronts, ignore_index=True)


def prepare():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    if (OUTPUT/'finalists.json').exists():
        return json.loads((OUTPUT/'finalists.json').read_text())
    finalists, fronts = select()
    assert len(finalists) == 3 and len(SEEDS) == 10
    assert len({p['network'] for p in finalists}) == 3
    pilot.dump(OUTPUT/'finalists.json', finalists)
    pilot.dump(REPORT/'finalists.json', finalists)
    fronts.to_csv(REPORT/'selection_pareto_fronts.csv', index=False)
    pd.DataFrame([dict(network=p['network'], source=p['origin']['source'],
        source_point_index=p['origin']['point_index'], **p['params'],
        selection_logW=p['selection_logW'], selection_G=p['selection_G'],
        selection_Q=p['selection_Q']) for p in finalists]).to_csv(REPORT/'finalist_parameters.csv', index=False)
    pilot.dump(OUTPUT/'design.json', dict(status='frozen_configuration', jobs=30,
        seeds=SEEDS, workers=12, steps=20000, measurement_window_steps=10000,
        init_dist='uniform', fit_mode='raw', identity='Same frozen implementation as pilot',
        objectives='Full W ratios, mean within-bin Gini, root repost Q',
        selection='one finalist/network by exclusive hypervolume contribution; full history plus pilot',
        reference=pilot.REF, target_gini=pilot.TARGET_G, target_Q=pilot.TARGET_Q,
        horizon_note='Same 20k horizon as search; avoid confounding new seeds with longer runs.',
        exclusions='No new BO round, no automatic 40k validation, no restart of completed searches.'))
    return finalists


def report_results(finalists):
    records = [json.loads(f.read_text()) for f in (OUTPUT/'jobs').glob('*.json')]
    seeds, rows = [], []
    for p in finalists:
        jobs = [j for j in records if j['network']==p['network'] and j['point_index']==p['point_index']]
        successful = [j for j in jobs if j['status']=='ok']
        row = dict(network=p['network'], success=len(successful), planned=10,
                   valid_seeds=sum(j['valid'] for j in successful),
                   selection_logW=p['selection_logW'], selection_G=p['selection_G'], selection_Q=p['selection_Q'])
        for j in successful:
            r = dict(network=p['network'], seed=j['seed'], valid=j['valid'],
                W=j['all_activity_loss'], logW=math.log(j['all_activity_loss']),
                G=j['all_within_gini'], Q=j['root']['q'],
                repost_fraction=j['repost_fraction'], seconds=j['seconds'])
            r.update({f'ratio_{k}': v for k, v in enumerate(j['all_neutral_ratios'])})
            seeds.append(r)
        if successful:
            for name, values in dict(W=[j['all_activity_loss'] for j in successful],
                logW=[math.log(j['all_activity_loss']) for j in successful],
                G=[j['all_within_gini'] for j in successful], Q=[j['root']['q'] for j in successful],
                **{f'ratio_{k}': [j['all_neutral_ratios'][k] for j in successful] for k in range(4)}).items():
                row[name+'_mean'] = float(np.mean(values))
                row[name+'_sd'] = float(np.std(values, ddof=1)) if len(values)>1 else None
            row['logW_change_from_selection'] = row['logW_mean']-p['selection_logW']
        rows.append(row)
    pd.DataFrame(seeds).to_csv(REPORT/'per_seed.csv', index=False)
    pd.DataFrame(rows).to_csv(REPORT/'confirmation_summary.csv', index=False)
    status = dict(status='complete' if len(records)==30 and all(j['status']=='ok' for j in records) else 'incomplete',
        successful=sum(j['status']=='ok' for j in records), failed=sum(j['status']!='ok' for j in records),
        valid_runs=sum(j.get('valid',False) for j in records), planned=30, seeds_per_condition=10)
    pilot.dump(OUTPUT/'COMPLETE.json', status)
    pilot.dump(REPORT/'status.json', status)
    print('CONFIRMATION FINISHED', status, flush=True)


def run():
    torch.set_default_dtype(torch.double)
    torch.set_num_threads(2)
    finalists = prepare()
    if hashlib.sha256((ROOT/'scripts/calibration_metrics.py').read_bytes()).digest() != hashlib.sha256((pilot.OUTPUT/'calibration_metrics.py').read_bytes()).digest():
        raise RuntimeError('Measurement code differs from the pilot')
    for name in ['classes', 'source']:
        if not (OUTPUT/name).exists():
            shutil.copytree(pilot.OUTPUT/name, OUTPUT/name)
    for name in ['targets.json', 'calibration_metrics.py']:
        if not (OUTPUT/name).exists():
            shutil.copy(pilot.OUTPUT/name, OUTPUT/name)
    files = [Path(__file__), ROOT/'scripts/mobo_sobol_explore.py', ROOT/'scripts/mobo_full_w_pilot.py', ROOT/'scripts/mobo_dataset.py']
    for f in files:
        shutil.copy(f, OUTPUT/f.name)
    pilot.dump(OUTPUT/'provenance.json', {str(f.relative_to(ROOT)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
    runner = Explorer(OUTPUT, workers=12, steps=20000, timeout=3600)
    pilot.dump(OUTPUT/'RUNNING.json', dict(stage='confirmation', jobs=30, started=time.time(), seeds=SEEDS, workers=12))
    jobs = [(p, seed) for seed in SEEDS for p in finalists]
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(runner.run, p['point_index'], p['params'], p['network'], seed) for p, seed in jobs]
        for future in concurrent.futures.as_completed(futures):
            future.result()
    report_results(finalists)
    (OUTPUT/'RUNNING.json').unlink(missing_ok=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', action='store_true')
    args = ap.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with (OUTPUT/'manager.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.run:
            try:
                run()
            except Exception as error:
                pilot.dump(OUTPUT/'FAILED.json', dict(status='failed', error=f'{type(error).__name__}: {error}'))
                raise
        else:
            print(json.dumps(prepare(), indent=2))
