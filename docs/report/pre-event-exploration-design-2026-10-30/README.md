# Pre-event targets and focused exploration proposal

Prepared at the user's request; **no simulations launched**. Both activity measurements use January 1, 2020 through January 7, 2021 inclusive: 373 days, the same 762 unique respondents and seven self-reported opinion categories.

## Three objective blocks

1. Combined collected-record activity W profile, equal-side means normalized to neutral: `[1.739458, 1.048631, 0.701943, 1, 0.701943, 1.048631, 1.739458]`.
2. Conditional activity inequality: ordinary Gini within each opinion bin, then the unweighted mean of all seven Ginis, target `0.684936634894914`. This is not the full-window target 0.726768 and not an original-only or repost-only Gini.
3. Root-repost network Q, target `0.4783239903469115`, using the existing two-community measurement pipeline and historical Conover network. This source has a separate population and period; do not describe Q as measured in the activity panel.

`pre_event_targets.json` records source hashes, exact dates, bin populations, mean activity, individual-bin Ginis, and the W-profile bootstrap uncertainty. Both activity targets are recomputed in one function from the same filtered daily table. Generated W targets are checked against the frozen pre-event study targets. No old target file is overwritten.

The primary mapping of collected records to model originals+reposts remains provisional because upstream collection filters are unavailable. No empirical targets for originals alone, reposts alone, or the repost fraction are invented.

For a prospective engineering score, use an equal mean of the existing W-profile loss, Gini squared residual, and Q squared residual. The W-profile's three nontrivial log-ratio residuals form one block, so they do not get three times the weight of Gini. Gini tolerance 0.05 is proposed as a primary engineering choice, with 0.10 as sensitivity; neither is a claimed empirical bootstrap SD. Q tolerance stays 0.05. The score preview averages per-seed squared Gini residuals, including seed variance; it does not square only the seed-mean discrepancy. This is calibration loss, not a likelihood.

## Existing-data preview

Read-only preview of 191 raw search configurations meeting the five-seed/all-valid rule. Separate network conditions are ranked independently. Historical scores and optimization results remain unchanged.

At Gini tolerance 0.05:

| Initial network | Existing preferred condition | W loss | Mean within-bin Gini | Q | Three-block preview loss |
|---|---|---:|---:|---:|---:|
| HK-shuffled | recognition-heavy | 5.186 | 0.588 | 0.445 | 3.133 |
| Random ER | Gini-matching | 10.953 | 0.681 | 0.426 | 4.059 |
| DC-SBM | Gini-matching | 9.867 | 0.689 | 0.426 | 3.676 |

The HK recognition-heavy condition is also preferred across networks at Gini tolerance 0.10, but the preferred DC-SBM setting changes. Weight/tolerance sensitivity therefore matters. These observations establish useful starting points, not a successful fit of all three patterns, parameter convergence, or a validated initial-network winner. Do not silently replace the W-shaped target with just an extreme/neutral contrast.

## Proposed parameter settings

Reuse the existing 13-parameter raw-fit specification and its 12 fixed inputs; retain uniform fixed opinions and equal Chronological/For You/Trend mixtures. Rather than another broad independent 13-dimensional optimizer, prepare 32 explicit settings:

| Family | Number | Purpose |
|---|---:|---|
| Existing anchors | 3 | Best W/Q winner; recognition-heavy heterogeneous condition; Gini-matching condition |
| Bridges between anchors | 9 | Three interior points (1/4, 1/2, 3/4) on each anchor pair; interpolate in declared prior coordinates, with integer lifetime/degree rounded |
| Recognition fraction × exploration | 9 | Recognition fractions 0.35, 0.65, 0.90 crossed with epsilon 0.005, 0.03, 0.10; other parameters fixed at the recognition-heavy anchor |
| Homophily × rewiring cost | 9 | beta 3, 6, 9 crossed with rewiring costs 0.25, 1.50, 3.75; other parameters fixed at that same anchor |
| Posting/reposting cost contrasts | 2 | Separately halve posting cost or reposting cost at that anchor |

All real-valued anchor coordinates are preserved exactly. Log-prior coordinates (temperature, access probability, lifetime) are interpolated geometrically; other coordinates linearly. All 32 points are distinct and within existing prior bounds. Bridge changes are joint-path contrasts, not causal identification of each changed parameter. The controlled grids isolate their named interactions conditional on the anchor. The design explores different learned posting/resharing regimes without changing the raw-fit reward, adding latent heterogeneity, imposing a rewiring penalty, or extending previous bounds.

Thirteen coordinates remain represented: beta_h, like_max_dist, q_tau, q_eps, q_init, rec_fraction, cost_post, cost_reshare, cost_rewire, dead_after, access_prob, fy_beta, start_deg. The complete values are in `parameter_settings.csv`. This limited structured design does not estimate global importance or independent effects of all thirteen coordinates.

## Network conditions, seeds and budget

Each of the 32 settings is evaluated as three separate initial-network conditions (HK-shuffled, ER, DC-SBM). Network family is a categorical input, not an objective averaged across networks and not a requirement that one parameter vector fit every family. Compare the best fit obtainable under each family with equal evaluation budgets.

- Search: 32 × 3 networks × 5 seeds at 20k = 480 evaluations. All 45 anchor evaluations already exist at the exact same configurations/seeds/horizon, leaving **435 new search simulations**. Reuse their measurements under a separately versioned new loss; preserve old scores.
- Confirmation: best candidate per family, 10 fresh seeds each at the same 20k = **30 new simulations**.
- Horizon: best confirmed candidate in each family, using 5 paired confirmation seeds at 40k = **15 new simulations**. Check all families before selecting an initial network, rather than testing persistence for only the preliminary winner.
- Maximum new simulations: **480**, approximately **9.9 million new simulated steps**, before bounded resource retries. Twelve workers total is the proposed cap. No wall-time promise is made before execution timings are available.

Finalists' confirmation seed IDs must be reserved and recorded before launch. Existing search seeds are 271000–271004. No broad automatic Bayesian refinement or blanket validation matrix is queued. Extend the design only if the observed trade-offs justify it.

Post-fit diagnostics: original and repost rates/Ginis separately, repost fraction, chosen and executed rewires, initial-edge retention, original-post exploration floor, follower-degree distribution, and window/horizon drift. Do not optimize toward dominant reposting, homogeneous originals, low rewiring, or deliberately different network outcomes without matched empirical targets or separate model assumptions.

## Files and verification

`exploration_plan.json` is a prepared design, not an executable simulator job queue or a new Runner study. It records all settings and fixed values, network policy, proposed seeds/horizons and budget. `reusable_runs.json` identifies the 45 existing anchor runs. `existing_raw_three_objective_preview.csv` retains separate objective blocks and both Gini tolerance choices.

Reproduce with `venv/bin/python scripts/prepare_pre_event_exploration.py`. The preparation script never launches simulations or changes old results. Tests verify that post-event outliers and duplicate labels cannot change either target, that real-valued anchors remain exact, that the mixed integer/real design stays in range, and that controlled grid families change only their declared coordinates.
