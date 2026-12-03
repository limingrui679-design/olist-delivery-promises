"""Sharp paired bounds for the on-time rate difference with unverified receipt dates."""

import argparse
import csv
import sys

import numpy as np

from promise.policies import QUANTILES, RoutePolicy, training
from tools.study import PERIODS, orders


def bounds(old, new, signed, known, *, fixed_failures=None):
    old, new, signed, known = map(np.asarray, (old, new, signed, known))
    if not (old.shape == new.shape == signed.shape == known.shape and old.ndim == 1):
        raise ValueError("expected aligned order-level inputs")
    if not len(old) or not np.isfinite(old).all() or not np.isfinite(new).all():
        raise ValueError("finite promise required for each order")
    if known.dtype != np.bool_:
        raise ValueError("expected a boolean verified-receipt mask")
    unknown = ~known
    if fixed_failures is not None:
        fixed = np.asarray(fixed_failures)
        if (
            fixed.dtype != np.bool_
            or fixed.shape != known.shape
            or np.any(fixed & known)
        ):
            raise ValueError("fixed failures must be a disjoint boolean mask")
        unknown &= ~fixed
    if np.any(old < 0) or np.any(new < 0) or not np.isfinite(signed[known]).all():
        raise ValueError("invalid deadline or validated receipt")
    improved = int(np.count_nonzero(known & (signed > old) & (signed <= new)))
    lost = int(np.count_nonzero(known & (signed <= old) & (signed > new)))
    longer = int(np.count_nonzero(unknown & (new > old)))
    shorter = int(np.count_nonzero(unknown & (new < old)))
    equal = int(np.count_nonzero(unknown & (new == old)))
    # An order with a longer quote can only gain; a shorter quote can only lose.
    low = (improved - lost - shorter) / len(old)
    high = (improved - lost + longer) / len(old)
    return improved, lost, longer, shorter, equal, low, high


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--terminal-failures",
        action="store_true",
        help="Count canceled and unavailable orders as late for both policies",
    )
    terminal_failures = parser.parse_args().terminal_failures
    data = orders()
    frozen = RoutePolicy.fit(training(data, "2018-04-01"))
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        (
            "period",
            "route_quantile",
            "orders",
            "without_comparable_quote",
            "verified_receipts",
            *(("fixed_terminal_failures",) if terminal_failures else ()),
            "known_gains",
            "known_losses",
            "unknown_longer",
            "unknown_shorter",
            "unknown_equal",
            "lower_delta_pp",
            "upper_delta_pp",
        )
    )
    for period in ("test", "replication"):
        start, end = PERIODS[period]
        cohort = data.loc[(data.purchase >= start) & (data.purchase < end)]
        keep = cohort.original.notna() & cohort.original.ge(0)
        frame = cohort[keep]
        predictions = frozen.predict(frame)["route"]
        fixed = (
            frame.status.isin(["canceled", "unavailable"])
            if terminal_failures
            else None
        )
        for index, quantile in enumerate(QUANTILES):
            values = bounds(
                frame.original,
                predictions[:, index],
                frame.transit,
                frame.valid,
                fixed_failures=fixed,
            )
            out.writerow(
                (
                    period,
                    quantile,
                    len(frame),
                    len(cohort) - len(frame),
                    int(frame.valid.sum()),
                    *((int(fixed.sum()),) if terminal_failures else ()),
                    *values[:-2],
                    f"{100 * values[-2]:.4f}",
                    f"{100 * values[-1]:.4f}",
                )
            )


if __name__ == "__main__":
    main()
