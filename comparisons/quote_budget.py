"""How much measured reliability survives a per-order limit on quote extensions?"""

import csv
import sys

import numpy as np

from comparisons.receipt_bounds import bounds
from promise.policies import QUANTILES, RoutePolicy, training
from tools.study import PERIODS, orders


def capped_quotes(original, route, cap):
    if cap is None:
        return route.copy()
    if cap < 0:
        raise ValueError("extension must be nonnegative")
    return np.minimum(route, original + cap)


def experiment():
    frame = orders()
    model = RoutePolicy.fit(training(frame, "2018-04-01"))
    for period in ("test", "replication"):
        start, end = PERIODS[period]
        part = frame[
            (frame.purchase >= start) & (frame.purchase < end) & frame.original.ge(0)
        ]
        old = part.original.to_numpy()
        actual = part.transit.to_numpy()
        seen = part.valid.to_numpy()
        pred = model.predict(part)["route"]
        for q in (0.95, 0.975):
            route = pred[:, QUANTILES.index(q)]
            for cap in (0, 1, 2, 3, 5, 7, None):
                quote = capped_quotes(old, route, cap)
                gains, losses, _, _, _, low, high = bounds(old, quote, actual, seen)
                change = quote - old
                yield dict(
                    period=period,
                    quantile=q,
                    allowance="open" if cap is None else cap,
                    orders=len(old),
                    verified=int(seen.sum()),
                    held_to_cap=int(sum(quote < route)),
                    average_quote=f"{quote.mean():.5f}",
                    change_days=f"{change.mean():.5f}",
                    added_days_per_order=f"{np.maximum(change, 0).mean():.5f}",
                    known_gains=gains,
                    known_losses=losses,
                    observed_on_time=f"{100 * (actual[seen] <= quote[seen]).mean():.5f}",
                    historical_on_time=f"{100 * (actual[seen] <= old[seen]).mean():.5f}",
                    low_pp=f"{100 * low:.5f}",
                    high_pp=f"{100 * high:.5f}",
                )


if __name__ == "__main__":
    rows = list(experiment())
    csv_out = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
    csv_out.writeheader()
    csv_out.writerows(rows)
