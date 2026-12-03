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
