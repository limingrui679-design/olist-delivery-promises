"""Build an order-level extract without order IDs, customer IDs or street locations."""

import argparse
import gzip
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def build(archive, out):
    spec = json.loads((ROOT / "data/source.json").read_text())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != spec["sha256"]:
        raise ValueError("Archive hash differs from the pinned Olist v2 release")
    with zipfile.ZipFile(archive) as z:

        def read(name, cols):
            return pd.read_csv(z.open("olist_" + name + "_dataset.csv"), usecols=cols)

        orders = read(
            "orders",
            [
                "order_id",
                "customer_id",
                "order_purchase_timestamp",
                "order_delivered_customer_date",
                "order_estimated_delivery_date",
                "order_status",
            ],
        )
        customers = read("customers", ["customer_id", "customer_state"])
        sellers = read("sellers", ["seller_id", "seller_state"])
        items = read("order_items", ["order_id", "seller_id"])
    routes = items.merge(sellers, on="seller_id", validate="many_to_one")
    routes = (
        routes[["order_id", "seller_state"]]
        .drop_duplicates()
        .sort_values(["order_id", "seller_state"])
    )
    origins = routes.groupby("order_id").seller_state.agg(
        lambda x: x.iloc[0] if len(x) == 1 else "MULTI"
    )
    df = orders.merge(
        customers, on="customer_id", how="left", validate="many_to_one"
    ).join(origins, on="order_id")
    if len(df) != len(orders) or not df.order_id.is_unique:
        raise ValueError("Source order cardinality changed")
    result = pd.DataFrame(
        {
            "purchase": pd.to_datetime(df.order_purchase_timestamp).dt.date,
            "origin": df.seller_state.fillna("UNKNOWN"),
            "destination": df.customer_state.fillna("UNKNOWN"),
            "promised": pd.to_datetime(df.order_estimated_delivery_date).dt.date,
            "delivered": pd.to_datetime(df.order_delivered_customer_date).dt.date,
            "status": df.order_status,
        }
    )
    result = result.sort_values(list(result), na_position="last").reset_index(drop=True)
    out.mkdir(parents=True, exist_ok=True)
    payload = result.to_csv(index=False, lineterminator="\n").encode()
    (out / "orders.csv.gz").write_bytes(gzip.compress(payload, mtime=0))
    (out / "receipt.json").write_text(
        json.dumps(
            {
                "orders": len(result),
                "items": len(items),
                "observed_signed_deliveries": int(result.delivered.notna().sum()),
                "purchase_start": str(result.purchase.min()),
                "purchase_end": str(result.purchase.max()),
                "sha256_uncompressed": hashlib.sha256(payload).hexdigest(),
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--archive", type=Path, default=ROOT / ".cache/olist.zip")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--out", type=Path, default=ROOT / "data")
    a = p.parse_args()
    if a.fetch and not a.archive.exists():
        a.archive.parent.mkdir(parents=True, exist_ok=True)
        url = json.loads((ROOT / "data/source.json").read_text())["url"]
        subprocess.run(
            ["curl", "-fL", "--retry", "3", url, "-o", str(a.archive)], check=True
        )
    build(a.archive, a.out)
