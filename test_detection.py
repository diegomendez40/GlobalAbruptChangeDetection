import random
import unittest

from detection import Metrics, alarms, evaluate, scores, simulate


class SignalTests(unittest.TestCase):
    def test_seed_is_local_and_repeatable(self):
        state = random.getstate()
        self.assertEqual(simulate(1), simulate(1))
        self.assertNotEqual(simulate(1), simulate(2))
        self.assertEqual(random.getstate(), state)

    def test_known_change(self):
        signal = simulate(42, length=5, at=2, noise=0)
        self.assertEqual(signal.values, (0, 0, 2, 2, 2))
        self.assertEqual(signal.changes, (2,))

    def test_invalid_parameters(self):
        for params in ({"at": 0}, {"at": 200}, {"noise": -1}, {"shift": 0}):
            with self.assertRaises(ValueError):
                simulate(42, **params)

    def test_controls_have_no_persistent_change(self):
        for scenario, expected, changes in (
            ("fall", (0, 0, -2, -2), (2,)),
            ("spike", (0, 0, 2, 0), ()),
            ("stable", (0, 0, 0, 0), ()),
        ):
            series = simulate(1, scenario, length=4, at=2, noise=0)
            self.assertEqual((series.values, series.changes), (expected, changes))
        with self.assertRaises(ValueError):
            simulate(1, "other")

class DetectorTests(unittest.TestCase):
    def test_step_and_warmup(self):
        self.assertEqual(list(scores([0, 0, 0, 2, 2, 2, 2], 2)),
                         [(3, 1), (4, 2), (5, 1), (6, 0)])
        self.assertEqual(list(scores([1, 2, 3], 2)), [])
        with self.assertRaises(ValueError):
            list(scores([1], 0))

    def test_no_future_samples(self):
        data = simulate(2).values
        prefix = list(scores(iter(data[:120]), 8))
        self.assertEqual(prefix, list(scores(data, 8))[:len(prefix)])

    def test_crossings_and_cooldown(self):
        stream = enumerate([0, 1, 2, 0, 2, 0, 1, 1, 1, 1, 1, 1])
        self.assertEqual(list(alarms(stream, 1, 5)), [1, 6])
        for threshold, cooldown in [(0, 1), (1, -1), (float("nan"), 1)]:
            with self.assertRaises(ValueError):
                list(alarms([], threshold, cooldown))

class EvaluationTests(unittest.TestCase):
    def test_early_duplicate_late_and_boundary_alarms(self):
        result = evaluate([10, 20, 30, 40], [9, 10, 11, 23, 34], 3)
        self.assertEqual(result, Metrics((0, 3), 2, 3))

    def test_overlapping_windows_share_no_alarms(self):
        self.assertEqual(evaluate([3, 4], [5], 2), Metrics((2,), 1, 0))
        self.assertEqual(evaluate([], [3], 2), Metrics((), 0, 1))
        self.assertEqual(evaluate([3], [], 2), Metrics((), 1, 0))
        with self.assertRaises(ValueError):
            evaluate([], [], -1)
