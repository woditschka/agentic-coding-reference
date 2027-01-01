"""Read a Codex CLI run's thread files as timing events.

One thread file is one session: the root's, or one agent's. An agent's file
opens with the history it inherited from its parent, which is skipped. A
request ends at its `token_usage_record`. Its start is not recorded, so it
is taken as the latest input the thread received before that record: a tool
result, an agent's message, a turn's start, or the request before it.

A shell call that only polls a command still running names no command of
its own. It counts as build time once the thread has started a build
command, and as other tool time before that. Stdlib-only.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sessions.session_records import clock_seconds, count, mapping, object_lines, word
from sessions.timing_events import (
    PARENT,
    Event,
    Reading,
    Reports,
    Request,
    SessionSpan,
    Sources,
    TokenTotals,
    ToolCall,
    ToolClass,
    agent_name,
    command_class,
    model_name,
)

TOOL = "codex"
PARSER = "codex-rollout/1"
RECORD = "rollout"
SUBAGENT = "subagent"
INHERITED = "inherited_user_message"
SHELL_TOOL = "exec"
# A shell script polls a running command through this call, directly or
# through a helper it stored under a name earlier.
POLL_CALL = "write_stdin"
STORED_HELPER = re.compile(r'store\("([^"]*)"')
LOADED_HELPER = re.compile(r'load\("([^"]*)"\)')
# The tools that return when an agent the thread started has something to say.
WAIT_TOOLS = frozenset({"wait_agent", "wait"})
CALLS = frozenset({"function_call", "custom_tool_call"})
CALL_OUTPUTS = frozenset({"function_call_output", "custom_tool_call_output"})
# What reaches a thread from outside the model and so precedes its next request.
TURN_INPUTS = frozenset({"turn_context", "inter_agent_communication_metadata"})


@dataclass(slots=True)
class _OpenCall:
    """One tool call the thread shows a start for."""

    tool_class: ToolClass
    started_at: float


@dataclass(slots=True)
class _Scan:
    """What a pass over one thread file has gathered."""

    meta: dict[str, Any] | None = None
    calls: dict[str, _OpenCall] = field(default_factory=dict)
    tool_calls: list[ToolCall] = field(default_factory=list)
    requests: list[Request] = field(default_factory=list)
    usages: list[dict[str, Any]] = field(default_factory=list)
    models: set[str | None] = field(default_factory=set)
    stamps: list[float] = field(default_factory=list)
    last_input: float | None = None
    poll_helpers: set[str] = field(default_factory=set)
    build_started: bool = False

    @property
    def session(self) -> str:
        """Return the thread's id."""
        return str(mapping(self.meta).get("id"))

    def take(self, record: dict[str, Any]) -> None:
        """Read one record of the thread file."""
        stamp = clock_seconds(record.get("timestamp"))
        if stamp is None:
            return
        kind = word(record.get("type"))
        payload = mapping(record.get("payload"))
        if kind == "session_meta":
            # An agent's file repeats its parent's record after its own.
            self.meta = self.meta or payload
        if self.meta is None or mapping(record.get("metadata")).get(INHERITED):
            return
        self.stamps.append(stamp)
        if kind == "response_item":
            self._item(payload, stamp)
        elif kind == "token_usage_record":
            self._request_ended(payload, stamp)
        elif kind in TURN_INPUTS or payload.get("type") == "task_started":
            self.last_input = stamp

    def _item(self, payload: dict[str, Any], stamp: float) -> None:
        kind = word(payload.get("type"))
        call_id = str(payload.get("call_id"))
        if kind in CALLS:
            self.calls[call_id] = _OpenCall(self._tool_class(payload), stamp)
        elif kind in CALL_OUTPUTS:
            self.last_input = stamp
            call = self.calls.pop(call_id, None)
            if call is not None:
                self.tool_calls.append(
                    ToolCall(self.session, call.tool_class, call.started_at, stamp)
                )
        elif kind == "agent_message":
            self.last_input = stamp

    def _tool_class(self, payload: dict[str, Any]) -> ToolClass:
        """Class a tool call by its tool and, for a shell call, by the script it carries."""
        name = word(payload.get("name"))
        if name in WAIT_TOOLS:
            return "child_wait"
        if name == SHELL_TOOL:
            return self._shell_class(str(payload.get("input")))
        return "other_tools"

    def _shell_class(self, script: str) -> ToolClass:
        """Class a shell script by the command it names, or as a poll of a build still running."""
        named = command_class(script)
        self.build_started = self.build_started or named == "build_test"
        if POLL_CALL in script:
            self.poll_helpers.update(STORED_HELPER.findall(script))
        polls = POLL_CALL in script or any(
            helper in self.poll_helpers for helper in LOADED_HELPER.findall(script)
        )
        if named == "other_tools" and polls and self.build_started:
            return "build_test"
        return named

    def _request_ended(self, payload: dict[str, Any], stamp: float) -> None:
        if payload.get("thread_id") != self.session or self.last_input is None:
            return
        usage = mapping(payload.get("usage"))
        self.usages.append(usage)
        self.models.add(model_name(payload.get("model")))
        self.requests.append(
            Request(
                self.session,
                self.last_input,
                stamp,
                count(usage.get("output_tokens")),
                count(usage.get("reasoning_output_tokens")),
            )
        )
        self.last_input = stamp


def _agent(meta: dict[str, Any]) -> str:
    """Name the agent a thread belongs to: the root, or the role its record states."""
    if meta.get("thread_source") != SUBAGENT:
        return PARENT
    return agent_name(meta.get("agent_role"))


def _session_events(path: Path) -> list[Event]:
    """Read one thread file; a file that shows no request yields nothing."""
    scan = _Scan()
    for record in object_lines(path):
        scan.take(record)
    if scan.meta is None or not scan.requests:
        return []
    span = SessionSpan(
        session=scan.session,
        agent=_agent(scan.meta),
        model=scan.models.pop() if len(scan.models) == 1 else None,
        started_at=min(scan.stamps),
        ended_at=max(scan.stamps),
        tokens=TokenTotals(
            sum(count(usage.get("input_tokens")) for usage in scan.usages),
            sum(count(usage.get("cached_input_tokens")) for usage in scan.usages),
            sum(count(usage.get("output_tokens")) for usage in scan.usages),
        ),
    )
    return [span, *scan.requests, *scan.tool_calls]


def codex_reading(thread_files: Sequence[Path]) -> Reading:
    """Read the thread files of one Codex CLI run as its timing events."""
    return Reading(
        tool=TOOL,
        parser=PARSER,
        sources=Sources(seconds=RECORD, tokens=RECORD, requests=RECORD),
        reports=Reports(failed_requests=False, failed_tool_calls=False),
        events=tuple(
            event for path in sorted(thread_files) for event in _session_events(path)
        ),
    )
