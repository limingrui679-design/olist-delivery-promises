import unittest

import numpy as np
import pandas as pd

from comparisons.cold_start import FIELDS, cold_quotes, correction, score


class ColdStart(unittest.TestCase):
    def setUp(self):
        self.source = pd.DataFrame(
            {
                "transit": [6, 8, 15, 17, 400],
                "original": [5, 5, 11, 11, 7],
                "origin": ["AA"] * 5,
                "destination": ["BB"] * 4 + ["CC"],
            }
        )
        self.checkouts = pd.DataFrame(
            {
                "original": [5, 25, 50],
                "origin": ["AA"] * 3,
                "destination": ["CC"] * 3,
            }
        )

    def test_target_outcomes_cannot_change_predictions(self):
        first = cold_quotes(self.source, self.checkouts[FIELDS], "CC")
        self.source.loc[4, "transit"] = 1
        second = cold_quotes(self.source, self.checkouts[FIELDS], "CC")
        for a, b in zip(first, second):
            np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(first[0], [8, 17, 17])
        np.testing.assert_array_equal(first[1], [8, 28, 53])

    def test_bands_without_support_use_source_prior(self):
        self.source["transit"] = self.source.original - 4
        np.testing.assert_array_equal(
            correction(self.source, np.array([1, 100])), [0, 96]
        )
        with self.assertRaises(ValueError):
            cold_quotes(self.source, self.checkouts, "DD")

    def test_all_unresolved_completion_patterns(self):
        df = pd.DataFrame(
            {
                "original": [5, 9, 11, 6],
                "new": [8, 8, 12, 6],
                "valid": [True, False, False, False],
                "transit": [7, np.nan, np.nan, np.nan],
            }
        )
        record = score(df, "new")
        self.assertEqual((record["low_pp"], record["high_pp"]), (0, 50))
        df.loc[1, "new"] = 13
        with self.assertRaises(ValueError):
            score(df, "new")

    def test_independent_pooling_calculation(self):
        history = self.source.iloc[:4].copy()
        # Explicit distribution: 100 prior units plus observations from this band.
        prior = list(history.transit - history.original) * 25
        original = np.arange(0, 26)
        expected = []
        for d in original:
            group = history[history.original // 7 == d // 7]
            sample = sorted(prior + list(group.transit - group.original))
            q = sample[int(np.ceil(0.95 * len(sample))) - 1]
            expected.append(np.clip(d + q, 0, d + 3))
        np.testing.assert_array_equal(correction(history, original), expected)
