"""Read a Mistral Vibe run's session store as timing events.

One folder of the store is one session: the root's, or one agent's. Two of
its records are read. The chunks hold every tool call with its times and
are never trimmed, so the seconds come from them; a session's wait for the
model is its span less its tool calls. The journal
holds each request with its tokens, and Vibe removes its older files while
a session runs, so the request durations are a sample of what was left.
A watch that followed the journal during the run supplies the requests that
were removed. Stdlib-only.
"""

import json
import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

from sessions.session_records import (
    MILLISECONDS,
    clock_milliseconds,
    count,
    json_file,
    mapping,
    object_lines,
    plain_directory,
    word,
)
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
    covered,
    model_name,
)

TOOL = "vibe"
PARSER = "vibe-store/1"
SUMMARY = "listing-summary.json"
META = "meta.json"
CHUNKS = "chunks"
JOURNAL = "journal"
WATCHED_JOURNAL = "journal-watch"
SPAWN_TOOL = "agents.spawn"
WAIT_TOOL = "self.wait"
SHELL_TOOL = "file_system.bash"
PROCESS_START = "process.start"
COMMAND_TOOLS = frozenset({SHELL_TOOL, PROCESS_START})
PROCESS_READS = frozenset({"process.output", "process.stop"})
PROCESS_RUNNING = "running"
# The largest store of one recorded run held 561 chunk files and 30 MB.
MAX_CHUNK_FILE_BYTES = 1 << 24
MAX_CHUNK_FILES = 1 << 13
MAX_CHUNK_BYTES = 1 << 28
MIN_PREVIEW_CHARS = 40
TEMPLATE_DIGEST = "subagent_template_digest"
CUT_MARK = "…"
COMPLETION = "completion"
# The model's turn: its text and its reasoning carry the request's id.
TURN_ENTRY = re.compile(r"(?:assistant|reasoning)-([0-9a-f-]{36})")
TIMED_ENTRIES = frozenset({"effect", "message", "reasoning"})


class WatchedRequest(NamedTuple):
    """One request as the journal states it: its session, its action, its times in milliseconds, its tokens."""

    session: str
    action: str
    started_ms: int
    ended_ms: int
    output_tokens: int
    reasoning_tokens: int
    failed: bool

    def as_line(self) -> str:
        """Return the request as one JSON line."""
        return json.dumps(self._asdict(), separators=(",", ":")) + "\n"

    def as_event(self) -> Request:
        """Return the request as a timing event."""
        return Request(
            self.session,
            self.started_ms / MILLISECONDS,
            self.ended_ms / MILLISECONDS,
            self.output_tokens,
            self.reasoning_tokens,
            failed=self.failed,
        )


def watched_request(line: dict[str, Any]) -> WatchedRequest | None:
    """Rebuild a request from its JSON line; None for a line of another shape."""
    try:
        request = WatchedRequest(**line)
    except TypeError:
        return None
    texts = isinstance(request.session, str) and isinstance(request.action, str)
    counts = all(isinstance(value, int) for value in (*request[2:6], request.failed))
    return request if texts and counts else None


@dataclass(slots=True)
class JournalScan:
    """The requests one session's journal has shown so far, read record by record."""

    session: str
    kinds: dict[str, str] = field(default_factory=dict)
    started: dict[str, int] = field(default_factory=dict)
    usage: dict[str, tuple[int, int]] = field(default_factory=dict)
    failed: set[str] = field(default_factory=set)
    clock_ms: int | None = None

    def take(self, record: dict[str, Any]) -> WatchedRequest | None:
        """Read one journal record; return the request it completes, when it completes one."""
        payload = mapping(record.get("payload"))
        action = str(payload.get("action_id"))
        kind = record.get("type")
        if kind == "action_intent":
            self.kinds[action] = str(payload.get("kind"))
            if self.clock_ms is not None:
                self.started[action] = self.clock_ms
        elif kind == "action_result":
            self._result(action, payload)
        elif kind == "core_input":
            return self._settled(mapping(payload.get("input")))
        return None

    def _result(self, action: str, payload: dict[str, Any]) -> None:
        usage = mapping(mapping(payload.get("result")).get("result")).get("usage")
        if isinstance(usage, dict):
            self.usage[action] = (
                count(usage.get("output_tokens")),
                count(usage.get("reasoning_tokens")),
            )
        elif payload.get("state") == "failed":
            self.failed.add(action)

    def _settled(self, core_input: dict[str, Any]) -> WatchedRequest | None:
        """Advance the journal's clock; return the request whose result this input delivers."""
        now = clock_milliseconds(
            mapping(core_input.get("determinism")).get("time_unix_ms")
        )
        if now is None:
            return None
        self.clock_ms = now
        # An action is delivered once, so what the scan held of it is dropped.
        action = str(mapping(core_input.get("command")).get("action_id"))
        started = self.started.pop(action, None)
        kind = self.kinds.pop(action, None)
        usage = self.usage.pop(action, None)
        failed = action in self.failed
        self.failed.discard(action)
        answered = usage is not None or failed
        if started is None or kind != COMPLETION or not answered or now < started:
            return None
        output, reasoning = usage or (0, 0)
        return WatchedRequest(
            self.session, action, started, now, output, reasoning, failed
        )


