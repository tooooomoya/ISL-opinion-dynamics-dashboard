# Full-W finalist confirmation — 2026-11-02

Three conditions, **10 fresh seeds each (30 simulations)**. This starts the
confirmation stage, retaining completed searches. There is no new BO round.

Each network's finalist maximizes its exclusive hypervolume contribution on
the feasible Pareto front, using the pilot's frozen reference and transforms.
Selection considers all compatible prior observations plus the completed BO
pilot. Selection is frozen before observing confirmation outcomes. This is a
tradeoff selection rule, not a claim of a unique optimum.

| Network | Selected condition | Selection W loss, geometric mean | Within-bin Gini | Root Q |
|---|---|---:|---:|---:|
| HK-shuffled | BO point 3 | 3.471 | 0.679 | 0.446 |
| Random | Sobol point 105 | 2.774 | 0.619 | 0.452 |
| DC-SBM | BO point 3 | 2.737 | 0.685 | 0.464 |

These are **three-seed selection estimates**, not confirmation results. The
inner trough of the empirical W is still weak: selection slight/neutral ratios
are about 1.087, 0.923, 0.970 respectively, versus target 0.702. Confirmation
checks reproducibility and joint pattern fit, not whether the complete W has
already been reproduced.

The primary W objective uses combined original-plus-repost activity per person,
equal-weight mirror-bin means divided by neutral. The symmetric seven-bin
target is `[1.739458, 1.048631, 0.701943, 1, 0.701943, 1.048631, 1.739458]`.
The unchanged loss includes all three nontrivial log ratios. Absolute posting
counts are not calibration targets. The other targets are mean within-bin
Gini 0.684936634894914 and root repost Q 0.4783239903469115.

Seeds 720000–720009 are disjoint from the training and pilot seeds. There are
12 concurrent JVMs at most. Each run has n=1000, 20,000 steps and the final
10,000-step measurement window, uniform fixed opinions, and raw identity fit.
The same seed IDs are used for each network condition; this does not establish
matched network realizations. Exact compiled classes and source are copied
from the pilot, and measurement-code hashes must match. Parameter dictionaries
were checked for exact equality with the stored source jobs.

The same horizon is intentional: changing both seeds and run length would
confound replication with temporal drift. Longer-horizon checks are separate
and are not automatically scheduled.

Frozen settings and selection details: `finalists.json`,
`finalist_parameters.csv`, `selection_pareto_fronts.csv`.

The manager writes `per_seed.csv`, `confirmation_summary.csv` and `status.json`
after the batch. Summaries retain every successful seed, including unfavorable
or structurally invalid outcomes, and report valid-run counts separately. They
include mean/SD of full-W loss, all folded ratios, Gini and Q, together with
the change from the selection estimates. Failure is not encoded as an
arbitrary numerical fitness value.

Run directory: `results/mobo_full_w_confirmation_20261102/`.
Log: `logs/full_w_confirmation_20261102.log`.
PID: `logs/full_w_confirmation_20261102.pid`.
Live stage: run-directory `RUNNING.json`; final status: `COMPLETE.json`.
Manager errors, if any, appear in `FAILED.json` and the log.

The initial estimate is 45–60 minutes, based on previous runtimes; it is not a
completion guarantee. No additional rounds or simulations follow automatically.
