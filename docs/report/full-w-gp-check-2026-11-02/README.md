# Full-W ratio surrogate check — 2026-11-02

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

All 2304 Sobol job losses were reconstructed from stored
per-person rates, populations and window duration. Maximum discrepancy: 0.0.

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

| Network | GP | CV R² | Spearman | Best-quartile recall |
|---|---|---:|---:|---:|
| dcsbm | ard | 0.521 | 0.500 | 37.5% |
| dcsbm | saas | 0.592 | 0.596 | 42.5% |
| hkshuf | ard | 0.531 | 0.580 | 45.0% |
| hkshuf | saas | 0.563 | 0.618 | 46.2% |
| random | ard | 0.468 | 0.434 | 37.5% |
| random | saas | 0.555 | 0.499 | 37.5% |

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
