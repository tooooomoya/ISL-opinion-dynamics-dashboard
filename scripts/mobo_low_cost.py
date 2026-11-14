"""One bounded lower-cost BO round: 6 settings/network, 3 seeds, 54 runs.

SAAS full-W ratio loss + ARD Gini/Q, unchanged targets and reference. Models
learn from all compatible raw-fit data, including the previous BO and fresh
confirmation. Acquisition compares against the lower-cost feasible front.
One candidate/network is reserved for reshare<=.05 and rewire<=.1.
"""
import os
for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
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
from botorch.acquisition.multi_objective.logei import qLogNoisyExpectedHypervolumeImprovement
from botorch.acquisition.multi_objective.objective import GenericMCMultiOutputObjective
from botorch.acquisition.multi_objective.utils import prune_inferior_points_multi_objective
from botorch.optim.optimize import optimize_acqf_discrete
from botorch.sampling.normal import SobolQMCNormalSampler
from botorch.utils.multi_objective.box_decompositions.non_dominated import FastNondominatedPartitioning
from botorch.utils.multi_objective.pareto import is_non_dominated
from scipy.stats import qmc

import mobo_full_w_pilot as base

ROOT = base.ROOT
OUTPUT = ROOT/'results/mobo_low_cost_20261102'
REPORT = ROOT/'docs/report/low-cost-bo-2026-11-02'
CONFIRMATION = ROOT/'results/mobo_full_w_confirmation_20261102'
SEEDS = [730000, 730001, 730002]
R_INDEX = base.NAMES.index('cost_reshare')
W_INDEX = base.NAMES.index('cost_rewire')


def in_region(data):
    """Global GP coordinates: reshare u<=.25 gives cost<=.5; rewire same."""
    return (data[f'u{R_INDEX}'] <= .25+1e-12) & (data[f'u{W_INDEX}'] <= .25+1e-12)


def training_data():
    previous, _ = base.observations()
    extra = []
    for label, directory in [('previous_bo', base.OUTPUT), ('confirmation', CONFIRMATION)]:
        for f in sorted((directory/'jobs').glob('*.json')):
            j = json.loads(f.read_text())
            if j['status'] != 'ok' or j['steps'] != 20000:
                continue
            p = base.canonical(j['params'])
            extra.append(dict(network=j['network'], condition=str(base.signature(p)),
                seed=j['seed'], source=label, valid=bool(j['valid']),
                logW=math.log(j['all_activity_loss']), G=j['all_within_gini'], Q=j['root']['q'],
                **dict(zip(base.U, base.encode(p)))))
    seeds = pd.concat([previous, pd.DataFrame(extra)], ignore_index=True)
    assert not seeds.duplicated(['network', 'condition', 'seed']).any()
    assert not set(SEEDS).intersection(seeds.seed), 'New seeds overlap historical data'
    settings = []
    for (net, condition), d in seeds.groupby(['network', 'condition']):
        if len(d) < 3 or not d.valid.all():
            continue
        assert np.ptp(d[base.U].to_numpy(), axis=0).max() < 1e-10
        r = dict(network=net, condition=condition, n_seeds=len(d),
                 source='+'.join(sorted(d.source.unique())), **d.iloc[0][base.U].to_dict())
        for response in base.RESPONSES:
            r[response] = float(d[response].mean())
            r[response+'_sem2'] = float(d[response].var(ddof=1)/len(d))
        settings.append(r)
    return seeds, pd.DataFrame(settings)


