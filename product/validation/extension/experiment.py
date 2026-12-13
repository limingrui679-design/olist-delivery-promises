"""Isolate the historical demand floor using observed inventory records from 40 stores."""

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SHA = "b9fa618934afbd11039ddeabb9f721b19a3c876aec637df514791ef744550f35"


def require(flag, reason):
    if not flag:
        raise ValueError(reason)


def ration(weights, cap):
    """Hamilton allocation. The input order breaks equal fractional ties."""
    total = sum(weights)
    require(total > 0, "no need at this origin")
    orders = [cap * w // total for w in weights]
    rem = cap - sum(orders)
    rank = sorted(range(len(weights)), key=lambda j: -(cap * weights[j] % total))
    for j in rank[:rem]:
        orders[j] += 1
    require(
        sum(orders) == cap and all(w or not x for x, w in zip(orders, weights)),
        "unit accounting",
    )
    return orders


def compare(data, factor):
    periods = []
    per_store = Counter()
    for window in data["windows"]:
        rows = window["items"]
        require(len({r[1] for r in rows}) == len(rows), "duplicate identity")
        weights = [[], [], []]
        flags = 0
        for _, _, units, *more in rows:
            weeks = more[:4]
            mask, stock = more[4:6]
            flags += mask != 0
            for idx, floor in enumerate([0, 24 * ((units + 12) // 24), units]):
                signal = sum(
                    max(q * 24, floor) if mask & (1 << wk) else q * 24
                    for wk, q in enumerate(weeks)
                )
                weights[idx].append(max(0, signal - 24 * stock))
        cap = (sum(r[2] for r in rows) // 12) * factor // 100
        if factor == 0:
            cap = min(sum(weights[0]) // 24, sum(r[2] for r in rows) // 12)
        # Freeze all decisions before reading the next fourteen days of sales.
        plans = [ration(w, cap) for w in weights]
        fills = []
        differences = []
        for orders in plans:
            fills.append([min(n, max(0, r[-2] - r[-3])) for r, n in zip(rows, orders)])
        for i in (1, 2):
            delta = [y - x for x, y in zip(fills[0], fills[i])]
            moved = sum(abs(j - k) for j, k in zip(plans[0], plans[i])) // 2
            require(
                sum(delta) == sum(fills[i]) - sum(fills[0])
                and abs(sum(delta)) <= moved,
                "effect bound",
            )
            differences.append(
                {
                    "moved": moved,
                    "net": sum(delta),
                    "up": sum(max(0, x) for x in delta),
                    "down": sum(max(0, -x) for x in delta),
                    "available_net": sum(x for r, x in zip(rows, delta) if r[-1]),
                }
            )
            if i == 1:
                for r, x in zip(rows, delta):
                    per_store[r[0]] += x
        periods.append(
            {
                "start": window["start"],
                "n": len(rows),
                "zeros": flags,
                "units": cap,
                "eligible_future": sum(max(0, r[-2] - r[-3]) for r in rows),
                "fills": list(map(sum, fills)),
                "contrasts": differences,
            }
        )
    bounds = []
    for i in (0, 1):
        diffs = np.array([p["contrasts"][i]["net"] for p in periods])
        rng = np.random.default_rng(147)
        n = len(periods)
        start = rng.integers(0, n, (10000, (n + 1) // 2))
        ids = ((start[:, :, None] + [0, 1]) % n).reshape(len(start), -1)[:, :n]
        draws = diffs[ids].sum(1)
        bounds.append(np.quantile(draws, [0.025, 0.975]).round(2).tolist())
    total = np.sum([r["fills"] for r in periods], axis=0).tolist()
    require(sum(per_store.values()) == total[1] - total[0], "store totals")
    return {
        "units": sum(r["units"] for r in periods),
        "fills": total,
        "moved": [sum(r["contrasts"][i]["moved"] for r in periods) for i in (0, 1)],
        "deltas": [n - total[0] for n in total[1:]],
        "intervals": bounds,
        "store_signs": [
            sum(x > 0 for x in per_store.values()),
            sum(x < 0 for x in per_store.values()),
            list(per_store.values()).count(0),
        ],
        "by_review": periods,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--check", action="store_true")
    p.add_argument("--cache", type=Path)
    a = p.parse_args()
    source = gzip.decompress((HERE / "windows.json.gz").read_bytes())
    require(hashlib.sha256(source).hexdigest() == SHA, "window digest mismatch")
    data = json.loads(source)
    if a.cache:
        from prepare import prepare

        require(prepare(a.cache) == data, "mismatched original source files")
    d = {str(f): compare(data, f) for f in (75, 100, 125)}
    rows = []
    for size, v in d.items():
        for j, name in enumerate(["Rounded", "Fractional"]):
            rows.append(
                [
                    f"{name} · {size}%",
                    v["deltas"][j],
                    f"{v['units']:,} units ordered per rule across 11 reviews. {v['moved'][j]:,} shifted.",
                    v["intervals"][j],
                ]
            )
    limited = compare(data, 0)
    for j, name in enumerate(["Rounded", "Fractional"]):
        rows.append(
            [
                f"{name} · cap",
                limited["deltas"][j],
                f"{limited['units']:,} units per rule. Capped at unadjusted need.",
                limited["intervals"][j],
            ]
        )
    base = d["100"]
    periods = base["by_review"]
    pop = sum(r["n"] for r in periods)
    flag = sum(r["zeros"] for r in periods)
    report = {
        "title": "Does the sales floor help when zero stock is recorded?",
        "answer": "Across 40 stores, the fractional sales floor covered 14 more recorded units at the fixed budget and 14 fewer when orders were capped at observed need. The rounded rule gained two at the fixed budget and tied under the cap.",
        "metric": "Extra units of recorded sales covered vs. sales alone",
        "unit": "",
        "digits": 0,
        "rows": rows,
        "method": "Track 2,280 intermittent store–item pairs. At each review, compare observed sales with a historical floor applied only at recorded zero stock. Ration identical quantities by need. Check coverage of the next 14 days of gross sales above starting inventory.",
        "boundary": "Recorded sales can miss unmet demand. These independent order simulations start from observed inventory. They do not estimate actual sales recovered by a policy.",
        "source": "Smith (2026) · Retail Transactions and Stocks Data · CC BY 4.0",
        "sourceUrl": "https://data.mendeley.com/datasets/27x8mjm8k4/1",
        "details": {
            "windows": pop,
            "zero_windows": flag,
            "source": {k: v for k, v in data.items() if k != "windows"},
            "plans": d,
            "limit_to_signal": limited,
        },
    }
    f = HERE / "results.json"
    if a.check:
        require(json.loads(f.read_text()) == report, "mismatched results")
    else:
        f.write_text(
            json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        )
    print(pop, flag, base["fills"], base["store_signs"], rows)


if __name__ == "__main__":
    main()
