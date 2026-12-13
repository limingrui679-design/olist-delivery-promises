"""Rebuild 14-day allocation windows from a second retailer's transaction and stock files."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
END = "2026-04-24"
DAYS = 328
SOURCES = {
    "sales": (
        "0f2e12a6-6110-4bda-b343-63a76234fa02",
        "da4763939baed1f46bfca7e893f9512a0294544494b1e794e5b8f2c59efbd2a1",
    ),
    "inventory": (
        "6cdf316b-453e-482d-a9df-142262cfc6f6",
        "c765678a26c2d024e8300b8f5b4a67cb2e2bde6e24213f202914557d000ce37d",
    ),
}


def require(test, msg):
    if not test:
        raise ValueError(msg)


def inputs(cache, name, cols):
    d = cache / (name + ".csv")
    fid, sha = SOURCES[name]
    if not d.exists():
        from urllib.request import urlopen

        cache.mkdir(exist_ok=True, parents=True)
        base = "https://data.mendeley.com/public-api/datasets/27x8mjm8k4/files/"
        with urlopen(base + fid + "/file_downloaded", timeout=60) as r:
            url = json.load(r)["url"]
        with urlopen(url, timeout=420) as r:
            blob = r.read()
        require(hashlib.sha256(blob).hexdigest() == sha, "changed download")
        d.write_bytes(blob)
    require(hashlib.sha256(d.read_bytes()).hexdigest() == sha, "input digest " + name)
    return pd.read_csv(d, encoding="latin1", usecols=cols)


def day(s):
    return (pd.to_datetime(s) - pd.Timestamp("2025-06-01")).dt.days


def prepare(cache):
    keys = ["Store", "Product No"]
    sales = inputs(cache, "sales", keys + ["Transaction Date", "Qty Sold", "Is Return"])
    stock = inputs(cache, "inventory", keys + ["Start Date", "End Date", "Qty on hand"])
    sales["day"] = day(sales["Transaction Date"])
    gross = sales.loc[(sales["Is Return"] == 0) & (sales["Qty Sold"] > 0)].copy()
    require(
        (gross["Qty Sold"] % 1 == 0).all() and gross.day.between(0, DAYS - 1).all(),
        "sales domain",
    )
    gross["week"] = gross.day // 7
    qual = gross.loc[gross.week < 24].groupby(keys)["week"].nunique()
    active = qual[qual.between(4, 12)].sort_index().index
    n = len(active)
    require(n == 2280, "intermittency filter")
    gross["ix"] = active.get_indexer(pd.MultiIndex.from_frame(gross[keys]))
    observed = np.zeros((n, DAYS), dtype=int)
    for i, t, s in gross[["ix", "day", "Qty Sold"]].itertuples(index=False, name=None):
        if i >= 0:
            observed[i, t] += int(s)
    stock["ix"] = active.get_indexer(pd.MultiIndex.from_frame(stock[keys]))
    stock = stock.loc[stock.ix >= 0].copy()
    stock["s"] = day(stock["Start Date"])
    stock["e"] = day(stock["End Date"].clip(upper=END))
    q = np.full((n, DAYS), -999, dtype=int)
    for i, s, e, v in stock[["ix", "s", "e", "Qty on hand"]].itertuples(
        index=False, name=None
    ):
        require(
            0 <= s <= e < DAYS and (q[i, s : e + 1] == -999).all(),
            "dated intervals overlap",
        )
        q[i, s : e + 1] = v
    require(len(active.levels) == 2, "item identity")
    offline = {
        "stock_rows": len(stock),
        "sales_rows": len(sales),
        "sku_store": len(qual),
        "observed_zero_days": int((q == 0).sum()),
        "unknown_days": int((q == -999).sum()),
        "negative_days": int(((q < 0) & (q != -999)).sum()),
        "windows": [],
    }
    shops = {x: i for i, x in enumerate(sorted(set(active.get_level_values(0))))}
    for t in range(168, 315, 14):
        batch = []
        for i, shop_item in enumerate(active):
            past = q[i, t - 22 : t : 7]
            if min(past) < 0:
                continue
            week = observed[i, t - 28 : t].reshape(4, 7).sum(1)
            floor = int(observed[i, :168].sum())
            flagged = sum(int(v == 0) << j for j, v in enumerate(past))
            label = int(observed[i, t : t + 14].sum())
            batch.append(
                [
                    shops[shop_item[0]],
                    i,
                    floor,
                    *map(int, week),
                    flagged,
                    int(q[i, t - 1]),
                    label,
                    int(min(q[i, t : t + 14]) > 0),
                ]
            )
        offline["windows"].append(
            {
                "start": str(
                    (pd.Timestamp("2025-06-01") + pd.Timedelta(days=t)).date()
                ),
                "items": batch,
            }
        )
    return offline


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    x = prepare(args.cache)
    f = HERE / "windows.json.gz"
    print(
        {k: v for k, v in x.items() if k != "windows"},
        len(x["windows"]),
        [len(q["items"]) for q in x["windows"]],
    )
    if args.check:
        require(
            x == json.loads(gzip.decompress(f.read_bytes())), "source windows changed"
        )
    else:
        f.write_bytes(
            gzip.compress(json.dumps(x, separators=(",", ":")).encode(), mtime=0)
        )