def candidate_pool(d, seen_conditions, seed, global_count=1024, local_count=1024, corner_count=256):
    """Candidates cover the restricted box; other 17 dimensions remain broad."""
    scale = np.ones(len(base.U))
    scale[[R_INDEX, W_INDEX]] = .25
    rng = np.random.default_rng(seed)
    low = d[in_region(d)]
    assert len(low) > 0
    y = base.objective(torch.tensor(low[base.RESPONSES].to_numpy()))
    centers = low[base.U].to_numpy()[is_non_dominated(y).numpy()] / scale
    broad = qmc.Sobol(len(scale), scramble=True, seed=seed).random_base2(int(math.log2(global_count))) * scale
    centers = centers[rng.integers(len(centers), size=local_count)]
    width = rng.choice([.05, .15, .35], size=(local_count, 1))
    local = np.clip(centers+width*rng.normal(size=centers.shape), 0., 1.) * scale
    corner = qmc.Sobol(len(scale), scramble=True, seed=seed+1000).random_base2(int(math.log2(corner_count)))
    corner[:, [R_INDEX, W_INDEX]] *= .025
    # Explicit zero-cost axes, including zero/zero, address the previously empty corner.
    corner[::4, R_INDEX] = 0.
    corner[1::4, W_INDEX] = 0.
    corner[2::4, [R_INDEX, W_INDEX]] = 0.
    seen = set(seen_conditions)
    params, coordinates, labels = [], [], []
    for label, raw in [('restricted_sobol', broad), ('restricted_local', local), ('near_zero', corner)]:
        for u in raw:
            p = base.canonical(base.decode(u))
            assert 0 <= p['cost_reshare'] <= .5+1e-12
            assert 0 <= p['cost_rewire'] <= 1.+1e-12
            key = str(base.signature(p))
            if key in seen:
                continue
            seen.add(key)
            params.append(p); coordinates.append(base.encode(p)); labels.append(label)
    return params, torch.tensor(np.array(coordinates)), labels


def choose(acquisition, choices, observed, size=6):
    """Sequential qLogNEHVI; first proposal restricted to the near-zero corner."""
    pending, values = [], []
    corner = (choices[:, R_INDEX] <= .025+1e-12) & (choices[:, W_INDEX] <= .025+1e-12)
    assert corner.any()
    for i in range(size):
        allowed = choices[corner] if i == 0 else choices
        avoid = torch.cat([observed, *pending]) if pending else observed
        candidate, value = optimize_acqf_discrete(acquisition, q=1, choices=allowed,
            X_avoid=avoid, max_batch_size=16, unique=True)
        pending.append(candidate); values.append(value.reshape(()))
        with torch.no_grad():
            acquisition.set_X_pending(torch.cat(pending))
        print(f'  selected {i+1}/{size}, log acquisition={float(value):.4f}', flush=True)
    with torch.no_grad():
        acquisition.set_X_pending(None)
    result = torch.cat(pending)
    assert result.unique(dim=0).shape[0] == size
    return result, torch.stack(values)


