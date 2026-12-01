import unittest

import numpy as np
import pandas as pd

from promise.policies import RoutePolicy, training
from tools.study import metrics, select


class Policy(unittest.TestCase):
    def test_fallback_and_monotonicity(self):
        f = pd.DataFrame(
            {
                "origin": ["A"] * 3 + ["B"] * 4,
                "destination": ["Z"] * 3 + ["Y"] * 4,
                "transit": [1, 2, 3, 20, 25, 26, 27],
            }
        )
        m = RoutePolicy.fit(f, regional_prior=1, route_prior=1)
        new = pd.DataFrame(
            {"origin": ["A", "X", "X"], "destination": ["Z", "Z", "NEW"]}
        )
        result = m.predict(new)
        np.testing.assert_equal(result["route"][2], result["national"][2])
        np.testing.assert_equal(result["route"][1], result["destination"][1])
        self.assertTrue((np.diff(result["route"], axis=1) >= 0).all())

    def test_label_visibility_and_maturity(self):
        x = pd.DataFrame(
            {
                "purchase": pd.to_datetime(
                    ["2017-10-01", "2017-12-25", "2017-10-01", "2017-10-02"]
                ),
                "delivered": pd.to_datetime(
                    ["2017-12-31", "2017-12-26", "2018-01-01", None]
                ),
                "valid": [True, True, True, False],
            }
        )
        self.assertEqual(training(x, "2018-01-01").index.to_list(), [0])

    def test_joint_service_target_and_denominators(self):
        choices = pd.DataFrame(
            {
                "method": ["national", "route", "historical"],
                "q": [0.9, 0.9, 0],
                "on_time_pct": [93, 92, 99],
                "worst_state_pct": [70, 86, 99],
                "promise_days": [13, 15, 24],
            }
        )
        self.assertEqual(select(choices).method, "route")
        f = pd.DataFrame({"transit": [10, 11, np.nan]})
        m = metrics(f, [10, 10, 10], [True, True, False])
        self.assertEqual(m["on_time_pct"], 50)
        self.assertAlmostEqual(m["strict_pct"], 100 / 3)
