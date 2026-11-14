# DC-SBM point 2: recognition and follower strata

Read-only analysis of all ten confirmation seeds, 740000–740009. No simulation or model change. Action shares use per-agent action fractions averaged within each nonempty seed/group, then equally across seeds, matching the native baseline panels. Window: final 5,000 steps. Follower strata are final follower counts. Opinion groups here are the native baseline groups: Neutral |x|<1/3, Moderate 1/3≤|x|<2/3, Extreme |x|≥2/3. They differ from the seven calibration bins.

- At 20–49 followers, mean original-post choice share: Extreme 31.44%, Neutral 3.18%. Extreme exceeds Neutral in 6 of 8 seeds where both groups exist. Mean group sizes per seed, including empty groups: 4.5 Extreme and 2.0 Neutral; two seeds have no Neutral agents in this stratum.
- At 1–4 followers, mean reshare choice share: Extreme 54.54%, Neutral 15.46%. Extreme exceeds Neutral in all ten seeds. Mean group sizes: 18.4 Extreme and 16.6 Neutral.
- At 50+ followers, original-post shares are similar: Extreme 62.51%, Neutral 63.08%. At 5–19 followers, reshare shares are also similar: Extreme 87.43%, Neutral 86.22%.

These are observed choices, not direct evidence of learning trajectories or action-specific causal returns. Final follower groups are endogenous, not assigned treatments. Per-seed data and final greedy preferences are in `dcsbm2_actions_by_followers.csv`.

The fit uses w_rec=9.5 and w_fit=0.5, For You share=0, nominal Trend share≈0.9675. Identity-fit reward is reduced but nonzero. beta_h≈9.888 remains active for opinion-weighted Like/Reshare target choice and rewiring. Post selection weight is exp(-beta_h * opinion distance); relative weight at distance 0.5 versus 0 is about 0.0071. Thus removal of For You is not removal of opinion-based behavior.

Recognition sums likes on surviving own originals and reshare copies, then applies the mixed saturating recognition function. Likes on a copy credit its resharer. At zero prior surviving likes, one like adds approximately 0.311 recognition, or 2.954 weighted reward units, compared with Post cost 1.875 and Reshare cost 0.120. This is a scale comparison, not an expected return or action-specific reward attribution. The stock-credit learner credits current surviving-post recognition after any previous action, including Like.

A plausible mechanism is recognition competition interacting with homophilous reactions, Trend amplification, short post inactivity lifetime (25 steps), and follower opportunities. These diagnostics do not establish why extremes have a causal advantage. In particular, opinion bias alone does not guarantee an extreme advantage. A matched w_fit=0 ablation would test necessity of identity-fit reward; a separate beta_h=0 ablation would test opinion-based reaction/rewire selection. Neither ablation has been launched.
