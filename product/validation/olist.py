"""Reproduce from https://github.com/limingrui679-design/olist-delivery-promises/tree/88d89848774c09171cf06a2cc5e1c4570c0811bc."""

import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from fractions import Fraction
from functools import cache
from pathlib import Path

FILES = {
    "data/orders.csv.gz": "a33486586867ce64435de9f09b04da703ab6bfd59e64081b6199eb47362629d2",
}
HERE = Path(__file__).resolve().parent


def verify_inputs(root):
    for name, digest in FILES.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected file digest: {name}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path, nargs="?", default=Path.cwd())
    cli.add_argument(
        "--write", action="store_true", help="replace the output next to the script"
    )
    args = cli.parse_args()
    root = args.repo.resolve()
    verify_inputs(root)
    result = compute(root)
    out = HERE / "olist_results.json"
    if args.write:
        out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    elif not out.exists() or json.loads(out.read_text()) != result:
        raise ValueError(f"Results disagree with {out.name}")
    print(f"Verified {len(FILES)} inputs and {out.name}.")


def fit(rows):
    histories = defaultdict(Counter)
    cutoff = date(2018, 4, 1)
    for row in rows:
        t = date.fromisoformat(row["purchase"])
        if t.year < 2017 or (cutoff - t).days < 60 or not row["delivered"]:
            continue
        stop = date.fromisoformat(row["delivered"])
        if row["status"] != "delivered" or stop >= cutoff or stop < t:
            continue
        for group in ("all", row["destination"], (row["origin"], row["destination"])):
            histories[group][(stop - t).days] += 1
    counts = {k: sum(hist.values()) for k, hist in histories.items()}
    n = counts["all"]

    @cache
    def cdf(key, t):
        o, d, _ = key
        national = sum(v for u, v in histories["all"].items() if u <= t) / n
        regional = (
            sum(v for u, v in histories[d].items() if u <= t) + 100 * national
        ) / (counts.get(d, 0) + 100)
        return (
            sum(v for u, v in histories[o, d].items() if u <= t) + 50 * regional
        ) / (counts.get((o, d), 0) + 50)

    return cdf, n


def quote_options(key, cdf):
    original = key[2]
    p = cdf(key, original)
    gain = [0]
    for extension in range(1, 4):
        if cdf(key, original + extension - 1) >= 0.95:
            break
        gain.append(round(1e6 * (cdf(key, original + extension) - p)))
    return gain


def allocate(counts, forecasts):
    # Integer multiple-choice knapsack. Only observable group counts and forecasts enter.
    keys = [
        k for k in sorted(counts) if len(forecasts[k]) > 1 for _ in range(counts[k])
    ]
    cap = min(sum(counts.values()) // 2, sum(len(forecasts[k]) - 1 for k in keys))
    best = [0] + [-(10**15)] * cap
    choices = []
    for key in keys:
        option = forecasts[key]
        move, new = bytearray(cap + 1), best.copy()
        for step, improvement in enumerate(option[1:], 1):
            for budget in range(step, cap + 1):
                value = best[budget - step] + improvement
                if value > new[budget]:
                    move[budget] = step
                    new[budget] = value
        choices.append(move)
        best = new
    optimized = defaultdict(Counter)
    left = cap
    for key, move in zip(reversed(keys), reversed(choices)):
        step = move[left]
        optimized[key][step] += 1
        left -= step
    assert left == 0 and best[-1] >= 0
    # Spread the same budget one day at a time. Share the last partial pass uniformly.
    spread = defaultdict(Counter)
    left = cap
    for step in (1, 2, 3):
        eligible = [k for k in sorted(counts) if len(forecasts[k]) > step]
        n = sum(counts[k] for k in eligible)
        if not n:
            break
        fraction = Fraction(min(n, left), n)
        for k in eligible:
            spread[k][step] += fraction * counts[k]
            spread[k][step - 1] -= fraction * counts[k]
        left -= min(n, left)
    for assignment in (optimized, spread):
        for k in counts:
            assignment[k][0] += counts[k] - sum(assignment[k].values())
            assert min(assignment[k].values()) >= 0
        assert (
            sum(j * v for hist in assignment.values() for j, v in hist.items()) == cap
        )

    def objective(assignment):
        return sum(
            v * forecasts[k][j]
            for k, hist in assignment.items()
            for j, v in hist.items()
        )

    assert objective(optimized) == best[-1] >= objective(spread)
    return optimized, spread, cap


def evaluate(days, cdf):
    total = verified = budget = historical = 0
    gains, high = [0.0, 0.0], [0.0, 0.0]
    low_delta = high_delta = 0.0
    for _, records in sorted(days.items()):
        counts = Counter(k for k, _ in records)
        estimates = {k: quote_options(k, cdf) for k in counts}
        opt, spread, cap = allocate(counts, estimates)
        budget += cap
        # Integrate over permutations within indistinguishable purchase-time groups.
        tails = {
            k: [
                [
                    float(
                        sum(v for j, v in assignment[k].items() if j >= d) / counts[k]
                    )
                    for d in (1, 2, 3)
                ]
                for assignment in (opt, spread)
            ]
            for k in counts
        }
        for key, row in records:
            total += 1
            a, b = tails[key]
            seen = row["status"] == "delivered" and row["delivered"] >= row["purchase"]
            if seen:
                verified += 1
                late = (
                    date.fromisoformat(row["delivered"])
                    - date.fromisoformat(row["promised"])
                ).days
                historical += int(late <= 0)
                if 1 <= late <= 3:
                    gains[0] += a[late - 1]
                    gains[1] += b[late - 1]
            else:
                high[0] += a[0]
                high[1] += b[0]
                changes = [0.0] + [x - y for x, y in zip(a, b)]
                low_delta += min(changes)
                high_delta += max(changes)
    delta = gains[0] - gains[1]
    return {
        "orders": total,
        "verified": verified,
        "historical_on_time": historical,
        "extra_days": budget,
        "optimized_expected_gains": round(gains[0], 4),
        "spread_expected_gains": round(gains[1], 4),
        "verified_delta": round(delta, 4),
        "all_order_delta_bounds": [
            round(delta + low_delta, 4),
            round(delta + high_delta, 4),
        ],
        "all_order_delta_pp_bounds": [
            round(100 * (delta + d) / total, 5) for d in (low_delta, high_delta)
        ],
        "all_order_gains_upper": [round(x + y, 4) for x, y in zip(gains, high)],
    }


def compute(root):
    with gzip.open(root / "data/orders.csv.gz", "rt") as f:
        records = list(csv.DictReader(f))
    cdf, n = fit(records)
    results = {"training_orders": n}
    for period, start, end, expected in [
        ("apr_jun", "2018-04-01", "2018-07-01", (19979, 19643)),
        ("jul_aug", "2018-07-01", "2018-09-01", (12804, 12507)),
    ]:
        days = defaultdict(list)
        for row in records:
            t = row["purchase"]
            if not start <= t < end or row["promised"] < t:
                continue
            quote = (date.fromisoformat(row["promised"]) - date.fromisoformat(t)).days
            days[t].append(((row["origin"], row["destination"], quote), row))
        outcome = evaluate(days, cdf)
        assert (outcome["orders"], outcome["verified"]) == expected
        results[period] = outcome
    return results


if __name__ == "__main__":
    main()
