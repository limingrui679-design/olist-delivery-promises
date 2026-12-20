# The same national fallback can help orders and hurt destinations

If a destination has no local receipt history, the route model falls back to a national 95th percentile. Refit it 27 times, leaving one destination out on each pass. For July–August, that fallback improved verified outcomes by 263 orders. Even the most favorable completion of missing receipts left the **equally weighted** state change negative. A three-day limit on shortening reversed the direction of that state average.

| Period | Policy | Net verified switches | All orders, pp | Equal states, pp | Mean quote change |
| --- | --- | ---: | ---: | ---: | ---: |
| Apr–Jun | With local history | +93 | −0.06 to 1.55 | 1.07 to 2.78 | −1.34 days |
| Apr–Jun | National fallback | +53 | −0.10 to 1.54 | −4.70 to −3.12 | −0.12 days |
| Apr–Jun | Symmetric cap | +188 | 0.58 to 2.22 | −0.29 to 1.29 | +1.30 days |
| Apr–Jun | Quoted-duration correction | +152 | 0.58 to 2.04 | 0.62 to 2.23 | +1.83 days |
| Jul–Aug | With local history | +237 | 1.53 to 3.81 | 0.67 to 2.39 | +1.71 days |
| Jul–Aug | National fallback | +263 | 1.88 to 4.18 | −2.23 to −0.51 | +1.97 days |
| Jul–Aug | Symmetric cap | +274 | 1.97 to 4.26 | 0.89 to 2.61 | +2.37 days |
| Jul–Aug | Quoted-duration correction | +217 | 1.61 to 3.39 | 0.06 to 1.33 | +1.87 days |

Every difference compares two deadlines on the same checkout. In the first window the simple guard removes 135 verified losses (171 to 36) and keeps all 224 gains. The trade-off is more promised time. Under symmetric limits, four destinations in that window still lose even under favorable receipt assignments.

## How to read the evidence

* The April 1 fit uses purchases at least 60 days old with a valid delivery before the cutoff. Both windows use the same freeze. Each cold fit removes every row **to** the target destination. A merchant in that state can still ship elsewhere. This is a destination holdout within Olist. The recorded checkout promise remains available and may itself embed local knowledge.
* The national fallback caps extensions at three days. The symmetric sensitivity also limits a reduction to three days. A separate estimator groups existing promises by whole seven-day bands starting at zero. It pools transit minus quoted days in each band with 100 units of prior mass distributed as in the other destinations. Add its discrete 95th percentile to the existing quote, clip at zero and apply the same extension cap. The guard is a follow-up sensitivity analysis. All four methods remain visible.
* The ranges concern the 633 missing or invalid receipts. An unknown outcome can only improve under a longer quote, or worsen under a shorter one. Compute the paired endpoints within each state before averaging. They measure missing-outcome uncertainty only. Equal state weights give small samples considerable leverage. Roraima contributes five orders in the second window. Restricting the national fallback comparison to states with at least 100 orders changes the mean upper endpoint from −0.51 to **+2.86 pp** across 13 states. Check denominators before generalizing. A revised quote could also affect purchase decisions.

[All state counts](cold-start.csv) · [Weight and minimum-size sensitivity](cold-weights.csv) · [Calculation](cold_start.py) · [Olist source and CC BY-NC-SA terms](../data/README.md)

```sh
python -m pip install -r comparisons/requirements.txt
python -m unittest tests.test_cold_start
python -m comparisons.cold_start
```
