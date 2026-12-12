"""Render missing-receipt bounds for route promises under capped extensions."""

import pandas as pd
import matplotlib.pyplot as plt
from tools.prepare import ROOT

data = pd.read_csv(ROOT / "comparisons/quote-budget.csv").query("quantile == .95")
fig, axes = plt.subplots(1, 2, figsize=(12, 4.1), sharex=True, sharey=True)
fig.set_facecolor("#faf8f4")
fig.subplots_adjust(left=0.11, right=0.96, top=0.68, bottom=0.19, wspace=0.12)
fig.text(
    0.055,
    0.89,
    "How many extra days can checkout add?",
    fontsize=23,
    fontfamily="DejaVu Serif",
    color="#202b3e",
)
fig.text(
    0.056,
    0.795,
    "Possible change in on-time delivery across all comparable orders · percentage points · 95th-percentile route model",
    fontsize=10,
    color="#566171",
)
for ax, (period, d) in zip(axes, data.groupby("period", sort=False), strict=True):
    ax.set_facecolor("#faf8f4")
    x = range(len(d))
    ax.fill_between(x, d.low_pp, d.high_pp, color="#e1d6f6")
    ax.plot(x, d.low_pp, color="#744bb6", lw=1.7)
    ax.plot(x, d.high_pp, color="#744bb6", lw=1.7)
    ax.axhline(0, color="#687380", linestyle=":", lw=1)
    ax.set_xticks(list(x), d.allowance.replace({"open": "Open"}))
    ax.set_title(
        {"test": "April–June", "replication": "July–August"}[period],
        fontsize=12,
        loc="left",
    )
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors="#566171")
    ax.set_xlabel("Maximum extension (days)", color="#566171")
axes[0].set_ylabel("On-time change (pp)")
fig.savefig(ROOT / "comparisons/quote-cap.png", dpi=150)
