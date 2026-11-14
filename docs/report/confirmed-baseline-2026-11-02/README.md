# Confirmed calibration baselines — 2026-11-02

Working baseline ID: `confirmed-full-W-20261102`. The user designated the
completed ten-seed confirmation conditions as the baseline. No further
simulation was scheduled at designation. This freezes three network-specific
conditions rather than claiming that the empirical W has been reproduced.

## Figures

- [Full baseline-style results sheet](baseline_confirmed_fit.png): the same
  native layout as the existing `baseline_random.png`, with columns for HK,
  Random and SBM and ten fresh confirmation seeds per condition.
- [Calibration summary](baseline_confirmed_calibration.png): full symmetric
  seven-bin activity **ratios**, within-bin Gini, root repost Q, and action mix.
- [Follow-network history and standard repost snapshots](baseline_confirmed_network_snapshots.png).
- [Root repost snapshots matching the Q observation](baseline_confirmed_root_repost.png).
- [Action and strategy-selection histories](baseline_confirmed_strategy_history.png).
- [Action-selection detail](baseline_confirmed_action_selection.png).

## Frozen settings

`baseline_conditions.json` records exact searched parameters, derived reward
weights and feed mixtures, confirmed means/SDs and source conditions. It is the
parameter registry for these baselines. `baseline_columns.json` lists the exact
run directories. `selected_runs.json` records all seeds and the preselected
representative runs. The 30 source runs are in
`results/mobo_full_w_confirmation_20261102/` and remain unchanged.

| Condition | Chrono | For You | Trend | Post choices | Like choices | Repost choices | Rewire choices |
|---|---:|---:|---:|---:|---:|---:|---:|
| hkshuf | 12.050% | 45.623% | 42.326% | 8.780% | 89.353% | 0.943% | 0.924% |
| random | 13.317% | 44.780% | 41.902% | 10.435% | 86.566% | 1.498% | 1.501% |
| dcsbm | 15.098% | 24.130% | 60.773% | 11.271% | 67.713% | 21.015% | 0.001% |

Action percentages are decision shares during the final 5,000 steps, averaged
across ten seeds. Like includes gated no-ops. Final greedy strategy preference
is computed from bandit state 0 and is distinct from actual choices, which
include exploration and availability. Histories use 500-step intervals.
Error bands and bars indicate one seed SD, not uncertainty in the empirical
measurement. Group sizes absent across every seed produce empty panels.

The full sheet uses final-5k descriptive activity and attention measurements.
Its native P panel uses five opinion classes and original-post composition;
that is distinct from the seven-bin combined-activity calibration target.
Calibration uses the final 10,000 steps, neutral-normalized activity with equal
weight to mirror-bin per-person means, Gini, and root repost Q. The half-event
pseudocount from the frozen measurement protocol is retained.

Network snapshots use seed **720000**, the lowest confirmation seed, selected
without regard to visual appearance or fit. Follow panels show initial,
10k and 20k states. Colours encode intrinsic opinion; layout movement is not
opinion change. Opinions are fixed. Degree-rank curves show each condition's
own initial and final distributions.

The standard sheet's repost panel preserves the baseline convention:
**immediate-author/resharer pairs, final 5k**, with its weight cutoff and
retained-pair percentage printed. Filtering can emphasize segregation.
The additional root-repost figure uses **root-author/resharer pairs, final
10k**, the largest weak component used for Q, with **all pairs retained**.
Its edge counts and weighted event totals were checked against the saved
calibration graph. It is drawn as a weighted undirected projection, with
arrows omitted. The Q in each snapshot is for that individual seed, not the
ten-seed mean. See `root_repost_metadata.json`.

These baselines use different parameters and feed mixtures. Their differences
are not controlled estimates of the initial-network effect. The principal
remaining fit limitation is the missing inner W trough. HK and Random also
have low repost fractions; repost dominance was a diagnostic, not a fitted
objective. The figures retain these outcomes.

## Reproduction

```
venv/bin/python scripts/plot_raw_best_baseline.py --confirmation \
  --run results/mobo_full_w_confirmation_20261102 \
  --output docs/report/confirmed-baseline-2026-11-02
venv/bin/python scripts/plot_confirmed_calibration.py
```

Rendering launched no new ABM simulations. All final-10k action counts were
cross-checked against stored calibration totals, ten distinct seeds were
required per condition, and the native panels, strategy figure, calibration
summary and exact root graph snapshots were visually inspected.

## Subsequent mechanism audit

The user flagged low rewiring, rare reshares and unusual network structure.
[The audit](../confirmed-baseline-mechanism-audit-2026-11-02/README.md) compares
actual old baseline parameters, verifies reshare-code continuity and identifies
exploration-only reposting/rewiring in HK/Random, frequent gated Like no-ops,
and persistence of the initial SBM blocks. Baseline settings remain frozen.

Following the cost-coverage audit, the user authorized a separate
[lower-cost BO branch](../low-cost-bo-2026-11-02/README.md), capped at 54
evaluations. This continuation leaves the baseline parameters and results
unchanged.
