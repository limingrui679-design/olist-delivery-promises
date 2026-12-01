"""Test whether the frozen national rule agrees with scikit-learn quantile baselines."""

import numpy as np
from sklearn.dummy import DummyRegressor

from promise.policies import QUANTILES, RoutePolicy, training
from tools.study import orders


def measure():
    frame = orders()
    rows = []
    for cutoff in ("2018-01-01", "2018-04-01"):
        sample = training(frame, cutoff)
        policy = RoutePolicy.fit(sample)
        durations = sample.transit.to_numpy()
        for q, quoted in zip(QUANTILES, policy.national, strict=True):
            dummy = DummyRegressor(strategy="quantile", quantile=q).fit(
                np.zeros((len(sample), 1)), durations
            )
            reference = dummy.predict([[0]])[0]
            below = float(np.mean(durations < quoted))
            at_or_below = float(np.mean(durations <= quoted))
            if not below < q <= at_or_below:
                raise ValueError((cutoff, q, quoted, below, at_or_below))
            rows.append(
                [
                    cutoff,
                    len(sample),
                    q,
                    int(quoted),
                    round(reference, 4),
                    round(below, 6),
                    round(at_or_below, 6),
                ]
            )
    return [
        "as_of",
        "mature_training_orders",
        "quantile",
        "empirical_days",
        "sklearn_days",
        "fraction_below",
        "fraction_at_or_below",
    ], rows


if __name__ == "__main__":
    import csv
    import sys

    columns, records = measure()
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(columns)
    output.writerows(records)
