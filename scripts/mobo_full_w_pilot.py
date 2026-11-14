"""One bounded GP-based, three-objective BO pilot on the full W ratio profile.

Separate network surrogates; six settings/network, three fresh seeds each.
SAAS for mean log W loss, ARD for Gini and root Q. Acquisition is qLogNEHVI,
optimized over a fresh mixed global/local candidate pool after integer and
conditional canonicalization. This is approximate acquisition optimization,
not TuRBO. Historical runs and their scores are never modified.
"""
import os
for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[key] = '2'

import argparse
import concurrent.futures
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
from botorch.fit import fit_gpytorch_mll
from botorch.models import ModelListGP, SingleTaskGP
from botorch.models.fully_bayesian import SaasFullyBayesianSingleTaskGP
from botorch.models.transforms import Standardize
from botorch.optim.optimize import optimize_acqf_discrete
from botorch.sampling.normal import SobolQMCNormalSampler
from botorch.utils.multi_objective.box_decompositions.non_dominated import FastNondominatedPartitioning
from botorch.utils.multi_objective.pareto import is_non_dominated
from gpytorch.mlls import ExactMarginalLogLikelihood
from pyro.infer import MCMC, NUTS
from scipy.stats import qmc

from mobo_dataset import ROOT, HET, OLD, encode, old_params
from mobo_sobol_explore import Explorer, SPACE, NAMES, NETWORKS, decode

OUTPUT = ROOT / 'results/mobo_full_w_pilot_20261102'
REPORT = ROOT / 'docs/report/full-w-bo-pilot-2026-11-02'
FROZEN = ROOT / 'results/mobo_sobol_20261030'
SEEDS = [710000, 710001, 710002]
U = [f'u{i}' for i in range(len(NAMES))]
RESPONSES = ['logW', 'G', 'Q']
TARGET_G = .684936634894914
TARGET_Q = .4783239903469115
# Engineering hypervolume reference; a bound for the pilot, not data uncertainty.
# Losses are minimized. Positive scales do not create a weighted-sum objective.
REF = [-math.log(12.), -4., -3.]


def dump(path, value):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    tmp.replace(path)


def canonical(p):
    """Round integers before acquisition; collapse physically inactive inputs."""
    p = decode(encode(p))
    if p['recog_mix'] == 0.:
        p['recog_lambda'] = 2.
    if p['feed_u'] == 0.:
        p['feed_v'] = .5
    if p['feed_u'] == 0. or p['feed_v'] == 0.:
        p['fy_beta'] = 0.
    return p


def signature(p):
    return tuple(round(v, 12) for v in encode(canonical(p)))


def objective(y, X=None):
    """Maximization form: lower W loss and smaller target deviations are better."""
    return torch.stack((-y[..., 0], -(y[..., 1]-TARGET_G).abs()/.1,
                        -(y[..., 2]-TARGET_Q).abs()/.05), dim=-1)


def observations():
    """Keep seed means and variance-of-the-mean; exclude entire infeasible settings."""
    rows = []
    het = pd.read_csv(HET).set_index('key')
    for source in [FROZEN, *[OLD / net for net in NETWORKS]]:
        for f in sorted((source / 'jobs').glob('*.json')):
            j = json.loads(f.read_text())
            if j['status'] != 'ok' or j['steps'] != 20000:
                continue
            if source == FROZEN:
                net, p, g = j['network'], j['params'], j['all_within_gini']
            else:
                if j['key'] not in het.index:
                    continue
                net, p, g = source.name, old_params(j['tokens']), float(het.loc[j['key'], 'all_within_gini'])
            p = canonical(p)
            rows.append(dict(network=net, condition=str(signature(p)), seed=j['seed'],
                source='sobol' if source == FROZEN else 'old', valid=bool(j['valid']),
                logW=math.log(j['all_activity_loss']), G=g, Q=j['root']['q'],
                **dict(zip(U, encode(p)))))
    seeds = pd.DataFrame(rows)
    assert not seeds.duplicated(['network', 'condition', 'seed']).any()
    stats = []
    for (net, cond), d in seeds.groupby(['network', 'condition']):
        if len(d) < 3 or not d.valid.all():
            continue
        r = dict(network=net, condition=cond, n_seeds=len(d), source=d.source.iloc[0],
                 **d.iloc[0][U].to_dict())
        for response in RESPONSES:
            r[response] = float(d[response].mean())
            r[response+'_sem2'] = float(d[response].var(ddof=1) / len(d))
        stats.append(r)
    return seeds, pd.DataFrame(stats)


class ReplicatedARD(SingleTaskGP):
    """Identical ARD replicas with the same input batch convention as SAAS."""
    _is_ensemble = True

    def posterior(self, X, **kwargs):
        return super().posterior(X.unsqueeze(-3), **kwargs)


