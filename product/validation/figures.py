"""Translate checked study outputs into public comparison views."""

import json
import math
import sys
from pathlib import Path


def row(name, val, note, ci=None):
    return [name, val, *(ci or [None, None]), note]


def chart(
    label,
    axis,
    unit,
    note,
    question,
    read,
    rows,
    goal=0,
    step=0.1,
    precision=2,
    lower=False,
):
    assert rows and len({r[0] for r in rows}) == len(rows)
    assert all(math.isfinite(r[1]) and (r[2] is None or r[3] >= r[2]) for r in rows)
    return dict(
        id=label.lower().replace(" ", "-"),
        label=label,
        axis=axis,
        unit=unit,
        note=note,
        question=question,
        read=read,
        rows=rows,
        goal=goal,
        step=step,
        precision=precision,
        direction="le" if lower else "ge",
    )


def story(tag, title, lead, source, method, scope, views):
    return dict(
        tag=tag,
        title=title,
        lead=lead,
        source=source,
        method=method,
        scope=scope,
        views=views,
    )


def build(x):
    z = next(t for t in x["cases"] if t["cap"] == 12252 and t["uplift_pct"] == 0)
    assert z["policies"]["floor"]["filled"] - z["policies"]["served"]["filled"] == 10241
    assert z["equal_purchases"]["floor_minus_served"] == -781
    o = json.loads(Path(__file__).with_name("olist_results.json").read_text())

    def panel(t):
        return [
            row(
                n,
                p["filled"],
                f"{p.get('ordered', 98016):,} units ordered · {p['ending']:,} left",
            )
            for n, p in [
                ("Recent sales", t["served"]),
                ("Historical floor", t["floor"]),
            ]
        ]

    def stress(u):
        return [
            row(
                f"{r['cap']:,} per review",
                r["equal_purchases"]["floor_minus_served"],
                f"{r['cap'] * 8:,} orders in units · {u}% extra demand",
            )
            for r in x["cases"]
            if r["uplift_pct"] == u
        ]

    return story(
        "UK stock · 1,084 SKUs · 8 reviews",
        "What do you miss when stock runs out?",
        "When empty shelves hide demand, a historical floor adds 10,241 fills but also 17,399 purchases. Require identical purchases and the same correction loses 781 fills.",
        "UCI Online Retail · UK simulation / Olist Brazil · separate order study, CC BY-NC-SA 4.0",
        "After a common warm-up each rule sees only its own fulfilled units. For weeks ending empty, the floor restores at least the first 24 weeks’ mean. Eight orders arrive with a two-week lead. In the equal-volume test, each rule allocates its entire allowance.",
        "Recorded UK sales proxy demand and the stockouts are simulated. Spending the entire cap changes rationing. The separate Olist check tests how to share extra promised days across Brazilian orders. Moving the promise does not speed up delivery.",
        [
            chart(
                "Shared cap",
                "Fills under the same purchasing ceiling",
                "units filled",
                "Each rule can buy up to 12,252 units per review and may leave room unused.",
                "Does the correction earn its extra inventory?",
                "The higher fill count comes with a larger order. Switch to Equal volume to compare the same two policies when total purchases match.",
                panel(z["policies"]),
                90000,
                100,
                0,
            ),
            chart(
                "Equal volume",
                "Fills with exactly 98,016 purchases",
                "units filled",
                "Eight reviews use the full 12,252-unit allowance, even when estimated needs fall below it.",
                "Which policy allocates a fixed order better?",
                "The recent-sales rule serves more units and holds less inventory at the end. The floor wins only three of nine equal-volume stress cases.",
                panel(z["equal_purchases"]),
                98000,
                100,
                0,
            ),
            chart(
                "Stress test",
                "Extra fills from the historical floor",
                "extra units",
                "Equal purchases within each pair. Logged demand and a 50% stress case.",
                "Would a tighter purchasing limit help?",
                "Positive values favour the floor. Check how that sign shifts across purchasing limits and higher assumed demand.",
                [
                    row(
                        f"{c['cap']:,} · +{c['uplift_pct']}%",
                        c["equal_purchases"]["floor_minus_served"],
                        f"{8 * c['cap']:,} units purchased per rule",
                    )
                    for c in x["cases"]
                    if c["uplift_pct"] != 25
                ],
                0,
                50,
                0,
            ),
            chart(
                "Olist orders",
                "On-time difference among verified receipts",
                "extra on-time orders",
                "Optimized allocation minus spreading the same extra promised days, in expectation.",
                "Would the rule travel to the next period?",
                "After fitting on 50,466 orders, the ranking reverses in July–August. Unknown receipts allow both signs in each period. This is a separate Brazilian delivery study.",
                [
                    row(
                        label,
                        o[key]["verified_delta"],
                        f"{o[key]['verified']:,} verified · {o[key]['extra_days']:,} extra days · bounds over all orders {o[key]['all_order_delta_pp_bounds'][0]:+.2f} to {o[key]['all_order_delta_pp_bounds'][1]:+.2f} pp",
                    )
                    for label, key in [("Apr–Jun", "apr_jun"), ("Jul–Aug", "jul_aug")]
                ],
                0,
                1,
                2,
            ),
        ],
    )


HERE = Path(__file__).resolve().parent
MODEL = {
    "name": "Replenishment Lab",
    "key": "retail",
    "ink": "#005b46",
    "pale": "#e1f2e9",
    "bg": "#103a37",
    "accent": "#89ebba",
    "headline": "More sales or just more stock?",
    "context": "1,084 SKUs  /  eight reviews",
    "cap": "Extra units filled by the historical floor",
    "nav": "Stockouts",
    "repo": "https://github.com/limingrui679-design/retail-replenishment-lab/tree/main/product/validation",
}


def payload():
    base = json.loads((HERE / "results.json").read_text())
    return dict(**MODEL, **build(base))


if __name__ == "__main__":
    data = payload()
    out = HERE / "evidence.json"
    if "--check" in sys.argv:
        if data != json.loads(out.read_text()):
            raise SystemExit("Public view differs from the study")
    else:
        out.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    print(data["key"], len(data["views"]), "comparisons")
