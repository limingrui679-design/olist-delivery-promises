"""Show the promise-length/service frontier from the untouched primary test period."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from tools.prepare import ROOT


def main():
    f = pd.read_csv(ROOT / "results/policies.csv").query("period=='test'")
    fig, ax = plt.subplots(figsize=(8.3, 4.6), layout="constrained")
    for label, g in f.groupby("method"):
        g = g.sort_values("q")
        ax.plot(
            g.promise_days,
            g.on_time_pct,
            marker="D" if label == "historical" else "o",
            label="quantile forest" if label == "quantile_tree" else label.replace("_", " "),
            linewidth=1.7,
        )
    ax.axhline(90, color="#526779", linestyle="--", linewidth=0.8)
    ax.set(
        xlabel="Average promise at checkout (calendar days)",
        ylabel="Delivered by promised date (%)",
        title="Brazilian marketplace delivery commitments · April–June 2018",
    )
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(ncol=2, fontsize=8, frameon=False)
    fig.savefig(ROOT / "results/frontier.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    main()
