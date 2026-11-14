# Common features of settings with elevated activity at both extremes

Existing-run analysis dated 2026-11-13. No simulations, reoptimization, model changes or parameter interventions were performed. This addresses the first hypothesis only: which parameter features are shared by extreme-vocal settings. It does not assume that For You favors neutrals in every such setting.

## Screening definition and units

Primary screen: each extreme-bin/neutral mean activity ratio is at least 1.2, and both extreme bins exceed neutral within at least two of the three seeds. Activity is per-person original-plus-repost publication rate, final 10,000 steps of a 20,000-step run; ratios are calculated separately per seed and then averaged. No mirror pooling or inner-trough requirement is imposed. The 20% cutoff is an exploratory practical-effect screen, not an empirical confidence threshold. Sensitivity checks use 10%, 20% and 30% cutoffs and require either two or all three seeds.

Primary dataset: all 2,304 completed Sobol runs, 256 parameter vectors × three initial networks × three seeds. All frozen Java source file hashes match the compatible sweep provenance; all successful runs are retained regardless of the earlier calibration realism screen. These are three-seed screening results, not ten-seed confirmations.

The primary screen selects **24 of 768 network/parameter conditions**, corresponding to **13 distinct parameter vectors**. 8 qualify in at least two networks and 3 in all three. Feature comparisons count each parameter vector once: 13 selected versus 243 other vectors, avoiding pseudoreplication across networks.

## Main finding

**Low action-selection temperature is the clearest common feature.** Selected-vector median q_tau is 0.0557 versus 0.2245 elsewhere; 11/13 selected vectors have q_tau<0.1, versus 79/243 others. All 13 selected vectors have q_tau between 0.0228 and 0.1598. Only q_tau passes the exploratory 5% Benjamini–Hochberg screen across the 22 inspected features. The lower-temperature association survives all six alternative outcome screens below. This is an association, not a necessity or sufficiency result.

Longer post inactivity lifetimes are a secondary enrichment: median 173 versus 60 steps. Expected visits before an unrefreshed post expires, defined as access_prob × (dead_after+1), are also higher (14.68 versus 4.71). Their adjusted q values are above 0.05, and short-lifetime counterexamples exist. These observations suggest testing persistence of reward opportunities, but do not establish that persistence causes extreme vocality.

**Recognition dominance, strong behavioral homophily, and a particular feed mixture are not universal features.** The selected recognition fractions range from 0.0538 to 0.8797 (recognition weights 0.538 to 8.797 out of total reward weight 10); beta_h ranges from 0.802 to 11.970. Both identity-fit-dominated/high-For-You and recognition-dominated/low-For-You examples qualify. Neither recognition fraction nor beta_h shows a reliable univariate enrichment under this screen.

## Parameter comparisons

Mann–Whitney rank comparisons and Benjamini–Hochberg correction are exploratory association diagnostics across 22 parameters/derived quantities. The Sobol design is space-filling rather than an independent population sample, and selecting outcomes does not create a causal experiment. Cliff’s delta is positive when selected settings tend to have higher values and negative when they tend to have lower values.

| Feature | Selected median | Other median | Cliff’s delta | Raw p | Adjusted q |
|---|---:|---:|---:|---:|---:|
| q_tau | 0.05565 | 0.2245 | -0.592 | 0.0003248 | 0.007145 |
| dead_after | 173 | 60 | +0.426 | 0.009667 | 0.1062 |
| expected_visits_before_unrefreshed_expiry | 14.68 | 4.71 | +0.403 | 0.01448 | 0.1062 |
| fy_beta | 29.42 | 19.42 | +0.294 | 0.07444 | 0.4094 |
| rec_fraction | 0.3494 | 0.5109 | -0.211 | 0.2005 | 0.7421 |
| recog_lambda | 2.142 | 1.535 | +0.186 | 0.26 | 0.7421 |
| beta_h | 8.148 | 5.933 | +0.182 | 0.2699 | 0.7421 |
| repost_to_post_cost | 0.6571 | 1.025 | -0.147 | 0.3745 | 0.7421 |
| chrono_share | 0.1818 | 0.2987 | -0.142 | 0.3913 | 0.7421 |
| foryou_share | 0.4478 | 0.2891 | +0.135 | 0.415 | 0.7421 |
| like_max_dist | 1.018 | 1.064 | -0.133 | 0.4195 | 0.7421 |
| q_init | 12.43 | 9.959 | +0.124 | 0.4511 | 0.7421 |
| access_prob | 0.08702 | 0.07533 | +0.121 | 0.4651 | 0.7421 |
| q_eta | 0.1105 | 0.09449 | +0.113 | 0.4938 | 0.7421 |
| cost_reshare | 0.7291 | 1.011 | -0.110 | 0.506 | 0.7421 |
| cost_post | 1.121 | 0.9878 | +0.090 | 0.5878 | 0.7641 |
| q_eps | 0.06432 | 0.07708 | -0.089 | 0.5904 | 0.7641 |
| recog_mix | 0.6284 | 0.4929 | +0.076 | 0.6473 | 0.7912 |
| trend_share | 0.3632 | 0.3028 | -0.038 | 0.8206 | 0.9501 |
| cost_rewire | 2.134 | 1.998 | +0.011 | 0.9479 | 0.9954 |
| feed_capacity | 21 | 23 | -0.002 | 0.9939 | 0.9954 |
| start_deg | 23 | 28 | +0.001 | 0.9954 | 0.9954 |

