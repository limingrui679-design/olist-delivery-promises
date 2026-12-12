import unittest

import numpy as np

from comparisons.quote_budget import capped_quotes


class QuoteBudgetTests(unittest.TestCase):
    def test_shortenings_and_equal_promises_survive(self):
        old = np.array([5, 10, 8])
        route = np.array([9, 8, 8])
        for budget, out in (
            (0, [5, 8, 8]),
            (2, [7, 8, 8]),
            (4, [9, 8, 8]),
            (None, [9, 8, 8]),
        ):
            np.testing.assert_array_equal(capped_quotes(old, route, budget), out)
        with self.assertRaises(ValueError):
            capped_quotes(old, route, -1)


class PublishedBoundsTests(unittest.TestCase):
    def test_uncapped_matches_original_paired_bounds_and_path_is_monotone(self):
        import csv
        from pathlib import Path

        root = Path(__file__).resolve().parents[1] / "comparisons"
        with (root / "receipt-bounds.csv").open() as fp:
            original = {
                (r["period"], r["route_quantile"]): r for r in csv.DictReader(fp)
            }
        with (root / "quote-budget.csv").open() as fp:
            rows = list(csv.DictReader(fp))
        for key in {(r["period"], r["quantile"]) for r in rows}:
            group = [r for r in rows if (r["period"], r["quantile"]) == key]
            self.assertEqual(len(group), 7)
            self.assertEqual(group[0]["known_gains"], "0")
            self.assertEqual(
                {r["known_losses"] for r in group}, {original[key]["known_losses"]}
            )
            for field in ("average_quote", "known_gains", "low_pp", "high_pp"):
                observations = [float(r[field]) for r in group]
                self.assertEqual(observations, sorted(observations))
            self.assertEqual(original[key]["known_gains"], group[-1]["known_gains"])
            self.assertAlmostEqual(
                float(original[key]["lower_delta_pp"]),
                float(group[-1]["low_pp"]),
                places=3,
            )
            self.assertAlmostEqual(
                float(original[key]["upper_delta_pp"]),
                float(group[-1]["high_pp"]),
                places=3,
            )
