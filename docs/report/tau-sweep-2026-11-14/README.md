# Matched tau sweep — 2026-11-14

## Decision and hypothesis

The November 13 existing-run analysis identified low `q_tau` as the clearest common feature of settings with elevated activity at both opinion extremes. The user requested a direct sweep of tau within several settings. This experiment tests whether raising temperature removes that advantage while holding the rest of each setting fixed. It supersedes no previous results and performs no reoptimization.

`q_tau` is the temperature in epsilon-softmax action selection: lower values translate learned action-value differences into larger choice-probability differences. The epsilon exploration probability remains fixed. Changing tau can alter subsequent learning, rewards and networks, so this tests its total dynamic effect at the specified horizon, not just an instantaneous softmax response.

## Fixed prospective design

Four settings were selected before these interventions from the earlier ten-seed confirmation: DC-SBM point 2 (recognition dominated, short post lifetime), HK-shuffled point 1 (identity-fit dominated), HK-shuffled point 4 (mixed reward), and random-network point 2 (recognition dominated). They all passed the earlier bilateral extreme-vocality screen. Selection deliberately spans reward balances and initial networks; it is not representative sampling. Differences between their curves cannot isolate network effects because their other parameters differ.

Within each setting change **only** `q_tau` to 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.28 and 2.0, plus its exact original temperature. This covers the prior search range and brackets the low-temperature association. Use five matched seeds, 740000–740004, at every level, 1,000 agents and 20,000 simulation steps. Five seeds follow the standing screening budget. These are a prespecified subset of earlier confirmation seeds, independent of the original search but not fresh validation of setting selection. No further search or conditional expansion is scheduled.

There are 35 setting/temperature conditions × five seeds = 175 runs: 20 reused original-temperature baselines and 155 new interventions. The source, compiled classes, targets and measurement code come from the frozen lower-cost confirmation. Their hashes and all exact CLI tokens reconstructed from parameters are recorded in `design.json`. Unchanged non-tau tokens are checked; initial directed edges and all initial agent snapshot fields must match exactly within each pair. Distinct hashed run directories prevent output collisions. Dynamics can consume different random draws after intervention despite the shared seeds.

## Outcomes and interpretation

Primary outcomes are left extreme/neutral and right extreme/neutral per-person original-plus-repost publication rates separately over the final 10,000 steps. Ratios are calculated within each seed, then equally averaged. Count seeds with both ratios above 1 and both at least 1.2. Report absolute left, neutral and right rates to distinguish changing relative advantage from a general activity change. Undefined ratios for a silent neutral bin remain missing rather than smoothed.

Diagnostics retain all seven bins, original-only rates/ratios, repost fraction, mean within-bin activity Gini, and root-attributed repost modularity Q. Calibration realism validity is reported but does not filter successful intervention outcomes. Failed runs are reported explicitly with no fabricated observations.

Paired contrasts compare every temperature with the exact original tau within the same setting and seed. Descriptive 95% percentile bootstrap intervals resample the five paired differences 10,000 times with a fixed analysis seed. These exploratory intervals have limited precision and no multiple-comparison correction. Seed SD is a separate variability summary. Response curves need not be monotone. Effects concern the four selected regimes and 20k horizon; they cannot establish global necessity or sufficiency of low tau or distinguish transient effects from long-run equilibria.

## Execution and files

The resource check found 112 GiB physical memory, 32 logical CPUs, no competing simulation JVMs, 88 GB of existing results and about 1.6 TiB available disk. Limit concurrency to 16 JVMs, normally 2 GiB heaps each (4 GiB retry only on out-of-memory). The driver uses a process lock, resumes successful jobs and saves each run independently. Launch with nohup and disown; all output is logged:

```sh
nohup venv/bin/python -u scripts/tau_sweep.py --run --workers 16 > logs/tau_sweep_20261114.log 2>&1 &
disown
```

The same command resumes an interrupted batch. No successful simulations are rerun. For analysis when the manager is stopped:

```sh
venv/bin/python scripts/tau_sweep.py --analyze
```

`status.json`, `per_seed.csv`, `summary.csv`, `paired_contrasts.csv`, `failures.json` and `results.md` update during execution. Incomplete cells are omitted from the Markdown outcome table. `tau_response.png` is generated after all jobs finish. Full raw outputs, simulator snapshot, per-job logs and JSON records are in `results/tau_sweep_20261114/`. A completion marker distinguishes a finished batch from a stopped process.

## Launch validation — 2026-11-14

Prepared and validated all 35 unique conditions and all 20 reused baseline measurements. Launched the detached manager with 16 workers; checked all first 16 intervention initial graphs and complete agent snapshots against their paired baseline files, with exact matches. The manager PID is recorded in `RUNNING.json`; per-job invariant checks and completed-window checks run before a job is accepted. Current completion counts are authoritative in `status.json`.

### Restart correction — 11:33 JST

The follow-up status check found the nohup manager and its JVMs had stopped after the tool session ended, despite the initial live-process checks. No new runs completed; the earlier running status file was stale. Restarted the same resumable design in the persistent tmux session `tau_sweep_20261114`, logging to the same file. Use this launch method for subsequent resumption:

```sh
tmux new-session -d -s tau_sweep_20261114 -c /Users/tomoyatakeda/Documents/polarized-vocal-minority-model 'venv/bin/python -u scripts/tau_sweep.py --run --workers 16 >> logs/tau_sweep_20261114.log 2>&1'
```

Check that the recorded manager PID is live as well as reading status.json; a status file alone cannot establish that the batch is still running.