## Three parameter vectors qualifying in every network

| Sobol point | Recognition / identity reward weights | For You / Trend share | beta_h | q_tau | dead_after | Left/right extreme ratios by network |
|---|---|---|---:|---:|---:|---|
| 32 | 2.98 / 7.02 | 61.4% / 25.9% | 5.049 | 0.0240 | 293 | dcsbm: 3.40/3.85; hkshuf: 2.73/2.81; random: 3.05/4.28 |
| 185 | 8.80 / 1.20 | 13.3% / 36.9% | 9.111 | 0.0874 | 255 | dcsbm: 3.77/4.76; hkshuf: 1.69/1.79; random: 3.70/5.08 |
| 236 | 0.54 / 9.46 | 96.7% / 0.6% | 0.802 | 0.0728 | 167 | dcsbm: 1.34/1.24; hkshuf: 1.26/1.26; random: 1.29/1.23 |

All nine network/parameter conditions in this table have bilateral elevation in all three seeds. The shared parameters work across initial-network families, but they remain three-seed results. Point 236 is especially useful as a counterexample to a universal strong-homophily/recognition-dominance account. These examples establish alternative compatible regimes, not complete mechanisms.

## Threshold robustness

| Minimum mean ratio at each end | Required bilateral seeds | Network settings | Distinct vectors | Selected / other median q_tau | Selected / other median lifetime |
|---|---:|---:|---:|---|---|
| 1.1 | 2/3 | 67 | 34 | 0.0754 / 0.2628 | 131 / 56 |
| 1.1 | 3/3 | 55 | 27 | 0.0769 / 0.2514 | 139 / 56 |
| 1.2 | 2/3 | 24 | 13 | 0.0557 / 0.2245 | 173 / 60 |
| 1.2 | 3/3 | 20 | 11 | 0.0574 / 0.2199 | 173 / 60 |
| 1.3 | 2/3 | 14 | 8 | 0.0470 / 0.2150 | 297 / 60 |
| 1.3 | 3/3 | 12 | 7 | 0.0574 / 0.2147 | 293 / 61 |

## Ten-seed lower-cost confirmation cross-check

This is a separate, adaptively selected set of 18 candidates, not an unbiased extension of the Sobol frequency comparison. Apply the same 1.2 mean-ratio screen and require bilateral elevation in at least 7/10 seeds. All 18 candidates, including those not selected, are retained in ten_seed_confirmation_crosscheck.csv.

| Network / point | Left / neutral | Right / neutral | Bilateral seeds | q_tau | Lifetime | Recognition weight | For You share |
|---|---:|---:|---:|---:|---:|---:|---:|
| hkshuf / 1 | 1.830 | 1.801 | 10/10 | 0.0762 | 69 | 0.500 | 23.0% |
| hkshuf / 3 | 1.253 | 1.221 | 7/10 | 0.0200 | 30 | 9.318 | 0.0% |
| hkshuf / 4 | 1.415 | 1.362 | 10/10 | 0.1501 | 139 | 4.063 | 73.6% |
| random / 2 | 1.203 | 1.273 | 8/10 | 0.0283 | 34 | 7.820 | 0.7% |
| dcsbm / 2 | 1.615 | 1.794 | 10/10 | 0.0200 | 25 | 9.500 | 0.0% |
| dcsbm / 3 | 1.678 | 1.763 | 9/10 | 0.0200 | 34 | 9.500 | 0.0% |

The ten-seed examples retain low temperatures while spanning very different reward balances and lifetimes. DC-SBM 2 is a short-lifetime recognition-dominated example; HK-shuffled 1 is identity-fit-dominated. Thus the long-lifetime enrichment in the broad sweep must not be described as a necessary condition.

## Mechanistic implications and limits

The implementation chooses actions with epsilon-softmax. Conditional on exploitation, lower q_tau makes a given action-value difference translate into a larger choice-probability difference. For example, a Q gap of 0.1 gives a pairwise odds ratio exp(0.1/0.0557)≈6.0 at the selected median temperature, versus exp(0.1/0.2245)≈1.56 at the other median. The epsilon exploration mixture, available actions, learned Q gaps and changing rewards still matter. A plausible hypothesis is that selective exploitation converts opinion-dependent reward opportunities into distinct producer/resharer roles. It does not explain on its own why those opportunities favor extremes.

The longer-lifetime association suggests another possible reinforcement channel: under stock credit, likes on surviving own posts contribute to reward after subsequent actions. Longer persistence can change how often that recognition stock is sampled. But identity-fit-dominated examples and short-lifetime confirmations rule out treating this as one universal recognition-only mechanism. The next causal tests would vary q_tau and reward persistence within fixed successful settings; none were launched here.

Files: selected_network_settings.csv and selected_unique_parameters.csv provide the exact shortlist; feature_comparisons.csv and threshold_robustness.csv preserve all screening results; common_features.png visualizes temperature, lifetime, reward balance and bilateral outcomes. Reproduce with `venv/bin/python scripts/analyze_extreme_vocality_features.py`.
