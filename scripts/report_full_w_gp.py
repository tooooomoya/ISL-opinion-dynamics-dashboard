"""Summarize saved full-W cross-validation predictions; no model fitting."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/report/full-w-gp-check-2026-11-02'


def main():
    summary = pd.read_csv(OUT / 'summary.csv')
    predictions = pd.read_csv(OUT / 'heldout_predictions.csv')
    rankings = []
    for (net, variant), d in predictions.groupby(['net', 'variant']):
        k = len(d) // 4
        actual = set(d.nsmallest(k, 'observed_logW').index)
        predicted = set(d.nsmallest(k, 'predicted_logW').index)
        rankings.append(dict(network=net, variant=variant,
                             best_quartile_recall=len(actual & predicted)/k,
                             random_selection_expected_recall=k/len(d)))
    merged = summary.merge(pd.DataFrame(rankings), on=['network', 'variant'])
    merged.to_csv(OUT / 'comparison.csv', index=False)
    fig, axes = plt.subplots(2, 3, figsize=(12, 7), constrained_layout=True)
    for row, variant in enumerate(['ard', 'saas']):
        for col, net in enumerate(['hkshuf', 'random', 'dcsbm']):
            ax = axes[row, col]
            d = predictions[(predictions.net == net) & (predictions.variant == variant)]
            for src, color, label in [('sobol', '#237ca8', 'New Sobol'), ('old', '#d47e27', 'Existing')]:
                p = d[d.src == src]
                ax.scatter(p.observed_logW, p.predicted_logW, s=13, alpha=.6,
                           color=color, label=label, edgecolors='none')
            lo = min(d.observed_logW.min(), d.predicted_logW.min()) - .1
            hi = max(d.observed_logW.max(), d.predicted_logW.max()) + .1
            ax.plot([lo, hi], [lo, hi], '--', color='.4', lw=1)
            ax.set(xlim=(lo, hi), ylim=(lo, hi), xlabel='Observed log W ratio loss',
                   ylabel='Held-out predicted log W ratio loss')
            s = merged[(merged.network == net) & (merged.variant == variant)].iloc[0]
            ax.set_title(f'{net} · {variant.upper()}\nR²={s.r2:.2f}, rank ρ={s.spearman:.2f}')
            ax.grid(alpha=.15)
    axes[0, 0].legend(fontsize=8)
    fig.suptitle('Full symmetric W profile: relative activity, neutral = 1\n'
                 '5-fold cross-validation · 320 settings per network · lower loss is better')
    fig.savefig(OUT / 'heldout_predictions.png', dpi=160)
    plt.close(fig)
    table = ['| Network | GP | CV R² | Spearman | Best-quartile recall |',
             '|---|---|---:|---:|---:|']
    for _, r in merged.iterrows():
        table.append(f'| {r.network} | {r.variant} | {r.r2:.3f} | {r.spearman:.3f} | '
                     f'{r.best_quartile_recall:.1%} |')
    audit = json.loads((OUT / 'ratio_audit.json').read_text())
    text = '''# Full-W ratio surrogate check — 2026-11-02

This is a predictive check, not a new ABM sweep or Bayesian optimization run.

The empirical target is pre-event, 2020-01-01 through 2021-01-07. The primary
model event count is original posts plus reposts. For each ideology bin, activity
is events per agent. Mirror bins' per-agent rates receive equal weight, then are
divided by the neutral rate. The symmetric seven-bin target is
`[1.739458, 1.048631, 0.701943, 1, 0.701943, 1.048631, 1.739458]`.

The full W loss is the mean of the three squared standardized log-ratio
deviations (extreme, partisan, slight). The fixed engineering scales are
`[0.161978, 0.174341, 0.168857]`, inherited from the frozen target. Thus the
inner trough matters; fitting extreme/neutral alone is not sufficient.
Absolute posting totals are not fitted. The existing half-event pseudocount
per original bin regularizes zeros and introduces a small dependence on
count scale when counts are sparse. The unsmoothed ratio definition is
exactly invariant to multiplying all activity by the same constant.
For the 2,304 Sobol runs, removing this pseudocount changes W loss by a
median 0.0000214 and maximum 0.05436; no folded rate is zero. See
`smoothing_sensitivity.json`. Historical losses are retained unchanged.

All ''' + str(audit['checked_jobs']) + ''' Sobol job losses were reconstructed from stored
per-person rates, populations and window duration. Maximum discrepancy: ''' + str(audit['max_loss_reconstruction_error']) + '''.

Each network has 320 distinct parameter settings: 256 Sobol plus 64 previous
raw-fit settings. Seeds are aggregated before splitting, preventing seed
replicates of a setting from leaking across folds. Exact duplicate encoded
settings are rejected. Both GP variants use the same five folds, matching
the prior CV split. Existing and new settings are mixed in these folds.

The response matches the earlier check: mean across seeds of log W loss,
not log of arithmetic mean loss. GP likelihood noise is learned; empirical
seed-mean variances are not supplied. SAAS uses 128 NUTS warmup steps,
128 draws and thinning 8. This is a short-chain exploratory comparison;
MCMC convergence and fixed seed-noise modeling need attention before BO.

''' + '\n'.join(table) + '''

Best-quartile recall is the overlap between the 80 truly lowest-loss settings
and the 80 lowest predicted losses, divided by 80. Random selection expects
25%. Rankings use pooled held-out predictions. These are interpolation CV
results, not proof of reliable extrapolation or BO improvement. There is no
independent final test set after model selection. Stored interval coverage
uses latent posterior SD, not predictive observation noise.

SAAS improves global R² and rank correlation on all three networks, with
modest improvement in identifying the best quarter on HK and SBM and no
improvement in that retrieval metric on Random. Use SAAS as the candidate
full-W surrogate for a small initial BO trial, retaining exploration and
checking actual improvement before a long optimization. Gini and Q can
retain their previously checked ARD surrogates. No BO is launched by this
check. Predictive noise and MCMC diagnostics remain implementation checks
for a production BO loop.

Artifacts: `comparison.csv`, `heldout_predictions.csv`,
`heldout_predictions.png`, `ratio_audit.json`, `provenance.json`, `dataset.csv`.

Reproduce the check with the separate BoTorch environment:
`/Users/tomoyatakeda/Documents/pvm-botorch-venv/bin/python scripts/check_full_w_gp.py`
Then render this report with `venv/bin/python scripts/report_full_w_gp.py`.
'''
    (OUT / 'README.md').write_text(text)
    print(merged.to_string(index=False))


if __name__ == '__main__':
    main()
