"""Discrete calendar-day policies for a purchase-time delivery promise."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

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
    """Independent quantile learning reference with order-time states and calendar terms."""
    origin = {s: i for i, s in enumerate(sorted(train.origin.unique()))}
    dest = {s: i for i, s in enumerate(sorted(train.destination.unique()))}

    def features(df):
        return np.column_stack(
            (
                df.origin.map(origin),
                df.destination.map(dest),
                df.purchase.dt.dayofweek,
                df.purchase.dt.month,
            )
        )

    a, b = features(train), features(batch)
    cols = []
    for q in QUANTILES:
        model = HistGradientBoostingRegressor(
            loss="quantile",
            quantile=q,
            categorical_features=[True, True, False, False],
            min_samples_leaf=100,
            max_leaf_nodes=12,
            max_iter=65,
            random_state=915,
        )
        model.fit(a, train.transit)
        cols.append(np.maximum(0, np.ceil(np.round(model.predict(b), 7))).astype(int))
    return np.maximum.accumulate(np.column_stack(cols), axis=1)
