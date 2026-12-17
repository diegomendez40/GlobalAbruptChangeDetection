"""Synthetic signals and causal mean-shift detection."""

import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Series:
    values: tuple[float, ...]
    changes: tuple[int, ...]


def simulate(seed, *, length=200, at=100, noise=0.5, shift=2.0):
    """Generate an independent Gaussian noise trace with a step at index at."""
    if not 0 < at < length:
        raise ValueError("at must leave samples on both sides")
    if not math.isfinite(noise) or noise < 0:
        raise ValueError("noise must be finite and nonnegative")
    if not math.isfinite(shift) or shift <= 0:
        raise ValueError("shift must be finite and positive")
    rng = random.Random(seed)
    values = tuple(
        rng.gauss(0, noise) + (shift if i >= at else 0.0)
        for i in range(length)
    )
    return Series(values, (at,))
