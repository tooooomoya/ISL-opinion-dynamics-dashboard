# Existing sweep: partial sensitivity to For You

## Finding

The existing sweep is directionally consistent with the DC-SBM 2 matched experiment, but does not establish the same result as a general rule. Both adjusted models estimate positive average absolute-activity responses for neutrals and extremes, with a larger neutral response in all three networks. However, every network’s left/right extreme-to-neutral effect interval includes zero, and the linear and nonlinear models differ substantially in effect magnitude. Held-out ratio prediction is weak (R² about 0.16–0.19). The conclusion is therefore a tentative broad tendency; the strong causal result remains specific to the tested matched setting.

Analysis of existing runs only; no simulation was launched. Primary data: 2,304 successful Sobol runs, 256 shared parameter vectors × three networks × three seeds, 20,000 steps. All frozen Java source files and calibration measurement code match the DC-SBM 2 confirmation. All successful runs are retained, including 11 failing the old calibration realism screen. Adaptive BO, confirmation repeats and the recent matched experiment are excluded from model fitting.

## What the partial effect means

Increase the nominal For You share by ten percentage points while reducing Trend by the same amount, holding total algorithmic share and the other 17 searched parameters fixed. Outcomes use final-10k original-plus-repost publications per person. Rates are averaged over the three seeds at a setting before logging. The independent analysis unit is a parameter setting, not a simulation seed.

For each network separately, the linear model controls all 17 nonfeed search coordinates plus total algorithmic share. Coordinates follow the original search transformations (e.g. log-scaled learning rate). Its coefficient is a partial derivative of the fitted conditional log activity, not of the simulator. The nonlinear cross-check uses extra randomized trees with equal standardized weight on log neutral activity and the two log extreme/neutral ratios. Absolute extreme effects are reconstructed by adding neutral and ratio log sensitivities, ensuring consistency.

Nonlinear finite differences alter one or two integer For You slots and oppositely alter Trend slots, preserving each evaluated setting’s chronological slot allocation exactly. The original fractional slot remainders and nominal total algorithmic share are preserved. Differences are divided by their actual share span and scaled to a ten-percentage-point sensitivity. This is not an exact infinitesimal derivative: the simulator allocates integer slots, and the tree model is piecewise constant. Settings with no replaceable algorithmic slots are excluded from that local averaging.

Linear intervals use 1,500 setting bootstrap fits; nonlinear intervals use 120 bootstrap refits and resampled evaluation settings. They describe fitted-model/design sensitivity and do not include all model misspecification or establish causal effects. Five-fold held-out evaluation keeps all three seeds of a setting together by aggregating first. There are no exact nonfeed-matched feed-only pairs within the primary Sobol design. Thus the recently completed matched intervention remains the stronger local causal evidence.

## Estimated percent changes per +10 percentage points For You

| Network | Model | Neutral | Left extreme | Right extreme | Left / neutral | Right / neutral |
|---|---|---:|---:|---:|---:|---:|
| dcsbm | adjusted_linear | +3.62% [+0.20, +7.19] | +2.42% [-0.96, +6.06] | +1.82% [-1.47, +5.34] | -1.16% [-3.38, +0.94] | -1.74% [-4.04, +0.31] |
| dcsbm | nonlinear_finite_difference | +0.43% [-0.06, +1.16] | +0.26% [-0.27, +0.95] | +0.24% [-0.30, +0.94] | -0.17% [-0.46, +0.02] | -0.19% [-0.55, +0.00] |
| hkshuf | adjusted_linear | +3.88% [+0.66, +7.37] | +3.27% [+0.04, +6.83] | +2.91% [-0.24, +6.40] | -0.59% [-2.42, +1.24] | -0.93% [-2.82, +0.90] |
| hkshuf | nonlinear_finite_difference | +0.45% [-0.01, +1.01] | +0.28% [-0.15, +0.99] | +0.27% [-0.19, +0.91] | -0.16% [-0.44, +0.06] | -0.18% [-0.45, +0.04] |
| random | adjusted_linear | +2.79% [-0.53, +6.12] | +1.91% [-1.61, +5.58] | +1.76% [-1.66, +5.31] | -0.86% [-3.19, +1.29] | -1.00% [-3.28, +1.09] |
| random | nonlinear_finite_difference | +0.30% [-0.12, +0.82] | +0.15% [-0.40, +0.68] | +0.16% [-0.35, +0.68] | -0.15% [-0.52, +0.09] | -0.14% [-0.48, +0.08] |

## Held-out predictive R²

| Network | Model | Neutral | Left extreme | Right extreme | Left / neutral | Right / neutral |
|---|---|---:|---:|---:|---:|---:|
| dcsbm | adjusted_linear | 0.664 | 0.663 | 0.671 | 0.156 | 0.180 |
| dcsbm | nonlinear_finite_difference | 0.566 | 0.547 | 0.549 | 0.171 | 0.162 |
| hkshuf | adjusted_linear | 0.674 | 0.690 | 0.694 | 0.177 | 0.190 |
| hkshuf | nonlinear_finite_difference | 0.580 | 0.573 | 0.570 | 0.186 | 0.163 |
| random | adjusted_linear | 0.667 | 0.653 | 0.655 | 0.174 | 0.182 |
| random | nonlinear_finite_difference | 0.579 | 0.539 | 0.539 | 0.182 | 0.171 |

Low or negative held-out R² for an extreme/neutral ratio limits inference about local relative-advantage derivatives even if absolute activity is predicted well. The 19-dimensional sweep is sparse near any single fitted optimum; these global adjusted slopes must not replace the direct DC-SBM 2 feed intervention.

## Files

`per_seed_input.csv`, `per_setting_input.csv` and `provenance.json` preserve the dataset and source audit. `partial_effects.csv` reports averages/intervals, `local_finite_differences.csv` retains setting-level sensitivities, `subgroup_sensitivities.csv` describes recognition-weight regimes without causal claims, and `held_out_predictions.csv` supports the reported predictive checks. `feed_partial_sensitivities.png` visualizes both models.

Method documentation: [scikit-learn partial dependence and ICE](https://scikit-learn.org/stable/modules/partial_dependence.html) warns against changing correlated features to impossible values; this analysis respects the feed-share simplex and fixes total algorithmic allocation. [ExtraTreesRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.ExtraTreesRegressor.html) documents the nonlinear estimator. Installed scikit-learn version is 1.6.1; no library installation or update was performed.
