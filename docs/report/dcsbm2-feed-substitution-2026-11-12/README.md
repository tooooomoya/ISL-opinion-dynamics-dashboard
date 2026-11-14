# DC-SBM point 2: matched Trend-to-For-You substitution

## Authorization and frozen design — 2026-11-12

The user requested the proposed matched comparison: hold DC-SBM point 2 fixed, replace Trend slots by For You slots while preserving chronological allocation, and measure extreme activity, segregation and recognition concentration separately. No reoptimization or unrelated model changes.

Implementation inspection revealed that DC-SBM point 2 has dormant `fy_beta=0`. A pure slot substitution with this value does not activate opinion-based personalization. Therefore the design includes both the exact fixed-parameter slot substitution at beta=0 and an explicit second factor, beta=10 (the original standing configuration's For You sharpness). This supersedes interpreting every For You slot as necessarily personalized. No other parameters change.

| Condition | Chronological slots | Trend slots | For You slots | For You sharpness |
|---|---:|---:|---:|---:|
| Existing DC-SBM 2 | 2 | 33 | 0 | 0, inactive |
| Half replaced, stream control | 2 | 17 | 16 | 0 |
| Half replaced, personalized | 2 | 17 | 16 | 10 |
| All replaced, stream control | 2 | 0 | 33 | 0 |
| All replaced, personalized | 2 | 0 | 33 | 10 |

Ten paired seeds 740000–740009, 20,000 steps each. Reuse ten existing successful baseline runs, launch 40 new simulations; 50 total evaluations. Each new condition starts from the identical initial opinions and network for its paired seed, verified by exact initial agent-field comparisons and hashes of directed edge files. The same seed does not guarantee identical subsequent random draws once the intervention changes the number or order of draws.

Both algorithms keep their original reach/candidate rules, notification rules and drawing order. Thus beta=0 isolates the consequences of substituting the For You stream, including its candidate rules; beta=10 versus beta=0 at the same allocation measures added personalization. For You is built before Trend, with deduplication by story, so this comparison estimates the implemented feed-policy effect rather than merely reordering an identical post set. Feed slots are an allocation, not a guarantee that every slot fills.

The original total nominal algorithmic share is preserved exactly. Interior fractional shares implement exact integer allocations under floor(share × 35), while retaining two chronological slots. Design assertions check all five allocations and that only `feed_v` and the explicit sharpness factor `fy_beta` differ from the fitted parameter dictionary.

Frozen Java classes/source, target file, Python simulation runner and calibration measurement code are copied from the original DC-SBM confirmation, with file hashes persisted in `design.json`. No Java changes or recompilation. Ten concurrent JVMs use the existing 2GB heap policy; available physical memory is 112GiB, with about 1.6TiB free disk before launch. The run is resumable and protected by a manager lock, inside tmux session `pvm_dcsbm2_feed_20261112`; log: `logs/dcsbm2_feed_substitution_20261112.log`.

## Outcomes and interpretation

- **Extreme activity:** separate left/right extreme-bin per-person original-plus-repost rates relative to neutral, final 10,000 steps. Also retain all seven absolute rates, original-only rates/ratios, and counts of seeds where both extremes exceed neutral. Never mirror-average before checking bilateral advantage. Neutral-adjacent dips remain a secondary diagnostic.
- **Segregation:** initial and final same-sign fractions of all directed follow edges, and same-sign fractions of root-attributed repost events, final 10,000 steps. Retain root repost Q as a separate descriptive metric. Opinions are fixed: these are structural/interaction outcomes, not attitude changes.
- **Recognition concentration:** Gini and top-1% share across all 1,000 agents of last-observed recognition in the final agent snapshot; separately, Gini and top-1% share of received likes during the final 5,000 steps, including zero recipients. Snapshot recognition is bounded/saturating and recorded at each agent's last visit, not synchronized live likes at the final instant; received likes provide a distinct realized-attention measure.
- **Supporting diagnostics:** mean recognition by broad opinion group, actual action choices by group, final-10k mean identity fit/feed size/empty-feed share, and stream composition at logged checkpoints (every 100 steps). Logged stream composition is a sampled diagnostic, not an exhaustive count of every visit.

Condition summaries retain all successfully completed runs, including ones failing the older calibration realism criterion. Structural invalidity is reported separately and not used to discard intervention outcomes. Failed simulations receive no fabricated outcomes. Paired differences use matching seeds; 95% percentile bootstrap intervals resample paired seed differences (20,000 resamples, fixed analysis RNG seed). Seed SD and bootstrap uncertainty are explicitly distinct. With ten seeds these intervals are descriptive evidence, not definitive asymptotic inference.

Primary contrasts: each intervention versus baseline, plus beta=10 versus beta=0 at each replacement level. These contrasts address feed policy, not the separate necessity of recognition, residual identity-fit reward or behavioral homophily; those parameters remain unchanged.

## Outputs and resumption

`status.json`, `per_seed.csv` and `summary.csv` update after each finished job. Final outputs include `paired_contrasts.csv`, `failures.json` and `feed_substitution_results.png`. Full raw runs remain under `results/dcsbm2_feed_substitution_20261112/`. Existing baseline directories are referenced without modification.

```sh
venv/bin/python scripts/compare_dcsbm2_feeds.py --run
```

The same command resumes completed jobs. Analysis only, when the manager is not running:

```sh
venv/bin/python scripts/compare_dcsbm2_feeds.py --analyze
```

## Validation correction during execution — 2026-11-12

The first completed intervention revealed that a byte-for-byte comparison of the entire initial agent snapshot is too strict: its `xhat` column contains NaN in the no-For-You baseline and initialized random platform estimates in all For You conditions. This is an expected consequence of enabling the implemented stream. All other initial snapshot columns (including intrinsic/current opinions, degrees, recognition, identity fit and action values) match exactly, and directed initial edge files match byte-for-byte. The postprocessing check now compares all initial agent fields except `xhat`, and still hashes the entire initial directed edge file. Model code, scientific conditions, simulation outputs and pairing are unchanged. The original manager waits for its already-submitted simulations to finish after encountering the old reporting assertion; the corrected reporter resumes from completed job files without rerunning successful simulations. Platform profile initialization uses the network RNG after graph/agent initialization, while subsequent dynamics use a separate dynamics RNG.

## Completion — 2026-11-12

All 40 new simulations completed successfully, with no reruns required. Together with ten reused baseline runs, all 50 passed the prior calibration validity criterion. After the reporting-only initial-profile comparison was corrected, resumption used the completed job records and launched no additional JVMs. The corrected check verified all non-profile initial agent fields and the full initial directed graph for all paired runs.

Final analysis and the full native baseline-style PNG were rendered and inspected. Personalized replacement reduces both extreme/neutral activity ratios below one in the ten-seed means while increasing absolute activity; neutral activity grows faster. Recognition and received-like concentration decrease. Final same-side follow ties increase, whereas root-repost same-side fractions remain close to the already-high baseline. The unpersonalized stream controls also reduce the advantage, with added personalization reducing it further. See `results.md` for the complete tables and paired bootstrap intervals.

The full native figure is `baseline_feed_substitution_fit.png`, with columns baseline, 16 personalized For You slots, and 33 personalized For You slots. Its native network/action exports preserve the established plotting definitions. Network snapshots use the lowest seed, 740000; standard repost pictures are filtered immediate-source graphs over the final 5k, not the unfiltered root-attributed graph used for the segregation summaries. `feed_substitution_results.png` includes all five conditions.
