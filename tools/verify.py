"""Independently recover reference counts, temporal eligibility, national quantiles and state totals."""

import argparse
import gzip
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from tools.prepare import ROOT
from tools.study import PERIODS, orders


def audit(out):
    source = ROOT / "data/orders.csv.gz"
    receipt = json.loads((ROOT / "data/receipt.json").read_text())
    assert (
        hashlib.sha256(gzip.decompress(source.read_bytes())).hexdigest()
        == receipt["sha256_uncompressed"]
    )
    df = orders()
    assert len(df) == receipt["orders"] == 99441
    t = pd.read_csv(out / "training.csv")
    summary = pd.read_csv(out / "policies.csv")
    states = pd.read_csv(out / "states.csv")
    pop = pd.read_csv(out / "populations.csv")
    assert (
        len(summary) == 63 and not summary.duplicated(["period", "method", "q"]).any()
    )
    for key, g in states.groupby(["period", "method", "q"]):
        p, m, q = key
        r = summary[
            (summary.period == p) & (summary.method == m) & (summary.q == q)
        ].iloc[0]
        assert (
            g[["orders", "matched", "on_time"]].sum()
            == r[["orders", "matched", "on_time"]]
        ).all()
        assert (
            abs(r.worst_state_pct - g.loc[g.matched >= 100, "on_time_pct"].min()) < 1e-7
        )
    for p, (start, end) in PERIODS.items():
        cohort = df[(df.purchase >= start) & (df.purchase < end)]
        known = cohort.valid & (
            (cohort.delivered < "2018-04-01") if p == "validation" else True
        )
        row = pop[pop.period == p].iloc[0]
        assert (
            row.eligible_signed
            + row.cancelled
            + row.unavailable
            + row.other_without_eligible_receipt
            == row.orders
            == len(cohort)
        )
        historical = summary.query("period==@p and method=='historical'").iloc[0]
        assert (
            int((known & (cohort.delivered <= cohort.promised)).sum())
            == historical.on_time
        )
        fit = t.iloc[0 if p == "validation" else 1]
        cutoff = pd.Timestamp(fit.cutoff)
        train = df[
            (df.purchase >= "2017-01-01")
            & (df.purchase <= cutoff - pd.Timedelta(days=60))
            & (df.delivered < cutoff)
            & df.valid
        ]
        assert (
            len(train) == fit.training_orders
            and pd.Timestamp(fit.latest_training_delivery) < cutoff
        )
        for r in summary.query("period==@p and method=='national'").itertuples():
            days = np.quantile(train.transit, r.q, method="inverted_cdf")
            assert (
                int(days) == r.promise_days
                and int((known & (cohort.transit <= days)).sum()) == r.on_time
            )
    print(
        "Verified 63 policy-period cells, state totals, all denominators, source signature and chronological cutoffs."
    )


def reproduce():
    from tools.study import run

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        run(path)
        audit(path)
        for fn in path.glob("*.csv"):
            a = pd.read_csv(fn)
            b = pd.read_csv(ROOT / "results" / fn.name)
            pd.testing.assert_frame_equal(a, b, atol=1e-6, rtol=1e-8)
        assert (path / "selection.json").read_text() == (
            ROOT / "results/selection.json"
        ).read_text()
    print("Reproduced all method, policy, state and sensitivity results.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--reproduce", action="store_true")
    if p.parse_args().reproduce:
        reproduce()
    else:
        audit(ROOT / "results")
