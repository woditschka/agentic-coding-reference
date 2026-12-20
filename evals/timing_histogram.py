"""Hold request durations as a sparse exponential histogram that merges and yields percentiles.

Bucket bounds follow the OpenTelemetry exponential histogram: bucket i holds
the durations in (BASE^(i/2^SCALE), BASE^((i+1)/2^SCALE)]. Each bucket also
carries the seconds and the tokens of its requests. Stdlib-only.
"""

import itertools
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, NamedTuple

MARKER = "agent-team/timing-histogram/v1"
BASE = 2
SCALE = 1
BUCKETS_PER_DOUBLING = 1 << SCALE
# The buckets a histogram may hold, from a millisecond to twelve days: a
# shorter request falls in the first, a longer one in the last.
FIRST_BUCKET, LAST_BUCKET = -20, 39
SECONDS_DIGITS = 1
# Each bucket's seconds are rounded on their own, so their sum may differ
# from the rounded total by half a unit of the last digit per bucket.
ROUNDING_SLACK = 0.5 * 10**-SECONDS_DIGITS
COLUMNS = ("index", "requests", "seconds", "output_tokens", "reasoning_tokens")


class Sample(NamedTuple):
    """One finished request: how long it took and the tokens it returned."""

    seconds: float
    output_tokens: int
    reasoning_tokens: int


class Bucket(NamedTuple):
    """The requests of one duration range, with their seconds and tokens."""

    number: int
    requests: int
    seconds: float
    output_tokens: int
    reasoning_tokens: int


def bucket_index(seconds: float) -> int:
    """Return the index of the bucket a duration falls in."""
    if seconds <= 0:
        raise ValueError(
            f"a request of {seconds} seconds has no bucket: a duration is above zero"
        )
    index = math.ceil(math.log2(seconds) * BUCKETS_PER_DOUBLING) - 1
    return min(max(index, FIRST_BUCKET), LAST_BUCKET)


def upper_bound(index: int) -> float:
    """Return the longest duration a bucket holds, in seconds."""
    return float(BASE ** ((index + 1) / BUCKETS_PER_DOUBLING))


@dataclass(frozen=True, slots=True)
class Histogram:
    """Request durations by bucket, in rising index order; an empty bucket is absent."""

    buckets: tuple[Bucket, ...]

    @property
    def count(self) -> int:
        """Return the requests in all buckets."""
        return sum(bucket.requests for bucket in self.buckets)

    @property
    def seconds(self) -> float:
        """Return the seconds of all requests."""
        return sum(bucket.seconds for bucket in self.buckets)

    def quantile(self, share: float) -> float | None:
        """Estimate the duration a share of the requests stay at or below; None when empty."""
        target = share * self.count
        below = 0
        for bucket in self.buckets:
            if below + bucket.requests >= target:
                low = math.log(upper_bound(bucket.number - 1))
                high = math.log(upper_bound(bucket.number))
                inside = (target - below) / bucket.requests
                return math.exp(low + (high - low) * inside)
            below += bucket.requests
        return None

    def as_json(self) -> dict[str, Any]:
        """Return the stored form: the marker, the totals, and one column per bucket field."""
        return {
            "schema": MARKER,
            "base": BASE,
            "scale": SCALE,
            "count": self.count,
            "sum_seconds": round(self.seconds, SECONDS_DIGITS),
            "index": [bucket.number for bucket in self.buckets],
            "requests": [bucket.requests for bucket in self.buckets],
            "seconds": [
                round(bucket.seconds, SECONDS_DIGITS) for bucket in self.buckets
            ],
            "output_tokens": [bucket.output_tokens for bucket in self.buckets],
            "reasoning_tokens": [bucket.reasoning_tokens for bucket in self.buckets],
        }


def _summed(rows: Iterable[Bucket]) -> Histogram:
    """Add up the rows that share an index."""
    by_index: dict[int, Bucket] = {}
    for row in rows:
        held = by_index.get(row.number, Bucket(row.number, 0, 0.0, 0, 0))
        by_index[row.number] = Bucket(
            row.number,
            held.requests + row.requests,
            held.seconds + row.seconds,
            held.output_tokens + row.output_tokens,
            held.reasoning_tokens + row.reasoning_tokens,
        )
    return Histogram(tuple(by_index[number] for number in sorted(by_index)))


def histogram_of(samples: Iterable[Sample]) -> Histogram:
    """Sort finished requests into buckets."""
    return _summed(
        Bucket(
            bucket_index(sample.seconds),
            1,
            sample.seconds,
            sample.output_tokens,
            sample.reasoning_tokens,
        )
        for sample in samples
    )


def relation_errors(stored: Mapping[str, Any]) -> list[str]:
    """Name each way the columns of a stored histogram disagree with one another."""
    columns = [stored[name] for name in COLUMNS]
    index, requests, seconds, output_tokens, reasoning_tokens = columns
    if len({len(column) for column in columns}) != 1:
        return ["the columns differ in length"]
    errors: list[str] = []
    if any(low >= high for low, high in itertools.pairwise(index)):
        errors.append("the bucket indexes do not rise strictly")
    if sum(requests) != stored["count"]:
        errors.append("count is not the sum of the requests column")
    if abs(sum(seconds) - stored["sum_seconds"]) > ROUNDING_SLACK * (len(index) + 1):
        errors.append("sum_seconds is not the sum of the seconds column")
    if any(
        reasoning > output
        for reasoning, output in zip(reasoning_tokens, output_tokens, strict=True)
    ):
        errors.append("a bucket holds more reasoning tokens than output tokens")
    return errors


def stored_histogram(stored: Mapping[str, Any]) -> Histogram:
    """Rebuild a histogram from its stored form, which the schema and the relations have passed."""
    return Histogram(
        tuple(
            Bucket(*row)
            for row in zip(*(stored[name] for name in COLUMNS), strict=True)
        )
    )
