# Olist Delivery Promises · Interactive edition

[Purchase desk](https://retail-replenishment.limingrui2.chatgpt.site/#buy)  ·  [Cost ledger](https://retail-replenishment.limingrui2.chatgpt.site/#book)  ·  [Delivery promises](https://retail-replenishment.limingrui2.chatgpt.site/#deliver)

Choose a delivery allowance before revealing the receipts. Inspect which orders switch from late to on time.

[![Delivery promises · desktop screenshot](screens/desktop.png)](https://retail-replenishment.limingrui2.chatgpt.site/#deliver)

## Can a promise stay within its time budget?

[Try a one-day budget in July–August](https://retail-replenishment.limingrui2.chatgpt.site/?view=allowance#deliver) · [Compare a half-day increment in April–June](https://retail-replenishment.limingrui2.chatgpt.site/?view=allowance&budget=3&period=0&weight=states&reference=35#deliver) · [Review the source data](https://github.com/limingrui679-design/olist-delivery-promises/tree/666ede7590165255749c2a21f35a2872b8831d2b/data)

A delivery rule that added 0.950 days per order in January–February 2018 added 1.759 days in July–August. A checkout limit held the latter figure to 0.888 days. It also reduced the number of verified deliveries reclassified as on time from 208 to 130. Delivery dates stay fixed throughout.

| Evaluation | Orders | Average extra days, early rule | With checkout limit | Verified gains, early rule | With checkout limit |
|---|---:|---:|---:|---:|---:|
| Apr–Jun | 19,979 | 1.374 | 0.705 | 154 | 96 |
| Jul–Aug | 12,804 | 1.759 | 0.888 | 208 | 130 |

**Choose before scoring.** Fit the 95th percentile of transit days separately for each held-out destination using receipts from the other 26 destinations. Each fit uses purchases since January 2017 at least 60 days old with a nonnegative delivery duration and receipt date before the fit. Start with a January 1 fit. Evaluate 36 extension and shortening limits on 13,997 January–February checkouts. The April 1 decision uses dates recorded before then, excluding March purchases from selection and ignoring final status. One February purchase has both a March receipt date and a final cancellation. It enters calibration by that recorded date. This cutoff approximates what could be known from a final archive.

For each of seven average time budgets, prefer the best lower endpoint across both order and equal-state weighting. Specifically, maximise the smaller of those two endpoints subject to the budget on mean net added days. Break ties by total absolute movement, then smaller extension and tightening limits. Optimising the order endpoint alone selected the same seven rules. Both chose extensions only, with no shortening. Refit the transit percentiles on April 1 and keep them fixed through August. Changing the reference limits in the panel only changes the comparison row.

**Control at checkout.** After observing the budget drift, we tested a per-state rule on the same sample. With budget *b*, the *i*th order since April can extend by at most floor(*ib*) − floor((*i* − 1)*b*) days. The allowances telescope, so total extensions for any prefix are at most floor(*ib*). Unused days expire. Carry the counter across July.

**Bound the missing information.** The data give dates without times. Within each destination and day, count the orders eligible for an extra half-step rounded up. For *n* checkouts, *h* larger allowances and *m* orders that would benefit from that extra day, the number benefiting ranges from max(0, *m* + *h* − *n*) to min(*m*, *h*). Apply this separately to extra time and to the change in on-time status. The two endpoints need not occur in the same ordering. At evaluation an unverified delivery can gain only under a longer quote and lose only under a shorter one. The displayed intervals cover these scenarios. Averaging states gives each destination the same weight in the on-time measure. Time budgets always use orders.

Data and adapted results © Olist, [Brazilian E-Commerce Public Dataset, version 2](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The public panel contains state-level aggregates.

**View rows** opens the comparison table. **Export CSV** downloads these values. **Share view** opens a link with the current choices. Day and gain columns in the export are totals for each state. Divide by that state’s order count for averages. From `product/`, `python3 -I -B -S promises/check.py` regenerates the data in memory. `node promises/independent.mjs` repeats the calculation independently. `npm test` also runs the [boundary tests](promises/edge_cases.py). Use Python 3.11+ and Node 22.

[![Comparison with the starting settings](screens/promises.png)](https://retail-replenishment.limingrui2.chatgpt.site/?view=allowance#deliver)

## How far should a store revise its order?

[Hold quantities fixed](https://retail-replenishment.limingrui2.chatgpt.site/?view=orders&mode=fixed&cap=8&end=10#buy) · [Use a purchase ceiling](https://retail-replenishment.limingrui2.chatgpt.site/?view=orders#buy) · [Use earlier gains](https://retail-replenishment.limingrui2.chatgpt.site/?view=orders&mode=capped&cap=9&end=10#buy)

Use the cutoff date to see how a conclusion builds across 11 reviews. A full rewrite under fixed quantities covers 45 more units of recorded sales. The first two reviews account for 25 of them. A rule using earlier gains skips the most recent review to allow for reporting. It therefore starts with two unchanged orders and finishes at +20. Under a ceiling the same rule ends at +4, compared with +7 for one edit and −7 for a full rewrite.

The 242 views cross two buying rules, nine fixed caps plus two dated choices, and eleven cutoffs. The tie range varies equally ranked edits with both endpoint orders and chosen caps fixed. Omitting a review changes only the score. Covered sales are measured above recorded opening stock with a reset at each review.

[Stock study and allocation method](https://github.com/limingrui679-design/retail-replenishment-lab/tree/ff6e09ba37bd3746878cb120c1be7cc7fffe9a2d/tools/store_quotas) · [Underlying panel and attribution](https://github.com/limingrui679-design/retail-replenishment-lab/tree/ff6e09ba37bd3746878cb120c1be7cc7fffe9a2d/tools/cohort_transfer) · [Replay code](decisions/check.py)

Derived from Jimmy Smith, [Retail Transactions and Stocks Data, v1](https://data.mendeley.com/datasets/27x8mjm8k4/1), CC BY 4.0. The table and export use aggregated order outcomes with no customer identifiers. Olist records enter the delivery desk separately.

Open **View rows** for the underlying values. **Share view** opens a link with only the study settings. **Export CSV** downloads the visible comparison.

This checkout checks the companion digest and historical choices. To rebuild from all store records, run `python3 decisions/check.py --also /path/to/retail-replenishment-lab` from `product/` with the linked retail checkout.

[![Interactive comparison with the starting settings](screens/decisions.png)](https://retail-replenishment.limingrui2.chatgpt.site/?view=orders#buy)

## Try it

Reveal the default July–August cohort of 12,804 Brazilian orders. Observed on-time rates rise from 95.19% to 97.09% with an average extension of 1.71 days. Inspect the 269 gains and 32 losses, then filter by destination and examine the missing-receipt bounds.

UK weekly sales and the Brazilian order panel describe separate populations. Purchase costs use assumed rules. A revised delivery promise reclassifies existing receipts while the observed delivery dates stay fixed.

<details>
<summary>Mobile view</summary>

<a href="https://retail-replenishment.limingrui2.chatgpt.site/#deliver"><img src="screens/mobile.png" alt="Delivery promises on a phone" width="315"></a>

</details>

## Architecture

```mermaid
flowchart TD
  A["Olist route and receipt records"] --> B["Fit route quantiles before April 2018"]
  B --> C["Constrain the allowed extension"]
  C --> D["Inspect date changes and bounds"]
  D --> E["Save locally, compare runs or export JSON"]
```

| Component | Responsibility |
| --- | --- |
| [Release manifest](release.json) | Maps each experiment to its research revision and records SHA-256 for every publicly served file. |
| [Engine](public/engine.js) | Runs the calculations used in the experiment. |
| [Screen logic](public/app.js) | Maps input and scenario selections to the results shown on screen. |
| [Browser controls](public/studio.js) | Handles navigation, reset, local run history, comparisons, source links and export. |
| [Interaction tests](exercise.cjs) | Exercises this product’s controls and checks exported values. |

Open the [entry view](https://retail-replenishment.limingrui2.chatgpt.site/#deliver) and change one setting. Use **Save** to keep a run in this browser, then **Compare** to inspect a second configuration. **Export report** downloads settings, results and research revisions. The header’s **GitHub** link follows the active experiment.

The shared site keeps the UK purchasing ledger separate from the Brazilian promise experiment. Each tab loads its own cohort and units. The [companion repository](https://github.com/limingrui679-design/retail-replenishment-lab/tree/main/product) carries the same runnable files. Its [direct link](https://retail-replenishment.limingrui2.chatgpt.site/#buy) opens the other experiment. Compare `release.json` across both repositories when updating this site.

## Verification

The inventory replay checks 576 reference rows, purchase caps, stock conservation and invalid edits. The delivery replay checks 28 combinations of quantiles, date allowances and cohorts.

[Algorithm checks](test.mjs) · [Browser checks](browser.cjs) · [GitHub Actions](https://github.com/limingrui679-design/olist-delivery-promises/actions/workflows/product.yml)

From the repository root, start the app with the Python standard library. Serve the public directory only.

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory product/public
```

Open [the local experiment](http://127.0.0.1:8080/#deliver). The static site runs without an application server. For verification use Node.js 22 or later and Chrome in a separate terminal.

```sh
cd product
npm test
npm ci --ignore-scripts --no-audit --no-fund
npm run test:browser
```

`npm test` works offline with the checked-in references. Browser tests launch a temporary loopback server, check five widths from 320 to 1,440 pixels and open each tab in a fresh 414-pixel context. They exercise exports, saved runs and repository links. The [workflow](../.github/workflows/product.yml) runs on pull requests and pushes to `main`. Run `npm run verify:live` after deployment to repeat the browser checks and compare every published file with this snapshot.

## Rebuild the research inputs

The full release is already in [public/](public/). To regenerate research data, run `python3 restore.py` from this directory in a clean working copy. It checks out the revisions below into the ignored `.inputs/` directory, using the local Git object store when possible. Additional repositories or missing revisions require access to GitHub.

- [retail-replenishment-lab at `29a1e89a`](https://github.com/limingrui679-design/retail-replenishment-lab/tree/29a1e89ae2bf8b5ec4c643a47e7c3959e22806a7)
- [olist-delivery-promises at `ac132b9e`](https://github.com/limingrui679-design/olist-delivery-promises/tree/ac132b9e428b0210f3740835aa25f5c8bc16f2bc)

Use Python 3.12 with NumPy, pandas, SciPy and scikit-learn as pinned in the Olist research requirements. Run `python3 -B build.py` to regenerate the cohort, delivery panel and audit tables.

Review any regenerated data and reference changes before running `npm run record`. Rerun both local checks before publishing the contents of `public/`. The checksum file identifies the release under test. Updating it does not publish a site.

## Data credits

Daqing Chen’s [Online Retail](https://doi.org/10.24432/C5BW33) supplies the sales records, grouped here into weekly product counts under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Olist’s [Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) version 2 supplies purchase, promise and receipt data. The adapted Brazilian route panel and derived results retain [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

## How to compare runs

Save a baseline in the relevant view, change one input and open **Compare**. Each saved column shows current minus saved for eligible measurements. Percentages use percentage points. A change in the comparison scope suppresses the arithmetic while retaining both observations. The exported JSON includes the reading guide, the relevant input changes and the signed differences.

- **Are the units going to the right items?** Save a draft. Switch the ordering rule and keep the review week and allowance fixed. Check unspent units first, then use the ledger to find shortages that remain despite excess stock elsewhere.
- **Where did the cost difference come from?** Compare two completed runs over the same number of weeks. Check the cost of holding stock and the penalty for unmet demand separately. Recorded sales serve as the demand proxy.
- **Did the delivery change or the promise?** Reveal a cohort and save it. Change only the allowed days and reveal again. The same orders arrived on the same dates. The rate changes because the promise moved.

## What do you miss when stock runs out?

When empty shelves hide demand, a historical floor adds 10,241 fills but also 17,399 purchases. Require identical purchases and the same correction loses 781 fills.

[Open the comparison](https://retail-replenishment.limingrui2.chatgpt.site/?study=shared-cap) · [Data and method](validation/README.md) · [Recomputed results](validation/results.json) · [Olist design and licence](validation/OLIST.md)

## Does correcting for stockouts help at the same quantity?

With identical order schedules, the floor lost 6,237 fills in 2009–10 and 781 in 2010–11 at the base quantity. It won only one of six comparisons. Its 10,241 extra fills in the later capped run came with larger orders.

Select intermittent products using each year's first 24 weeks. Compare recent fills with a historical floor when shelves empty. Hold opening inventory, lead time, order quantities and the proportional allocation rule fixed for eight reviews. Each percentage scales that year's training average.

Both periods come from one retailer. Sales proxy demand. Inventory and missed units are simulated. The final order arrives after evaluation and cannot improve fills.

[Compare the results](https://retail-replenishment.limingrui2.chatgpt.site/?replica=0.0) · [Reproduce the check](validation/replication/README.md) · [Aggregate results](validation/replication/results.json)

## Does the sales floor help when zero stock is recorded?

Across 40 stores, the fractional sales floor covered 14 more recorded units at the fixed budget and 14 fewer when orders were capped at observed need. The rounded rule gained two at the fixed budget and tied under the cap.

Track 2,280 intermittent store–item pairs. At each review, compare observed sales with a historical floor applied only at recorded zero stock. Ration identical quantities by need. Check coverage of the next 14 days of gross sales above starting inventory.

Recorded sales can miss unmet demand. These independent order simulations start from observed inventory. They do not estimate actual sales recovered by a policy.

[Explore all 5 comparisons](https://retail-replenishment.limingrui2.chatgpt.site/?test=0.0) · [Run the experiment](validation/extension/README.md) · [Inspect the results](validation/extension/results.json)

Run `python3 product/validation/extension/views.py --check` from the repository root with Python 3.11+ to compare every chart with the checked results. Omit `--check` to rebuild the views.

## Checking the published response

Run `npm run verify:live` in this directory. The browser report records both the source SHA-256 and the SHA-256 received over HTTPS for every file. Local checks always require exact bytes. The hosting service can add a script immediately before the final closing body tag of a live HTML page. The checker verifies both surrounding byte ranges and pins the 1,114-byte script template, allowing only its request identifier and timestamp to vary. A changed template, a shifted insertion or any other difference fails verification.
