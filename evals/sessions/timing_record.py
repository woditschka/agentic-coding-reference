"""Reduce a run's timing events to its timing record, one entry per agent role.

The record is `timing.json` of a run folder. Its shape is the schema beside
this module, checked with the harness's own schema checker. Stdlib-only.
"""

import datetime
import functools
import importlib.util
import json
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from pages.timing_histogram import Sample, histogram_of, relation_errors

from sessions.timing_events import (
    TOOL_CLASSES,
    Reading,
    Request,
    SessionSpan,
    TokenTotals,
    ToolCall,
    ToolClass,
    covered,
)

MARKER = "agent-team/run-timing/v1"
RECORD_FILE = "timing.json"
HERE = Path(__file__).resolve().parents[1]
SCHEMA_FILE = HERE / "run-timing.schema.json"
SCHEMA_CHECKER = (
    HERE.parent
    / "harness"
    / "core"
    / "scripts"
    / "agent-team"
    / "handoff"
    / "schema.py"
)
SECONDS_DIGITS = 1
COVERAGE_DIGITS = 2
# The classes a failed call is counted in; a wait for an agent has no result of its own.
FAILING_CLASSES: tuple[ToolClass, ...] = ("build_test", "handoff", "other_tools")


@dataclass(frozen=True, slots=True)
class _Activity:
    """The requests and tool calls of a run, by the session that made them."""

    requests: Mapping[str, Sequence[Request]]
    tool_calls: Mapping[str, Sequence[ToolCall]]


def timing_record(reading: Reading) -> dict[str, Any]:
    """Build the timing record of one run from its events."""
    requests: dict[str, list[Request]] = defaultdict(list)
    tool_calls: dict[str, list[ToolCall]] = defaultdict(list)
    spans: dict[str, list[SessionSpan]] = defaultdict(list)
    for event in reading.events:
        if isinstance(event, SessionSpan):
            spans[event.agent].append(event)
        elif isinstance(event, Request):
            requests[event.session].append(event)
        else:
            tool_calls[event.session].append(event)
    activity = _Activity(requests, tool_calls)
    by_first_start = sorted(
        spans.values(), key=lambda sessions: min(s.started_at for s in sessions)
    )
    return {
        "schema": MARKER,
        "tool": reading.tool,
        "parser": reading.parser,
        "agents": [
            _agent_entry(sessions, activity, reading) for sessions in by_first_start
        ],
    }


def _agent_entry(
    spans: Sequence[SessionSpan], activity: _Activity, reading: Reading
) -> dict[str, Any]:
    """Fold the sessions of one agent role into its entry."""
    requests = [r for span in spans for r in activity.requests.get(span.session, ())]
    timed = [r for r in requests if not r.failed and r.ended_at > r.started_at]
    samples = [
        Sample(r.ended_at - r.started_at, r.output_tokens, r.reasoning_tokens)
        for r in timed
    ]
    output = sum(span.tokens.output for span in spans)
    output_recorded = sum(sample.output_tokens for sample in samples)
    models = {span.model for span in spans}
    return {
        "agent": spans[0].agent,
        "model": models.pop() if len(models) == 1 else None,
        "sessions": len(spans),
        "started_at": _utc(min(span.started_at for span in spans)),
        "ended_at": _utc(max(span.ended_at for span in spans)),
        "requests": sum(_request_count(span, activity) for span in spans),
        "failed_requests": (
            sum(r.failed for r in requests) if reading.reports.failed_requests else None
        ),
        "seconds": _seconds(spans, activity),
        "failed_tool_calls": _failed_tool_calls(spans, activity, reading),
        "tokens": {
            "input": sum(span.tokens.input for span in spans),
            "cached_input": sum(span.tokens.cached_input for span in spans),
            "output": output,
            "reasoning_recorded": sum(sample.reasoning_tokens for sample in samples),
            "output_recorded": output_recorded,
        },
        "quality": {
            "request_coverage": (
                round(output_recorded / output, COVERAGE_DIGITS) if output else None
            ),
            "sources": reading.sources._asdict(),
        },
        "request_seconds": histogram_of(samples).as_json() if samples else None,
    }


