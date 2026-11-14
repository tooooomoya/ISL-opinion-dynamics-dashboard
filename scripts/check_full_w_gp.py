"""Compare GP prediction of the existing symmetric, neutral-relative W loss.

Uses the same per-setting mean log loss and five folds as mobo_gp_cv.py.
Writes held-out predictions and incremental summaries for a reproducible audit.
No ABM simulations are launched or historical outputs changed.
"""
import os
for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '2'

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr
from botorch.fit import fit_fully_bayesian_model_nuts, fit_gpytorch_mll
from botorch.models import SingleTaskGP
from botorch.models.fully_bayesian import SaasFullyBayesianSingleTaskGP
from botorch.models.transforms import Standardize
from gpytorch.mlls import ExactMarginalLogLikelihood

from calibration_metrics import neutral_activity_loss
from mobo_dataset import ROOT, load


def audit_ratios():
    target = json.loads((ROOT / 'results/mobo_sobol_20261030/targets.json').read_text())
    max_error = 0.
    n = 0
    for f in (ROOT / 'results/mobo_sobol_20261030/jobs').glob('*.json'):
        j = json.loads(f.read_text())
        if j['status'] != 'ok':
            continue
        window = j['steps'] - j['window_start']
        populations = np.asarray(j['populations'])
        counts = np.rint(np.asarray(j['all_rates']) * populations * window)
        loss, _ = neutral_activity_loss(counts, populations, window, target)
        max_error = max(max_error, abs(loss - j['all_activity_loss']))
        n += 1
    assert max_error < 1e-9, max_error
    # With no pseudocount, common activity scaling cancels exactly.
    rates = np.array([2., 1.1, .7, 1., .7, 1.1, 2.])
    def ratios(r):
        return np.array([(r[0]+r[6])/2, (r[1]+r[5])/2,
                         (r[2]+r[4])/2, r[3]]) / r[3]
    assert np.allclose(ratios(rates), ratios(rates * 37.))
    return dict(checked_jobs=n, max_loss_reconstruction_error=max_error,
                target_seven_ratios=target['symmetric_neutral']['ratios'][:3]
                + [1.] + target['symmetric_neutral']['ratios'][2::-1],
                definition='mean squared standardized error of three mirror-averaged log ratios to neutral',
                smoothing='0.5 event per original bin before per-person rates; negligible at high counts, not exactly scale invariant at very low counts')


def main():
    out = ROOT / 'docs/report/full-w-gp-check-2026-11-02'
    out.mkdir(parents=True, exist_ok=True)
    audit = audit_ratios()
    (out / 'ratio_audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    print('Ratio audit:', audit, flush=True)
    torch.set_default_dtype(torch.double)
    torch.set_num_threads(2)
    data, columns = load()
    data.to_csv(out / 'dataset.csv', index=False)
    rng = np.random.default_rng(0)
    all_predictions, summaries = [], []
    for net, d in data.groupby('net'):
        d = d.reset_index(drop=True)
        # Prevent the same physical setting leaking between training and test folds.
        assert not d.duplicated(columns).any(), 'Duplicate parameter settings need grouped folds'
        folds = rng.permutation(len(d)) % 5
        X = torch.tensor(d[columns].to_numpy())
        y = d.logW.to_numpy()
        for variant in ('ard', 'saas'):
            t0 = time.time()
            pred, sd = np.zeros(len(d)), np.zeros(len(d))
            for k in range(5):
                torch.manual_seed(100 + k)
                train, test = folds != k, folds == k
                yt = torch.tensor(y[train])[:, None]
                if variant == 'saas':
                    gp = SaasFullyBayesianSingleTaskGP(X[train], yt, outcome_transform=Standardize(m=1))
                    fit_fully_bayesian_model_nuts(gp, warmup_steps=128, num_samples=128,
                                                  thinning=8, disable_progbar=True)
                    with torch.no_grad():
                        p = gp.posterior(X[test])
                        mean = p.mean.mean(0)[:, 0]
                        variance = p.variance.mean(0)[:, 0] + p.mean.var(0, unbiased=False)[:, 0]
                else:
                    gp = SingleTaskGP(X[train], yt, outcome_transform=Standardize(m=1))
                    fit_gpytorch_mll(ExactMarginalLogLikelihood(gp.likelihood, gp))
                    with torch.no_grad():
                        p = gp.posterior(X[test])
                        mean, variance = p.mean[:, 0], p.variance[:, 0]
                pred[test], sd[test] = mean.numpy(), variance.sqrt().numpy()
                print(f'{net} {variant} fold {k+1}/5 complete', flush=True)
            z = (y - pred) / sd
            row = dict(network=net, variant=variant, n=len(d),
                       r2=float(1 - ((y-pred)**2).sum()/((y-y.mean())**2).sum()),
                       spearman=float(spearmanr(y, pred).statistic),
                       rmse=float(np.sqrt(np.mean((y-pred)**2))),
                       standardized_residual_sd=float(z.std()),
                       latent_interval_95_coverage=float((abs(z) <= 1.96).mean()),
                       elapsed_seconds=time.time()-t0)
            summaries.append(row)
            frame = d[['net', 'src', 'cond']].copy()
            frame['variant'], frame['fold'] = variant, folds
            frame['observed_logW'], frame['predicted_logW'], frame['latent_sd'] = y, pred, sd
            all_predictions.append(frame)
            pd.DataFrame(summaries).to_csv(out / 'summary.csv', index=False)
            pd.concat(all_predictions).to_csv(out / 'heldout_predictions.csv', index=False)
            print(json.dumps(row), flush=True)
    (out / 'COMPLETE.json').write_text(json.dumps(dict(status='complete', models=6,
        note='Predictive comparison only. Seed-level noise is inferred, not supplied as fixed variance. '
             'Same folds used for both variants; no independent model-selection test set.'), indent=2)+'\n')


if __name__ == '__main__':
    main()
