from pathlib import Path
import sys, json, csv, shutil

base = Path(__file__).resolve().parent / ".inputs"
r = base / "retail-replenishment-lab"
o = base / "olist-delivery-promises"
sys.path[:0] = [str(r), str(o)]
dst = Path(__file__).parent / "public"
dst.mkdir(exist_ok=True)
from replenishment.backtest import read_panel, frozen_cohort

weeks, panel = read_panel(r / "data")
codes = frozen_cohort(panel)
assert len(codes) == 1084
(dst / "weeks.json").write_text(
    json.dumps(
        dict(dates=list(map(str, weeks)), codes=codes, sales=[panel[c] for c in codes]),
        separators=(",", ":"),
    )
)
for f in [
    r / "results/lead-periods.csv",
    r / "site/decision-audit.csv",
    o / "comparisons/quote-budget.csv",
    o / "showcase/decision-audit.csv",
]:
    shutil.copy(f, dst / (("uk-" if r in f.parents else "br-") + f.name))
from comparisons.quote_budget import QUANTILES, RoutePolicy, training, PERIODS, orders

df = orders()
m = RoutePolicy.fit(training(df, "2018-04-01"))
output = []
for period in ("test", "replication"):
    start, end = PERIODS[period]
    p = df[(df.purchase >= start) & (df.purchase < end) & df.original.ge(0)]
    a = m.predict(p)["route"]
    rows = [
        [str(s), int(old), int(y) if v else None, int(x), int(z)]
        for s, old, y, v, x, z in zip(
            p.destination,
            p.original,
            p.transit,
            p.valid,
            a[:, QUANTILES.index(0.95)],
            a[:, QUANTILES.index(0.975)],
        )
    ]
    output.append(dict(period=period, dates=[str(start)[:10], str(end)[:10]], rows=rows))
    print(period, start, end, len(rows))
assert sum(len(p["rows"]) for p in output) == 32783
(dst / "routes.json").write_text(json.dumps(output, separators=(",", ":")))
