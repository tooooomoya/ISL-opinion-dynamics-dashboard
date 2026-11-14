"""Warm-start audit: embed existing raw-fit 13-dim runs in the new box and test GP predictive skill.

Reads docs/report/existing-heterogeneity-search-2026-10-30/per_seed_heterogeneity.csv (read-only).
Objectives per setting (mean over seeds): W-profile loss, |within-bin Gini - 0.68494|, |Q - 0.4783|.
Run with the botorch venv.
"""
import json, warnings
import numpy as np, pandas as pd, torch
from scipy.stats import spearmanr
from botorch.models import SingleTaskGP
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
warnings.filterwarnings('ignore')
D = 'docs/report/existing-heterogeneity-search-2026-10-30/per_seed_heterogeneity.csv'
NAMES = ['beta_h','like_max_dist','q_tau','q_eps','q_init','rec_fraction','cost_post','cost_reshare',
         'cost_rewire','dead_after','access_prob','fy_beta','start_deg']
LOG = {'q_tau','dead_after','access_prob'}
NEW = dict(beta_h=(0,12), like_max_dist=(.3,2), q_tau=(.02,.3), q_eps=(0,.1), q_init=(0,10), rec_fraction=(.2,.95),
           cost_post=(.25,1.5), cost_reshare=(.1,2), cost_rewire=(0,4), dead_after=(20,400), access_prob=(.03,.25),
           fy_beta=(0,20), start_deg=(10,50))
df = pd.read_csv(D)
df = df[(df.fit_mode=='raw') & (df.steps==20000) & (df.init_dist=='uniform') & df.valid]
print('rows', len(df), df.source.value_counts().to_dict())
def point(t):
    t = json.loads(t); t['rec_fraction'] = t['w_rec']/10; return [t[n] for n in NAMES]
df['x'] = df.tokens.map(point)
g = df.groupby(['network','condition'])
S = g.agg(w=('all_activity_loss','mean'), gini=('all_within_gini','mean'), q=('q','mean'), n=('seed','size'),
          x=('x','first')).reset_index()
S['logw'] = np.log(S.w); S['gini_dev'] = (S.gini-0.68494).abs(); S['q_dev'] = (S.q-0.4783).abs()
X = np.array(S.x.tolist())
inside = np.stack([(X[:,i]>=NEW[n][0])&(X[:,i]<=NEW[n][1]) for i,n in enumerate(NAMES)],1)
print('settings per network', S.network.value_counts().to_dict(), 'seeds/setting', S.n.value_counts().to_dict())
print('fraction of settings inside NEW box, per dim:', dict(zip(NAMES, inside.mean(0).round(2))))
print('inside all dims:', inside.all(1).mean().round(3))
# union box = old observed support widened to declared bounds
def unit(X):
    lo = np.array([min(NEW[n][0], X[:,i].min()) for i,n in enumerate(NAMES)]); hi = np.array([max(NEW[n][1], X[:,i].max()) for i,n in enumerate(NAMES)])
    Z = X.copy().astype(float)
    for i,n in enumerate(NAMES):
        if n in LOG: Z[:,i], l, h = np.log(Z[:,i]), np.log(max(lo[i],1e-3)), np.log(hi[i]); lo[i], hi[i] = l, h
    return (Z-lo)/(hi-lo)
U = unit(X)
torch.manual_seed(0); rng = np.random.default_rng(0)
for net, sub in S.groupby('network'):
    idx = sub.index.values; folds = rng.permutation(len(idx)) % 5
    for obj in ['logw','gini_dev','q_dev']:
        y = sub[obj].values; pred = np.zeros(len(idx))
        for k in range(5):
            tr, te = folds!=k, folds==k
            m, s = y[tr].mean(), y[tr].std()
            gp = SingleTaskGP(torch.tensor(U[idx][tr]), torch.tensor(((y[tr]-m)/s)[:,None]))
            fit_gpytorch_mll(ExactMarginalLogLikelihood(gp.likelihood, gp))
            with torch.no_grad(): pred[te] = gp.posterior(torch.tensor(U[idx][te])).mean.numpy()[:,0]*s+m
        r2 = 1-((y-pred)**2).sum()/((y-y.mean())**2).sum()
        print(f'{net:7s} {obj:9s} n={len(idx)} CV R2={r2:.2f} spearman={spearmanr(y,pred)[0]:.2f}  range=[{y.min():.3f},{y.max():.3f}]')
