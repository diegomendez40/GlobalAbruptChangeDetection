"""Synthetic signals and causal mean-shift detection."""

import math
import random
from collections import deque
from dataclasses import dataclass
from statistics import fmean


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


def scores(values, window):
    """Yield (index, absolute difference of adjacent means) after warm-up."""
    if not isinstance(window, int) or window < 1:
        raise ValueError("window must be a positive integer")
    history = deque(maxlen=2 * window)
    for index, value in enumerate(values):
        history.append(value)
        if len(history) == history.maxlen:
            samples = tuple(history)
            yield index, abs(fmean(samples[window:]) - fmean(samples[:window]))


def alarms(scored, threshold, cooldown):
    """Emit an alarm on threshold crossings, at least cooldown samples apart."""
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be finite and positive")
    if not isinstance(cooldown, int) or cooldown < 0:
        raise ValueError("cooldown must be a nonnegative integer")
    high = False
    next_allowed = 0
    for index, score in scored:
        if not high and score >= threshold and index >= next_allowed:
            yield index
            next_allowed = index + cooldown
        high = score >= threshold


@dataclass(frozen=True)
class Metrics:
    delays: tuple[int, ...]
    missed: int
    false_alarms: int


def evaluate(changes, alerts, tolerance):
    """Match each alarm to at most one change, earliest eligible event first."""
    if not isinstance(tolerance, int) or tolerance < 0:
        raise ValueError("tolerance must be a nonnegative integer")
    pending = deque(sorted(changes))
    delays = []
    missed = false_alarms = 0
    for alert in sorted(alerts):
        while pending and pending[0] + tolerance < alert:
            pending.popleft()
            missed += 1
        if pending and pending[0] <= alert:
            delays.append(alert - pending.popleft())
        else:
            false_alarms += 1
    return Metrics(tuple(delays), missed + len(pending), false_alarms)
