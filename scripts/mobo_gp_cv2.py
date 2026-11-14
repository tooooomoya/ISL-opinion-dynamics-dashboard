"""GP variants for the hard metric (log extreme/neutral) and others: base ARD GP, input warping, SAAS."""
import sys, time, warnings; warnings.filterwarnings('ignore')
import numpy as np, torch
from scipy.stats import spearmanr
from botorch.models import SingleTaskGP
from botorch.models.transforms import Standardize
from botorch.models.transforms.input import Warp
from botorch.models.fully_bayesian import SaasFullyBayesianSingleTaskGP
from botorch.fit import fit_gpytorch_mll, fit_fully_bayesian_model_nuts
from gpytorch.mlls import ExactMarginalLogLikelihood
from mobo_dataset import load
torch.set_default_dtype(torch.double); torch.manual_seed(0)
variant, ys = sys.argv[1], sys.argv[2].split(',')
m, U = load(); rng = np.random.default_rng(0)
def fit_predict(Xtr, ytr, Xte):
    yt = torch.tensor(ytr)[:, None]
    if variant == 'saas':
        gp = SaasFullyBayesianSingleTaskGP(Xtr, yt, train_Yvar=None, outcome_transform=Standardize(m=1))
        fit_fully_bayesian_model_nuts(gp, warmup_steps=128, num_samples=128, thinning=8, disable_progbar=True)
        with torch.no_grad():
            post = gp.posterior(Xte); mu = post.mean.mean(0)[:, 0]; var = post.variance.mean(0)[:, 0] + post.mean.var(0)[:, 0]
        return mu.numpy(), var.sqrt().numpy()
    kw = dict(input_transform=Warp(d=Xtr.shape[-1], indices=list(range(Xtr.shape[1])))) if variant == 'warp' else {}
    gp = SingleTaskGP(Xtr, yt, outcome_transform=Standardize(m=1), **kw)
    fit_gpytorch_mll(ExactMarginalLogLikelihood(gp.likelihood, gp))
    with torch.no_grad(): post = gp.posterior(Xte)
    return post.mean[:, 0].numpy(), post.variance[:, 0].sqrt().numpy()
for net, d in m.groupby('net'):
    d = d.reset_index(drop=True); X = torch.tensor(d[U].values); folds = rng.permutation(len(d)) % 5
    for y in ys:
        t = d[y].values; p = np.zeros(len(d)); sd = np.zeros(len(d)); t0 = time.time()
        for k in range(5):
            tr, te = folds != k, folds == k
            p[te], sd[te] = fit_predict(X[tr], t[tr], X[te])
        r2 = 1 - ((t - p) ** 2).sum() / ((t - t.mean()) ** 2).sum(); z = (t - p) / sd
        print(f'{variant:5s} {net:7s} {y:7s} CV R2={r2:.2f} spearman={spearmanr(t,p)[0]:.2f} RMSE={np.sqrt(((t-p)**2).mean()):.3f} z-sd={z.std():.2f} ({time.time()-t0:.0f}s)', flush=True)
