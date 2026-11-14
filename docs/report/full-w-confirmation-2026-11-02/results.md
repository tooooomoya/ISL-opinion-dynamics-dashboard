# Confirmation results — 2026-11-02

All 30 runs succeeded and passed structural validity checks: 10 fresh seeds per condition, 20,000 steps. Completed at 13:21 JST.

| Condition | W loss mean ± SD | Extreme/neutral | Partisan/neutral | Slight/neutral | Gini mean ± SD | Q mean ± SD |
|---|---:|---:|---:|---:|---:|---:|
| hkshuf | 3.459 ± 1.793 | 1.343 | 1.120 | 1.019 | 0.681 ± 0.007 | 0.458 ± 0.008 |
| random | 3.264 ± 1.463 | 1.308 | 1.114 | 1.012 | 0.623 ± 0.007 | 0.452 ± 0.013 |
| dcsbm | 3.027 ± 1.882 | 1.522 | 1.253 | 1.018 | 0.683 ± 0.013 | 0.419 ± 0.060 |
| Empirical target | 0 | 1.739 | 1.049 | 0.702 | 0.685 | 0.478 |

SD is across simulation seeds, not empirical uncertainty or a confidence interval. W loss is the full symmetric neutral-relative profile error; lower is better. The objective used mean seed-level log W loss; arithmetic W means above are descriptive.

The full W pattern remains unreproduced: mean slight/neutral is about 1.01–1.02 in every finalist rather than 0.702. Extremes are more active than neutral, but that alone does not reproduce W. Gini is stable and close to target for HK and SBM; Random remains around 0.623. HK Q is stable (0.458 ± 0.008). SBM Q falls from the three-seed selection mean 0.464 to 0.419 ± 0.060, so its earlier joint fit was optimistic.

Conditions use independently selected parameter settings; these are calibration finalists, not a controlled estimate of initial-network effects. Confirmation outcomes are retained for all ten seeds without favorable-seed filtering. No new optimization or longer-horizon run is automatically scheduled.
