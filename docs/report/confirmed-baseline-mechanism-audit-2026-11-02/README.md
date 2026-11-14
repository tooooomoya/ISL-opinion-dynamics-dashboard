# Why the confirmed conditions differ from the old standing baseline — 2026-11-02

This is a read-only audit of saved runs and source history. No new simulations, parameter changes, or objectives were introduced. The three confirmed conditions remain frozen comparison points; matching the three calibration patterns does not establish behavioral realism.

The comparison uses the historical `baseline_random_{chrono,foryou,trend}` runs (10 seeds each), not the current `standard_run.py` default. The old records explicitly use relative fit and dead_after=50; the current launcher now selects raw fit. Missing old parameters are taken from the historical configuration defaults, verified against the October 26 source.

| Parameter | Old standing baseline | Confirmed HK | Confirmed Random | Confirmed SBM |
|---|---:|---:|---:|---:|
| cost_post | 0.5 | 0.4507 | 0.5159 | 0.7972 |
| cost_reshare | 0.25 | 2 | 1.987 | 0.6591 |
| cost_rewire | 1 | 2.086 | 2.484 | 3.937 |
| w_rec | 5 | 2.145 | 2.73 | 2.396 |
| recog_mix | 0.5 | 0.0561 | 0.002189 | 0.6054 |
| like_max_dist | 1 | 0.1484 | 0.1186 | 1.866 |
| q_eps | 0.05 | 0.03741 | 0.05992 | 0 |
| q_tau | 0.1 | 0.07124 | 0.05739 | 0.0454 |
| q_init | 10 | 6.338 | 6.048 | 5.703 |
| beta_h | 3 | 9.833 | 10.18 | 11.69 |
| feed_capacity | 10 | 40 | 39 | 36 |
| dead_after | 50 | 400 | 322 | 366 |
| start_deg | 15 | 30 | 32 | 42 |
| access_prob | 0.1 | 0.03882 | 0.0382 | 0.2944 |

The old feeds were separate 100% Chrono / For You / Trend conditions; the new baselines use fitted mixtures. Thus this is a configuration comparison, not a controlled parameter-effect experiment. The old HK figure also used HK whereas the confirmed condition is HK-shuffled, a degree-matched randomized-wiring control.

## Policy evidence

All four actions were offered at **every decision in the final 5,000 steps** of all 30 confirmation runs. This follows from the exact offered-action counts in `choice_gap.csv` equalling four times the decisions in `agent_actions.csv`. Post and Rewire are always available in these non-intervention runs, so the logger never skips a forced single-action decision. Low resharing in this window is not lack of an eligible target.

| Condition | ε/4 | Observed repost choices | Observed rewire choices | Gated Like no-ops, all decisions |
|---|---:|---:|---:|---:|
| hkshuf | 0.9353% | 0.9435% | 0.9240% | 17.4843% |
| random | 1.4981% | 1.4980% | 1.5010% | 22.1186% |
| dcsbm | 0.0000% | 21.0154% | 0.0005% | 0.0000% |

HK and Random have no agents whose final greedy bandit action is Repost or Rewire. Their observed shares of these actions are consistent with exploration alone. Median agent-level Like−Repost Q gaps are approximately 1.52 (HK) and 1.56 (Random), large relative to their softmax temperatures 0.071 and 0.057. These snapshots support learned rejection, rather than an availability restriction. They do not establish an isolated causal effect of any single parameter.

The cost ordering reverses: originally Post cost 0.5 and Repost 0.25; now HK/Random Post costs about 0.45/0.52 while Repost costs about 2.0. SBM retains Repost cheaper than Post and has approximately 21% repost choices. Recognition weights also fall from 5 to 2.1–2.7. The fast recognition component almost disappears for HK/Random (mix 0.056/0.002 versus 0.5). Narrow like ranges create frequent gated no-ops.

