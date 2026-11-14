# DC-SBM point 2: matched feed comparison results

Completed all 40 new simulations plus ten reused baseline runs: ten paired seeds per condition, 20,000 steps each. All parameters remain fixed apart from the Trend-to-For-You allocation and the explicit For You sharpness factor. Every condition retains two chronological slots. Initial agent fields match exactly except for platform estimates that are initialized only with For You; directed follow edges match byte-for-byte within each paired seed.

## Main findings

In this fitted setting, personalized For You removes the bilateral extreme activity advantage, increases absolute publication activity for both extremes and neutrals, and distributes recognition and received likes less unequally. Neutral publication activity rises faster than extreme activity. Same-side follow ties increase, while same-side root reposting stays near its already high baseline. Thus stronger structural segregation does not imply greater relative extreme vocality.

The unpersonalized stream controls also reduce the extreme advantage. Added personalization reduces it further at both replacement levels: the paired 95% bootstrap intervals for both left/right ratio changes versus the corresponding beta=0 control are below zero. These conclusions concern DC-SBM point 2, this implementation and the tested 20k horizon; they are not a general claim about personalized recommenders.

## Extreme activity and segregation

| Feed allocation / sharpness | Left extreme / neutral | Right extreme / neutral | Both extremes elevated | Same-side follow edges | Same-side root reposts |
|---|---:|---:|---:|---:|---:|
| 0 FY / 33 Trend | 1.615 | 1.794 | 10/10 | 94.1% | 96.2% |
| 16 FY / 17 Trend · β=0 | 1.291 | 1.290 | 7/10 | 95.3% | 95.6% |
| 16 FY / 17 Trend · β=10 | 0.959 | 0.953 | 3/10 | 96.3% | 96.7% |
| 33 FY / 0 Trend · β=0 | 1.133 | 1.104 | 6/10 | 95.7% | 95.8% |
| 33 FY / 0 Trend · β=10 | 0.926 | 0.900 | 1/10 | 96.2% | 96.3% |

Activity uses original plus repost publications per person, final 10,000 steps, normalized by neutral within each seed and then equally averaged. Both-extremes counts require both extreme bins separately above neutral in the same seed. Follow edges use the full final directed graph; root reposts use all event weights, final 10,000 steps. Structural segregation does not measure opinion change, which is disabled.

## Absolute publication activity

| Feed allocation / sharpness | Left extreme | Neutral | Right extreme |
|---|---:|---:|---:|
| 0 FY / 33 Trend | 15.44 | 9.66 | 17.06 |
| 16 FY / 17 Trend · β=0 | 34.75 | 27.58 | 34.36 |
| 16 FY / 17 Trend · β=10 | 39.85 | 41.77 | 39.61 |
| 33 FY / 0 Trend · β=0 | 45.53 | 40.54 | 44.40 |
| 33 FY / 0 Trend · β=10 | 47.40 | 51.64 | 46.24 |

Units: original-plus-repost publications per person per 1,000 simulation steps, final 10,000 steps. These absolute rates distinguish reduced extreme advantage from reduced extreme activity: the ratio can fall because neutral activity rises faster.

## Recognition and attention concentration

| Feed allocation / sharpness | Recognition Gini | Recognition top 1% share | Received-like Gini | Received-like top 1% share | Mean recognition |
|---|---:|---:|---:|---:|---:|
| 0 FY / 33 Trend | 0.909 | 11.6% | 0.931 | 18.8% | 0.075 |
| 16 FY / 17 Trend · β=0 | 0.780 | 5.0% | 0.820 | 10.3% | 0.168 |
| 16 FY / 17 Trend · β=10 | 0.706 | 3.8% | 0.715 | 5.9% | 0.214 |
| 33 FY / 0 Trend · β=0 | 0.698 | 3.7% | 0.717 | 6.2% | 0.219 |
| 33 FY / 0 Trend · β=10 | 0.654 | 3.3% | 0.629 | 4.6% | 0.242 |