def replicated_ard(gp, X, Y, Yvar, samples):
    """Explicit MCMC-sized replication avoids unsupported implicit model-list mixing.

    Every ARD replicate has identical trained parameters and predictions; only
    the SAAS component varies across MCMC draws. Check the equivalence below.
    """
    batch = ReplicatedARD(X.expand(samples, *X.shape), Y.expand(samples, *Y.shape),
                         train_Yvar=Yvar.expand(samples, *Yvar.shape),
                         outcome_transform=Standardize(m=1, batch_shape=torch.Size([samples])))
    target_state = batch.state_dict()
    batch.load_state_dict({k: v.expand_as(target_state[k]).clone() for k, v in gp.state_dict().items()})
    batch.eval()
    with torch.no_grad():
        for test_X in [X[:3], X[:4].unsqueeze(-2)]:
            expected = gp.posterior(test_X)
            actual = batch.posterior(test_X)
            for attr in ['mean', 'variance']:
                e, a = getattr(expected, attr).unsqueeze(-3), getattr(actual, attr)
                assert torch.allclose(a, e.expand_as(a), atol=1e-7, rtol=1e-6), attr
    return batch


def fit_models(d, folder, warmup=256, samples=256, thinning=16):
    folder.mkdir(parents=True, exist_ok=True)
    X = torch.tensor(d[U].to_numpy())
    models = []
    for i, response in enumerate(RESPONSES):
        Y = torch.tensor(d[[response]].to_numpy())
        # SEM variance, not individual-seed variance. Floors only prevent degeneracy.
        floor = 1e-4 if response == 'logW' else 1e-6
        Yvar = torch.tensor(d[[response+'_sem2']].to_numpy()).clamp_min(floor)
        torch.manual_seed(20261102+i)
        if i == 0:
            gp = SaasFullyBayesianSingleTaskGP(X, Y, train_Yvar=Yvar, outcome_transform=Standardize(m=1))
            gp.train()
            chain = MCMC(NUTS(gp.pyro_model.sample, full_mass=True, max_tree_depth=6),
                         warmup_steps=warmup, num_samples=samples, disable_progbar=True)
            chain.run()
            raw = chain.get_samples()
            diagnostics = chain.diagnostics()
            # Save unthinned draws and numerical diagnostics before proceeding.
            torch.save(dict(draws=raw, diagnostics=diagnostics), folder / 'nuts_diagnostics.pt')
            divergent = diagnostics.get('divergences', {}).get('chain 0', [])
            acceptance = diagnostics.get('acceptance rate', {}).get('chain 0', None)
            dump(folder / 'nuts_summary.json', dict(divergences=len(divergent), samples=samples,
                 acceptance_rate=acceptance, single_chain=True,
                 note='Single-chain diagnostics do not establish multi-chain convergence.'))
            if len(divergent) > max(1, samples * .05):
                raise RuntimeError('Too many divergent NUTS transitions; simulations not launched')
            draws = gp.pyro_model.postprocess_mcmc_samples(raw)
            gp.load_mcmc_samples({k: v[::thinning] for k, v in draws.items()})
            gp.eval()
            n_mcmc = gp.num_mcmc_samples
        else:
            single = SingleTaskGP(X, Y, train_Yvar=Yvar, outcome_transform=Standardize(m=1))
            fit_gpytorch_mll(ExactMarginalLogLikelihood(single.likelihood, single))
            single.eval()
            gp = replicated_ard(single, X, Y, Yvar, n_mcmc)
        models.append(gp)
        torch.save(gp.state_dict(), folder / f'{response}_state.pt')
        print(folder.name, response, 'fit complete', flush=True)
    combined = ModelListGP(*models).eval()
    with torch.no_grad():
        p = combined.posterior(X[:3])
        assert p.mean.shape == (n_mcmc, 3, 3), p.mean.shape
        assert torch.isfinite(p.mean).all() and torch.isfinite(p.variance).all()
    return combined, X


def pool(d, seed, n_global=1024, n_local=1024):
    """Broad Sobol proposals plus perturbations near the observed Pareto set."""
    rng = np.random.default_rng(seed)
    Y = objective(torch.tensor(d[RESPONSES].to_numpy()))
    front = d[U].to_numpy()[is_non_dominated(Y).numpy()]
    global_u = qmc.Sobol(len(U), scramble=True, seed=seed).random_base2(int(math.log2(n_global)))
    centers = front[rng.integers(len(front), size=n_local)]
    widths = rng.choice([.05, .15, .35], size=(n_local, 1))
    local_u = np.clip(centers + widths * rng.normal(size=centers.shape), 0., 1.)
    seen = {signature(decode(row)) for row in d[U].to_numpy()}
    params, coordinates, sources = [], [], []
    for i, u in enumerate(np.concatenate([global_u, local_u])):
        p = canonical(decode(u))
        key = signature(p)
        if key in seen:
            continue
        seen.add(key)
        params.append(p); coordinates.append(encode(p))
        sources.append('global_sobol' if i < n_global else 'local_pareto_perturbation')
    return params, torch.tensor(np.array(coordinates)), sources