Recognition credit remains `stock`: likes on surviving own posts contribute to the reward after any preceding action, not solely the action that created the posts. Identity fit also contributes after any action, and Like has no action cost. Therefore an inexpensive Like, including a gated no-op, can receive ongoing stock rewards. The selected high publishing/rewiring costs expose this pre-existing credit-assignment issue; a new reshare implementation is not required to produce it.

## Network persistence and degree curves

| Condition | Rewire choices / initial edges, whole run | Initial endpoint overlap at end |
|---|---:|---:|
| confirmed / hkshuf | 0.304 | 69.93% |
| confirmed / random | 0.401 | 60.05% |
| confirmed / dcsbm | 0.025 | 97.48% |
| old_random_chrono / random | 4.623 | 3.95% |
| old_random_foryou / random | 3.914 | 1.66% |
| old_random_trend / random | 4.012 | 1.62% |

Endpoint overlap means the same directed pair appears at both times; it is not proof that the edge was never removed and re-added. Rewire counts are action choices, not guaranteed executed swaps. Nevertheless the endpoint overlap itself is an exact topological comparison.

The new Random access probability is 0.038 rather than 0.1, while mean degree is 32 rather than 15. It experiences about 764 rather than 2,000 expected visits per agent in 20k steps, with more edges to replace. Early learning and initialization also differ. This explains why similar final choice shares do not imply similar network turnover.

The four visible SBM groups exist at initialization: K=4, within-block affinity 0.08 versus between-block 0.002. About 97.5% of initial directed edge endpoints remain at the end, so these blocks are predominantly inherited structure, not newly generated ideological camps. Their initial opinions are mixed. These are dense blocks, not necessarily complete graph-theoretic cliques.

A plateau or cliff in a degree-rank curve does not establish a clique. HK-shuffled preserves HK in/out-degree sequences while randomizing wiring. HK begins with an m+1-node seed clique; increasing m from 15 to 30 changes the early high-degree cohort and its finite-size plateau even though subsequent shuffling destroys that specific clique. SBM uses capped edge probabilities with 250-node blocks; high-popularity vertices can saturate within-block connections, contributing a shoulder around that degree scale. These are construction-based explanations; no pure power-law degree fit was imposed.

## Reshare-code history and reward normalization

The October 26 commit `1e62909` removed α splitting: likes on a copy credit its immediate author only, and each copy-like refreshes the root original lifetime. The old baseline Random snapshots were regenerated October 27; `scripts/rerun_no_alpha.py` documents that rerun. The frozen confirmation `Post.java` and `AdminOptim.java` are byte-for-byte identical to that commit. The complete Agent diff is saved: it adds only the empirical-initialization branch, unused by these uniform runs. Resharing, root deduplication and reaction selection are unchanged. These statements distinguish the later baseline from earlier α=0.5 figures, which did use a different mechanism.

The substantive reward setting changed from relative to raw identity fit. With fixed opinions the subtracted baseline is an agent-specific constant shared by all actions, so it is not correct to attribute a stationary within-agent action preference directly to that shift alone. It can interact with absolute Q initialization and finite/nonstationary learning. A controlled test is required to measure its contribution.

If the comparison is instead to the earlier raw reduced-search winner, that winner had cost_rewire≈0.0158, q_eps≈0.1885 and feed capacity 10, versus cost 2–4, q_eps 0–0.06 and capacity 36–40 here. Its ≈37.5% final rewiring share belongs to a very different parameter regime.

## Interpretation

The observed behavior is compatible with a calibration solution that matches inequality and network segregation while suppressing costly actions. Action composition, degree shape and initial-network persistence were diagnostics rather than fitted targets. Consequently the existing objective set did not rule this solution out. The audit establishes the policy mechanism and code continuity; ranking parameter causal effects would require controlled comparisons using the same seeds. No such runs were launched.

Reproduce: `venv/bin/python scripts/audit_confirmed_baseline_mechanisms.py`. Data: `per_seed.csv`, `condition_means.csv`, `parameter_comparison.csv`, `exploration_floor.csv`, `code_verification.json`.
