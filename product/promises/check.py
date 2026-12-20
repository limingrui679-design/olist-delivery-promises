"""Choose extension and shortening limits before seeing the two evaluation windows."""

import csv
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = "a33486586867ce64435de9f09b04da703ab6bfd59e64081b6199eb47362629d2"
START = date(2017, 1, 1)
JAN = date(2018, 1, 1)
MAR = date(2018, 3, 1)
APR = date(2018, 4, 1)
JUL = date(2018, 7, 1)
SEP = date(2018, 9, 1)
RULES = [(e, s) for e in range(4) for s in (*range(8), None)]


def read():
    raw = (ROOT / "data/orders.csv.gz").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Source changed")
    for r in csv.DictReader(gzip.decompress(raw).decode().splitlines()):
        day = date.fromisoformat(r["purchase"])
        delivery = date.fromisoformat(r["delivered"]) if r["delivered"] else None
        if delivery and delivery < day:
            delivery = None
        days = (date.fromisoformat(r["promised"]) - day).days if r["promised"] else -1
        yield day, r["destination"], days, delivery, r["status"] == "delivered"


def fit(rows, cutoff):
    # The fit uses dates known by the simulated cutoff, without final status.
    table = defaultdict(Counter)
    all_times = Counter()
    for day, state, _, received, _ in rows:
        if (
            day >= START
            and (cutoff - day).days >= 60
            and received
            and received < cutoff
        ):
            n = (received - day).days
            table[state][n] += 1
            all_times[n] += 1
    national = {}
    for state in table:
        others = all_times - table[state]
        rank = (19 * sum(others.values()) + 19) // 20
        seen = 0
        for t in sorted(others):
            seen += others[t]
            if seen >= rank:
                national[state] = t
                break
    if len(national) != 27:
        raise ValueError("Missing destination holdout")
    return national


def cohorts(rows):
    blocks = [defaultdict(Counter) for _ in range(3)]
    for d, state, q, delivered, ok in rows:
        if q < 0:
            continue
        if JAN <= d < MAR:
            group = 0
            seen = delivered and delivered < APR
        elif APR <= d < SEP:
            group = 1 if d < JUL else 2
            seen = delivered and ok
        else:
            continue
        receipt = (delivered - d).days if seen else None
        blocks[group][state][q, receipt] += 1
    return blocks


def score(entries, p95, e, s):
    count = good = bad = add = cut = extension = shortening = 0
    for (old, receipt), n in entries.items():
        new = min(old + e, max(0 if s is None else old - s, p95))
        count += n
        extension += max(new - old, 0) * n
        shortening += max(old - new, 0) * n
        if receipt is None:
            add += n * (new > old)
            cut += n * (new < old)
        else:
            good += n * (old < receipt <= new)
            bad += n * (new < receipt <= old)
    return [count, good, bad, add, cut, extension, shortening]


def stats(cells):
    n = sum(x[0] for x in cells)
    if n <= 0 or len(cells) != 27:
        raise ValueError("Incomplete cohort")
    changes = [r[1] - r[2] - r[4] for r in cells]
    orders = Fraction(sum(changes), n)
    equal = sum(Fraction(v, r[0]) for v, r in zip(changes, cells, strict=True)) / len(
        cells
    )
    return [
        orders,
        equal,
        sum(r[5] - r[6] for r in cells),
        sum(r[5] + r[6] for r in cells),
        n,
    ]


def pick(scores, twice, dual):
    feasible = [j for j, row in enumerate(scores) if row[2] * 2 <= twice * row[4]]

    def key(j):
        lower, states, _, gross, _ = scores[j]
        return (min(lower, states) if dual else lower, -gross, -j)

    return max(feasible, key=key)


def endpoints(values, jumps):
    """Each order can gain at most one marginal unit from a high allowance."""
    n = len(values)
    if not 0 <= jumps <= n or min(values) < 0 or max(values) > 1:
        raise ValueError("Expected binary increment and feasible high-slot count")
    m = sum(values)
    return max(m + jumps - n, 0), min(m, jumps)


