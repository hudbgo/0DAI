import random
import unittest

from engine.inspection.comparison import PairedDifference, compare_quality


EQUAL = PairedDifference(0, 0, 0)


class ComparisonTest(unittest.TestCase):
    def test_a02_same_accuracy_different_families(self):
        candidate = [1] * 24 + [0] * 6
        control = [1] * 18 + [0] * 6 + [1] * 6
        self.assertEqual(sum(candidate), sum(control))
        deltas = [x - y for x, y in zip(candidate, control)]
        estimate = sum(deltas) / 30
        # La regla anterior habría avanzado a F por el empate puntual.
        self.assertLessEqual(abs(estimate), 0.02)

        # Un único grupo. Las cinco tareas comparten el patrón y las extracciones.
        rng = random.Random(20)
        samples = sorted(
            sum(deltas[rng.randrange(30)] for _ in range(30)) / 30
            for _ in range(10_000)
        )
        a = PairedDifference(estimate, samples[249], samples[9749])
        self.assertEqual(a, PairedDifference(0, -7 / 30, 7 / 30))
        self.assertEqual(
            compare_quality(a=a, f=EQUAL, b=a),
            {"outcome": "inconclusive", "criterion": "A", "compare_resources": False}
        )

    def test_precise_equivalence_allows_resources(self):
        for difference in (EQUAL, PairedDifference(0.003, -0.008, 0.009)):
            with self.subTest(difference=difference):
                self.assertEqual(
                    compare_quality(a=difference, f=difference, b=difference),
                    {"outcome": "equivalent", "criterion": None, "compare_resources": True}
                )

    def test_direction_and_priority(self):
        increase = PairedDifference(0.04, 0.03, 0.05)
        decrease = PairedDifference(-0.04, -0.05, -0.03)
        cases = [
            (increase, increase, decrease, "A", "superior"),
            (decrease, decrease, increase, "A", "regression"),
            (EQUAL, decrease, decrease, "F", "superior"),
            (EQUAL, increase, increase, "F", "regression"),
            (EQUAL, EQUAL, increase, "B", "superior"),
            (EQUAL, EQUAL, decrease, "B", "regression")
        ]
        for a, f, b, criterion, outcome in cases:
            with self.subTest(criterion=criterion, outcome=outcome):
                self.assertEqual(
                    compare_quality(a=a, f=f, b=b),
                    {"outcome": outcome, "criterion": criterion, "compare_resources": False}
                )

    def test_touching_either_margin_blocks_resources(self):
        for key, margin in (("a", 0.02), ("f", 0.01), ("b", 0.02)):
            for difference in (
                PairedDifference(0, 0, margin),
                PairedDifference(0, -margin, 0),
                PairedDifference(0.04, margin, 0.05),
                PairedDifference(-0.04, -0.05, -margin),
                PairedDifference(margin, margin, margin),
                PairedDifference(-margin, -margin, -margin)
            ):
                with self.subTest(key=key, difference=difference):
                    metrics = {"a": EQUAL, "f": EQUAL, "b": EQUAL}
                    metrics[key] = difference
                    result = compare_quality(**metrics)
                    self.assertEqual(result["criterion"], key.upper())
                    self.assertEqual(result["outcome"], "inconclusive")
                    self.assertFalse(result["compare_resources"])

    def test_uncertainty_stops_before_a_later_advantage(self):
        advantage = PairedDifference(0.06, 0.04, 0.08)
        for a in (
            PairedDifference(0.03, -0.01, 0.06),  # E10 de P20.
            PairedDifference(0.03, 0, 0.01),
            PairedDifference(0, 0.03, 0.06)
        ):
            with self.subTest(a=a):
                result = compare_quality(a=a, f=EQUAL, b=advantage)
                self.assertEqual(result["outcome"], "inconclusive")
                self.assertEqual(result["criterion"], "A")
                self.assertFalse(result["compare_resources"])

    def test_incomplete_or_invalid_measurements(self):
        for values in (
            (0, 0.02, -0.02), (float("nan"), 0, 0), (0, 0, float("inf")),
            (0, -1.01, 0), (0, 0, 1.01), (None, 0, 0), (True, 0, 0)
        ):
            with self.subTest(values=values), self.assertRaises(ValueError):
                PairedDifference(*values)
        with self.assertRaises(ValueError):
            compare_quality(a=PairedDifference(0.04, 0.03, 0.05), f=EQUAL, b=None)