Recognition is the bounded/saturating reward level recorded at each agent’s last visit in the final snapshot. Received likes are counts credited to immediate original/copy authors in the final 5,000 steps. Both measures include all 1,000 agents, including zeros. A decline in concentration can reflect more agents obtaining attention, changes in total activity, or saturation; it is not an unqualified welfare improvement.

## Paired treatment effects

Changes below are treatment minus control, matched by simulation seed. Brackets are 95% percentile bootstrap intervals over the ten seed differences (20,000 resamples, fixed analysis RNG). Ratios are dimensionless; segregation changes are percentage points. These finite-seed intervals describe the tested model conditions, not empirical uncertainty or a general platform effect.

| Treatment minus control | Left extreme ratio | Right extreme ratio | Same-side follow edges (pp) | Same-side root reposts (pp) | Recognition Gini | Received-like Gini |
|---|---:|---:|---:|---:|---:|---:|
| 16 FY / 17 Trend · β=0 minus 0 FY / 33 Trend | -0.324 [-0.492, -0.129] | -0.504 [-0.718, -0.257] | +1.159 [+0.856, +1.478] | -0.651 [-1.113, -0.273] | -0.129 [-0.135, -0.121] | -0.111 [-0.117, -0.105] |
| 16 FY / 17 Trend · β=10 minus 0 FY / 33 Trend | -0.656 [-0.794, -0.517] | -0.841 [-1.016, -0.639] | +2.142 [+1.762, +2.580] | +0.463 [-0.015, +1.155] | -0.203 [-0.210, -0.196] | -0.216 [-0.223, -0.209] |
| 33 FY / 0 Trend · β=0 minus 0 FY / 33 Trend | -0.481 [-0.648, -0.312] | -0.690 [-0.832, -0.538] | +1.602 [+1.210, +2.022] | -0.444 [-0.916, +0.013] | -0.211 [-0.217, -0.205] | -0.214 [-0.217, -0.210] |
| 33 FY / 0 Trend · β=10 minus 0 FY / 33 Trend | -0.689 [-0.799, -0.568] | -0.894 [-1.054, -0.712] | +2.036 [+1.718, +2.369] | +0.023 [-0.438, +0.487] | -0.255 [-0.260, -0.249] | -0.302 [-0.311, -0.294] |
| 16 FY / 17 Trend · β=10 minus 16 FY / 17 Trend · β=0 | -0.332 [-0.453, -0.219] | -0.337 [-0.549, -0.144] | +0.983 [+0.739, +1.231] | +1.114 [+0.494, +1.866] | -0.074 [-0.080, -0.066] | -0.105 [-0.110, -0.101] |
| 33 FY / 0 Trend · β=10 minus 33 FY / 0 Trend · β=0 | -0.208 [-0.310, -0.107] | -0.204 [-0.291, -0.119] | +0.433 [+0.206, +0.687] | +0.467 [-0.123, +1.193] | -0.044 [-0.050, -0.036] | -0.088 [-0.098, -0.079] |

The beta=0 stream control removes opinion-based scoring while retaining For You candidate selection, reach, notification and deduplication rules. Beta=10 versus beta=0 at a fixed slot allocation therefore estimates the incremental effect of personalization in this implementation. Comparisons against baseline include the entire stream substitution. Actual delivered composition is sampled at 100-step log checkpoints; empty slots and candidate overlap can alter delivered shares.

## Validation and files

All 50 simulations completed successfully; 50/50 met the prior calibration realism criterion. Successful intervention outcomes were retained regardless of that criterion. Java invariant markers were checked by the frozen runner. Slot allocations, unchanged parameters, frozen source/class hashes and paired initial states were checked; summary ranges and delivered-feed identities were verified.

- `feed_substitution_results.png`: activity, segregation, recognition concentration and delivered composition.
- `per_seed.csv`, `summary.csv`, `paired_contrasts.csv`: complete numeric results.
- `baseline_feed_substitution_fit.png`: full native baseline-style sheet for baseline and the two personalized replacement levels.
- `design.json` and `README.md`: exact settings, provenance and prospective definitions.