def propose():
    if (OUTPUT/'proposals.json').exists():
        return json.loads((OUTPUT/'proposals.json').read_text())
    seeds, data = training_data()
    seeds.to_csv(OUTPUT/'training_seed_observations.csv', index=False)
    data.to_csv(OUTPUT/'training_settings.csv', index=False)
    data[in_region(data)].to_csv(OUTPUT/'lower_cost_training_settings.csv', index=False)
    branch_space = [list(s) for s in base.SPACE]
    branch_space[R_INDEX][2] = .5
    branch_space[W_INDEX][2] = 1.
    base.dump(OUTPUT/'design.json', dict(status='frozen_configuration',
        simulation_limit=54, settings_per_network=6, seeds=SEEDS, workers=12, steps=20000,
        candidate_space=branch_space, gp_coordinate_space=base.SPACE,
        objectives=['full symmetric neutral-relative W profile loss', 'within-bin Gini target deviation', 'root repost Q target deviation'],
        reference=base.REF, target_G=base.TARGET_G, target_Q=base.TARGET_Q,
        acquisition_baseline='Only feasible observed lower-cost settings; GP training uses all compatible settings.',
        surrogate='SAAS mean log W loss; ARD Gini and Q; fixed empirical variance of seed means',
        nuts=dict(warmup=256, samples=256, thinning=16),
        acquisition=dict(method='sequential qLogNEHVI over canonical finite pool', mc_samples=32,
                         pruning_mc=64, pruning_max_fraction=1., cache_root=False),
        candidates=dict(restricted_sobol=1024, local_perturbations=1024, near_zero=256),
        guaranteed_corner='One setting/network has reshare<=0.05 and rewire<=0.1; other five selected throughout restricted box.',
        diagnostics_only=['action composition', 'gated Like no-ops', 'repost fraction', 'initial edge persistence', 'degree distribution'],
        continuation='Stop after this round; no automatic confirmation or additional BO round.',
        frozen_simulation_source=str(base.FROZEN.relative_to(ROOT))))
    proposals = []
    for ni, net in enumerate(base.NETWORKS):
        partial = OUTPUT/f'proposals_{net}.json'
        if partial.exists():
            proposals.extend(json.loads(partial.read_text()))
            continue
        d = data[data.network == net].reset_index(drop=True)
        print(net, 'training settings', len(d), 'lower-cost settings', int(in_region(d).sum()), flush=True)
        model, X = base.fit_models(d, OUTPUT/'models'/net)
        seen = seeds[seeds.network == net].condition.tolist()
        params, candidates, labels = candidate_pool(d, seen, seed=20261120+ni)
        print(net, 'canonical candidate pool', len(params), flush=True)
        low_X = X[in_region(d).to_numpy()]
        pruned = prune_inferior_points_multi_objective(model, X=low_X,
            ref_point=torch.tensor(base.REF), objective=GenericMCMultiOutputObjective(base.objective),
            num_samples=64, max_frac=1., marginalize_dim=-3)
        assert len(pruned) > 0
        acq = qLogNoisyExpectedHypervolumeImprovement(model=model, ref_point=base.REF,
            X_baseline=pruned, sampler=SobolQMCNormalSampler(torch.Size([32]), seed=20261120+ni),
            objective=GenericMCMultiOutputObjective(base.objective), marginalize_dim=-3,
            prune_baseline=False, cache_root=False)
        print(net, 'pruned lower-cost baseline', len(pruned), flush=True)
        selected, values = choose(acq, candidates, X)
        with torch.no_grad():
            posterior = model.posterior(selected)
            mean = posterior.mean.mean(0)
            variance = posterior.variance.mean(0)+posterior.mean.var(0, unbiased=False)
        chosen = []
        for i, x in enumerate(selected):
            idx = int((candidates-x).abs().sum(-1).argmin())
            chosen.append(dict(network=net, point_index=i, params=params[idx], pool_source=labels[idx],
                reserved_near_zero=i == 0, log_acquisition=float(values[i]),
                prediction=dict(zip(base.RESPONSES, mean[i].tolist())),
                latent_sd=dict(zip(base.RESPONSES, variance[i].sqrt().tolist()))))
        base.dump(partial, chosen)
        proposals.extend(chosen)
        print(net, 'six lower-cost proposals saved', flush=True)
    base.dump(OUTPUT/'proposals.json', proposals)
    base.dump(REPORT/'proposals.json', proposals)
    pd.DataFrame([dict(network=p['network'], point_index=p['point_index'], reserved_near_zero=p['reserved_near_zero'],
        **p['params'], **{'predicted_'+k: v for k,v in p['prediction'].items()}) for p in proposals]).to_csv(REPORT/'proposals.csv', index=False)
    return proposals


def summarize(proposals):
    # Unchanged global comparison, in addition to the branch-specific front below.
    base.summarize_pilot(OUTPUT, REPORT, proposals)
    train = pd.read_csv(OUTPUT/'lower_cost_training_settings.csv')
    observed = pd.read_csv(REPORT/'observed_vs_predicted.csv')
    ref = torch.tensor(base.REF)
    hypervolumes = []
    for net in base.NETWORKS:
        before = torch.tensor(train[train.network == net][base.RESPONSES].to_numpy())
        extra = observed[(observed.network == net) & observed.valid_all]
        extra_values = torch.tensor(extra[base.RESPONSES].to_numpy()) if len(extra) else before[:0]
        after = torch.cat([before, extra_values])
        hv = [float(FastNondominatedPartitioning(ref_point=ref,Y=base.objective(v)).compute_hypervolume()) for v in [before,after]]
        hypervolumes.append(dict(network=net, before=hv[0], after=hv[1], change=hv[1]-hv[0]))
    pd.DataFrame(hypervolumes).to_csv(REPORT/'lower_cost_hypervolume.csv', index=False)
    behaviors = []
    for f in (OUTPUT/'jobs').glob('*.json'):
        j = json.loads(f.read_text())
        if j['status'] != 'ok':
            continue
        run = OUTPUT/'runs'/j['key']/f"run_{j['seed']}_id-{j['key']}"
        a = pd.read_csv(run/'metrics/agent_actions.csv')
        a = a[a.step > 15000]
        counts = a[['nPost','nLike','nReshare','nRewire']].sum()
        first = pd.read_csv(run/'degrees/edges_t0.csv')[['follower','followee']]
        last = pd.read_csv(run/'degrees/edges_final.csv')[['follower','followee']]
        endpoints = set(map(tuple,first.to_numpy()))
        behaviors.append(dict(network=j['network'],point_index=j['point_index'],seed=j['seed'],
            valid=j['valid'],repost_fraction=j['repost_fraction'],gated_like_share=float(a.nLikeGated.sum()/counts.sum()),
            initial_edge_endpoint_overlap=len(endpoints & set(map(tuple,last.to_numpy())))/len(endpoints),
            original_within_gini=j['original_within_gini'],**{k+'_share':float(v/counts.sum()) for k,v in counts.items()}))
    behavior = pd.DataFrame(behaviors)
    behavior.to_csv(REPORT/'behavior_per_seed.csv',index=False)
    if len(behavior):
        behavior.groupby(['network','point_index']).mean(numeric_only=True).to_csv(REPORT/'behavior_means.csv')


