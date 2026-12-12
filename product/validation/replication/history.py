"""Rebuild the earlier non-overlapping weekly panel from UCI Online Retail II."""
import argparse
import hashlib
import io
import sys
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
DIGEST = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"
START = date(2009, 12, 7)


def project(archive, root):
    sys.path.insert(0, str(root.resolve()))
    from replenishment.prepare import code, disposition

    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected unmodified UCI Online Retail II archive")
    with zipfile.ZipFile(archive) as z:
        data = io.BytesIO(z.read("online_retail_II.xlsx"))
    book = openpyxl.load_workbook(data, read_only=True, data_only=True)
    rows = book["Year 2009-2010"].values
    assert tuple(next(rows)) == ("Invoice", "StockCode", "Description", "Quantity",
                                 "InvoiceDate", "Price", "Customer ID", "Country")
    counts = defaultdict(lambda: [0] * 52)
    for invoice, stock, _, units, stamp, price, _, country in rows:
        sku = code(stock)
        if disposition(code(invoice), sku, units, price, country) != "included":
            continue
        idx = (stamp.date() - START).days // 7
        if 0 <= idx < 52:
            counts[sku][idx] += int(units)
    book.close()
    chosen = sorted(k for k, values in counts.items() if 4 <= sum(v > 0 for v in values[:24]) <= 12)
    header = "sku," + ",".join(f"w{w + 1}" for w in range(52))
    return "\n".join([header] + [k + "," + ",".join(map(str, counts[k])) for k in chosen]) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    calculated = project(args.archive, args.root).encode()
    file = HERE / "earlier.csv"
    if args.check:
        if file.read_bytes() != calculated:
            raise SystemExit("Earlier panel mismatch")
    else:
        file.write_bytes(calculated)
    print(len(calculated.splitlines()) - 1, hashlib.sha256(calculated).hexdigest())
