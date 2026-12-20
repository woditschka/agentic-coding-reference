"""Name what a run's session records say about time, in one form for every tool.

An adapter per tool reads that tool's session store and yields these events.
Nothing past an adapter knows a tool's own format. Stdlib-only.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal, NamedTuple

ToolClass = Literal["build_test", "handoff", "other_tools", "child_wait"]
TOOL_CLASSES: tuple[ToolClass, ...] = (
    "build_test",
    "handoff",
    "other_tools",
    "child_wait",
)
# The root session of a run, which no agent file names.
PARENT = "(parent)"
# A session whose agent the store does not name in the expected form.
UNNAMED = "(unknown)"
AGENT_NAME = re.compile(r"[a-z][a-z0-9-]{0,63}")
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}")
# What a shell command names when it runs the project's build checks.
BUILD_COMMANDS = ("build-tool.sh", "gradlew", "mvnw")
HANDOFF_COMMAND = "handoff.py"


def agent_name(stated: object) -> str:
    """Return an agent name a store states, or the marker for one of another form."""
    if isinstance(stated, str) and AGENT_NAME.fullmatch(stated):
        return stated
    return UNNAMED


def model_name(stated: object) -> str | None:
    """Return a model name a store states; None for one of another form."""
    if isinstance(stated, str) and MODEL_NAME.fullmatch(stated):
        return stated
    return None


def command_class(command: str) -> ToolClass:
    """Class a shell command by what it runs: the build checks, the handoff engine, or anything else."""
    if any(name in command for name in BUILD_COMMANDS):
        return "build_test"
    if HANDOFF_COMMAND in command:
        return "handoff"
    return "other_tools"


class TokenTotals(NamedTuple):
    """The tokens one session used; input counts cached input too, output counts reasoning."""

    input: int
    cached_input: int
    output: int


@dataclass(frozen=True, slots=True)
class SessionSpan:
    """One session of an agent: who ran it, when, and its token totals.

    `requests` and `model_seconds` are stated only where the store holds a
    complete figure that its request records lack; otherwise the request
    events of the session carry both.
    """

    session: str
    agent: str
    model: str | None
    started_at: float
    ended_at: float
    tokens: TokenTotals
    requests: int | None = None
    model_seconds: float | None = None


@dataclass(frozen=True, slots=True)
class Request:
    """One model request of a session, timed at the client."""

    session: str
    started_at: float
    ended_at: float
    output_tokens: int
    reasoning_tokens: int
    failed: bool = False


@dataclass(frozen=True, slots=True)
class ToolCall:
    """One tool call of a session, by what it was spent on."""

    session: str
    tool_class: ToolClass
    started_at: float
    ended_at: float
    failed: bool = False


Event = SessionSpan | Request | ToolCall


class Sources(NamedTuple):
    """The record of the store each kind of figure was read from."""

    seconds: str
    tokens: str
    requests: str


class Reports(NamedTuple):
    """Whether the tool's records state a failed request and a failed tool call."""

    failed_requests: bool
    failed_tool_calls: bool


@dataclass(frozen=True, slots=True)
class Reading:
    """What one run's session records yield: the events, and how they were read."""

    tool: str
    parser: str
    sources: Sources
    reports: Reports
    events: tuple[Event, ...]


def covered(intervals: Iterable[tuple[float, float]]) -> float:
    """Return the time a set of intervals covers, an overlap counted once."""
    total = 0.0
    reached: float | None = None
    # An interval that ends before it starts covers nothing.
    for start, end in sorted(pair for pair in intervals if pair[1] > pair[0]):
        if reached is None or start > reached:
            total += end - start
            reached = end
        elif end > reached:
            total += end - reached
            reached = end
    return total
