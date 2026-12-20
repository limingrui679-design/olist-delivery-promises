"""State-held-out delivery quotes with a frozen, pre-checkout adjustment."""

import csv
import io
from pathlib import Path

import numpy as np

from promise.policies import QUANTILES, RoutePolicy, training
from tools.study import PERIODS, orders

from .quote_budget import capped_quotes
from .receipt_bounds import bounds

CUTOFF = "2018-04-01"
LEVEL = 0.95
PRIOR = 100
CAP = 3
FIELDS = ["origin", "destination", "original"]


def correction(history, original):
    """Pool sparse weekly quote bands toward other states' residual distribution."""
    df = history[history.original >= 0]
    if df.empty:
        raise ValueError("no mature source quotes")
    residuals = (df.transit - df.original).to_numpy(dtype=int)
    unique, counts = np.unique(residuals, return_counts=True)
    prior = PRIOR * counts.cumsum() / len(df)
    extra = np.empty_like(original)
    for band in np.unique(original // 7):
        sample = np.sort(residuals[(df.original // 7).to_numpy() == band])
        cumulative = np.searchsorted(sample, unique, side="right") + prior
        pos = np.searchsorted(cumulative, LEVEL * (len(sample) + PRIOR), side="left")
        extra[original // 7 == band] = unique[pos]
    return np.clip(original + extra, 0, original + CAP)


def cold_quotes(history, checkout, target):
    """Refit without receipts to this destination. Checkout contains no outcomes."""
    if checkout.empty or not checkout.destination.eq(target).all():
        raise ValueError("one held-out state required")
    source = history[history.destination != target]
    cold = RoutePolicy.fit(source)
    if target in cold.regions:
        raise ValueError("held-out state leaked into fit")
    old = checkout.original.to_numpy(dtype=int)
    national = cold.predict(checkout)["route"][:, QUANTILES.index(LEVEL)]
    if not np.all(national == cold.national[QUANTILES.index(LEVEL)]):
        raise ValueError("unexpected route lookup")
    return capped_quotes(old, national, CAP), correction(source, old)


def evaluate(df):
    past = training(df, CUTOFF)
    warm = RoutePolicy.fit(past)
    last = PERIODS["replication"][1]
    scored = df[
        (df.purchase >= CUTOFF) & (df.purchase < last) & df.original.ge(0)
    ].copy()
    if scored.destination.isna().any() or not scored.index.is_unique:
        raise ValueError("every checkout needs a state and unique position")
    quotes = scored[FIELDS].copy()
    scored["local"] = capped_quotes(
        quotes.original.to_numpy(),
        warm.predict(quotes)["route"][:, QUANTILES.index(LEVEL)],
        CAP,
    )
    for state, part in quotes.groupby("destination", observed=True):
        national, residual = cold_quotes(past, part, state)
        scored.loc[part.index, "national"] = national
        scored.loc[part.index, "residual"] = residual
    if scored[["national", "residual"]].isna().any().any():
        raise ValueError("missing cold predictions")
    # Sensitivity: bound shortening as well as extensions for unknown destinations.
    scored["symmetric"] = np.maximum(scored.national, scored.original - CAP)
    return scored


def score(part, method):
    old = part.original.to_numpy()
    new = part[method].to_numpy(dtype=int)
    if np.any(new < 0) or np.any(new > old + CAP):
        raise ValueError("invalid quote")
    n = len(part)
    up, down, longer, shorter, same, lo, hi = bounds(
        old, new, part.transit.to_numpy(), part.valid.to_numpy()
    )
    return {
        "orders": n,
        "receipts": int(part.valid.sum()),
        "gains": up,
        "losses": down,
        "unknown_longer": longer,
        "unknown_shorter": shorter,
        "unknown_equal": same,
        "low_pp": 100 * lo,
        "high_pp": 100 * hi,
        "mean_day_change": float((new - old).mean()),
    }


def records(scored):
    for period in ("test", "replication"):
        start, end = PERIODS[period]
        group = scored[(scored.purchase >= start) & (scored.purchase < end)]
        for state, part in [
            ("ALL", group),
            *group.groupby("destination", observed=True),
        ]:
            for method in ("local", "national", "symmetric", "residual"):
                yield dict(
                    period=period,
                    destination=state,
                    method=method,
                    **score(part, method),
                )


def weighting(rows):
    for period in ("test", "replication"):
        for method in ("local", "national", "symmetric", "residual"):
            cells = [r for r in rows if r["method"] == method and r["period"] == period]
            [total] = [r for r in cells if r["destination"] == "ALL"]
            states = [r for r in cells if r["destination"] != "ALL"]
            for field in (
                "orders",
                "receipts",
                "gains",
                "losses",
                "unknown_longer",
                "unknown_shorter",
                "unknown_equal",
            ):
                if sum(r[field] for r in states) != total[field]:
                    raise ValueError("inconsistent state totals")
            for minimum in (1, 100):
                selected = [r for r in states if r["orders"] >= minimum]
                weights = [r["orders"] for r in selected]
                record = {
                    "period": period,
                    "method": method,
                    "minimum_orders": minimum,
                    "states": len(selected),
                    "orders": sum(weights),
                    "strict_gain": sum(r["low_pp"] > 0 for r in selected),
                    "strict_loss": sum(r["high_pp"] < 0 for r in selected),
                }
                for field in ("low_pp", "high_pp", "mean_day_change"):
                    x = [r[field] for r in selected]
                    record["equal_" + field] = float(np.mean(x))
                    record["volume_" + field] = float(np.average(x, weights=weights))
                    if minimum == 1 and not np.isclose(
                        total[field], record["volume_" + field]
                    ):
                        raise ValueError("inconsistent weights")
                yield record


def table(rows):
    stream = io.StringIO()
    for i, row in enumerate(rows):
        if i == 0:
            writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
            writer.writeheader()
        writer.writerow(
            {k: f"{v:.6f}" if isinstance(v, float) else v for k, v in row.items()}
        )
    return stream.getvalue()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    write = parser.parse_args().write
    rows = list(records(evaluate(orders())))
    for name, data in (("cold-start.csv", rows), ("cold-weights.csv", weighting(rows))):
        target = Path(__file__).with_name(name)
        text = table(data)
        if write:
            target.write_text(text)
        if target.read_text() != text:
            raise ValueError("state rollup changed")
    print("Rebuilt checkouts and both weighting schemes for both periods.")
