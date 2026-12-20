"""Read a run's timing record back, hold it to its cost record, and render the run page's section. Stdlib-only."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from session_records import count, mapping, open_regular
from timing_events import TOOL_CLASSES, TokenTotals
from timing_histogram import Histogram, bucket_index, stored_histogram
from timing_record import record_errors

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
SHAPE_COLUMN = (
    f"histogram<br>{SHAPE_FIRST_UP_TO_SECONDS:g} to {SHAPE_LAST_UP_TO_SECONDS:g} s"
)
HEADING = "## Where the time went"
METHOD_LINK = "[README § Timing record](../../../../README.md#timing-record)"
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
    "Seconds per agent role, in the order the roles first started, read from"
    " the tool's own session records on the machine that ran it. {model} It"
    " holds network time. The tool columns count overlapping calls of one"
    " session once. **Waiting** is time spent waiting for an agent the role"
    " started or for a message. Roles run beside one another and a parent"
    " waits for its agents, so the columns add up to more than the run's"
    " elapsed time. A role is named as its session records name it, so a"
    " variant has its own row. Method and limits: {method}."
)
SPREAD_NOTE = (
    "**Timed** is the share of the role's output tokens its timed requests"
    " carry. **Reasoning** is the share of those tokens the model spent"
    " reasoning. **Median** and **90%** are read from duration ranges that"
    " each span a factor of 1.4, so each lies within 41% of the measured"
    " value. **Histogram** counts the timed requests by duration, one mark per range."
    f" The first mark holds requests up to {SHAPE_FIRST_UP_TO_SECONDS:g}"
    " seconds, each two marks double the duration, and the last holds those"
    f" above {SHAPE_LAST_UP_TO_SECONDS / 2**0.5:.0f} seconds. A mark's height"
    " is relative to the role's fullest mark, so two rows compare in form"
    f" alone. Below {SPREAD_COVERAGE:.0%} timed, the four are not stated;"
    f" below {SPREAD_REQUESTS} timed requests, the median and the 90% are not."
    f" `{ABSENT}` also marks a figure the tool's records do not state. Token"
    " counts are each provider's own units and compare within one tool alone."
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
    if errors or not isinstance(costs, dict):
        return errors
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
    alignment = ("---" if column in LEFT_COLUMNS else "---:" for column in COLUMNS)
    return [
        "",
        HEADING,
        "",
        INTRO.format(model=MODEL_COLUMN[record["tool"]], method=METHOD_LINK),
        "",
        "| " + " | ".join(COLUMNS) + " |",
        "|" + "|".join(alignment) + "|",
        *(_row(agent) for agent in record["agents"]),
        "",
        SPREAD_NOTE,
    ]
