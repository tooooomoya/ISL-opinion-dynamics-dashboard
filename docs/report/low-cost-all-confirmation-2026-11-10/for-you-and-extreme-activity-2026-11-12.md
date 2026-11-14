# For You exposure, bilateral extreme activity, and segregation

Analysis date: 2026-11-12. Existing ten-seed confirmations only; no new simulations. All 18 lower-cost candidates were checked. Source: design.json, per-job all_rates and root metrics, initial/final follow-edge CSVs, final opinion snapshots, and root repost event CSVs for steps 15000/20000.

## Additional low/zero For You examples

Ratios are per-seed raw per-person original-plus-repost activity in the final 10k divided by that seed's neutral rate, then equally averaged over ten seeds. Both-extremes counts require each extreme bin separately above neutral within a seed.

| Condition | Nominal For You share | For You allocated slots | Left extreme / neutral | Right extreme / neutral | Both extremes elevated |
|---|---:|---:|---:|---:|---:|
| DC-SBM 2 | 0% | 0/35 | 1.615 | 1.794 | 10/10 |
| DC-SBM 3 | 0% | 0/40 | 1.678 | 1.763 | 9/10 |
| HK-shuffled 3 | 0% | 0/29 | 1.253 | 1.221 | 7/10 |
| Random 2 | 0.739% approximately | 0/32 | 1.203 | 1.273 | 8/10 |

For You slots are floor(nominal share × feed capacity); allocation counts are not observed delivered-content proportions. Random 2 has no For You slots despite its positive nominal share. Exact nominal shares and slot counts for all 18 conditions are in bilateral_shape_and_feed_shares.csv. Nominal Trend shares for the four examples above are approximately 96.8%, 77.8%, 95.8%, and 96.7%. Therefore these are cases without personalized For You curation, with popularity ranking still active.

## Segregation measured separately

Mean initial/final fractions of directed follow edges joining agents on the same sign of intrinsic opinion, and same-sign fractions of root-attributed repost events (all events retained, final 10k):

| Condition | Initial same-sign follow edges | Final same-sign follow edges | Same-sign root repost events |
|---|---:|---:|---:|
| DC-SBM 2 | 49.9% | 94.1% | 96.2% |
| DC-SBM 3 | 49.9% | 94.7% | 96.0% |
| HK-shuffled 3 | 50.2% | 93.3% | 95.3% |
| Random 2 | 50.0% | 93.4% | 95.2% |
| DC-SBM 5 | 49.9% | 92.3% | 93.6% |
| HK-shuffled 4 | 50.2% | 90.5% | 89.1% |
| HK-shuffled 5 | 50.1% | 95.8% | 93.9% |

These are full-population directed follow edges and event-weighted full root-repost records, averaged equally across seeds. They are different measurements from graph-community Q on the largest weak component. Sign mixing under independent group assignment is approximately 50.1%. Sign segregation is a coarse proxy for an echo chamber; delivered-feed exposure homophily requires its own measurement. No opinion change occurs in these fixed-opinion simulations.

DC-SBM 5 is a useful counterexample: zero For You, recognition weight 9.5, beta_h≈10.515, strong final segregation, yet extreme/neutral means are only 0.995 and 1.016; both extremes exceed neutral in 3/10 seeds. Thus segregation does not by itself imply extreme vocality. HK-shuffled 5 also has high nominal For You share (~76.1%) but ratios 0.798 and 0.816, despite strong segregation. Independently fitted conditions are not a controlled causal estimate of For You's effect.

## Interpretation and unresolved causal questions

The simulations demonstrate existence of reproducible bilateral extreme vocality without a personalized For You stream, under positive residual identity-fit reward, recognition incentives, opinion-selective reactions/rewiring, and Trend ranking. They support investigating this as an alternative generative mechanism. They do not establish that recognition or homophily individually causes the extreme advantage, that echo chambers cause the advantage, that For You is ineffective, or that all recommendation can be removed without changing outcomes.

A matched experiment would vary For You while holding fitted parameters fixed, explicitly defining which feed it replaces. Replacing Trend with For You at fixed chronological share tests personalized versus popularity curation. Holding other parameters fixed, beta_h=0 and recognition-removal ablations would address necessity of behavioral homophily and recognition incentives; w_fit=0 would test necessity of residual identity-fit reward. Reward-scale changes can affect learning, so any removal should state whether remaining weights and temperature are kept fixed or normalized. No such experiments were launched.

Related empirical literature: Bakshy, Messing & Adamic (2015), https://doi.org/10.1126/science.aaa1160, distinguishes network, ranking and individual-choice filtering and finds choice played a stronger role than ranking in limiting cross-cutting exposure in the studied Facebook sample. Cinelli et al. (2021), https://doi.org/10.1073/pnas.2023301118, operationalizes echo chambers through interaction homophily and like-minded information diffusion. Neither study tests this model's recognition-driven extreme-vocality mechanism.
