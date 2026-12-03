# Reference comparison

Scikit-learn’s DummyRegressor estimates the unconditional quantile for the same two historical training cohorts as the discrete empirical promise rule. No later available observations enter either training cutoff.

[Measured comparison](results.csv) · [Implementation](benchmark.py)

## Result

All ten national quantiles agree on these data. In the April freeze, 50,466 mature training orders imply 36 days at the 97.5th percentile. This is the national comparator for a more granular route policy, not the route’s mean quoted promise.

The new table shows the empirical probability mass immediately below and at each quoted integer day. Ties in delivery times are common, so achieving a percentile does not generally require an interpolated promise.

## Reproduce

The forest legend now identifies the conditional quantile forest used in the held-out comparison. The model and original outputs retain their historical method identifier for reproducibility.

Install the reference environment with `python -m pip install -r comparisons/requirements.txt`. From the repository root, run `python -m comparisons.check`. The command recomputes every row of the public comparison.

[Upstream project](https://github.com/scikit-learn/scikit-learn) · [Upstream source snapshot inspected](https://github.com/scikit-learn/scikit-learn/tree/9fc8a9773da00e68b58521dd209c7feb32eaddd6)

### Could unverified receipt dates reverse the result?

Rebuild the [published results](receipt-bounds.csv) from the repository root.

```sh
python -m comparisons.receipt_bounds
```

Counting canceled and unavailable orders as failures under both quotes gives a second retrospective sensitivity analysis. The 82 terminal orders in April–June and 150 in July–August stay in the denominator. With the frozen 97.5th-percentile route rule, the feasible changes in on-time rate narrow to +2.77 to +4.03 percentage points and +4.17 to +5.31 points, respectively. Both analyses hold fulfillment and recorded status fixed across quotes. [Terminal-status sensitivity](terminal-status-bounds.csv). Rebuild with `python -m comparisons.receipt_bounds --terminal-failures`.