def run():
    torch.set_default_dtype(torch.double)
    torch.set_num_threads(2)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    base.dump(OUTPUT/'RUNNING.json',dict(stage='fitting_and_proposing',planned_jobs=54,started=time.time()))
    if hashlib.sha256((ROOT/'scripts/calibration_metrics.py').read_bytes()).digest() != hashlib.sha256((base.FROZEN/'calibration_metrics.py').read_bytes()).digest():
        raise RuntimeError('Measurement code differs from the compatible frozen study')
    for name in ['classes','source']:
        if not (OUTPUT/name).exists():
            shutil.copytree(base.FROZEN/name,OUTPUT/name)
    for name in ['targets.json','calibration_metrics.py']:
        if not (OUTPUT/name).exists():
            shutil.copy(base.FROZEN/name,OUTPUT/name)
    files = [Path(__file__),ROOT/'scripts/mobo_full_w_pilot.py',ROOT/'scripts/mobo_sobol_explore.py',ROOT/'scripts/mobo_dataset.py']
    for f in files:
        shutil.copy(f,OUTPUT/f.name)
    base.dump(OUTPUT/'provenance.json',{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
    proposals = propose()
    assert len(proposals) == 18
    for net in base.NETWORKS:
        rows = [p for p in proposals if p['network']==net]
        assert len(rows)==6 and len({base.signature(p['params']) for p in rows})==6
        assert sum(p['reserved_near_zero'] for p in rows)==1
        for p in rows:
            assert 0 <= p['params']['cost_reshare'] <= .5+1e-12
            assert 0 <= p['params']['cost_rewire'] <= 1+1e-12
            if p['reserved_near_zero']:
                assert p['params']['cost_reshare']<=.05+1e-12 and p['params']['cost_rewire']<=.1+1e-12
    runner = base.Explorer(OUTPUT,workers=12,steps=20000,timeout=3600)
    jobs = [(p,s) for i in range(6) for p in proposals if p['point_index']==i for s in SEEDS]
    base.dump(OUTPUT/'RUNNING.json',dict(stage='simulations',jobs=54,workers=12,started=time.time(),seeds=SEEDS))
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(runner.run,p['point_index'],p['params'],p['network'],s) for p,s in jobs]
        for future in concurrent.futures.as_completed(futures):
            future.result()
    summarize(proposals)
    base.dump(REPORT/'status.json',json.loads((OUTPUT/'COMPLETE.json').read_text()))
    (OUTPUT/'RUNNING.json').unlink(missing_ok=True)
    print('LOWER-COST ROUND FINISHED',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true')
    args=parser.parse_args()
    if not args.run:
        parser.print_help()
    else:
        OUTPUT.mkdir(parents=True,exist_ok=True)
        with (OUTPUT/'manager.lock').open('w') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                run()
            except Exception as error:
                base.dump(OUTPUT/'FAILED.json',dict(status='failed',error=f'{type(error).__name__}: {error}'))
                raise
