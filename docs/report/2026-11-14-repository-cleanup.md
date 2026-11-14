# Repository cleanup — 2026-11-14

The user requested deleting files no longer needed and pushing the research work. Cleanup retains the current raw-fit calibration, Sobol sweep, all November confirmations and interventions, empirical inputs, written conclusions, scripts required to reproduce those analyses, and the active tau sweep.

Removed the obsolete root-level `fix_json.py`, `remove_outputs.py` and `refactor_notebooks.py`. These were one-off notebook repair/migration scripts with no references from the maintained source, documentation or run commands. The notebooks themselves remain.

Removed only the large raw `runs/` subdirectories of the superseded relative-identity-fit studies below. Before deletion, their total logical size was approximately **36.24 GiB** across 271,032 files:

| Study | Raw files | Logical GiB |
|---|---:|---:|
| `results/calibration_20261027/runs` | 50,688 | 6.799 |
| `results/calibration_uniform_20261028/runs` | 40,592 | 6.097 |
| `results/calibration_multinetwork_20261028/hkshuf/runs` | 65,463 | 8.361 |
| `results/calibration_multinetwork_20261028/random/runs` | 56,987 | 7.493 |
| `results/calibration_multinetwork_20261028/dcsbm/runs` | 57,302 | 7.493 |

The October 29 raw-identity-fit decision superseded these relative-fit experiments; the multi-network relative-fit study was explicitly stopped. Keep their per-job JSON measurements and exact parameters/seeds, targets, frozen source/classes, manifests, logs, attempt metadata and all written reports. Detailed event-level reanalysis or rerendering of those historical runs now requires regeneration; existing aggregate outcomes remain available. No current-study raw output was deleted. This is a storage cleanup, not a change to scientific measurement or conclusions.

The tau batch runs independently in tmux. Its baseline sources are the November 10 and November 6 lower-cost confirmations, both retained in full. `results/` and `logs/` remain gitignored; the push contains code, written reports and compact research tables, not raw simulations or generated images. Tau report tables are an interim snapshot and continue to update during execution.

Validation: parsed all 28 pending Python source files successfully; both pre-event exploration unit tests passed. The full-W and lower-cost BO suites could not import because this local environment lacks `torch`; they were not rerun successfully. No scientific model code changed during cleanup. Reviewed staged file types/sizes, parsed staged JSON files, scanned for common credential patterns, and normalized one CSV's CRLF line endings so the staged whitespace check passes. The configured remote branch was fetched and matched local HEAD before this checkpoint.
