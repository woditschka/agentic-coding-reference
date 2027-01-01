"""Read a run's timing record back, hold it to its cost record, and render the run page's section. Stdlib-only."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from sessions.session_records import count, mapping, open_regular
from sessions.timing_events import TOOL_CLASSES, TokenTotals
from sessions.timing_record import record_errors

from pages.timing_histogram import (
    Histogram,
    bucket_index,
    stored_histogram,
    upper_bound,
)

SECONDS_PER_MINUTE = 60
# A duration below this many seconds is shown with its tenths.
TENTHS_BELOW = 10
# Half a unit of the digit a duration is rounded to.
HALF_TENTH, HALF_SECOND = 0.05, 0.5
# Below this share of a role's output tokens, or this many timed requests,
# the timed requests say too little of the role to state how they spread.
SPREAD_COVERAGE = 0.8
SPREAD_REQUESTS = 10
MEDIAN, NINE_IN_TEN = 0.5, 0.9
ABSENT = "—"
# The duration ranges the shape column draws, one mark each: a request below
# the first is drawn in it, and one above the last in the last.
SHAPE_FIRST_UP_TO_SECONDS, SHAPE_LAST_UP_TO_SECONDS = 0.5, 256.0
SHAPE_BUCKETS = range(
    bucket_index(SHAPE_FIRST_UP_TO_SECONDS), bucket_index(SHAPE_LAST_UP_TO_SECONDS) + 1
)
SHAPE_MARKS = "▁▂▃▄▅▆▇█"
SHAPE_EMPTY = "·"
# The durations the header's scale names, in seconds. Seven ranges lie
# between one tick and the next, so no label reaches its neighbour.
SCALE_SECONDS = (1, 10, 100)


SCALE_TICK = "│"
# Between the labels the line holds the dot of the tick line: a viewer
# collapses a run of spaces, and the labels would leave their ticks.
SCALE_BLANK = SHAPE_EMPTY


def _shape_scale() -> tuple[str, str]:
    """Return the scale's two lines, one character per drawn range: the labels, and a tick under each."""
    width = len(SHAPE_BUCKETS)
    labels = [SCALE_BLANK] * width
    ticks = [SHAPE_EMPTY] * width
    for seconds in SCALE_SECONDS:
        tick = bucket_index(seconds) - SHAPE_BUCKETS[0]
        label = f"{seconds:g}"
        start = tick - (len(label) - 1) // 2
        taken = labels[max(start, 0) : start + len(label)]
        if start < 0 or start + len(label) > width or set(taken) != {SCALE_BLANK}:
            raise ValueError(
                f"the scale label {label} runs past the drawn ranges or into its neighbour"
            )
        labels[start : start + len(label)] = label
        ticks[tick] = SCALE_TICK
    return "".join(labels), "".join(ticks)


# A tick points at the mark that holds its duration. It stands under the
# label's middle digit, or the one left of the middle: the 1 of 10.
SHAPE_SCALE, SHAPE_TICKS = _shape_scale()
# The header states the span the marks cover, the lower bound of the first
# range and the upper bound of the last, and the scale below it.
SHAPE_COLUMN = (
    f"histogram<br>{upper_bound(SHAPE_BUCKETS[0] - 1):.2g} to "
    f"{upper_bound(SHAPE_BUCKETS[-1]):g} s<br>`{SHAPE_SCALE}`"
    f"<br>`{SHAPE_TICKS}`"
)
HEADING = "## Where the time went"
METHOD_LINK = "[the timing record](../../../../timing.md)"
# What the model column measures differs with what each tool records.
MODEL_COLUMN = {
    "claude": "**Model** is the time from each request to its response.",
    "codex": (
        "**Model** is the time from the latest input before each response to"
        " that response."
    ),
    "vibe": "**Model** is a session's span less its tool calls.",
}
INTRO = (
    "Seconds per agent role, in the order the roles first started. {model}"
    " Roles run beside one another and a parent waits for its agents, so the"
    " columns add up to more than the run's elapsed time."
)
SPREAD_NOTE = (
    "**Timed** is the share of the role's output tokens its timed requests"
    " carry, and **reasoning** the share of those the model spent reasoning."
    " **Median** and **90%** are estimates, within 41% of the measured value."
    " **Histogram** counts the timed requests by duration, one mark per"
    " range; two marks double the duration. Each vertical line in its"
    " header points at the mark that holds the number of seconds above it."
    f" `{ABSENT}` marks a figure that"
    " is not stated. How each figure is calculated, and what it cannot"
    f" carry: {METHOD_LINK}."
)
LEFT_COLUMNS = frozenset({"agent", SHAPE_COLUMN})
COLUMNS = (
    "agent",
    "sessions",
    "requests",
    "model",
    "build and test",
    "handoff",
    "other tools",
    "waiting",
    "output tokens",
    "timed",
    "reasoning",
    "median",
    "90%",
    SHAPE_COLUMN,
    "failed requests",
    "failed tool calls",
)


def _no_constant(name: str) -> float:
    """Refuse the number names JSON itself does not hold."""
    raise ValueError(f"{name} is no JSON number")


def stored_record(path: Path) -> dict[str, Any] | None:
    """Read a timing record file; None when it is absent or holds no JSON object."""
    handle = open_regular(path)
    if handle is None:
        return None
    try:
        with handle:
            loaded = json.loads(handle.read(), parse_constant=_no_constant)
    # Deeply nested JSON exhausts the parser's recursion.
    except (OSError, ValueError, RecursionError):
        return None
    return loaded if isinstance(loaded, dict) else None


