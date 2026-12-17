"""Synthetic signals and causal mean-shift detection."""

import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Series:
    values: tuple[float, ...]
    changes: tuple[int, ...]


SCENARIOS = ("rise", "fall", "stable", "spike")


def simulate(seed, scenario="rise", *, length=200, at=100, noise=0.5, shift=2.0):
    """Use matched Gaussian noise across scenarios for any given seed."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    if not 0 < at < length:
        raise ValueError("at must leave samples on both sides")
    if not math.isfinite(noise) or noise < 0:
        raise ValueError("noise must be finite and nonnegative")
    if not math.isfinite(shift) or shift <= 0:
        raise ValueError("shift must be finite and positive")
    rng = random.Random(seed)
    values = [rng.gauss(0, noise) for _ in range(length)]
    changes = ()
    if scenario in ("rise", "fall"):
        offset = shift if scenario == "rise" else -shift
        for i in range(at, length):
            values[i] += offset
        changes = (at,)
    elif scenario == "spike":
        values[at] += shift
    return Series(tuple(values), changes)
