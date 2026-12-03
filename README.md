<h1 align="center">Olist Delivery Promises</h1>

<p align="center"><a href="https://limingrui679-design.github.io/olist-delivery-promises/"><strong>Open the results explorer</strong></a> · <a href="comparisons/README.md">Reference comparison</a> · <a href=".github/workflows/verify.yml">Verification</a></p>

What should a marketplace promise at checkout when delivery reliability differs by route? This retrospective study compares Brazil-wide, destination and seller-to-buyer route commitments against Olist's recorded promises and an independent conditional quantile forest.

[Management decision](DECISION.md) · [Held-out policy table](results/policies.csv) · [Regional results](results/selected_states.csv) · [Protocol](PROTOCOL.md) · [Data and licence](data/README.md)

![Average promised days and historical on-time rates for competing delivery rules](results/frontier.png)

The archive contains **99,441 orders**. A frozen comparison used **19,979** April–June orders, including **19,643** with a usable signed delivery. The route rule selected before April covered **98.79%** of those deliveries on time, against **95.83%** under the recorded promise. Average quoted time across all orders rose from **25.29 to 31.62 days**. A lower service target selected a 95th-percentile route rule that gave **97.55%** on time with a **25.89-day** average promise in the same holdout. [Selection](results/selection.json) · [Target sensitivity](results/target_sensitivity.csv)

### Could unverified receipt dates reverse the result?

Each order is evaluated against both its historical promise and its proposed route deadline. A longer deadline can only improve that order’s on-time indicator, a shorter one can only reduce it, and equal deadlines always agree. This yields attainable lower and upper bounds across all comparable orders when the signed delivery date is missing or unverified.

For the 95th-percentile route policy, the gain over the historical promise was bounded at +1.17 to +2.78 percentage points on 19,979 April–June orders and +3.29 to +5.57 points on 12,804 July–August orders. The result concerns whether the same delivery met its quoted date. The replay holds delivery behaviour fixed when changing the promise. [Five policies, two holdouts](comparisons/receipt-bounds.csv) · [Paired bounds and inputs](comparisons/receipt_bounds.py)

### Reproduce the decision

```sh
python -m pip install -r requirements.txt
make verify
make reproduce
```

The code estimates discrete time-to-delivery distributions and pools sparse route histories toward the destination and then the national distribution. New routes fall back automatically. Validation and fitting use only outcomes available at each cutoff. The second chronological check uses July–August with the original policy and April fit frozen. [Policy implementation](promise/policies.py) · [Cutoffs and data visibility](results/training.csv) · [Audit checks](tools/verify.py)
