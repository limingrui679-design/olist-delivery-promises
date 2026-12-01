"""Discrete calendar-day policies for a purchase-time delivery promise."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.tree import ExtraTreeRegressor

QUANTILES = (0.80, 0.85, 0.90, 0.95, 0.975)


def training(orders, cutoff):
    cutoff = pd.Timestamp(cutoff)
    age = (cutoff - orders.purchase).dt.days
    eligible = (
        (orders.purchase >= "2017-01-01")
        & (age >= 60)
        & (orders.delivered < cutoff)
        & orders.valid
    )
    return orders.loc[eligible].copy()


def quantiles(cdf, levels=QUANTILES):
    return np.searchsorted(cdf, levels, side="left").clip(0, len(cdf) - 1)


@dataclass
class RoutePolicy:
    national: np.ndarray
    regions: dict
    routes: dict

    @classmethod
    def fit(cls, train, regional_prior=100, route_prior=50):
        if len(train) == 0 or regional_prior <= 0 or route_prior <= 0:
            raise ValueError(
                "Historical observations and positive pooling weights required"
            )
        duration = train.transit.to_numpy(dtype=int)
        if (duration < 0).any():
            raise ValueError("Negative delivery duration")
        size = int(duration.max()) + 1
        national = np.bincount(duration, minlength=size).cumsum() / len(train)

        def pooled(group, prior, size_prior):
            counts = np.bincount(group.transit.astype(int), minlength=size).cumsum()
            return (counts + size_prior * prior) / (len(group) + size_prior)

        regions = {
            k: pooled(g, national, regional_prior)
            for k, g in train.groupby("destination")
        }
        routes = {
            k: pooled(g, regions[k[1]], route_prior)
            for k, g in train.groupby(["origin", "destination"])
        }
        return cls(
            quantiles(national),
            {k: quantiles(v) for k, v in regions.items()},
            {k: quantiles(v) for k, v in routes.items()},
        )

    def predict(self, orders):
        national = np.tile(self.national, (len(orders), 1))
        regions = np.stack(
            [self.regions.get(s, self.national) for s in orders.destination]
        )
        routes = np.stack(
            [
                self.routes.get((o, d), self.regions.get(d, self.national))
                for o, d in zip(orders.origin, orders.destination)
            ]
        )
        return {"national": national, "destination": regions, "route": routes}


def tree_predictions(train, batch):
    """Estimate conditional duration CDFs using independent structure and leaf samples."""
    labels = train.transit.to_numpy(dtype=int)
    size = int(labels.max()) + 1
    order = np.random.default_rng(915).permutation(len(train))
    folds = np.array_split(order, 2)
    total = np.zeros((len(batch), size), dtype=float)
    for fold, structure in enumerate(folds):
        estimation = folds[1 - fold]
        grow = train.iloc[structure]
        medians = {
            key: grow.groupby(key).transit.median() for key in ("origin", "destination")
        }
        fallback = float(grow.transit.median())

        def features(frame, medians, fallback):
            return np.column_stack(
                (
                    frame.origin.map(medians["origin"]).fillna(fallback),
                    frame.destination.map(medians["destination"]).fillna(fallback),
                    frame.purchase.dt.dayofweek,
                    frame.purchase.dt.month,
                )
            )

        a, e, b = [
            features(frame, medians, fallback)
            for frame in (grow, train.iloc[estimation], batch)
        ]
        national = np.bincount(labels[estimation], minlength=size).cumsum() / len(
            estimation
        )
        for seed in range(8):
            tree = ExtraTreeRegressor(
                max_features=1,
                max_depth=10,
                min_samples_leaf=75,
                random_state=915 + 8 * fold + seed,
            )
            tree.fit(a, labels[structure])
            leaves = tree.apply(e)
            histogram = np.zeros((tree.tree_.node_count, size), dtype=int)
            np.add.at(histogram, (leaves, labels[estimation]), 1)
            cdf = (histogram.cumsum(axis=1) + 15 * national) / (
                histogram.sum(axis=1)[:, None] + 15
            )
            total += cdf[tree.apply(b)]
    distribution = np.round(total / 16, 12)
    return np.column_stack([(distribution < q).sum(axis=1) for q in QUANTILES])