def cost_tokens(costs: Mapping[str, Any]) -> TokenTotals:
    """Return the token totals a cost record states, in whichever of its three shapes it has."""
    usage = mapping(costs.get("usage"))
    by_model = usage.get("by_model")
    if isinstance(by_model, dict):
        models = [mapping(model) for model in by_model.values()]
        return TokenTotals(
            sum(count(model.get("input_tokens")) for model in models),
            sum(count(model.get("cached_input_tokens")) for model in models),
            sum(count(model.get("output_tokens")) for model in models),
        )
    if usage:
        return TokenTotals(
            count(usage.get("input_tokens")),
            count(usage.get("cached_input_tokens")),
            count(usage.get("output_tokens")),
        )
    total = mapping(costs.get("total"))
    return TokenTotals(
        count(total.get("total_input")),
        count(total.get("cache_read")),
        count(total.get("output")),
    )


def record_tokens(record: Mapping[str, Any]) -> TokenTotals:
    """Return the token totals a timing record states, one that has passed its schema."""
    tokens = [agent["tokens"] for agent in record["agents"]]
    return TokenTotals(
        sum(entry["input"] for entry in tokens),
        sum(entry["cached_input"] for entry in tokens),
        sum(entry["output"] for entry in tokens),
    )


def record_problems(record: object, costs: object) -> list[str]:
    """Name each way a stored timing record breaks its schema or differs from the cost record beside it."""
    if not isinstance(record, dict):
        return ["holds no JSON object"]
    errors = record_errors(record)
    if errors:
        return errors
    if not isinstance(costs, dict):
        return ["no readable cost record stands beside it"]
    if record_tokens(record) != cost_tokens(costs):
        return ["its token totals differ from the cost record's"]
    return []


def _seconds(value: float) -> str:
    """Render seconds as minutes and seconds, with tenths below ten seconds."""
    if value >= SECONDS_PER_MINUTE - HALF_SECOND:
        whole = round(value)
        return f"{whole // SECONDS_PER_MINUTE}m {whole % SECONDS_PER_MINUTE}s"
    return f"{value:.0f}s" if value >= TENTHS_BELOW - HALF_TENTH else f"{value:.1f}s"


def _count(value: int | None) -> str:
    """Render a count, or the absent mark for one the tool does not state."""
    return ABSENT if value is None else f"{value:,}"


def _failed_tool_calls(counts: Mapping[str, int | None]) -> str:
    """Render the failed tool calls of all classes as one count."""
    stated = [count for count in counts.values() if count is not None]
    return _count(sum(stated)) if stated else ABSENT


def _shape(histogram: Histogram) -> str:
    """Draw a histogram as one mark per duration range."""
    drawn = dict.fromkeys(SHAPE_BUCKETS, 0)
    for bucket in histogram.buckets:
        within = min(max(bucket.number, SHAPE_BUCKETS[0]), SHAPE_BUCKETS[-1])
        drawn[within] += bucket.requests
    fullest = max(drawn.values())
    top = len(SHAPE_MARKS) - 1
    marks = (
        SHAPE_MARKS[round(requests / fullest * top)] if requests else SHAPE_EMPTY
        for requests in drawn.values()
    )
    return f"`{''.join(marks)}`"


def _spread(agent: Mapping[str, Any]) -> tuple[str, str, str, str]:
    """Return the reasoning share, the median, the nine-in-ten duration and the shape of a role's timed requests, where they say enough of the role."""
    stored = agent["request_seconds"]
    coverage = agent["quality"]["request_coverage"]
    if stored is None or coverage is None or coverage < SPREAD_COVERAGE:
        return ABSENT, ABSENT, ABSENT, ABSENT
    tokens = agent["tokens"]
    timed = tokens["output_recorded"]
    reasoning = f"{tokens['reasoning_recorded'] / timed:.0%}" if timed else ABSENT
    histogram = stored_histogram(stored)
    median, most = histogram.quantile(MEDIAN), histogram.quantile(NINE_IN_TEN)
    if histogram.count < SPREAD_REQUESTS or median is None or most is None:
        return reasoning, ABSENT, ABSENT, _shape(histogram)
    return reasoning, _seconds(median), _seconds(most), _shape(histogram)


def _row(agent: Mapping[str, Any]) -> str:
    """Render one role's entry as a table row."""
    seconds = agent["seconds"]
    coverage = agent["quality"]["request_coverage"]
    cells = (
        f"`{agent['agent']}`",
        _count(agent["sessions"]),
        _count(agent["requests"]),
        _seconds(seconds["model"]),
        *(_seconds(seconds[tool_class]) for tool_class in TOOL_CLASSES),
        _count(agent["tokens"]["output"]),
        ABSENT if coverage is None else f"{coverage:.0%}",
        *_spread(agent),
        _count(agent["failed_requests"]),
        _failed_tool_calls(agent["failed_tool_calls"]),
    )
    return "| " + " | ".join(cells) + " |"


def timing_section(record: object) -> list[str]:
    """Render a timing record as the run page's section; nothing for a record that breaks its schema."""
    # The schema bounds every name and number the table shows, so a record
    # that passes it holds nothing that could break a cell or the arithmetic.
    if not isinstance(record, dict) or record_errors(record):
        return []
    # Left by name: a header cell is centred otherwise, and the scale in the
    # histogram header must stand over the marks at any column width.
    alignment = (":---" if column in LEFT_COLUMNS else "---:" for column in COLUMNS)
    return [
        "",
        HEADING,
        "",
        INTRO.format(model=MODEL_COLUMN[record["tool"]]),
        "",
        "| " + " | ".join(COLUMNS) + " |",
        "|" + "|".join(alignment) + "|",
        *(_row(agent) for agent in record["agents"]),
        "",
        SPREAD_NOTE,
    ]
