import importlib.util
import unittest
from datetime import timedelta
from itertools import combinations, product
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "replay", Path(__file__).with_name("check.py")
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class TestAllowance(unittest.TestCase):
    def test_all_orders_within_a_day(self):
        checked = 0
        for size in range(1, 8):
            for bits in product(range(2), repeat=size):
                for larger in range(size + 1):
                    all_cases = [sum(v) for v in combinations(bits, larger)]
                    self.assertEqual(
                        mod.endpoints(bits, larger), (min(all_cases), max(all_cases))
                    )
                    checked += 1
        self.assertEqual(checked, 1792)
        with self.assertRaises(ValueError):
            mod.endpoints([1, 2], 1)
        with self.assertRaises(ValueError):
            mod.endpoints([1], 2)

    def test_unknown_dates_and_half_day_carry(self):
        orders = [
            (mod.APR, "X", 1, mod.APR + timedelta(days=2), True),
            (mod.JUL, "X", 2, None, False),
        ]
        result = mod.guarded(orders, ["X"], {"X": 4}, 1, (2, 0))
        self.assertEqual(result, [[[1, 0, 0, 0, 0, 0]], [[1, 1, 1, 1, 0, 1]]])
        with self.assertRaises(ValueError):
            mod.guarded(orders, ["X"], {"X": 4}, 1, (2, 1))
        counts = mod.score({(2, None): 2, (2, 2): 3, (2, 1): 4}, 1, 0, 1)
        self.assertEqual(counts, [9, 0, 3, 0, 2, 0, 9])

    def test_cutoff_and_selection(self):
        purchases = [
            (mod.JAN, "A", 3, mod.APR, True),
            (mod.JAN, "B", 3, mod.APR - timedelta(days=1), False),
        ]
        calibration = mod.cohorts(purchases)[0]
        self.assertEqual(calibration["A"][(3, None)], 1)
        self.assertEqual(calibration["B"][(3, (mod.APR - mod.JAN).days - 1)], 1)
        scores = [[0, 0, 0, 0, 5], [1, -1, 1, 1, 5], [2, 1, 6, 6, 5]]
        self.assertEqual(mod.pick(scores, 2, False), 1)
        self.assertEqual(mod.pick(scores, 2, True), 0)
        self.assertEqual(mod.pick(scores, 3, True), 2)
        with self.assertRaises(ValueError):
            mod.stats([[1] * 7])


if __name__ == "__main__":
    unittest.main()
