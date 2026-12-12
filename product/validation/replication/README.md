# How much of the apparent gain came from buying more?

Under a per-review cap, replacing low observed sales with a historical floor after stock ran out gained **10,241** simulated fills in 2010–11. It also purchased 17,399 extra units. Crossing the two purchase calendars with both allocation signals changed the interpretation.

| Replay year | Units ordered on each review | Sales signal | Floor signal | Difference |
| --- | ---: | ---: | ---: | ---: |
| 2009–10 | 21,753 | 164,375 | 158,138 | −6,237 |
| 2010–11 | 12,252 | 98,334 | 97,553 | −781 |

The earlier panel adds 1,394 intermittent products from the preceding 52 weeks. It has no calendar overlap with the 1,084-product reference period. The same retailer can sell the same item in both years. In the earlier base case **288 items gained and 269 lost**. Total fills still fell by 6,237 because the losses were larger. The floor gained 547 fills in the later 125% case, the only win among six equal-quantity comparisons.

## Separate volume from allocation

Each year starts on the first complete Monday in December. Select items selling in 4–12 of weeks 1–24. Use those weeks for a fixed item mean, rounded to the nearest unit, and a portfolio-wide two-week quantity, rounded down. Reviews 1–6 use logged sales for a common warm-up. Reviews 7–14 cover weeks 37–52. Orders arrive two weeks later. Opening stocks and inbound shipments match. The last order remains outstanding after evaluation.

Each review allocates a specified total proportionally to positive needs using integer largest remainders with SKU order breaking ties. Need is the latest four weeks of the signal minus available inventory, floored at zero. Sales uses simulated fulfillment. Floor sets that observation to at least the item's initial mean whenever ending stock is zero. The matched comparisons force each review to purchase 75%, 100% or 125% of the initial two-week quantity, rounded down. The rule can assign more than current need. The code reconciles all supply and demand at item level.

A second diagnostic lets each policy order up to the initial two-week limit. Record sales policy A's eight quantities and floor policy B's eight quantities. Replay the same allocation formula with both schedules held fixed.

| 2010–11 calendar | Sales signal | Floor signal | Signal effect |
| --- | ---: | ---: | ---: |
| A | 83,911 | 83,303 | −608 |
| B | 95,019 | 94,152 | −867 |

Averaging the two signal effects gives −737.5 fills. Averaging the two changes down columns gives +10,978.5 from quantity and timing. Their sum recovers +10,241. The corresponding 2009–10 split was −5,577 plus 18,993. This symmetric decomposition describes realized policy paths. Only the fixed-percentage experiments set quantities in advance. Recorded sales proxy requests, so neither missing demand nor actual warehouse shortages are observed.

## Reproduce

Run from this directory. [paired.csv](paired.csv) records each item's base-case fills, first week with **unmet units** (blank if none), and the four crossed outcomes. [results.json](results.json) includes both order calendars. Python 3.9+ suffices for the comparison.

```sh
python3 -B experiment.py --root /path/to/retail-replenishment-lab --check
```

To rebuild the compact [earlier panel](earlier.csv) from the public archive, install openpyxl and run

```sh
curl -fLsS 'https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip' -o online-retail-ii.zip
python3 -B history.py --root /path/to/retail-replenishment-lab --archive online-retail-ii.zip --check
```

Both scripts pin inputs by SHA-256. Omit `--check` to regenerate each output. Daqing Chen's [Online Retail II](https://doi.org/10.24432/C5CG6D) and [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adaptations use the repository's qualifying UK invoice rules, aggregate gross sales by stock code and week, retain zero-sales weeks and omit customer identifiers. The earlier panel uses 7 December 2009 through 5 December 2010 from the first worksheet. The reference panel starts 6 December 2010.
