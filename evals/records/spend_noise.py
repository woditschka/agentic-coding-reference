"""Measure how far a sweep's spend moves by chance."""

import json
import math
import random
import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from pages.page_text import scrub

from records.json_values import finite
from records.run_records import DEV_LABEL_PREFIX, Run, version_key

# One (task, version, pin, delivery spend) reading of a rep with a known spend.
SpendReading = tuple[str, str, str, float]
NOISE_MIN_REPS = 3
# A pin is read once every task priced on it holds this many cells.
NOISE_MIN_CELLS = 3
NOISE_ARM_REPS = 3
NOISE_DRAWS = 20_000
NOISE_SEED = 20261128
NOISE_QUANTILE = 0.95
NOISE_Z = 1.96
NOISE_RISES = (0.30, 0.15)


NoiseCells = dict[str, list[list[float]]]


def _pin_cells(rows: list[SpendReading], pin: str) -> NoiseCells:
    """Group one pin's readings into per-task cells of three or more priced reps."""
    cells: dict[tuple[str, str], list[float]] = {}
    for task, version, row_pin, spend in rows:
        if row_pin == pin:
            cells.setdefault((task, version), []).append(spend)
    by_task: NoiseCells = {}
    for (task, _version), spends in sorted(cells.items()):
        if len(spends) >= NOISE_MIN_REPS and statistics.median(spends) > 0:
            by_task.setdefault(task, []).append(spends)
    return by_task


class NoiseBasis(NamedTuple):
    """The pin the chance ranges read, its cells, and a newer pin passed over."""

    pin: str
    cells: NoiseCells
    # The newest pin, when it holds too few cells of a task to be read.
    passed_over: str | None = None


def noise_basis(readings: Iterable[SpendReading]) -> NoiseBasis | None:
    """Choose the newest pin with three cells of each of its tasks, else the newest pin."""
    rows = list(readings)
    newest: dict[str, tuple[int, tuple[int, ...] | str]] = {}
    for _task, version, pin, _spend in rows:
        newest[pin] = max(newest.get(pin, version_key(version)), version_key(version))
    pins = sorted(newest, key=lambda pin: (newest[pin], pin), reverse=True)
    if not pins:
        return None
    for pin in pins:
        cells = _pin_cells(rows, pin)
        tasks = {row[0] for row in rows if row[2] == pin}
        if all(len(cells.get(task, ())) >= NOISE_MIN_CELLS for task in tasks):
            return NoiseBasis(pin, cells, pins[0] if pin != pins[0] else None)
    return NoiseBasis(pins[0], _pin_cells(rows, pins[0]))


def task_half_widths(cells: NoiseCells) -> dict[str, float]:
    """Return each task's 95% half-width of a three-against-three cost delta."""
    # The median within-cell coefficient of variation, carried to the
    # difference of two three-rep means by a normal approximation.
    scale = NOISE_Z * math.sqrt(2 / NOISE_ARM_REPS)
    return {
        task: scale
        * statistics.median(statistics.stdev(c) / statistics.mean(c) for c in found)
        for task, found in cells.items()
    }


@dataclass(frozen=True, slots=True)
class SweepNoise:
    """How far the total of a three-rep sweep moves by chance, and what the threshold catches."""

    threshold: float
    # The share of resampled sweeps past the threshold, per true rise.
    caught: dict[float, float]


def sweep_noise(cells: NoiseCells) -> SweepNoise | None:
    """Resample two arms of three rep-sets and return the 95th percentile of their ratio of means."""
    # Each rep is normalised by its cell's median, so a task's pool holds the
    # spread and no version's level. A rep-set draws one rep per task at the
    # task's median cell level. The seed is fixed and each pool is sorted, so
    # the figure is a record of the reps and not of the order they are read in.
    if not cells:
        return None
    pools = [
        (
            statistics.median(statistics.median(c) for c in found),
            sorted(spend / statistics.median(c) for c in found for spend in c),
        )
        for _task, found in sorted(cells.items())
    ]
    rng = random.Random(NOISE_SEED)

    def arm() -> float:
        return sum(
            level * rng.choice(pool)
            for _ in range(NOISE_ARM_REPS)
            for level, pool in pools
        )

    ratios = sorted(arm() / arm() for _ in range(NOISE_DRAWS))
    threshold = ratios[int(NOISE_QUANTILE * NOISE_DRAWS)] - 1
    caught = {
        rise: sum(1 for r in ratios if r * (1 + rise) > 1 + threshold) / NOISE_DRAWS
        for rise in NOISE_RISES
    }
    return SweepNoise(threshold, caught)


def _run_readings(runs: list[Run]) -> list[SpendReading]:
    """Return the priced tagged reps as noise readings."""
    return [
        (r.task, r.version, r.model_requested, r.agent_spend)
        for r in runs
        if r.spend_known and not r.version.startswith(DEV_LABEL_PREFIX)
    ]


def noise_bullet(runs: list[Run]) -> list[str]:
    """Render the legend line of each task's chance range, or nothing without three-rep cells."""
    basis = noise_basis(_run_readings(runs))
    widths = task_half_widths(basis.cells) if basis else {}
    if not (basis and widths):
        return []
    ranges = ", ".join(f"{scrub(task)} ±{w:.0%}" for task, w in sorted(widths.items()))
    return [
        "- By chance alone a three-against-three Δ moves within these ranges, 95%"
        f" of the time: {ranges}. They read the cells on the `{scrub(basis.pin)}`"
        " pin (README § Per-task noise)."
    ]


def noise_report(data_path: Path) -> str:
    """Render the acceptance threshold and the per-task ranges from the trend data file."""
    reps = json.loads(data_path.read_text(encoding="utf-8"))["reps"]
    # A rep marked priced without a usable figure is left out, as an unpriced one.
    basis = noise_basis(
        (r["task"], r["version"], r["model_pin"], spend)
        for r in reps
        if r["spend_known"] and (spend := finite(r.get("agent_spend_usd"))) is not None
    )
    noise = sweep_noise(basis.cells) if basis else None
    if basis is None or noise is None:
        return "no cell of three or more priced reps on record"
    cells = basis.cells
    passed = (
        f" ({basis.passed_over} holds fewer than {NOISE_MIN_CELLS} cells of a task)"
        if basis.passed_over
        else ""
    )
    lines = [
        f"pin: {basis.pin}{passed}",
        f"tasks pooled: {len(cells)}",
        f"sweep total threshold: +{noise.threshold:.1%}",
    ]
    lines += [
        f"a {rise:.0%} rise in the total is caught in {share:.0%} of sweeps"
        for rise, share in noise.caught.items()
    ]
    lines += [
        f"{task}: ±{width:.0%} over {len(cells[task])} cells"
        for task, width in sorted(task_half_widths(cells).items())
    ]
    return "\n".join(lines)
