"""Reproduce from https://github.com/limingrui679-design/retail-replenishment-lab/tree/e1e681ae41456d7664357c4b805173ae1ed84ae2."""

import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

FILES = {
    "data/weekly.csv.gz": "beb3796f5a99bdaf096ecc30eeb4f31f39827ee8a8e37499530aa3919da7ef4e",
    "data/source.json": "ddd4cb1109c7c90d2627afe2bd9f0e090342b5a616b18274d6d4988f83c2c0bb",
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
    out = HERE / "results.json"
    if args.write:
        out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    elif not out.exists() or json.loads(out.read_text()) != result:
        raise ValueError(f"Results disagree with {out.name}")
    print(f"Verified {len(FILES)} inputs and {out.name}.")


def load_panel(root):
    metadata = json.loads((root / "data/source.json").read_text())
    start = date.fromisoformat(metadata["first_week"])
    weeks = [(start + timedelta(weeks=i)).isoformat() for i in range(52)]
    items = defaultdict(lambda: [0] * 52)
    with gzip.open(root / "data/weekly.csv.gz", "rt") as stream:
        for row in csv.DictReader(stream):
            week = weeks.index(row["week"])
            assert not items[row["sku"]][week]
            items[row["sku"]][week] = int(row["units"])
    selected = [
        items[k] for k in sorted(items) if 4 <= sum(v > 0 for v in items[k][:24]) <= 12
    ]
    assert len(selected) == 1084
    return selected, weeks


def allocate(needs, cap, exhaust):
    total = sum(needs)
    if total == 0 or (total <= cap and not exhaust):
        return needs
    order = [n * cap // total for n in needs]
    rank = sorted(range(len(order)), key=lambda j: -(needs[j] * cap % total))
    for j in rank[: cap - sum(order)]:
        order[j] += 1
    assert sum(order) == cap
    return order


def replay(panel, cap, policy, shock, exhaust=False):
    # Historical warm-up uses logged sales for all policies, preserving the source handover.
    history = [row[:24] for row in panel]
    floor = [(sum(row) + 12) // 24 for row in history]
    hand = [0] * len(panel)
    pending = hand.copy()
    purchased = filled = demand = stock = dry = 0
    detail = []
    for i in range(24, 52, 2):
        opening = sum(hand)
        incoming = sum(pending)
        hand = [h + q for h, q in zip(hand, pending)]
        if i == 36:
            initial = opening + incoming
        targets = [sum(row[-4:]) for row in history]
        if i >= 36 and policy == "fixed":
            targets = [(sum(row[:24]) + 3) // 6 for row in history]
        pending = allocate(
            [max(0, t - h) for t, h in zip(targets, hand)], cap, exhaust and i >= 36
        )
        # Only now enter the two unobserved weeks and settle receipts.
        period_hits = period_requests = 0
        for week in [i, i + 1]:
            for j, row in enumerate(panel):
                requested = (row[week] * (100 + (shock if i >= 36 else 0)) + 50) // 100
                served = min(hand[j], requested)
                hand[j] -= served
                period_hits += served
                period_requests += requested
                depleted = hand[j] == 0
                if i < 36 or policy == "full_information":
                    observation = requested
                elif policy == "floor" and depleted:
                    observation = max(served, floor[j])
                else:
                    observation = served
                history[j].append(observation)
                if i >= 36:
                    dry += int(depleted)
        assert opening + incoming == sum(hand) + period_hits
        assert sum(pending) <= cap
        if i >= 36:
            purchased += sum(pending)
            filled += period_hits
            demand += period_requests
            stock += sum(hand)
            detail.append(period_hits)
    assert initial + purchased == filled + sum(hand) + sum(pending)
    return {
        "filled": filled,
        "demand": demand,
        "fill_pct": round(100 * filled / demand, 4),
        "ordered": purchased,
        "ending": sum(hand),
        "pipeline": sum(pending),
        "cost19": 19 * (demand - filled) + stock,
        "empty_sku_weeks": dry,
        "fills_by_review": detail,
    }


def compute(root):
    panel, weeks = load_panel(root)
    base = sum(sum(r[:24]) for r in panel) // 12
    assert base == 12252
    diagnostic = replay(panel, base, "full_information", 0)
    assert diagnostic["filled"] == 101078
    cases = []
    for cap in (base // 2, base, 3 * base // 2):
        for shock in (0, 25, 50):
            outcomes = {
                p: replay(panel, cap, p, shock) for p in ("served", "floor", "fixed")
            }
            assert len({r["demand"] for r in outcomes.values()}) == 1
            assert len({r["fills_by_review"][0] for r in outcomes.values()}) == 1
            for result in outcomes.values():
                if cap != base or shock:
                    result.pop("fills_by_review")
            forced = {
                p: replay(panel, cap, p, shock, True) for p in ("served", "floor")
            }
            assert all(
                v["ordered"] == cap * 8 and v["pipeline"] == cap
                for v in forced.values()
            )
            eq = {
                p: {k: v[k] for k in ("filled", "cost19", "ending")}
                for p, v in forced.items()
            }
            eq["floor_minus_served"] = eq["floor"]["filled"] - eq["served"]["filled"]
            cases.append(
                {
                    "cap": cap,
                    "uplift_pct": shock,
                    "policies": outcomes,
                    "equal_purchases": eq,
                    "floor_minus_served": outcomes["floor"]["filled"]
                    - outcomes["served"]["filled"],
                    "floor_minus_fixed": outcomes["floor"]["filled"]
                    - outcomes["fixed"]["filled"],
                }
            )
    return {
        "skus": len(panel),
        "reviews": weeks[36::2],
        "logged_history_check": diagnostic,
        "cases": cases,
    }


if __name__ == "__main__":
    main()
