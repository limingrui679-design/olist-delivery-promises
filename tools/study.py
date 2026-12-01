"""Fit using only outcomes visible at commitment time and replay a frozen policy on two periods."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from promise.policies import QUANTILES, RoutePolicy, training, tree_predictions
from tools.prepare import ROOT

PERIODS = {
    "validation": ("2018-01-01", "2018-04-01"),
    "test": ("2018-04-01", "2018-07-01"),
    "replication": ("2018-07-01", "2018-09-01"),
}


def orders():
    df = pd.read_csv(
        ROOT / "data/orders.csv.gz", parse_dates=["purchase", "delivered", "promised"]
    )
    df["transit"] = (df.delivered - df.purchase).dt.days
    df["original"] = (df.promised - df.purchase).dt.days
    df["valid"] = df.status.eq("delivered") & df.transit.ge(0)
    return df


def metrics(df, pred, observed):
    p = np.asarray(pred, dtype=float)
    obs = np.asarray(observed, dtype=bool) & np.isfinite(p)
    delta = p - df.transit.to_numpy()
    hits = (delta >= 0) & obs
    return {
        "orders": len(df),
        "matched": int(obs.sum()),
        "on_time": int(hits.sum()),
        "on_time_pct": 100 * hits.sum() / obs.sum() if obs.any() else np.nan,
        "strict_pct": 100 * hits.sum() / len(df),
        "promise_days": float(p[np.isfinite(p)].mean()),
        "late_days_per_delivered": float(np.maximum(-delta[obs], 0).mean())
        if obs.any()
        else np.nan,
    }


def select(summary, national=90, regional=85):
    f = summary[summary.method != "historical"].copy()
    f["shortfall"] = np.maximum(
        0, np.maximum(national - f.on_time_pct, regional - f.worst_state_pct)
    )
    return f.sort_values(["shortfall", "promise_days", "method", "q"]).iloc[0]


def weekly_interval(df, pred, observed):
    ok = np.asarray(observed) & np.isfinite(df.original)
    temp = pd.DataFrame(
        {
            "week": df.purchase.dt.to_period("W-SUN").astype(str),
            "n": ok.astype(int),
            "hitdiff": (
                (df.transit <= pred).astype(int)
                - (df.transit <= df.original).astype(int)
            )
            * ok,
            "daydiff": np.where(ok, pred - df.original, 0.0),
        }
    )
    groups = temp.groupby("week")[["n", "hitdiff", "daydiff"]].sum().to_numpy()
    rng = np.random.default_rng(878)
    draws = groups[rng.integers(0, len(groups), size=(2000, len(groups)))].sum(axis=1)
    rate = 100 * draws[:, 1] / draws[:, 0]
    days = draws[:, 2] / draws[:, 0]
    point = groups.sum(axis=0)
    return {
        "week_clusters": len(groups),
        "paired_deliveries": int(point[0]),
        "on_time_difference_pp": 100 * point[1] / point[0],
        "on_time_low": np.quantile(rate, 0.025),
        "on_time_high": np.quantile(rate, 0.975),
        "promise_difference_days": point[2] / point[0],
        "days_low": np.quantile(days, 0.025),
        "days_high": np.quantile(days, 0.975),
    }


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    df = orders()
    features = {}
    summaries = []
    states = []
    populations = []
    fits = []
    trade = []
    example = []
    for stage, parts, cut in [
        ("development", ["validation"], "2018-01-01"),
        ("frozen", ["test", "replication"], "2018-04-01"),
    ]:
        train = training(df, cut)
        begin, end = PERIODS[parts[0]][0], PERIODS[parts[-1]][1]
        cohort = df[
            df.purchase.between(begin, pd.Timestamp(end) - pd.Timedelta(days=1))
        ].copy()
        model = RoutePolicy.fit(train)
        fits.append(
            {
                "stage": stage,
                "cutoff": cut,
                "training_orders": len(train),
                "latest_training_delivery": str(train.delivered.max().date()),
                "latest_training_purchase": str(train.purchase.max().date()),
                "training_routes": len(model.routes),
            }
        )
        with threadpool_limits(limits=1):
            pred = model.predict(cohort)
            pred["quantile_tree"] = tree_predictions(train, cohort)
        for p in parts:
            lo, hi = PERIODS[p]
            ix = (cohort.purchase >= lo) & (cohort.purchase < hi)
            b = cohort[ix].reset_index(drop=True)
            valid = b.valid & (
                (b.delivered < "2018-04-01") if p == "validation" else True
            )
            decisions = {("historical", 0.0): b.original.to_numpy()}
            decisions.update(
                {
                    (m, q): values[ix.to_numpy(), j]
                    for m, values in pred.items()
                    for j, q in enumerate(QUANTILES)
                }
            )
            features[p] = (b, valid, decisions)
            populations.append(
                {
                    "period": p,
                    "orders": len(b),
                    "eligible_signed": int(valid.sum()),
                    "cancelled": int(b.status.eq("canceled").sum()),
                    "unavailable": int(b.status.eq("unavailable").sum()),
                    "other_without_eligible_receipt": int(
                        (~valid & ~b.status.isin(["canceled", "unavailable"])).sum()
                    ),
                    "original_promise_missing": int(b.original.isna().sum()),
                    "new_route_orders": sum(
                        (o, d) not in model.routes
                        for o, d in zip(b.origin, b.destination)
                    ),
                }
            )
            group_indices = b.groupby("destination").indices
            for (m, q), v in decisions.items():
                group = []
                for s, ind in group_indices.items():
                    item = {
                        "period": p,
                        "method": m,
                        "q": q,
                        "destination": s,
                        **metrics(b.iloc[ind], v[ind], valid.iloc[ind]),
                    }
                    states.append(item)
                    if item["matched"] >= 100:
                        group.append(item)
                worst = min(group, key=lambda x: x["on_time_pct"])
                summaries.append(
                    {
                        "period": p,
                        "method": m,
                        "q": q,
                        **metrics(b, v, valid),
                        "states_ge100": len(group),
                        "worst_state": worst["destination"],
                        "worst_state_pct": worst["on_time_pct"],
                    }
                )
    summary = pd.DataFrame(summaries)
    dev = summary[summary.period == "validation"]
    selected = select(dev)
    model_key = (selected.method, selected.q)
    validation, observed, options = features["validation"]
    aged = validation.purchase <= pd.Timestamp("2018-04-01") - pd.Timedelta(days=60)
    mature_rows = []
    for (name, q), prediction in options.items():
        sub = validation[aged]
        ok = observed[aged]
        decision = prediction[aged]
        group_rates = []
        for positions in sub.groupby("destination").indices.values():
            part = metrics(sub.iloc[positions], decision[positions], ok.iloc[positions])
            if part["matched"] >= 100:
                group_rates.append(part["on_time_pct"])
        mature_rows.append(
            {
                "method": name,
                "q": q,
                **metrics(sub, decision, ok),
                "states_ge100": len(group_rates),
                "worst_state_pct": min(group_rates),
            }
        )
    mature = select(pd.DataFrame(mature_rows))
    maturity_replay = summary[
        (summary.method == mature.method) & (summary.q == mature.q)
    ].copy()
    for na, re in [(85, 80), (90, 85), (95, 90)]:
        s = select(dev, na, re)
        for p in PERIODS:
            row = summary[
                (summary.period == p)
                & (summary.method == s.method)
                & (summary.q == s.q)
            ].iloc[0]
            trade.append(
                {
                    "national_target": na,
                    "state_target": re,
                    "period": p,
                    "method": s.method,
                    "q": s.q,
                    "on_time_pct": row.on_time_pct,
                    "worst_state_pct": row.worst_state_pct,
                    "promise_days": row.promise_days,
                }
            )
    paired = []
    for p, (b, v, decisions) in features.items():
        d = decisions[model_key]
        paired.append({"period": p, **weekly_interval(b, d, v)})
        for key in [("historical", 0.0), model_key]:
            a = decisions[key]
            for dest, ind in b.groupby("destination").indices.items():
                example.append(
                    {
                        "period": p,
                        "method": key[0],
                        "q": key[1],
                        "destination": dest,
                        **metrics(b.iloc[ind], a[ind], v.iloc[ind]),
                    }
                )
    tables = {
        "policies": summary,
        "states": states,
        "populations": populations,
        "training": fits,
        "target_sensitivity": trade,
        "paired": paired,
        "selected_states": example,
        "mature_validation": mature_rows,
        "mature_selection_replay": maturity_replay,
    }
    for key, rows in tables.items():
        pd.DataFrame(rows).to_csv(
            out / (key + ".csv"), index=False, float_format="%.8f"
        )
    (out / "selection.json").write_text(
        json.dumps(
            {
                "method": selected.method,
                "quantile": selected.q,
                "validation_shortfall_pp": selected.shortfall,
                "selection_period": "validation",
                "national_target": 90,
                "state_target": 85,
            },
            indent=2,
        )
        + "\n"
    )
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / "results")
    run(p.parse_args().out)
