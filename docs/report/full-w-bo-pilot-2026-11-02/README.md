# Full W ratio Bayesian optimization pilot — 2026-11-02

One bounded round: 6 proposed settings per network × 3 fresh seeds = **54 ABM
runs**, with 12 concurrent JVMs at most. This does not authorize or schedule a
second round. Search seeds are 710000–710002, horizon 20,000 steps, measurement
window the final 10,000 steps, n=1000, uniform fixed opinions, raw identity fit.

The manager first fits models and saves proposals; it starts simulations only
after all three networks have six checked proposals. The exact compiled ABM and
Java source are copied from `results/mobo_sobol_20261030`, preserving the model
that generated the training data. The measurement-code hashes must match.

## Objectives and observations

Three separate objectives, with no weighted-sum selection:

1. Full symmetric W ratio loss. Per-person original-plus-repost activity is
   averaged equally between mirror bins and divided by neutral. Seven-bin
   target: `[1.739458, 1.048631, 0.701943, 1, 0.701943, 1.048631, 1.739458]`.
   The inherited mean squared standardized log-ratio error includes all three
   nontrivial mirror groups. It does not fit absolute posting volume. The
   existing half-event pseudocount is retained; see the full-W surrogate audit.
2. Distance to mean within-bin Gini **0.684936634894914**, equal weight across
   seven ideology bins, using combined original-plus-repost individual activity.
3. Distance to root-attributed repost-network Q **0.4783239903469115**.

W and Gini targets use the same pre-event window, 2020-01-01–2021-01-07,
and 762 deduplicated panel accounts. The empirical collection filters do not
establish original/repost/reply inclusion, so combined model activity remains
a provisional observation mapping. Q is from the separate Conover network;
these are stylized pattern targets, not a joint population likelihood.

HK-shuffled, Random, and DC-SBM have separate surrogates and proposals. No
parameter vector is required to fit all three networks. Rewire share, degree
statistics, original/repost shares and separate heterogeneity remain diagnostics.

## Surrogates and acquisition

- 19 dimensions, the widened union box used by the completed Sobol study.
- Compatible 20k-step raw-fit settings provide the warm start. Every setting
  with any invalid seed is excluded as a whole: 318 HK, 317 Random, 319 SBM.
- SAAS-GP models mean seed-level **log(full W loss)**; ordinary ARD GPs model
  mean Gini and mean Q. SAAS uses 256 NUTS warmup and 256 draws, thinning 16.
  Diagnostics are saved; >5% divergent transitions blocks simulation launch.
  A single chain cannot establish multi-chain convergence.
- Training noise is empirical variance **of the seed mean**, with numerical
  floors. This is an explicit noise refinement from the earlier inferred-noise
  CV, rather than a claim that the exact production specification was validated.
  Shared seeds cause cross-setting correlations; diagonal noise is approximate.
- ARD posteriors are explicitly replicated over the SAAS MCMC axis. Integration
  checks verify mean/variance equivalence and batched acquisition behavior.
- qLogNEHVI selects six settings sequentially from a fresh pool of 1,024 global
  Sobol points plus 1,024 perturbations around the observed Pareto set. Integer
  rounding, inactive-coordinate canonicalization and deduplication happen
  **before** acquisition scoring. This is approximate acquisition optimization
  over a finite pool, not TuRBO or exhaustive continuous maximization.
- Baseline pruning uses 64 draws, retaining at most half the training points.
  Acquisition MC uses 32 draws. These are bounded pilot approximations.

Hypervolume reference is frozen before proposals: W loss **12**, absolute
Gini error **0.4**, absolute Q error **0.15**. Maximization coordinates are
`[-mean(log W loss), -|mean Gini-target|/0.1, -|mean Q-target|/0.05]`, reference
`[-log(12), -4, -3]`. These are engineering choices, not confidence intervals.
The positive unit conversions are not weighted-sum objective weights.

## Status and output

Run directory: `results/mobo_full_w_pilot_20261102/`.
Manager log: `logs/full_w_bo_pilot_20261102.log`.
PID: `logs/full_w_bo_pilot_20261102.pid`.

`RUNNING.json` records the live stage. `FAILED.json`, if present, records a
manager error. `COMPLETE.json` is written after the bounded batch finishes.
Per-simulation jobs retain their success/failure status; resource failures are
not converted to arbitrary scientific objective values. One 2→4 GB retry is
allowed for out-of-memory failures, with the same parameters and seed.

`proposals.csv/json` contain settings and predictions. After all jobs return,
the manager automatically writes `observed_vs_predicted.csv`,
`observed_hypervolume.csv`, and `status.json` here. Hypervolume improvement is
computed separately per network and only includes complete, valid conditions.
It is a noisy three-seed pilot result; finalists still need ten fresh seeds.

Integration checks: `scripts/test_full_w_pilot.py`, log
`logs/full_w_pilot_tests_20261102.log` (3 checks passed).

The next decision is based on actual full-W improvement, Pareto improvement,
prediction errors and runtime. There is no automatic ten-round continuation.