def guarded(rows, states, final, twice, rule):
    """Accrue a per-destination allowance with exact bounds for unknown day order."""
    if rule[1] != 0:
        raise ValueError("A shortening rule needs a separate spending account")
    buckets = defaultdict(list)
    for d, state, old, delivered, ok in rows:
        if APR <= d < SEP and old >= 0:
            want = min(max(0, final[state] - old), rule[0])
            late = (delivered - d).days - old if ok and delivered else None
            buckets[d, state].append((want, late))
    seen = Counter()
    out = [[[0] * 6 for _ in states] for _ in range(2)]
    for (d, state), jobs in sorted(buckets.items()):
        n = len(jobs)
        i = seen[state]
        base = twice // 2
        high = ((i + n) * twice) // 2 - i * twice // 2 - base * n
        seen[state] += n

        def value(want, late, cap):
            x = min(want, cap)
            certain = int(late is not None and 0 < late <= x)
            return (x, certain, certain + int(late is None and x > 0))

        low = [value(*job, base) for job in jobs]
        upper = [value(*job, base + 1) for job in jobs]
        target = out[int(d >= JUL)][states.index(state)]
        target[0] += n
        target[1] += high
        for axis in (0, 1, 2):
            a = sum(row[axis] for row in low)
            lo, hi = endpoints(
                [b[axis] - z[axis] for z, b in zip(low, upper, strict=True)], high
            )
            if axis == 0:
                target[2] += a + lo
                target[3] += a + hi
            elif axis == 1:
                target[4] += a + lo
            else:
                target[5] += a + hi
    for i, state in enumerate(states):
        if sum(part[i][3] for part in out) > twice * seen[state] // 2:
            raise ValueError("Per-state rollout budget exceeded")
    return out


def build():
    rows = list(read())
    calibration = fit(rows, JAN)
    selected, first, second = cohorts(rows)
    states = sorted(calibration)

    def matrix(part, fit):
        return [
            [score(part[state], fit[state], e, s) for state in states] for e, s in RULES
        ]

    train = matrix(selected, calibration)
    summary = [stats(cells) for cells in train]
    winners = [[pick(summary, b, dual) for b in range(7)] for dual in (False, True)]
    # At April 1 freeze both the adjustment rule and each destination's new fit.
    final = fit(rows, APR)
    windows = [matrix(block, final) for block in (first, second)]
    with (ROOT / "comparisons/cold-start.csv").open(encoding="utf-8") as stream:
        for r in csv.DictReader(stream):
            if (
                r["method"] not in ("symmetric", "national")
                or r["destination"] == "ALL"
            ):
                continue
            j = RULES.index((3, 3 if r["method"] == "symmetric" else None))
            window = windows[int(r["period"] == "replication")]
            check = window[j][states.index(r["destination"])]
            if check[:5] != [
                int(r[k])
                for k in (
                    "orders",
                    "gains",
                    "losses",
                    "unknown_longer",
                    "unknown_shorter",
                )
            ]:
                raise ValueError("Different benchmark counts")
            if (
                abs((check[5] - check[6]) / check[0] - float(r["mean_day_change"]))
                > 0.000001
            ):
                raise ValueError("Day difference")
    guard = [
        guarded(rows, states, final, b, RULES[j]) for b, j in enumerate(winners[1])
    ]
    return {
        "guard": guard,
        "states": states,
        "rules": RULES,
        "plan": winners,
        "panel": [train, *windows],
        "fits": [[f[s] for s in states] for f in (calibration, final)],
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    body = build()
    payload = (
        "export const measurements = "
        + json.dumps(body, separators=(",", ":"), sort_keys=True)
        + ";\n"
    )
    target = HERE.parent / "public" / "promises-data.js"
    if args.write:
        target.write_text(payload, encoding="utf-8")
    if target.read_text(encoding="utf-8") != payload:
        raise ValueError("Product replay changed")
    print("Rebuilt delivery budgets from three windows and 27 destination holdouts.")


if __name__ == "__main__":
    main()
