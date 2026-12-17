"""Compare preselected thresholds on matched synthetic runs."""

import argparse
import csv
import sys
from dataclasses import asdict, dataclass, fields
from statistics import fmean

from detection import SCENARIOS, alarms, evaluate, scores, simulate


@dataclass(frozen=True)
class Experiment:
    seed: int = 0
    runs: int = 20
    length: int = 200
    at: int = 100
    noise: float = 0.5
    shift: float = 2.0
    window: int = 10
    cooldown: int = 20
    tolerance: int = 15

    def __post_init__(self):
        if self.runs < 1:
            raise ValueError("runs must be positive")
        if self.window < 1 or 2 * self.window > self.at + 1:
            raise ValueError("need two full windows by the change sample")
        if self.at + self.tolerance >= self.length:
            raise ValueError("tolerance extends past the last sample")


def compare(config, thresholds):
    thresholds = tuple(thresholds)
    if not thresholds or len(set(thresholds)) != len(thresholds):
        raise ValueError("provide at least one threshold, without duplicates")
    for scenario in SCENARIOS:
        results = {level: [] for level in thresholds}
        for seed in range(config.seed, config.seed + config.runs):
            series = simulate(
                seed, scenario, length=config.length, at=config.at,
                noise=config.noise, shift=config.shift,
            )
            trace = list(scores(series.values, config.window))
            for level in thresholds:
                events = alarms(trace, level, config.cooldown)
                results[level].append(evaluate(series.changes, events, config.tolerance))

        for level, runs in results.items():
            delays = [delay for run in runs for delay in run.delays]
            yield {
                "scenario": scenario,
                "threshold": level,
                **asdict(config),
                "detections": len(delays),
                "missed": sum(run.missed for run in runs),
                "false_alarms": sum(run.false_alarms for run in runs),
                "mean_delay": round(fmean(delays), 3) if delays else None,
            }


def write_csv(output, config, thresholds):
    rows = list(compare(config, thresholds))
    writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Write one CSV row per scenario and threshold to stdout.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    descriptions = {
        "seed": "first seed in the consecutive range",
        "runs": "number of seeds per scenario",
        "length": "samples per series",
        "at": "zero-based step or spike index",
        "noise": "Gaussian noise standard deviation",
        "shift": "absolute step or spike size",
        "window": "samples per trailing window",
        "cooldown": "minimum samples between alarms",
        "tolerance": "maximum accepted delay in samples",
    }
    for field in fields(Experiment):
        parser.add_argument(
            f"--{field.name}", type=field.type, default=field.default,
            help=descriptions[field.name],
        )
    parser.add_argument(
        "--thresholds", type=float, nargs="+", default=[0.6, 1.0, 1.5],
        help="positive thresholds to evaluate",
    )
    options = vars(parser.parse_args())
    levels = options.pop("thresholds")
    try:
        write_csv(sys.stdout, Experiment(**options), levels)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
