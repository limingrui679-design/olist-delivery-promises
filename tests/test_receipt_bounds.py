import itertools
import unittest

import numpy as np

from comparisons.receipt_bounds import bounds


class BoundsTest(unittest.TestCase):
    def test_extrema_are_attainable_on_the_same_orders(self):
        old = np.array([2, 4, 2, 1])
        new = np.array([4, 2, 2, 3])
        lo, hi = bounds(
            old,
            new,
            np.array([np.nan, np.nan, np.nan, 2]),
            np.array([False] * 3 + [True]),
        )[-2:]
        deltas = []
        for possible in itertools.product([0, 1, 2, 3, 4, 5, np.inf], repeat=3):
            actual = np.array([*possible, 2])
            deltas.append(np.mean(actual <= new) - np.mean(actual <= old))
        self.assertEqual((lo, hi), (min(deltas), max(deltas)))

    def test_terminal_orders_remain_in_denominator_and_make_zero_contribution(self):
        old, new = [1, 3, 3, 1], [3, 1, 1, 3]
        known = np.array([True, False, False, False])
        fixed = np.array([False, True, False, True])
        values = [2, np.nan, np.nan, np.nan]
        self.assertEqual(
            bounds(old, new, values, known, fixed_failures=fixed)[-2:], (0, 0.25)
        )
        with self.assertRaises(ValueError):
            bounds(old, new, values, known, fixed_failures=known)
        with self.assertRaises(ValueError):
            bounds(old, new, values, known.astype(int))