def propose(output=OUTPUT, report=REPORT, warmup=256, samples=256, pool_size=1024, mc=32):
    output.mkdir(parents=True, exist_ok=True)
    report.mkdir(parents=True, exist_ok=True)
    if (output / 'proposals.json').exists():
        return json.loads((output / 'proposals.json').read_text())
    seeds, data = observations()
    seeds.to_csv(output / 'training_seed_observations.csv', index=False)
    data.to_csv(output / 'training_settings.csv', index=False)
    dump(output / 'design.json', dict(status='frozen_configuration', method='SAAS + ARD qLogNEHVI finite-pool optimization',
         space=SPACE, networks=NETWORKS, settings_per_network=6, seeds=SEEDS, steps=20000,
         reference=dict(W_loss=12., gini_absolute_error=.4, Q_absolute_error=.15),
         objective_scales=dict(logW=1., gini=.1, Q=.05), targets=dict(gini=TARGET_G, Q=TARGET_Q),
         baseline='All compatible feasible settings; networks remain separate.',
         simulation_limit=54, workers=12,
         noise='Fixed empirical variance of the seed mean plus numerical floor; differs from earlier inferred-noise CV.',
         noise_caveat='Shared seeds induce cross-setting noise correlation; diagonal variance is an approximation.',
         warmup=warmup, nuts_samples=samples, thinning=16, acquisition_mc=mc,
         baseline_pruning=dict(mc_samples=64, maximum_fraction=.5),
         candidate_pool=dict(global_sobol=pool_size, local_pareto_perturbations=pool_size),
         frozen_simulation_source=str(FROZEN),
         validity='Any setting with an invalid training seed is excluded as a whole; invalid pilot settings cannot improve the reported Pareto front.'))
    proposals = []
    for ni, net in enumerate(NETWORKS):
        if (output / f'proposals_{net}.json').exists():
            proposals.extend(json.loads((output / f'proposals_{net}.json').read_text()))
            continue
        d = data[data.network == net].reset_index(drop=True)
        folder = output / 'models' / net
        model, X = fit_models(d, folder, warmup=warmup, samples=samples)
        params, candidates, sources = pool(d, 20261102+ni, pool_size, pool_size)
        print(net, 'candidate pool', len(params), flush=True)
        pruned = prune_inferior_points_multi_objective(model=model, X=X,
            ref_point=torch.tensor(REF), objective=GenericMCMultiOutputObjective(objective),
            num_samples=64, max_frac=.5, marginalize_dim=-3)
        acquisition = qLogNoisyExpectedHypervolumeImprovement(model=model, ref_point=REF,
            X_baseline=pruned, sampler=SobolQMCNormalSampler(torch.Size([mc]), seed=20261102),
            objective=GenericMCMultiOutputObjective(objective), prune_baseline=False,
            marginalize_dim=-3, cache_root=False)
        print(net, 'pruned baseline', len(acquisition.X_baseline), flush=True)
        selected, values = optimize_acqf_discrete(acquisition, q=6, choices=candidates,
                                                  max_batch_size=16, unique=True, X_avoid=X)
        with torch.no_grad():
            p = model.posterior(selected)
            mean = p.mean.mean(0)
            var = p.variance.mean(0) + p.mean.var(0, unbiased=False)
        for i, x in enumerate(selected):
            idx = int(torch.argmin((candidates-x).abs().sum(-1)))
            proposals.append(dict(network=net, point_index=i, params=params[idx], pool_source=sources[idx],
                log_acquisition=float(values[i]), prediction=dict(zip(RESPONSES, mean[i].tolist())),
                latent_sd=dict(zip(RESPONSES, var[i].sqrt().tolist()))))
        dump(output / f'proposals_{net}.json', proposals[-6:])
        print(net, 'six proposals saved', flush=True)
    dump(output / 'proposals.json', proposals)
    shutil.copy(output / 'proposals.json', report / 'proposals.json')
    pd.DataFrame([dict(network=p['network'], point_index=p['point_index'], **p['params'],
        **{'predicted_'+k: v for k, v in p['prediction'].items()}) for p in proposals]).to_csv(report / 'proposals.csv', index=False)
    return proposals


