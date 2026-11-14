"""Per-network GP predictive check (5-fold CV) on the assembled dataset. Run with the botorch venv."""
import warnings; warnings.filterwarnings('ignore')
import numpy as np, torch
from scipy.stats import spearmanr
from botorch.models import SingleTaskGP
from botorch.models.transforms import Standardize
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from mobo_dataset import load
torch.set_default_dtype(torch.double); torch.manual_seed(0)
m, U = load(); rng = np.random.default_rng(0)
Y = ['logext', 'G', 'Q', 'logW']
for net, d in m.groupby('net'):
    d = d.reset_index(drop=True); X = torch.tensor(d[U].values); folds = rng.permutation(len(d)) % 5
    for y in Y:
        t = d[y].values; p = np.zeros(len(d)); sd = np.zeros(len(d))
        for k in range(5):
            tr, te = folds != k, folds == k
            gp = SingleTaskGP(X[tr], torch.tensor(t[tr])[:, None], outcome_transform=Standardize(m=1))
            fit_gpytorch_mll(ExactMarginalLogLikelihood(gp.likelihood, gp))
            with torch.no_grad(): post = gp.posterior(X[te]); p[te] = post.mean[:, 0].numpy(); sd[te] = post.variance[:, 0].sqrt().numpy()
        r2 = 1 - ((t - p) ** 2).sum() / ((t - t.mean()) ** 2).sum(); z = (t - p) / sd
        so = (d.src == 'sobol').values
        r2s = 1 - ((t[so] - p[so]) ** 2).sum() / ((t[so] - t[so].mean()) ** 2).sum()
        print(f'{net:7s} {y:7s} n={len(d)} CV R2={r2:.2f} (sobol rows {r2s:.2f}) spearman={spearmanr(t,p)[0]:.2f} '
              f'RMSE={np.sqrt(((t-p)**2).mean()):.3f} sd(y)={t.std():.3f} z-sd={z.std():.2f}', flush=True)
