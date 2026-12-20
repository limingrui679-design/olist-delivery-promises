# Olist Delivery Promises

**[Live Demo · Delivery promises](https://retail-replenishment.limingrui2.chatgpt.site/#deliver)**  ·  [Source](product/public/)  ·  [Architecture & walkthrough](product/README.md)  ·  [Test runs](https://github.com/limingrui679-design/olist-delivery-promises/actions/workflows/product.yml)

Choose a delivery allowance before revealing the receipts. Inspect which orders switch from late to on time.

[Open the companion purchase study](https://retail-replenishment.limingrui2.chatgpt.site/?view=orders#buy). Compare the effect of changing one item or the entire order. The 40-store stock data are separate from the Olist delivery records.

[Test the one-day quote budget](https://retail-replenishment.limingrui2.chatgpt.site/?view=allowance#deliver). A rule that added 0.950 days per order in the early sample later added 1.759. A checkout limit brought that to 0.888, with 78 fewer verified gains in July–August.

<details>
<summary>Preview on desktop and mobile</summary>

[![Olist Delivery Promises · Delivery promises on desktop](product/screens/desktop.png)](https://retail-replenishment.limingrui2.chatgpt.site/#deliver)

[Mobile view](product/screens/mobile.png) · [Reproduce these results](product/README.md#verification)

</details>

How much reliability can a marketplace gain if it promises each customer at most three extra days? Compare historical checkout dates with a route-specific delivery model on **32,783 Brazilian orders** across two evaluation periods. [Explore quote caps →](https://limingrui679-design.github.io/olist-delivery-promises/)

[![Paired bounds for the change in on-time coverage as the maximum per-order quote extension rises, across April–June and July–August.](comparisons/quote-cap.png)](https://limingrui679-design.github.io/olist-delivery-promises/)

## When a state has no local delivery history

Across 27 held-out destinations, the national fallback gained 263 verified on-time orders in July–August. Giving each state equal weight placed the change between −2.23 and −0.51 percentage points. Limiting both shortening and extension to three days moved that range to +0.89 to +2.61 points, while adding time to the average quote. [Check the eight comparisons and small-state sensitivity](comparisons/COLD_START.md).

## What the cap changes

With a 95th-percentile route quote and a three-day extension ceiling, the average April–June promise **shortened by 1.34 days**. Of 19,643 verified receipts, 221 moved from late to on time and 128 moved the other way. Across all 19,979 comparable orders, the possible change in punctuality ranged from **−0.06 to +1.55 percentage points** once missing receipts were included. The later period produced a different trade-off.

| Same three-day ceiling | April–June | July–August |
| --- | ---: | ---: |
| Comparable orders | 19,979 | 12,804 |
| Change in average quoted days | −1.34 | +1.71 |
| Historical → proposed on-time rate, verified receipts | 95.83% → 96.30% | 95.19% → 97.09% |
| Possible on-time change, all orders | −0.06 to +1.55 pp | +1.53 to +3.81 pp |

Both periods use an April-frozen model. Each proposed quote is the earlier of the route deadline and the customer's historical quote plus the chosen allowance. Receipt bounds use the fact that lengthening an individual deadline can only move its outcome toward on time. This retrospective replay holds the actual delivery process fixed. [All 28 comparisons](comparisons/quote-budget.csv) · [Bound calculations](comparisons/receipt_bounds.py)

## Why did the quote policy travel differently?

Across 27 destination states, the verified-receipt advantage rose from 0.47345 to 1.89494 percentage points. Changes within states contributed 1.42139 points to that increase; changes in destination weights contributed 0.00010. The later all-order gain lay between 1.53077 and 3.81131 points under unknown receipt outcomes. [Inspect the comparison](https://limingrui679-design.github.io/olist-delivery-promises/#decision-audit) · [Reproduce](comparisons/state_transfer.py)

## Reproduce and inspect

```sh
python -m pip install -r requirements.txt
make verify
python -m comparisons.quote_budget
```

The original study compares national, regional and route distributions, hierarchical pooling and a conditional quantile forest. The reporting and fitting cutoffs, regional targets and replication results are available in the [full study](STUDY.md), [evaluation protocol](PROTOCOL.md) and [source documentation](data/README.md).