def summarize_pilot(output, report, proposals):
    records = [json.loads(f.read_text()) for f in (output/'jobs').glob('*.json')]
    rows = []
    for p in proposals:
        jobs = [j for j in records if j['network'] == p['network'] and j['point_index'] == p['point_index']]
        good = [j for j in jobs if j['status'] == 'ok']
        r = dict(network=p['network'], point_index=p['point_index'], successful_seeds=len(good),
                 valid_all=len(good) == 3 and all(j['valid'] for j in good),
                 **{'predicted_'+k: v for k, v in p['prediction'].items()})
        if len(good) == 3:
            r.update(logW=float(np.mean([math.log(j['all_activity_loss']) for j in good])),
                     W_arithmetic_mean=float(np.mean([j['all_activity_loss'] for j in good])),
                     G=float(np.mean([j['all_within_gini'] for j in good])),
                     Q=float(np.mean([j['root']['q'] for j in good])))
            for k in range(4):
                r[f'ratio_{k}'] = float(np.mean([j['all_neutral_ratios'][k] for j in good]))
        rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(report/'observed_vs_predicted.csv', index=False)
    train = pd.read_csv(output/'training_settings.csv')
    hvs = []
    for net in NETWORKS:
        before = torch.tensor(train[train.network == net][RESPONSES].to_numpy())
        observed = df[(df.network == net) & df.valid_all]
        extra = torch.tensor(observed[RESPONSES].to_numpy()) if len(observed) else before[:0]
        values = []
        for raw in [before, torch.cat([before, extra])]:
            values.append(float(FastNondominatedPartitioning(ref_point=torch.tensor(REF), Y=objective(raw)).compute_hypervolume()))
        hvs.append(dict(network=net, hypervolume_before=values[0], hypervolume_after=values[1],
                        change=values[1]-values[0]))
    pd.DataFrame(hvs).to_csv(report/'observed_hypervolume.csv', index=False)
    status = dict(status='complete' if len(records)==54 and all(j['status']=='ok' for j in records) else 'incomplete',
                  successful=sum(j['status']=='ok' for j in records), failed=sum(j['status']!='ok' for j in records),
                  valid_conditions=int(df.valid_all.sum()), planned_jobs=54,
                  note='Three-seed pilot; candidates are not fresh-ten-seed confirmed.')
    dump(output/'COMPLETE.json', status)
    dump(report/'status.json', status)
    print('PILOT FINISHED', status, flush=True)


def run(output=OUTPUT, report=REPORT):
    torch.set_default_dtype(torch.double)
    torch.set_num_threads(2)
    output.mkdir(parents=True, exist_ok=True)
    report.mkdir(parents=True, exist_ok=True)
    dump(output/'RUNNING.json', dict(stage='fitting_and_proposing', planned_jobs=54, started=time.time()))
    # Preserve the historical model, including its exact compiled implementation.
    if hashlib.sha256((ROOT/'scripts/calibration_metrics.py').read_bytes()).digest() != hashlib.sha256((FROZEN/'calibration_metrics.py').read_bytes()).digest():
        raise RuntimeError('Measurement code differs from the compatible frozen study')
    for name in ['classes', 'source']:
        if not (output/name).exists():
            shutil.copytree(FROZEN/name, output/name)
    for name in ['targets.json', 'calibration_metrics.py']:
        if not (output/name).exists():
            shutil.copy(FROZEN/name, output/name)
    for f in [Path(__file__), ROOT/'scripts/mobo_sobol_explore.py', ROOT/'scripts/mobo_dataset.py']:
        shutil.copy(f, output/f.name)
    dump(output/'provenance.json', {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [Path(__file__), ROOT/'scripts/mobo_sobol_explore.py', ROOT/'scripts/mobo_dataset.py', FROZEN/'targets.json']})
    proposals = propose(output, report)
    assert len(proposals) == 18
    for net in NETWORKS:
        pp = [p for p in proposals if p['network'] == net]
        assert len(pp) == 6 and len({signature(p['params']) for p in pp}) == 6
    explorer = Explorer(output, workers=12, steps=20000, timeout=3600)
    jobs = [(p, s) for i in range(6) for p in proposals if p['point_index']==i for s in SEEDS]
    dump(output/'RUNNING.json', dict(stage='simulations', jobs=54, workers=12, started=time.time()))
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(explorer.run, p['point_index'], p['params'], p['network'], seed) for p, seed in jobs]
        for future in concurrent.futures.as_completed(futures):
            future.result()
    summarize_pilot(output, report, proposals)
    (output/'RUNNING.json').unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='fit, propose and launch the bounded 54-run pilot')
    args = parser.parse_args()
    if args.run:
        import fcntl
        OUTPUT.mkdir(parents=True, exist_ok=True)
        with (OUTPUT/'manager.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                run()
            except Exception as error:
                dump(OUTPUT/'FAILED.json', dict(status='failed', error=f'{type(error).__name__}: {error}'))
                raise
    else:
        parser.print_help()
