# Does correcting censored sales improve allocation?

With a 12,252-unit cap, recent fulfilled sales alone produce 83,911 fills. Replacing depleted weeks' sales with at least the training-period weekly mean raises fills to 94,152. The extra 10,241 fills come with 17,399 more units ordered. The corresponding 19:1 costs fall from 4,022,221 to 3,845,495 modeled units. Compared with the original logged-sales replay of 101,078 fills, both capped policies lose ground.

Using **exactly 98,016 purchases each** reverses the comparison. Distributing the entire allowance in proportion to positive needs yields 98,334 fills under recent sales and 97,553 under the floor. The latter loses 781 fills and costs 13,801 units more. The floor wins only three of nine equal-purchase scenarios. A higher order volume can explain part of its apparent benefit. This comparison changes each policy's rationing rule and does not isolate a causal mechanism.

## Design and scope

Use the standard library. [Daqing Chen, UCI Online Retail](https://doi.org/10.24432/C5BW33) is licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The tracked extract aggregates qualifying UK transactions by SKU and week. Select 1,084 items with sales in four to twelve of the first 24 weeks. Keep the original six warm-up reviews using publicly logged history. Then evaluate eight two-week reviews with a two-week lead time, common opening stocks and incoming purchase orders. The diagnostic using full prior weekly logs reproduces the repository's base case. Other policies switch to their own prior fulfilled units at handover.

For each SKU subtract available stock after receipts from the previous four weeks' observed units, clipping needs at zero. The floor policy raises an observed week's value to at least the rounded first-24-week mean only if inventory ended at zero, even if there were no recorded requests. The fixed comparator targets four weeks at the first-24-week average. Allocate by largest proportional remainder with sorted SKU ties. The ordinary case may leave capacity unused. The equal-purchase sensitivity scales all positive needs up or down to spend the entire cap, potentially exceeding estimated needs. Each run checks stock and pipeline conservation.

Recorded sales proxy weekly requests. Only the simulation generates censoring. True lost demand and historical inventory are unknown. The 25% and 50% stress cases increase each evaluated SKU-week's recorded units with nearest-integer rounding. Training, operating parameters and warm-up remain fixed. Cost adds 19 per unmet unit to the sum of review-end inventory. Pending orders enter the ledger, with no terminal salvage value or procurement price. These are deterministic scenarios on one historical panel.

The independent [Olist extension-budget comparison](OLIST.md) uses Brazilian marketplace orders and separate code. The two datasets are never joined.

## Reproduction

Use a local checkout of [limingrui679-design/retail-replenishment-lab at e1e681ae](https://github.com/limingrui679-design/retail-replenishment-lab/tree/e1e681ae41456d7664357c4b805173ae1ed84ae2) as the input directory. From this study's directory, run the following commands with Python 3.9 or later.

```sh
python3 run.py /path/to/retail-replenishment-lab --write
python3 run.py /path/to/retail-replenishment-lab
```

The first command regenerates `results.json` alongside the script. The second checks the calculations against the saved results without writing. The script pins every input with SHA-256. The checkout may be newer if its input bytes match.

### Inspect the published figures

[Open the interactive study](https://retail-replenishment.limingrui2.chatgpt.site/?study=shared-cap). The target control changes the decision threshold on a fixed comparison. The values in the table and downloaded chart use the same rows. From this directory, run `python3 figures.py --check` to compare computed results with the published panels. Run `node cover.mjs preview.png` with Chrome installed after installing the product’s pinned Playwright dependency to render the social preview. The readout uses the same numeric data as the study. The main experiment retains its own settings when the study closes.

For the separate Brazilian delivery comparison, see [Olist data, licence and reproduction](OLIST.md).
