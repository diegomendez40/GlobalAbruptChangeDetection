import random
import unittest

from detection import simulate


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