def journal_files(session_dir: Path) -> list[Path]:
    """Return a session's journal files in the order Vibe wrote them; none behind a link."""
    journal = session_dir / JOURNAL
    if not (plain_directory(session_dir) and plain_directory(journal)):
        return []
    return sorted(journal.glob("*.jsonl"))


def _journal_requests(session_dir: Path) -> Iterator[WatchedRequest]:
    """Yield the requests the journal files of a session still hold."""
    scan = JournalScan(session_dir.name)
    for path in journal_files(session_dir):
        for record in object_lines(path):
            request = scan.take(record)
            if request is not None:
                yield request


class _Effect(NamedTuple):
    """One tool call as a chunk states it: its times in milliseconds, its call and its result."""

    started_ms: int
    ended_ms: int
    detail: dict[str, Any]
    state: dict[str, Any]

    @property
    def tool(self) -> str | None:
        """Return the name of the tool called."""
        return word(self.detail.get("toolName"))

    @property
    def process(self) -> dict[str, Any]:
        """Return what a process tool call reported about its process."""
        return mapping(mapping(self.state.get("output")).get("structured_content"))


@dataclass(slots=True)
class _Chunks:
    """What the chunks of one session show: its tool calls, its turns, and its first and last moment."""

    effects: dict[str, _Effect] = field(default_factory=dict)
    turns: set[str] = field(default_factory=set)
    first_ms: int | None = None
    last_ms: int | None = None

    def take(self, entry: dict[str, Any]) -> None:
        """Read one chunk entry."""
        created = clock_milliseconds(entry.get("createdAt"))
        if word(entry.get("type")) not in TIMED_ENTRIES or created is None:
            return
        # An entry that states no later moment, or an earlier one, ends as it starts.
        ended = max(clock_milliseconds(entry.get("updatedAt")) or created, created)
        self.first_ms = min(self.first_ms or created, created)
        self.last_ms = max(self.last_ms or ended, ended)
        if entry["type"] == "effect":
            # A later chunk repeats an entry as it settles: the last one holds.
            self.effects[str(entry.get("id"))] = _Effect(
                created,
                ended,
                mapping(entry.get("detail")),
                mapping(entry.get("state")),
            )
            return
        turn = TURN_ENTRY.match(str(entry.get("id")))
        if turn and (entry["type"] == "reasoning" or entry.get("role") == "assistant"):
            self.turns.add(turn.group(1))


def _chunk_files(session_dirs: list[Path]) -> dict[Path, list[Path]]:
    """Return each session's chunk files; a store past the bounds of any real run is refused."""
    files = {
        session_dir: sorted((session_dir / CHUNKS).glob("*.json"))
        if plain_directory(session_dir / CHUNKS)
        else []
        for session_dir in session_dirs
    }
    paths = [path for found in files.values() for path in found]
    if len(paths) > MAX_CHUNK_FILES:
        raise ValueError(f"the store holds more than {MAX_CHUNK_FILES} chunk files")
    if sum(path.lstat().st_size for path in paths) > MAX_CHUNK_BYTES:
        raise ValueError(
            f"the store's chunk files hold more than {MAX_CHUNK_BYTES} bytes"
        )
    return files


def _chunks(paths: list[Path]) -> _Chunks:
    """Read the chunk files of one session."""
    chunks = _Chunks()
    for path in paths:
        entries = json_file(path, MAX_CHUNK_FILE_BYTES)
        for entry in entries if isinstance(entries, list) else ():
            if isinstance(entry, dict):
                chunks.take(entry)
    return chunks


