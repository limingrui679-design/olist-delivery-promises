"""Reconstruct decision-time edit caps and reconcile individual stores and dates."""

import csv
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAPS = ["0", "1", "2", "4", "8", "16", "32", "64", "all"]
MODES = ["fixed", "capped"]


def csv_rows(p):
    with p.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def choices(panel):
    # Before an order, the most recent review is still being reconciled.
    def pick(i, field):
        h = panel[: max(0, i - 1)]
        return max(
            range(len(CAPS)),
            key=lambda c: (sum(d[c][field] for d in h), -sum(d[c][0] for d in h)),
        )

    return [[pick(i, 1), pick(i, 2)] for i in range(len(panel))]


def build(repo):
    sys.path.insert(0, str(repo))
    from tools.store_quotas.audit import HERE as inputs
    from tools.store_quotas.audit import SOURCE
    from tools.store_quotas.edits import records

    if inputs != repo / "tools/store_quotas":
        raise ValueError("Unexpected source checkout")
    windows = json.loads(gzip.decompress((SOURCE / "windows.json.gz").read_bytes()))[
        "windows"
    ]
    dates = [w["start"] for w in windows]
    if (
        sorted(set(dates)) != dates
        or len(dates) != 11
        or sum(len(w["items"]) for w in windows) != 132472
    ):
        raise ValueError("Wrong calendar")
    table = {m: [] for m in MODES}
    stores = defaultdict(int)
    for window in windows:
        totals = {mode: [[0] * 4 for _ in CAPS] for mode in MODES}
        seen = set()
        for mode, cap, shop, day, moves, gain, low, high in records(window):
            idx = CAPS.index(str(cap) if cap is not None else "all")
            if (
                not 0 <= shop < 40
                or day != window["start"]
                or (mode, idx, shop) in seen
                or not low <= gain <= high
            ):
                raise ValueError("Unexpected observation")
            seen.add((mode, idx, shop))
            stores[mode, idx, shop] += gain
            vals = totals[mode][idx]
            for j, n in enumerate([moves, gain, low, high]):
                vals[j] += n
        if len(seen) != 720:
            raise ValueError("Incomplete store ledger")
        for m in MODES:
            table[m].append(totals[m])
    sweep = csv_rows(inputs / "moves.csv")
    if len(sweep) != 18:
        raise ValueError("Incomplete cap sweep")
    for row in sweep:
        m = row["mode"]
        idx = CAPS.index(row["limit_per_review_per_store"])
        cols = [d[idx] for d in table[m]]
        values = [sum(x) for x in zip(*cols, strict=True)]
        result = [stores[m, idx, shop] for shop in range(40)]
        counts = [
            sum(v > 0 for v in result),
            result.count(0),
            sum(v < 0 for v in result),
        ]
        omitted = [values[1] - d[1] for d in cols]
        if values + counts + [min(omitted), max(omitted)] != list(
            map(int, list(row.values())[2:])
        ):
            raise ValueError("Cap mismatch")
    picked = {m: choices(table[m]) for m in MODES}
    history = csv_rows(inputs / "history.csv")
    if len(history) != 110:
        raise ValueError("Incomplete history")
    for row in history:
        t = dates.index(row["review"])
        m = row["mode"]
        cap = dict(
            zip(
                ["past", "past_lower", "no_edits", "one", "full"],
                [*picked[m][t], 0, 1, 8],
                strict=True,
            )
        )[row["rule"]]
        if (
            row["cap"] != CAPS[cap]
            or int(row["reviews_seen"]) != max(0, t - 1)
            or table[m][t][cap] != list(map(int, list(row.values())[-4:]))
        ):
            raise ValueError("Reporting lag or coverage mismatch")
    return {"dates": dates, "caps": CAPS, "values": table, "picks": picked}


def main():
    import hashlib

    data = HERE.parent / "public/decision-data.js"
    if (
        hashlib.sha256(data.read_bytes()).hexdigest()
        != "c994476d137dff6cf29c740a6b08da7d28ca768fcf2412dd68a9986b9946163b"
    ):
        raise ValueError("Different retail study")
    payload = json.loads(data.read_text().split(" = ", 1)[1].strip().removesuffix(";"))
    for mode in MODES:
        if choices(payload["values"][mode]) != payload["picks"][mode]:
            raise ValueError("Mismatched reporting lag")
    args = sys.argv[1:]
    if args:
        if len(args) != 2 or args[0] != "--also":
            raise SystemExit("Expected --also PATH to the retail repository")
        if build(Path(args[1]).resolve()) != payload:
            raise ValueError("Mismatched store data")
        print("Companion store decisions rebuilt")
    else:
        print("Companion panel digest and historical choices verified")


if __name__ == "__main__":
    main()
