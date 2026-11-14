# 2026-10-30 — GP-based multi-objective BO over a broad parameter space

Status: design decision; no BO run launched yet. Supersedes the 32-setting hand-designed screening proposal (a designed factorial/interpolation screen, not an optimizer) as the main search. Those 32 settings can still be used as extra seed points.

## Decisions

1. **Search method**: GP-based multi-objective Bayesian optimization (BoTorch; SAAS-GP or MORBO-style trust regions, qLogNEHVI acquisition). Not the skopt random-forest optimizer used in `scripts/bayesian_calibration.py`.
   - ARD length scales and trust regions do **not** perform automatic variable selection. Length scales are not interpreted as parameter importance; surrogate predictive performance is checked on held-out runs.
   - Conditional parameters (`recog_lambda` only when `recog_mix`>0; `fy_beta`, `foryou_*`, `rho_*` only with For You share>0; `trend_hop` only with Trend share>0) are handled explicitly, not left to the GP.
2. **Objectives (three, kept separate, not weighted)**: (i) 7-bin W-profile error vs the symmetrized empirical profile [1.739, 1.049, 0.702, 1, ...]; (ii) |mean within-bin Gini (original+reshare) − 0.68494|; (iii) |root-attributed repost Q − 0.4783|. Gini and Q are fitted to targets, never maximized. Reference point and final selection rule to be fixed before the first BO round.
3. **Seeds**: 3 per setting during search (user decision 2026-10-30; reverses the 5-seed recommendation to favor breadth). Confirmation of finalists uses fresh seeds. Surrogate must model seed noise explicitly.
4. **Space**: ~19 continuous/mixed dimensions with declared bounds (see the range table in the session record: beta_h 0–12, rec fraction 0.2–0.95, q_eps 0–0.10, q_tau 0.02–0.30 log, cost_post 0.25–1.5, cost_reshare 0.1–2 log, cost_rewire 0–4, dead_after 20–400 log int, fy_beta 0–20, like_max_dist 0.3–2 log, start_deg 10–50, access_prob 0.03–0.25 log, q_init 0–10, recog_mix 0–1, recog_lambda 0.5–8 log, feed_capacity 5–20, q_eta 0.03–0.3 log, feed shares on the simplex). Networks HK / Random / SBM stay separate input conditions with separate surrogates.
5. **Warm start**: reuse compatible existing runs (`results/calibration_raw_reduced_20261029/{hkshuf,random,dcsbm}`: 340 20k-step runs per network, raw-fit, uniform init) by embedding their recorded fixed values in the new space. Relative-fit runs are not mixed in. Within-bin Gini for them is already in `existing-heterogeneity-search-2026-10-30/per_seed_heterogeneity.csv`.
6. **Budget**: fixed in advance (no "until convergence"). To be proposed and approved before launch.
7. **Per-run cost** (measured): HK, n=1000, 20,000 steps, BASE setting: 112 s, 1.35 GB RSS, 7 MB output. `bin/` was stale (no `hkshuf`); rebuild before any launch.

## Open items
- Verify embedding of existing 13-dim runs inside the new bounds.
- botorch in a separate venv (`/Users/tomoyatakeda/Documents/pvm-botorch-venv`); project venv untouched.
- Choose SAAS-GP vs MORBO after a held-out predictive check on the warm-start data.
- Small Sobol batch covering the reopened dimensions; size to be proposed.

## Addendum (18:10) — box widened, Sobol exploration launched

- **Warm-start audit** (`scripts/mobo_warmstart_check.py`): only 17% of the existing 64 settings/network fall inside the first-proposed 19-dim box (q_eps 39%, q_init 53%, q_tau 59%, fy_beta 63% inside), because the proposed levels were narrower than the previously searched ranges. **Decision (user, 2026-10-30): widen to the union box.** GP 5-fold CV on existing 64 settings/network: Gini-deviation R² 0.69–0.77, Q-deviation R² 0.63–0.83, log(W loss) R² 0.54–0.66. Existing runs had feed fixed at equal thirds and q_eta/recog_mix/recog_lambda/feed_capacity fixed, so those dims are covered only by new runs.
- **Box** (see `SPACE` in `scripts/mobo_sobol_explore.py`): beta_h 0–12; like_max_dist 0.1–2; q_eta 0.03–0.3 log; q_tau 0.02–2 log; q_eps 0–0.3 (warped u² for density near 0); q_init 0–20; rec_fraction 0.05–0.95; cost_post/reshare 0–2; cost_rewire 0–4; recog_mix 0–1; recog_lambda 0.25–10 log; dead_after 10–400 log int; access_prob 0.02–0.3 log; feed_capacity 5–40; fy_beta 0–40; start_deg 5–50; feed shares via (u,v) with trend=√u(1−v), foryou=√u·v. Fixed: l_ref 1000, foryou_hop 5, foryou_hop_lambda 0.5, rho_l=rho_r 0.3, trend_hop 5.
- **Launched** `results/mobo_sobol_20261030/` (log `logs/mobo_sobol_20261030.log`): scrambled Sobol (seed 20261030), 256 points, same points on HK-shuffled / Random / DC-SBM, 3 seeds (700000–700002), 20k steps, raw fit, uniform init, 28 workers. Job order is point-major, so any stopping time leaves a balanced prefix. User-approved wall budget ≈ 3 h; observed run time 130–370 s under 28-way concurrency (≈450 runs/h), i.e. ~150 of the 256 points expected within 3 h. Per job: W-profile loss, root Q, within-bin Gini (all and original-only), repost fraction.
- **Next**: fit SAAS-GP/MORBO on Sobol + warm-start data, fix reference point and a finalist selection rule, propose BO budget for approval.
