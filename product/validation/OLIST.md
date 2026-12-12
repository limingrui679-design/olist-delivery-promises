# How should a scarce allowance of extra delivery days be distributed?

In April–June, two approaches spend exactly 9,165 extra quoted days. The optimizer gains an expected 70.00 on-time classifications among verified receipts, compared with 74.70 under spreading. In July–August, both spend 6,388 days and the optimizer gains 124.15 versus 70.01. Unknown receipts leave the optimizer-minus-spread contrast between −0.537 and +0.287 percentage points across all earlier orders, and −0.370 to +0.933 later. Neither all-order ranking is determined.

## Design and scope

Use the standard library. The archived [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), version 2, is supplied by Olist. The source repository reduces orders to dates, states and status. Adapted data-derived results are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). This exercise uses no UK retail records.

Freeze empirical transit distributions on April 1, 2018, using 50,466 deliveries since January 2017 whose order was at least 60 days old and whose receipt predated the freeze. Smooth each destination CDF with 100 national observations and each origin-destination CDF with 50 destination observations. The model assumes known seller state and the historical promise at checkout. For each comparable order permit only extensions up to the smaller of three days and the positive gap to the route's 95th percentile. Shortening is prohibited. Use the whole purchase date's batch, so this is retrospective planning.

Each date has at most one extra quoted day per two orders, rounded down, capped at total eligible extension. An integer multiple-choice knapsack maximizes the fitted gain in on-time probability, rounded to millionths, and checks the objective and budget. A matched comparator gives every eligible order one day before giving anyone a second, with uniform random allocation at the last partial pass. Reassignments only affect deadlines. The exercise holds deliveries fixed and omits customer reactions.

All orders sharing an origin, destination, purchase date and original quote are interchangeable. Integrating over within-group permutations avoids using outcomes or file order for ties and produces fractional expected counts. For each missing receipt compare both extension-tail probabilities at delays of one, two and three days, plus zero difference for other outcomes. Summing minima and maxima over orders gives paired identification bounds. These bounds do not quantify sampling error.

## Reproduction

Use a local checkout of [limingrui679-design/olist-delivery-promises at 88d89848](https://github.com/limingrui679-design/olist-delivery-promises/tree/88d89848774c09171cf06a2cc5e1c4570c0811bc) as the input directory. From this study's directory, run the following commands with Python 3.9 or later.

```sh
python3 olist.py /path/to/olist-delivery-promises --write
python3 olist.py /path/to/olist-delivery-promises
```

The first command regenerates `olist_results.json` alongside the script. The second checks the calculations against the saved results without writing. The script pins every input with SHA-256. The checkout may be newer if its input bytes match.
