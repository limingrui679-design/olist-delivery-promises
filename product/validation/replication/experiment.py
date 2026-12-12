"""Separate purchase-volume effects from the signal used to allocate purchases."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = "aab83e9fd7b06070e32d5f75373bd1bb9173b3941caf45fa7f322246b6fa0055"
CURRENT = "bf3fbc5d6330ebae5501ad6fd1041e9fba50a8a4dd29f693820a154a81de3643"


def panels(root):
    old = (HERE / "earlier.csv").read_bytes()
    new = gzip.decompress((root / "data/weekly.csv.gz").read_bytes())
    assert hashlib.sha256(old).hexdigest() == PRIOR and hashlib.sha256(new).hexdigest() == CURRENT
    prior = {k: list(map(int, row)) for k, *row in list(csv.reader(io.StringIO(old.decode())))[1:]}
    current = defaultdict(lambda: [0] * 52)
    for row in csv.DictReader(io.StringIO(new.decode())):
        day = (date.fromisoformat(row["week"]) - date(2010, 12, 6)).days
        assert 0 <= day < 364 and day % 7 == 0 and not current[row["sku"]][day // 7]
        current[row["sku"]][day // 7] = int(row["units"])
    for year, source, expected in ((2009, prior, 1394), (2010, current, 1084)):
        sample = {k: v for k, v in sorted(source.items()) if 4 <= sum(x > 0 for x in v[:24]) <= 12}
        assert len(sample) == expected and all(len(v) == 52 and min(v) >= 0 for v in sample.values())
        yield year, sample


def ration(weights, volume):
    """Exact integer largest remainders with stock-code order breaking ties."""
    total = sum(weights)
    assert total > 0
    parts = [divmod(weight * volume, total) for weight in weights]
    order = [q for q, _ in parts]
    for j in sorted(range(len(parts)), key=lambda i: -parts[i][1])[:volume - sum(order)]:
        order[j] += 1
    assert sum(order) == volume and min(order) >= 0
    return order


def replay(items, cap, use_floor, schedule=None):
    n = len(items)
    signal = [x[:24] for x in items]
    floor = [(sum(x) + 12) // 24 for x in signal]
    stock, pipeline, sales, purchases = [[0] * n for _ in range(4)]
    lost_at, orders = [""] * n, []
    for t in range(24, 52, 2):
        stock = [s + q for s, q in zip(stock, pipeline)]
        if t == 36:
            initial = list(stock)
        needs = [max(0, sum(x[-4:]) - s) for x, s in zip(signal, stock)]
        volume = min(sum(needs), cap)
        if t >= 36 and schedule is not None:
            volume = schedule[(t - 36) // 2]
        pipeline = ration(needs, volume)
        if t >= 36:
            orders.append(volume)
            purchases = [p + q for p, q in zip(purchases, pipeline)]
        for w in (t, t + 1):
            for j, demand in enumerate(items):
                fill = min(stock[j], demand[w])
                stock[j] -= fill
                obs = demand[w]
                if w >= 36:
                    sales[j] += fill
                    if fill < demand[w] and not lost_at[j]:
                        lost_at[j] = w + 1  # one-based week of first unmet demand
                    obs = max(fill, floor[j]) if use_floor and stock[j] == 0 else fill
                signal[j].append(obs)
    for j in range(n):
        assert initial[j] + purchases[j] == stock[j] + pipeline[j] + sales[j]
        assert (sales[j] == sum(items[j][36:])) == (not lost_at[j])
    assert sum(purchases) == sum(orders)
    return orders, sales, lost_at


def study(year, sample, writer):
    items = list(sample.values())
    cap = sum(sum(v[:24]) for v in items) // 12
    a, b = (replay(items, cap, flag) for flag in (False, True))
    # Each cross-run fixes all eight quantities from one policy and changes only the signal.
    assert a == replay(items, cap, False, a[0]) and b == replay(items, cap, True, b[0])
    floor_on_a = replay(items, cap, True, a[0])
    sales_on_b = replay(items, cap, False, b[0])
    aa, ab, ba, bb = [sum(r[1]) for r in (a, floor_on_a, sales_on_b, b)]
    signal = ((ab - aa) + (bb - ba)) / 2
    volume = ((ba - aa) + (bb - ab)) / 2
    assert signal + volume == bb - aa
    fixed = {}
    for pct in (75, 100, 125):
        q = cap * pct // 100
        plain, floor = (replay(items, cap, s, [q] * 8) for s in (False, True))
        assert sum(plain[0]) == sum(floor[0]) == 8 * q
        delta = [f - s for s, f in zip(plain[1], floor[1])]
        fixed[pct] = {"ordered_each": 8 * q, "available_within_window": 7 * q,
                      "served": sum(plain[1]), "floor": sum(floor[1]), "difference": sum(delta),
                      "items_gain": sum(x > 0 for x in delta), "items_lose": sum(x < 0 for x in delta),
                      "items_tie": delta.count(0)}
        if pct == 100:
            for j, sku in enumerate(sample):
                writer.writerow([year, sku, plain[1][j], floor[1][j], delta[j],
                                 plain[2][j], floor[2][j], a[1][j], floor_on_a[1][j],
                                 sales_on_b[1][j], b[1][j]])
    if year == 2010:
        assert (aa, bb, fixed[100]["served"], fixed[100]["floor"]) == (83911, 94152, 98334, 97553)
    return {"skus": len(items), "base_quantity": cap, "observed_units": sum(sum(v[36:]) for v in items),
            "sales_schedule": a[0], "floor_schedule": b[0], "capped_difference": bb - aa,
            "fills_by_quantity_then_signal": [[aa, ab], [ba, bb]],
            "signal_contribution": signal, "quantity_schedule_contribution": volume,
            "fixed": {str(k): v for k, v in fixed.items()}}


def report(stats):
    rows = []
    for year, panel in stats.items():
        for pct, x in panel["fixed"].items():
            rows.append([f"{year}–{int(year) + 1} · {pct}%", x["difference"],
                         f"{x['ordered_each']:,} ordered per policy · {x['items_gain']} SKUs gained, {x['items_lose']} lost"])
    assert sum(row[1] > 0 for row in rows) == 1
    assert (rows[1][1], rows[4][1], stats["2010"]["capped_difference"]) == (-6237, -781, 10241)
    return {
        "title": "Does correcting for stockouts help at the same quantity?",
        "answer": "With identical order schedules, the floor lost 6,237 fills in 2009–10 and 781 in 2010–11 at the base quantity. It won only one of six comparisons. Its 10,241 extra fills in the later capped run came with larger orders.",
        "metric": "Floor minus sales-only fills (units)",
        "unit": "", "digits": 0, "rows": rows,
        "method": "Select intermittent products using each year's first 24 weeks. Compare recent fills with a historical floor when shelves empty. Hold opening inventory, lead time, order quantities and the proportional allocation rule fixed for eight reviews. Each percentage scales that year's training average.",
        "boundary": "Both periods come from one retailer. Sales proxy demand. Inventory and missed units are simulated. The final order arrives after evaluation and cannot improve fills.",
        "source": "Daqing Chen · UCI Online Retail and Online Retail II (CC BY 4.0)",
        "sourceUrl": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
        "details": stats,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["start_year", "sku", "sales_fills", "floor_fills", "delta", "sales_first_miss_week",
                     "floor_first_miss_week", "qtyA_sales", "qtyA_floor", "qtyB_sales", "qtyB_floor"])
    results = report({str(y): study(y, panel, writer) for y, panel in panels(args.root)})
    out, pairs = HERE / "results.json", HERE / "paired.csv"
    if args.check:
        if json.loads(out.read_text()) != results or pairs.read_text() != buffer.getvalue():
            raise SystemExit("Retail result mismatch")
    else:
        out.write_text(json.dumps(results, indent=2) + "\n")
        pairs.write_text(buffer.getvalue())
    print(results["answer"])