@dataclass(slots=True)
class _ToolClasses:
    """Class the tool calls of one session, read in the order they started."""

    running_builds: set[str] = field(default_factory=set)

    def of(self, effect: _Effect) -> ToolClass:
        """Class a tool call by its tool and, for a command, by what it runs."""
        if effect.tool in COMMAND_TOOLS:
            found = command_class(json.dumps(effect.detail.get("input")))
            started = effect.process.get("processId")
            if (
                effect.tool == PROCESS_START
                and found == "build_test"
                and isinstance(started, str)
            ):
                self.running_builds.add(started)
            return found
        if effect.tool in PROCESS_READS:
            return self._process_read(effect)
        if effect.tool == WAIT_TOOL:
            return self._wait(effect)
        return "other_tools"

    def _wait(self, effect: _Effect) -> ToolClass:
        """Class a wait: for a build the session started in the background, else for an agent or a message."""
        if not self.running_builds:
            return "child_wait"
        # A wait that returns before its time was woken, and the build's end
        # is what wakes a session that waits for it.
        limit = mapping(effect.detail.get("input")).get("timeout_ms")
        if isinstance(limit, int) and effect.ended_ms - effect.started_ms < limit:
            self.running_builds.clear()
        return "build_test"

    def _process_read(self, effect: _Effect) -> ToolClass:
        """Class a read of a background process by the process, and note one that ended."""
        process = effect.process
        name = word(process.get("processId"))
        if name not in self.running_builds:
            return "other_tools"
        if process.get("status") != PROCESS_RUNNING:
            self.running_builds.discard(name)
        return "build_test"


def _tool_calls(session: str, chunks: _Chunks) -> list[ToolCall]:
    """Return the tool calls of a session as timing events."""
    classes = _ToolClasses()
    return [
        ToolCall(
            session,
            classes.of(effect),
            effect.started_ms / MILLISECONDS,
            effect.ended_ms / MILLISECONDS,
            failed=mapping(effect.state.get("display")).get("success") is False,
        )
        for effect in sorted(
            chunks.effects.values(), key=lambda effect: effect.started_ms
        )
    ]


def _tokens(session: dict[str, Any], root_id: str) -> TokenTotals | None:
    """Return the token totals a session's summary states; None when it is another run's."""
    usage = session.get("tokenUsage")
    if session.get("rootSessionId") != root_id or not isinstance(usage, dict):
        return None
    return TokenTotals(
        count(usage.get("inputTokens")),
        count(usage.get("cachedInputTokens")),
        count(usage.get("outputTokens")),
    )


def _root_model(store: Path, root_id: str) -> str | None:
    """Return the model the root session's record names; every agent file pins the same one."""
    config = mapping(mapping(json_file(store / root_id / META)).get("config"))
    return model_name(config.get("active_model"))


def _watched(path: Path | None) -> dict[tuple[str, str], WatchedRequest]:
    """Read the requests a watch wrote during the run, by session and action."""
    if path is None:
        return {}
    requests = (watched_request(line) for line in object_lines(path))
    return {(r.session, r.action): r for r in requests if r is not None}


class _Opening(NamedTuple):
    """What a session's summary states of its start: the digest of its agent definition, and how its first message opens."""

    definition: str
    preview: str


@dataclass(frozen=True, slots=True)
class _Session:
    """One session of the run as its untrimmed records show it."""

    name: str
    tokens: TokenTotals
    chunks: _Chunks
    opening: _Opening

    def span(self, agent: str, model: str | None, timed_requests: int) -> SessionSpan:
        """Return the session's span, its wait for the model taken as the span less its tool calls."""
        first, last = self.chunks.first_ms or 0, self.chunks.last_ms or 0
        busy = covered(
            (effect.started_ms, effect.ended_ms)
            for effect in self.chunks.effects.values()
        )
        return SessionSpan(
            session=self.name,
            agent=agent,
            model=model,
            started_at=first / MILLISECONDS,
            ended_at=last / MILLISECONDS,
            tokens=self.tokens,
            # A turn that left neither text nor reasoning shows in the journal alone.
            requests=max(len(self.chunks.turns), timed_requests),
            model_seconds=max(last - first - busy, 0) / MILLISECONDS,
        )


