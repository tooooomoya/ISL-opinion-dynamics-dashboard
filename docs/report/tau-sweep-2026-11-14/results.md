# Tau sweep results

Status: **running**; 69/175 successful, 106 pending, 0 failed. Includes 20 reused baseline runs.

Five paired seeds per condition, 20,000 steps; final-10k per-person original-plus-repost rates. Left/right ratios are calculated within seed before averaging. All other parameters and the simulator snapshot are fixed within each setting. Successful outcomes are retained regardless of the prior calibration realism screen.

Incomplete cells are omitted below. Seed SD in summary.csv measures variability; paired_contrasts.csv contains treatment-minus-original-tau changes and descriptive 95% paired bootstrap intervals (10,000 resamples, five pairs; no multiplicity adjustment). The selected settings support local intervention claims, not universal necessity or sufficiency. The five seeds reuse a prespecified subset of existing confirmations; they are independent of the original search, but are not a fresh validation of setting selection.

| Setting | Tau | Original tau? | Left / neutral | Right / neutral | Both > neutral | Left / neutral / right absolute rate* |
|---|---:|---|---:|---:|---:|---|
| dcsbm_2 | 0.02 | yes | 1.544 | 1.687 | 5/5 | 15.42 / 10.14 / 16.85 |
| hkshuf_1 | 0.0761908 | yes | 1.754 | 1.809 | 5/5 | 26.30 / 15.00 / 27.15 |
| hkshuf_4 | 0.150093 | yes | 1.383 | 1.355 | 5/5 | 12.07 / 8.86 / 11.84 |
| random_2 | 0.0283179 | yes | 1.116 | 1.231 | 3/5 | 16.41 / 14.76 / 17.98 |

*Publications per person per 1,000 simulation steps. Absolute rates distinguish changes in extreme activity from faster neutral growth.

See README.md and design.json for the prospective design, provenance, and resumption command.
