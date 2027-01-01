import random

from django.test import SimpleTestCase

from planner.errors import PlanError
from planner.optimizer import drop_minor_stops, plan_fuel


def brute_force(stops, total, max_range):
    """Exact answer by trying every whole purchase amount (small integer cases only)."""
    miles = [m for m, _ in stops] + [total]
    best = {0: 0}  # fuel in tank -> cheapest cost
    for i, (mile, price) in enumerate(stops):
        after = {}
        for fuel, cost in best.items():
            for level in range(fuel, max_range + 1):
                left = level - (miles[i + 1] - mile)
                if left >= 0:
                    value = cost + (level - fuel) * price
                    after[left] = min(value, after.get(left, value))
        best = after
    return min(best.values()) if best else None


class OptimizerTests(SimpleTestCase):
    def test_matches_brute_force(self):
        random.seed(1)
        for _ in range(500):
            total = random.randint(5, 40)
            miles = sorted({0, *random.sample(range(1, total), random.randint(1, min(8, total - 1)))})
            stops = [(m, random.randint(1, 9)) for m in miles]
            expected = brute_force(stops, total, 10)
            if expected is None:
                with self.assertRaises(PlanError):
                    plan_fuel(stops, total, 10, 1)
                continue
            actual = sum(g * stops[i][1] for i, g in plan_fuel(stops, total, 10, 1))
            self.assertAlmostEqual(actual, expected, msg=f"{stops} total={total}")

    def test_buys_just_enough_to_reach_cheaper_station(self):
        self.assertEqual(plan_fuel([(0, 4.0), (100, 3.0)], 600, 500, 10), [(0, 10.0), (1, 50.0)])

    def test_gap_longer_than_range(self):
        with self.assertRaises(PlanError):
            plan_fuel([(0, 3.0)], 900, 500, 10)

    def test_skips_stop_that_saves_only_cents(self):
        stops = [(0, 3.00), (490, 2.99)]
        self.assertEqual(len(plan_fuel(stops, 500, 500, 10)), 2)
        self.assertEqual(drop_minor_stops(stops, 500, 500, 10, 2), [(0, 50.0)])
