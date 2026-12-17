import csv
import io
import subprocess
import sys
import unittest

from benchmark import Experiment, compare, write_csv


class BenchmarkTests(unittest.TestCase):
    def test_matched_runs_and_order_independence(self):
        config = Experiment(seed=42, runs=3)
        rows = list(compare(config, [1, 2]))
        reversed_rows = list(compare(config, [2, 1]))
        self.assertCountEqual(rows, reversed_rows)
        self.assertEqual(len(rows), 8)
        for row in rows:
            expected = 3 if row["scenario"] in ("rise", "fall") else 0
            self.assertEqual(row["detections"] + row["missed"], expected)

    def test_csv_has_empty_delay_when_no_events_match(self):
        output = io.StringIO()
        write_csv(output, Experiment(runs=1), [100])
        rows = list(csv.DictReader(io.StringIO(output.getvalue())))
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["mean_delay"] == "" for row in rows))

    def test_invalid_experiment(self):
        for params in ({"runs": 0}, {"window": 101}, {"at": 199}):
            with self.assertRaises(ValueError):
                Experiment(**params)
        for levels in ([], [1, 1]):
            with self.assertRaises(ValueError):
                list(compare(Experiment(), levels))

class CommandTests(unittest.TestCase):
    def test_invalid_threshold_exits_without_partial_csv(self):
        result = subprocess.run(
            [sys.executable, "benchmark.py", "--thresholds", "1", "nan"],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("threshold", result.stderr)

    def test_noiseless_end_to_end(self):
        command = [
            sys.executable, "benchmark.py", "--seed", "11", "--runs", "2",
            "--noise", "0", "--window", "10", "--thresholds", "1",
        ]
        output = subprocess.check_output(command, text=True)
        self.assertEqual(output, subprocess.check_output(command, text=True))
        rows = list(csv.DictReader(io.StringIO(output)))
        self.assertEqual([row["scenario"] for row in rows], ["rise", "fall", "stable", "spike"])
        for row in rows:
            step = row["scenario"] in ("rise", "fall")
            self.assertEqual(row["seed"], "11")
            self.assertEqual(row["detections"], "2" if step else "0")
            self.assertEqual(row["mean_delay"], "4.0" if step else "")
            self.assertEqual(row["false_alarms"], "0")
            self.assertEqual(row["missed"], "0")
