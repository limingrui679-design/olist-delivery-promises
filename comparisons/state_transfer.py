"""Decompose the change in paired punctuality gains into destination mix and within-state terms."""

import csv
import sys

from promise.policies import QUANTILES, RoutePolicy, training
from tools.study import PERIODS, orders

from .quote_budget import capped_quotes
from .receipt_bounds import bounds


def measure():
    df = orders()
    model = RoutePolicy.fit(training(df, "2018-04-01"))
    panels = {}
    for period in ("test", "replication"):
        start, end = PERIODS[period]
        part = df[
            (df.purchase >= start) & (df.purchase < end) & df.original.ge(0)
        ].copy()
        part["new_quote"] = capped_quotes(
            part.original.to_numpy(),
            model.predict(part)["route"][:, QUANTILES.index(0.95)],
            3,
        )
        by_state = {}
        for state, group in part.groupby("destination"):
            old = group.original.to_numpy()
            new = group.new_quote.to_numpy()
            good, bad, *_, low, high = bounds(
                old, new, group.transit.to_numpy(), group.valid.to_numpy()
            )
            n = int(group.valid.sum())
            if n == 0:
                raise ValueError(f"no verified receipts in {state}")
            by_state[state] = (n, (good - bad) / n, low, high, len(group))
        if sum(g[4] for g in by_state.values()) != len(part):
            raise ValueError("unassigned orders")
        panels[period] = by_state
    early, late = panels.values()
    assert early.keys() == late.keys()
    n1, n2 = (sum(r[0] for r in panel.values()) for panel in (early, late))
    rows = []
    for state in sorted(early):
        a, b = early[state], late[state]
        wa, wb = a[0] / n1, b[0] / n2
        within = (wa + wb) / 2 * (b[1] - a[1])
        mix = (a[1] + b[1]) / 2 * (wb - wa)
        rows.append(
            {
                "scenario": state,
                "early_receipts": a[0],
                "late_receipts": b[0],
                "early_gain_pp": a[1] * 100,
                "late_gain_pp": b[1] * 100,
                "within_pp": within * 100,
                "mix_pp": mix * 100,
                "late_all_order_low_pp": b[2] * 100,
                "late_all_order_high_pp": b[3] * 100,
                "late_orders": b[4],
            }
        )
    early_rate = sum(a[0] * a[1] for a in early.values()) / n1
    late_rate = sum(b[0] * b[1] for b in late.values()) / n2
    within = sum(r["within_pp"] for r in rows)
    mix = sum(r["mix_pp"] for r in rows)
    assert abs(within + mix - 100 * (late_rate - early_rate)) < 1e-9
    orders_late = sum(r[4] for r in late.values())
    rows.insert(
        0,
        {
            "scenario": "All destinations",
            "early_receipts": n1,
            "late_receipts": n2,
            "early_gain_pp": early_rate * 100,
            "late_gain_pp": late_rate * 100,
            "within_pp": within,
            "mix_pp": mix,
            "late_all_order_low_pp": 100
            * sum(r[4] * r[2] for r in late.values())
            / orders_late,
            "late_all_order_high_pp": 100
            * sum(r[4] * r[3] for r in late.values())
            / orders_late,
            "late_orders": orders_late,
        },
    )
    for row in rows:
        yield {k: f"{v:.5f}" if k.endswith("_pp") else v for k, v in row.items()}


if __name__ == "__main__":
    rows = list(measure())
    out = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
