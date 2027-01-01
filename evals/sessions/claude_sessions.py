"""Read a Claude Code run's saved transcripts as timing events.

One transcript file is one session: the root's, or one agent dispatch's.
A request runs from its `api-request` entry to the last `assistant` entry
that names it. Stdlib-only.
"""

from collections.abc import Iterator, Sequence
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

TOOL = "claude"
PARSER = "claude-transcript/1"
RECORD = "transcript"
AGENT_FILE_PREFIX = "agent-"
# The tools that start an agent and return when it ends.
DISPATCH_TOOLS = frozenset({"Agent", "Task"})
SHELL_TOOL = "Bash"


@dataclass(slots=True)
class _OpenRequest:
    """One request as the transcript has shown it so far."""

    started_at: float
    ended_at: float | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    failed: bool = False


@dataclass(slots=True)
class _OpenCall:
    """One tool call the transcript shows a start for."""

    tool_class: ToolClass
    started_at: float


@dataclass(slots=True)
class _Scan:
    """What a pass over one transcript has gathered."""

    session: str
    requests: dict[str, _OpenRequest] = field(default_factory=dict)
    calls: dict[str, _OpenCall] = field(default_factory=dict)
    tool_calls: list[ToolCall] = field(default_factory=list)
    stamps: list[float] = field(default_factory=list)
    models: set[str | None] = field(default_factory=set)
    sources: set[str] = field(default_factory=set)

    def take(self, entry: dict[str, Any]) -> None:
        """Read one transcript entry."""
        stamp = clock_seconds(entry.get("timestamp"))
        if stamp is None:
            return
        self.stamps.append(stamp)
        kind = entry.get("type")
        if kind == "api-request":
            self._request_started(entry, stamp)
        elif kind == "assistant":
            self._response(entry, stamp)
        elif kind == "user":
            self._tool_results(entry, stamp)

    def _request_started(self, entry: dict[str, Any], stamp: float) -> None:
        self.requests[str(entry.get("id"))] = _OpenRequest(stamp)
        self.models.add(model_name(mapping(entry.get("params")).get("model")))
        self.sources.add(str(entry.get("querySource")))

    def _response(self, entry: dict[str, Any], stamp: float) -> None:
        request = self.requests.get(str(entry.get("requestRef")))
        message = mapping(entry.get("message"))
        if request is not None:
            request.ended_at = max(request.ended_at or stamp, stamp)
            request.failed = request.failed or entry.get("isApiErrorMessage") is True
            usage = mapping(message.get("usage"))
            # A response's entries repeat its usage as it grows: the largest is the last.
            if count(usage.get("output_tokens")) >= count(
                request.usage.get("output_tokens")
            ):
                request.usage = usage
        for block in _blocks(message, "tool_use"):
            self.calls[str(block.get("id"))] = _OpenCall(_tool_class(block), stamp)

    def _tool_results(self, entry: dict[str, Any], stamp: float) -> None:
        for block in _blocks(mapping(entry.get("message")), "tool_result"):
            call = self.calls.pop(str(block.get("tool_use_id")), None)
            if call is None:
                continue
            self.tool_calls.append(
                ToolCall(
                    self.session,
                    call.tool_class,
                    call.started_at,
                    stamp,
                    failed=block.get("is_error") is True,
                )
            )


def _blocks(message: dict[str, Any], kind: str) -> Iterator[dict[str, Any]]:
    """Yield a message's content blocks of one kind."""
    content = message.get("content")
    for block in content if isinstance(content, list) else ():
        if isinstance(block, dict) and block.get("type") == kind:
            yield block


def _tool_class(block: dict[str, Any]) -> ToolClass:
    """Class a tool call by its tool and, for a shell call, by its command."""
    name = word(block.get("name"))
    if name in DISPATCH_TOOLS:
        return "child_wait"
    if name == SHELL_TOOL:
        return command_class(str(mapping(block.get("input")).get("command")))
    return "other_tools"


def _agent(path: Path, scan: _Scan) -> str:
    """Name the agent a transcript belongs to: the root, or the role its requests name."""
    if not path.name.startswith(AGENT_FILE_PREFIX):
        return PARENT
    # A dispatch's requests name their source as agent:<kind>:<plugin>:<role>.
    roles = {source.rsplit(":", 1)[-1] for source in scan.sources}
    return agent_name(roles.pop() if len(roles) == 1 else None)


def _requests(scan: _Scan) -> list[Request]:
    """Return the requests of a scanned transcript; one with no response failed."""
    requests: list[Request] = []
    for request in scan.requests.values():
        details = mapping(request.usage.get("output_tokens_details"))
        requests.append(
            Request(
                scan.session,
                request.started_at,
                request.ended_at or request.started_at,
                count(request.usage.get("output_tokens")),
                count(details.get("thinking_tokens")),
                failed=request.failed or request.ended_at is None,
            )
        )
    return requests


def _tokens(scan: _Scan) -> TokenTotals:
    """Sum the tokens of a scanned transcript's requests."""
    usages = [request.usage for request in scan.requests.values()]
    cached = sum(count(usage.get("cache_read_input_tokens")) for usage in usages)
    fresh = sum(
        count(usage.get("input_tokens"))
        + count(usage.get("cache_creation_input_tokens"))
        for usage in usages
    )
    output = sum(count(usage.get("output_tokens")) for usage in usages)
    return TokenTotals(fresh + cached, cached, output)


def _session_events(path: Path) -> list[Event]:
    """Read one transcript; a file that shows no request yields nothing."""
    scan = _Scan(session=path.stem)
    for entry in object_lines(path):
        scan.take(entry)
    if not scan.requests:
        return []
    span = SessionSpan(
        session=scan.session,
        agent=_agent(path, scan),
        model=scan.models.pop() if len(scan.models) == 1 else None,
        started_at=min(scan.stamps),
        ended_at=max(scan.stamps),
        tokens=_tokens(scan),
    )
    return [span, *_requests(scan), *scan.tool_calls]


def claude_reading(transcripts: Sequence[Path]) -> Reading:
    """Read the transcripts of one Claude Code run as its timing events."""
    return Reading(
        tool=TOOL,
        parser=PARSER,
        sources=Sources(seconds=RECORD, tokens=RECORD, requests=RECORD),
        reports=Reports(failed_requests=True, failed_tool_calls=True),
        events=tuple(
            event for path in sorted(transcripts) for event in _session_events(path)
        ),
    )
