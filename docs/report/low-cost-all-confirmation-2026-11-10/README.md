# Ten-seed evaluation of all lower-cost candidates — 2026-11-10

User authorized reevaluating candidates with ten seeds after the promising three-seed SBM W pattern did not reproduce on ten fresh seeds. Scope: all 18 candidates from the completed lower-cost BO round, six per initial network family. Each retains its exact fitted parameters; network families are evaluated separately.

Ten confirmation seeds 740000–740009 are independent of search seeds 730000–730002 and paired across conditions. Reuse the ten completed, valid SBM point-2 confirmation runs; launch 170 additional simulations for 180 total confirmation evaluations. Reused outputs remain in their original folder and are referenced, not copied or recomputed. Three search seeds are excluded from confirmation aggregates.

Run length stays 20,000 steps, calibration final 10,000; uniform opinions and raw mean identity similarity. Reuse frozen Java classes/source, targets and identical Python runner/measurement code. Ten concurrent JVMs, no automatic new BO round or horizon extension. Completion records all successful/failed/valid runs without substituting invented objective values for failures.

Objectives remain full symmetric W ratios, mean within-bin activity Gini and root repost Q. Reports also count seeds with slight/neutral <1 and with the ordered folded W profile (extreme > partisan > slight and neutral > slight). These are diagnostics, not new optimization objectives. Repost fraction is among publications, not among all decisions.

`confirmation_summary.csv` and `per_seed.csv` update after each finished job. `status.json` reports progress including ten reused results. Exact settings/provenance in `design.json`; raw new runs in `results/low_cost_all_confirmation_20261110`. Persistent tmux session `pvm_all_confirm_20261110`; log `logs/low_cost_all_confirmation_20261110.log`.

Validation before launch: 18 distinct network/point conditions, each recovered from three successful valid search seeds with identical exact parameter dictionaries; seed separation; all ten reused seeds/parameters/horizons valid and matching; frozen measurement and runner bytes unchanged. Existing Explorer checks Java invariants and calibration completeness per run.

Reproduce/resume with `venv/bin/python -u scripts/confirm_low_cost_candidates.py --run`.
