# Lower-cost BO results — 2026-11-03

Completed 2026-11-02 at 20:32 JST. All 54 simulations succeeded; all 18 conditions passed validity checks on all three seeds. Runtime from frozen design to completion was about 40 minutes. No further runs or confirmation were scheduled automatically.

The observed lower-cost Pareto front improved for every network, and all three also contributed to the global observed front. This is one three-seed round, not convergence or ten-seed confirmation.

## Promising tradeoffs

| Condition | W mean | Extreme/neutral | Partisan/neutral | Slight/neutral | Gini | Root Q | Reposts / publications | Rewire choices / decisions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hkshuf / 4 | 1.756 | 1.438 | 1.044 | 0.969 | 0.510 | 0.390 | 92.7% | 3.69% |
| random / 2 | 2.084 | 1.332 | 1.025 | 0.954 | 0.753 | 0.421 | 66.4% | 0.43% |
| dcsbm / 2 | 2.164 | 1.695 | 1.198 | 0.883 | 0.810 | 0.462 | 59.4% | 0.41% |
| Empirical target | 0 | 1.739 | 1.049 | 0.702 | 0.685 | 0.478 | diagnostic | diagnostic |

The table illustrates different tradeoffs; it is not a scalar ranking or a declaration of winners. Calibration metrics and publication fractions use the final 10k; decision shares use the final 5k. Publication fractions are seed-wise repost/(original+repost), averaged across three seeds.

SBM point 2 is a promising lower-cost example: reshare cost 0.119709, rewire cost 0.352212, extremes/neutral 1.695, slight/neutral 0.883, Q 0.462, Gini 0.810. Its repost fraction is about 59% while final rewire choices are 0.41%. This demonstrates that lower action costs need not imply a high final rewiring share, and repost dominance can coexist with it. Gini overshoots 0.685 and the full W trough remains too shallow. Its initial endpoint overlap is only about 2%, so low final rewiring does not mean the network remained static throughout the run.

Near-zero reserved candidates had approximately 25–31% rewire choices and mostly flat activity profiles, with Gini about 0.27–0.60. Thus the exactly/nearly free corner exhibits a different regime. The promising cases have small positive costs. These are observations of different parameter vectors, not isolated causal cost effects.

Existing confirmed baseline parameters remain frozen. New candidates require independent ten-seed confirmation before reproducibility claims. See the raw per-condition predictions, outcomes, and behavioral diagnostic CSVs in this folder.
