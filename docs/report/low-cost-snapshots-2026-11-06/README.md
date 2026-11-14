# Lower-cost exploratory figures — 2026-11-06

Generated from existing completed runs; no simulations or confirmation launched. This report supplements the frozen confirmed baselines without replacing them.

Columns are previously discussed tradeoff examples, selected before drawing: HK-shuffled point 4, Random point 2, DC-SBM point 2 from `results/mobo_low_cost_20261102`. Each has three search seeds (730000–730002), 20,000 steps, uniform initial opinions and raw mean identity similarity. These are separate parameter conditions, not one parameter set shared across networks. They are not independently confirmed winners.

- `baseline_low_cost_fit.png`: complete baseline-style detailed results, including action choices by opinion/followers, identity/recognition, original/repost activity, attention, network snapshots and degree statistics.
- `baseline_low_cost_calibration.png`: symmetric seven-bin activity ratios, mean within-bin activity Gini, root repost Q, and action choices. Lines and bars are three-seed means; errors show sample seed SD, not confidence intervals. Mirror averaging imposes symmetry in the displayed calibration profile; it is not a claim that each finite run is exactly symmetric. Half-event smoothing matches the frozen W-loss pipeline.
- `baseline_low_cost_network_snapshots.png`: native panels from the full baseline figure, initial/mid/final follow networks and standard filtered immediate-source repost networks (final 5,000 steps).
- `baseline_low_cost_root_repost.png`: exact root-attributed graph for Q (final 10,000 steps), largest weak component, no edge cutoff. Directed pair/event counts checked against stored calibration metrics. Drawn as a weighted undirected projection without arrows. This graph differs from the standard baseline repost panel.
- `baseline_low_cost_strategy_history.png`: action history, opinion-group action histories, and final greedy preferences versus observed choices; three-seed means and SD. Greedy preferences are not convergence probabilities.
- `baseline_low_cost_action_selection.png`: native action panels from the full baseline figure.
- `baseline_low_cost_parameters.png` and `parameters.csv`: selected parameter settings.

Graph snapshots use the lowest seed (730000), chosen deterministically rather than selected for appearance. Aggregated descriptive panels use the final 5,000 steps; calibration uses final 10,000 steps. Like choices include gated no-ops. Repost fraction among publications differs from repost fraction among all decisions.

DC-SBM point 2 reproduces the qualitative W pattern (inner troughs shallower than target) and has Q close to target, but Gini overshoots. Interpretation remains exploratory with only three search seeds.

Reproduce:

```sh
venv/bin/python scripts/plot_raw_best_baseline.py --low-cost --run results/mobo_low_cost_20261102 --output docs/report/low-cost-snapshots-2026-11-06
venv/bin/python scripts/plot_low_cost_details.py
```

Validation: raw final-10k original/repost count checks in the baseline wrapper, three valid unique seeds with identical parameters per network, stored root-graph pair/event checks, and visual inspection of exported figures.