def _utc(stamp: float) -> str:
    """Return a clock reading as a UTC time to the second."""
    moment = datetime.datetime.fromtimestamp(stamp, datetime.UTC)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _request_count(span: SessionSpan, activity: _Activity) -> int:
    """Return a session's requests: the store's own count where it states one."""
    if span.requests is not None:
        return span.requests
    return len(activity.requests.get(span.session, ()))


def _seconds(spans: Sequence[SessionSpan], activity: _Activity) -> dict[str, float]:
    """Return the seconds of an agent role by what they were spent on."""
    seconds = {"model": sum(_model_seconds(span, activity) for span in spans)}
    for tool_class in TOOL_CLASSES:
        seconds[tool_class] = sum(
            covered(
                (call.started_at, call.ended_at)
                for call in activity.tool_calls.get(span.session, ())
                if call.tool_class == tool_class
            )
            for span in spans
        )
    return {name: round(spent, SECONDS_DIGITS) for name, spent in seconds.items()}


def _model_seconds(span: SessionSpan, activity: _Activity) -> float:
    """Return a session's wait for the model: the store's own figure where it states one."""
    if span.model_seconds is not None:
        return span.model_seconds
    return sum(
        max(request.ended_at - request.started_at, 0.0)
        for request in activity.requests.get(span.session, ())
    )


def _failed_tool_calls(
    spans: Sequence[SessionSpan], activity: _Activity, reading: Reading
) -> dict[str, int | None]:
    """Count the failed tool calls of an agent role by class; None where the tool states none."""
    if not reading.reports.failed_tool_calls:
        return dict.fromkeys(FAILING_CLASSES)
    calls = [c for span in spans for c in activity.tool_calls.get(span.session, ())]
    return {
        tool_class: sum(c.failed for c in calls if c.tool_class == tool_class)
        for tool_class in FAILING_CLASSES
    }


@functools.cache
def _schema_checker() -> ModuleType:
    """Load the harness's schema checker, a module that imports nothing of its package."""
    spec = importlib.util.spec_from_file_location("eval_schema_checker", SCHEMA_CHECKER)
    if spec is None or spec.loader is None:
        raise ImportError(f"no schema checker at {SCHEMA_CHECKER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@functools.cache
def _schema() -> dict[str, Any]:
    """Read the timing record's schema."""
    loaded: dict[str, Any] = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
    return loaded


def record_errors(record: object) -> list[str]:
    """Name each way a timing record breaks its schema or the relations the schema cannot state."""
    errors: list[str] = _schema_checker().validate_record(record, _schema())
    if errors or not isinstance(record, dict):
        return errors
    for entry in record["agents"]:
        stored = entry["request_seconds"]
        if stored is None:
            continue
        errors.extend(
            f"{entry['agent']}: request_seconds: {error}"
            for error in relation_errors(stored)
        )
        tokens = entry["tokens"]
        if tokens["reasoning_recorded"] > tokens["output_recorded"]:
            errors.append(
                f"{entry['agent']}: more reasoning tokens than output tokens recorded"
            )
    return errors


def reading_tokens(reading: Reading) -> TokenTotals:
    """Return the token totals of a reading's sessions."""
    spans = [event for event in reading.events if isinstance(event, SessionSpan)]
    return TokenTotals(
        sum(span.tokens.input for span in spans),
        sum(span.tokens.cached_input for span in spans),
        sum(span.tokens.output for span in spans),
    )


def write_timing_record(out_dir: Path, reading: Reading, stated: TokenTotals) -> Path:
    """Write a run's timing record into its folder, when its tokens are the ones the run's cost record states."""
    record = timing_record(reading)
    if not record["agents"]:
        raise ValueError(
            f"the session records of {out_dir.name} show no session, so no"
            " timing record was written"
        )
    if reading_tokens(reading) != stated:
        raise ValueError(
            f"the session records of {out_dir.name} state other tokens than its"
            " cost record, so no timing record was written"
        )
    errors = record_errors(record)
    if errors:
        raise ValueError(
            f"the timing record for {out_dir.name} breaks its schema and was not"
            f" written: {'; '.join(errors)}"
        )
    path = out_dir / RECORD_FILE
    path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return path
