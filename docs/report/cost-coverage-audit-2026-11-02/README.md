# Lower-cost coverage audit — 2026-11-02

Read-only audit of compatible raw-identity-fit, uniform-start, 20k-step runs. No new simulations were launched. The objective definitions and the confirmed baselines remain unchanged.

## What was evaluated

The broadened Sobol design searched reshare cost [0,2] and rewire cost [0,4] on linear scales. Each of its 256 parameter vectors was evaluated on all three networks with three seeds. The older raw-fit study supplied 64 vectors per network, normally five seeds, with ten extra confirmation seeds on some vectors. Its six subsequently reopened dimensions were fixed. One BO pilot round added six distinct vectors per network with three seeds. The latest confirmation added seeds to selected conditions, not new parameter vectors.

The following counts are **per network**. Sobol and earlier vectors are shared across networks; counting three networks does not triple the number of distinct cost vectors.

| Region | New Sobol (256 vectors) | Earlier raw (64 vectors) | BO pilot (6 vectors/network) |
|---|---:|---:|---:|
| Reshare ≤0.25 | 32 | 13–14 | 0 |
| Reshare ≤0.5 | 64 | 19–20 | 0–1 |
| Rewire ≤1 | 64 | 18–20 | 0 |
| Both: reshare ≤0.25 and rewire ≤1 | 8 | 10 | 0 |
| Both: reshare ≤0.5 and rewire ≤1 | 16 | 12 | 0 |
| Both nearly zero: reshare ≤0.05 and rewire ≤0.1 | 0 | 0 | 0 |

Thus 18 vectors per network were at or below both old baseline costs (0.25 and 1). Using a broader lower/moderate region (0.5 and 1), there were 28 vectors: 16 new Sobol plus 12 older raw. The 16 Sobol vectors used 48 simulations per network, but that is still only 16 locations in the 19-dimensional space. The earlier points cover a fixed slice of six dimensions.

No BO candidate had rewire cost ≤1. Only one of the 18 new network-specific BO candidates had reshare cost ≤0.5. In Random, every BO candidate had reshare cost between 1.78 and 2.0, and rewire cost between 1.70 and 2.81. None of the three latest ten-seed finalists lies in the lower/moderate joint region. The BO stage therefore did not refine or validate this region adaptively.

## What existing lower-cost results show

The earlier raw-fit winner (reshare 0.278006, rewire 0.015844) already demonstrates a good W fit at lower costs. Its mean seed-level log-loss corresponds to geometric W losses of about 1.73–1.79 across networks. It had five search seeds plus ten confirmation seeds at 20k, but its combined within-bin Gini is only about 0.13–0.23, far below 0.685. This is evidence of a tradeoff, not evidence that a low-cost W pattern is impossible.

The new Sobol point 54 (reshare 0.157566, rewire 0.335886, post 1.969581) gives Gini about 0.74–0.77 and Q about 0.44–0.45, but weak W fits (geometric W loss 4.84–6.99). The illustrative screening tolerances |Gini−target|≤0.1 and |Q−target|≤0.05 identify it; those tolerances are descriptive and are not a new acceptance rule or objective. Its post cost is high, so this example alone does not establish a behaviorally realistic low-cost solution.

## Assessment

Lower/moderate costs were included and have meaningful marginal coverage for an initial screen. Coverage is **insufficient to conclude that high costs are necessary for a good joint fit**: only one six-point BO round was completed per network; there are few joint low-cost points relative to 19 dimensions; near-zero joint costs have no evaluated points; and the latest finalists provide no fresh confirmation in the region. Surrogate global CV accuracy around R² 0.55–0.59 does not guarantee reliable local predictions here.

If exploration resumes, a dedicated lower-cost BO branch (for example reshare 0–0.5, rewire 0–1, other parameters still broad) would test this directly, preserving the three objectives and inspecting behavioral diagnostics. A subset of the same conditions with only costs changed would separately address mechanism. This audit does not launch either.

Artifacts: `evaluated_conditions.csv`, `coverage_counts.csv`, `lower_cost_conditions.csv`, `lower_cost_gini_Q_examples.csv`, and `cost_coverage.png`. Reproduce with `venv/bin/python scripts/audit_cost_coverage.py`.
