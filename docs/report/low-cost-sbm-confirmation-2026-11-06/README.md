# Independent lower-cost SBM confirmation — 2026-11-06

User authorized ten fresh seeds for the promising lower-cost DC-SBM point 2. This confirms one network condition only; existing confirmed baselines remain frozen.

- Exact parameters copied from successful point-2 source job JSON, verified identical across its three selection seeds (730000–730002).
- Ten independent fresh confirmation seeds: 740000–740009. The original three search seeds are excluded from confirmation summaries.
- 1,000 agents, uniform initial opinions, raw mean identity similarity, 20,000 steps; final 10,000 steps for calibration. Same frozen Java classes/source, targets and measurement pipeline as lower-cost search. Python measurement and runner bytes checked against frozen source.
- Ten concurrent JVMs; memory checked before launch (~90 GB free pages), disk 1.6 TiB available, existing results 87 GB. No other simulations were running.
- Objectives unchanged: symmetric full-W ratios of combined original plus repost per-person activity relative to neutral, equal-weight mean of seven within-bin Ginis, root-attributed repost Q. Repost share, action mix, rewiring and topology remain diagnostics.
- No new BO round, horizon extension or automatic further simulation stage.

The selection result was promising for W and Q but overshot Gini; confirmation evaluates reproducibility without changing parameters. Three-seed selection estimates and ten-seed confirmation estimates must remain separate. Ratios in the confirmation CSV use the same half-event smoothing as the W-loss pipeline.

Outputs: `design.json`, `parameters.csv`, `per_seed.csv`, `summary.json`, `status.json` in this report; raw resumable jobs in `results/low_cost_sbm_confirmation_20261106/`. Persistent tmux session: `pvm_sbm_confirm_20261106`. Log: `logs/low_cost_sbm_confirmation_20261106.log`.

Reproduce/resume:

```sh
venv/bin/python -u scripts/confirm_low_cost_sbm.py --run
```

Validation before launch: dry preparation passed, exact parameter equality, three valid selection seeds, no seed overlap with source jobs or previous study design seed lists, frozen runner/measurement bytes equal. Completed jobs additionally check Java invariants and measurement completeness through the existing Explorer runner.