def _sessions(store: Path, root_id: str) -> list[_Session]:
    """Return the sessions of a store that belong to one root and show a timed entry."""
    entries = {
        session_dir: mapping(mapping(json_file(session_dir / SUMMARY)).get("entry"))
        for session_dir in sorted(store.iterdir())
        if plain_directory(session_dir)
    }
    tokens = {
        path: _tokens(mapping(entry.get("session")), root_id)
        for path, entry in entries.items()
    }
    files = _chunk_files([path for path, found in tokens.items() if found is not None])
    sessions: list[_Session] = []
    for session_dir, paths in files.items():
        chunks = _chunks(paths)
        found = tokens[session_dir]
        if found is not None and chunks.first_ms is not None:
            entry = entries[session_dir]
            sessions.append(
                _Session(
                    session_dir.name,
                    found,
                    chunks,
                    _Opening(
                        str(mapping(entry.get("metadata")).get(TEMPLATE_DIGEST)),
                        _preview(mapping(entry.get("session")).get("preview")),
                    ),
                )
            )
    return sessions


def _words(text: object) -> str:
    """Return a text with each run of white space as one space; none for another value."""
    return " ".join(text.split()) if isinstance(text, str) else ""


def _preview(text: object) -> str:
    """Return the opening a summary states, without the mark Vibe ends a cut one with."""
    return _words(text).removesuffix(CUT_MARK).rstrip()


def _started(sessions: list[_Session]) -> tuple[dict[str, str], list[tuple[str, str]]]:
    """Return the agent of each session a start call names, and the task and agent of each call that names none."""
    named: dict[str, str] = {}
    unsettled: list[tuple[str, str]] = []
    for session in sessions:
        for effect in session.chunks.effects.values():
            if effect.tool != SPAWN_TOOL:
                continue
            asked = mapping(effect.detail.get("input"))
            agent = agent_name(asked.get("agent"))
            child = effect.detail.get("childSessionId")
            if isinstance(child, str):
                named[child] = agent
            else:
                unsettled.append((_words(asked.get("task")), agent))
    return named, unsettled


def _agents(root_id: str, sessions: list[_Session]) -> dict[str, str]:
    """Return the agent each session runs, as the call that started it names it."""
    named, unsettled = _started(sessions)
    agents = {root_id: PARENT, **named}
    # A start call that never settled names no session. Its session runs the
    # agent of a named session with the same definition, else the one agent
    # whose unsettled task opens as the session's first message does.
    definitions: dict[str, set[str]] = {}
    for session in sessions:
        if session.name in named:
            definitions.setdefault(session.opening.definition, set()).add(
                named[session.name]
            )
    for session in sessions:
        if session.name in agents:
            continue
        preview = session.opening.preview
        candidates = definitions.get(session.opening.definition) or {
            agent
            for task, agent in unsettled
            if len(preview) >= MIN_PREVIEW_CHARS and task.startswith(preview)
        }
        if len(candidates) == 1:
            agents[session.name] = next(iter(candidates))
    return agents


def _requests(
    store: Path, sessions: list[_Session], watch: Path | None
) -> tuple[list[Request], bool]:
    """Return the requests of the run's sessions, and whether a watch supplied any."""
    requests = _watched(watch)
    watched = bool(requests)
    for session in sessions:
        for request in _journal_requests(store / session.name):
            requests.setdefault((request.session, request.action), request)
    names = {session.name for session in sessions}
    events = [r.as_event() for r in requests.values() if r.session in names]
    return events, watched


def vibe_reading(store: Path, root_id: str, watch: Path | None = None) -> Reading:
    """Read one run's sessions from a Vibe store as its timing events."""
    sessions = _sessions(store, root_id)
    agents = _agents(root_id, sessions)
    model = _root_model(store, root_id)
    requests, watched = _requests(store, sessions, watch)
    timed = Counter(request.session for request in requests)
    events: list[Event] = []
    for session in sessions:
        agent = agents.get(session.name, agent_name(None))
        events.append(session.span(agent, model, timed[session.name]))
        events.extend(_tool_calls(session.name, session.chunks))
    return Reading(
        tool=TOOL,
        parser=PARSER,
        sources=Sources(
            seconds="chunks",
            tokens="summary",
            requests=WATCHED_JOURNAL if watched else JOURNAL,
        ),
        # Without a watch the journal holds a part of the requests, so their
        # failures are a part too and no count of them is stated.
        reports=Reports(failed_requests=watched, failed_tool_calls=True),
        events=(*events, *requests),
    )
