# Lower-cost Bayesian exploration — 2026-11-02

User-authorized continuation after the cost-coverage audit. The confirmed
baselines remain frozen. This study tests lower costs, with the same empirical
targets and ABM; it does not change model mechanisms or add behavioral targets.

## Fixed budget and bounds

- One round: **6 new settings × 3 networks × 3 seeds = 54 simulations**.
- Reshare cost **0–0.5**, rewire cost **0–1**. The other 17 searched dimensions
  keep the broad union ranges from the completed Sobol design, including
  independent original-post cost 0–2. No assumption that reshare is always
  cheaper than Post is added.
- One of the six settings per network is selected by qLogNEHVI within the
  previously untested near-zero corner: reshare ≤0.05 and rewire ≤0.1. The other
  five are selected over the entire restricted box, accounting for pending
  selections. Candidate pools include exact zero-cost axes and zero/zero.
- Fresh seeds **730000–730002**; n=1000; uniform fixed opinions; raw identity
  fit; 20,000 steps with the final 10,000-step calibration window.
- At most **12 concurrent JVMs**, 2 GB initial heap; one same-seed/parameter
  4 GB retry for an out-of-memory failure. Each attempt has a 3,600 s timeout.
- Stop after this round. No automatic confirmation, longer-horizon validation,
  additional BO rounds, or changes to the frozen baseline parameters.

## Targets and comparisons

Three separate objectives are preserved:

1. Full symmetric seven-bin W **ratios**, combined original-plus-repost activity
   per person divided by neutral. Target
   `[1.739458, 1.048631, 0.701943, 1, 0.701943, 1.048631, 1.739458]`.
   All three nontrivial mirror-group log ratios enter the inherited W loss.
   Absolute posting totals are not fitted. GP response is mean seed-level log
   W loss, consistent with the earlier validation and BO pilot.
2. Mean within-bin combined-activity Gini target **0.684936634894914**.
3. Root-attributed repost Q target **0.4783239903469115**.

W and Gini use the same pre-event empirical window, 2020-01-01–2021-01-07.
The upstream collection filters remain unresolved, so mapping empirical records
to original-plus-repost events remains provisional. Repost Q comes from the
separate Conover network, not the same jointly observed panel population.

Action composition, gated Like no-ops, repost fraction, degree shape and
initial-edge persistence remain **diagnostics**, not new optimization targets.

Each network (HK-shuffled / Random / DC-SBM) has its own surrogate and proposals.
The same parameter vector is not required to fit all networks.

## Surrogates and acquisition

The dataset contains **3,408** compatible historical seed runs, including the
previous BO pilot and ten-seed confirmation. Exact duplicate seed/condition
observations are rejected. Settings with any invalid seed are excluded as a
whole from training, leaving **324 HK, 322 Random, 325 SBM** feasible settings.
Each network has **28** feasible existing settings within the restricted costs.

SAAS-GP models mean log W loss; ARD-GPs model mean Gini and Q. Training noise is
the empirical variance of the seed mean with the same numerical floors as the
previous pilot. Shared-seed noise correlations are approximated diagonally.
SAAS uses 256 NUTS warmup and 256 samples, thinning 16. Diagnostics are saved;
more than 5% divergent transitions blocks launch. Single-chain diagnostics do
not establish multi-chain convergence.

GPs train on **all** compatible feasible settings. Acquisition uses **only the
observed lower-cost feasible front** as its baseline: the task is to find the
best joint fit available under the cost restrictions, even if out-of-region
high-cost conditions dominate it globally. Both restricted and global observed
hypervolume comparisons are reported after the round.

The objective transform and reference are unchanged:
`[-mean(log W loss), -|Gini-target|/0.1, -|Q-target|/0.05]`, reference
`[-log(12), -4, -3]`. These engineering bounds are not confidence intervals or
a weighted-sum objective.

Acquisition is sequential qLogNEHVI over a finite canonical pool, not TuRBO or
an exhaustive continuous optimizer. Each network's pool contains 1,024 Sobol
points across the restricted box, 1,024 local perturbations around its observed
lower-cost Pareto front, and 256 near-zero candidates. Integer rounding,
conditional-coordinate masking, and deduplication against **all** previously
evaluated conditions occur before acquisition scoring. The GP coordinate
system remains the original broad unit cube so historical points retain their
correct coordinates; the cost candidate bounds occupy only a subset of it.

Acquisition uses 32 Monte Carlo draws; baseline pruning uses 64 draws and can
retain all 28 lower-cost points. Pending choices are handled explicitly and
each selection is logged. These are bounded pilot approximations.

## Reproduction, status and artifacts

Driver: `scripts/mobo_low_cost.py --run`, using the separate environment
`/Users/tomoyatakeda/Documents/pvm-botorch-venv/bin/python`.

The persistent launch uses tmux session `pvm_low_cost_20261102`, with output
redirected to `logs/mobo_low_cost_20261102.log`. PID is recorded in
`logs/mobo_low_cost_20261102.pid`. The initial `nohup`/`disown` attempt exited
before Python initialized under the command-tool session; tmux replaced it.
No simulations or model fitting were lost in that launch attempt.

Study directory: `results/mobo_low_cost_20261102/`. `RUNNING.json` gives the
current stage. Per-network and combined `proposals*.json` record parameters and
predictions. Exact compiled classes and source are copied from the compatible
frozen Sobol implementation, and measurement-code hashes must match. Driver
and helper scripts and their hashes are archived before work begins.

After selection, this folder receives `proposals.csv/json`. After simulations,
the manager writes `observed_vs_predicted.csv`, global
`observed_hypervolume.csv`, restricted `lower_cost_hypervolume.csv`,
`behavior_per_seed.csv`, `behavior_means.csv`, and `status.json`.
Run-directory `COMPLETE.json` records successful and failed jobs. Invalid
conditions cannot improve reported fronts; resource failures are not encoded
as arbitrary fitness observations. Behavioral diagnostics retain every
successful seed, including invalid ones, with validity flagged separately.
Behavioral action shares refer to the final 5k; calibration/repost fraction
use the final 10k. Edge overlap records endpoint intersection, not proof that
an edge was never removed and re-added.

Checks in `scripts/test_mobo_low_cost.py` passed: restricted cost bounds while
other coordinates remain broad, exact zero/canonical deduplication, removal
of previously evaluated points, and reserved-corner sequential selection using
the actual mixed-GP acquisition. Log: `logs/mobo_low_cost_tests_20261102.log`.

Preflight: no active ABM runs, 120 GB machine RAM, about 87 GB under `results/`,
and about 1.6 TiB free disk. No cleanup was needed.
