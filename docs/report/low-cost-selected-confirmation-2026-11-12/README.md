# Selected ten-seed confirmation figures — 2026-11-12

`baseline_low_cost_confirmed_fit.png` is the full native baseline-style results sheet, rendered by `scripts/plot_std.py`. Left: DC-SBM point 2. Right: HK-shuffled point 4. Both use ten confirmation seeds, 740000–740009, and 20,000 simulation steps. Descriptive baseline panels use the final 5,000 steps. Network snapshots use the lowest seed, 740000, without selecting by appearance or fit. Standard repost panels show filtered immediate-author pairs, final 5,000 steps; they differ from the root-attributed graphs used for calibration Q.

DC-SBM runs are referenced in `results/low_cost_sbm_confirmation_20261106`; HK-shuffled runs are in `results/low_cost_all_confirmation_20261110`. Search seeds are excluded. Exact directories and parameters are recorded in `baseline_columns.json` and `selected_runs.json`. No simulations were launched.

The action-selection and network-snapshot PNGs export native panels from the full sheet. The strategy-history PNG uses all ten seeds. Supplementary activity PNGs show each side separately using raw original-plus-repost activity per person, divided by that seed's neutral rate, over the final 10,000 steps. Thin lines show individual seeds; error bars show sample seed SD. The empirical target remains symmetrized. `bilateral_activity_per_seed.csv` records their source values.

Both extremes exceed neutral in all ten seeds for both conditions. Both neutral-adjacent classes are below neutral in three DC-SBM seeds and five HK-shuffled seeds. These counts describe separate sides, unlike the folded symmetric diagnostics in the original confirmation summary.

Reproduce the full baseline sheet:

```sh
venv/bin/python scripts/plot_raw_best_baseline.py --low-cost-confirmation --run results/low_cost_all_confirmation_20261110 --output docs/report/low-cost-selected-confirmation-2026-11-12
```

Validation: ten unique valid seeds per condition, identical parameters within each condition, final-10k original/repost counts checked against saved calibration totals for every seed, successful full native rendering, and visual inspection of activity, action and network panels. Two-column native heading offsets were adjusted to keep labels inside the canvas.
