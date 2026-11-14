# Reconciliation of Gini 0.685 and 0.727

Both numbers are reproducible using the same source daily counts, 762 unique accounts, survey ideology bins, ordinary uncorrected Gini, and the equal-weight arithmetic mean of seven within-bin Ginis.

| Window | Dates inclusive | Days | Mean within-bin Gini |
|---|---|---:|---:|
| Pre-event | 2020-01-01–2021-01-07 | 373 | 0.684936634894914 |
| Full released period | 2020-01-01–2022-01-06 | 737 | 0.7267678551966531 |

The discrepancy is the observation window, not different weighting or Gini definitions. Each account is represented by its aggregate count (or equivalently its daily mean) over the chosen window; Gini is invariant to dividing all counts by the same number of days. The pre-event window was selected for the existing W-profile target to avoid mixing pre/post-deplatforming regimes. Therefore the corresponding heterogeneity target is 0.6849366. Using 0.7267679 is valid for a full-window specification, but then the W-profile and its uncertainty should also be recomputed over that full window, rather than mixing periods.

The source event-definition caveat is unchanged: these are supplied-record counts, not verified original-only counts. No frozen target, historical score or simulation was changed by this reconciliation. Per-bin figures are in gini_window_reconciliation.csv.
