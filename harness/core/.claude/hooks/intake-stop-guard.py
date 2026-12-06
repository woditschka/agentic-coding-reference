#!/usr/bin/env python3
"""Hold the main session while route names a dispatch, and allow otherwise.

A backstop that fails open, from intake to the last review: a turn that ends
while the router names agents to dispatch is nudged once per ledger position,
at most five times per session. It stands down when a human message is later
than the latest record, while a dispatch started inside the stall window is
the latest record, and on every other route answer. Every malfunction
allows, so a session is never trapped on an infrastructure error. Claude
Code's `stop_hook_active` is not read: one turn chain spans a whole headless
run, so it would cap the run at one nudge. Claude Code runs the guard as a Stop
hook; Mistral Vibe runs it as a post_agent hook, where the stand-down rule is
absent.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "intake-stop-guard.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(1)

import json
import os
import subprocess
import tempfile
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import NamedTuple

ALLOW_EXIT = 0
BLOCK_EXIT = 2
ALLOW = (ALLOW_EXIT, "", "")

LEDGER = Path(".scratch") / "handoff.jsonl"
# Per session id: its nudge count and the record count of its last nudge.
STATE = Path(".scratch") / "stop-guard.json"
MAX_NUDGES_PER_SESSION = 5
# The state keeps this many sessions, the most recently nudged last.
KEPT_SESSIONS = 20
# A dispatch-start younger than this is an agent still at work.
DISPATCH_START = "dispatch-start"
STALL_WINDOW = timedelta(minutes=10)
VIBE_EVENT = "post_agent"
# Transcript marks of a row no human typed.
NOT_TYPED = ("isMeta", "isSidechain", "isCompactSummary", "toolUseResult")
# The queued-command row and the `origin` kinds are read from this hook's test
# fixtures, not from a recorded transcript. An origin without a kind, or of a
# kind outside this set, counts as typed.
QUEUED_COMMAND = "queued_command"
MACHINE_ORIGINS = frozenset(("task-notification", "coordinator", "channel", "peer"))

ROUTE_TIMEOUT_SECONDS = 30

Runner = Callable[..., "subprocess.CompletedProcess[str]"]
Clock = Callable[[], datetime]
Verdict = tuple[int, str, str]


def utc_now() -> datetime:
    """Return the current time, aware and in UTC."""
    return datetime.now(UTC)


class Outside(NamedTuple):
    """What the guard reaches outside its process: the router run and the clock."""

    runner: Runner = subprocess.run
    clock: Clock = utc_now


def route_decision(
    project_dir: str, runner: Runner = subprocess.run
) -> dict[str, object] | None:
    """Return the parsed route decision, or None on any malfunction."""
    project = Path(project_dir)
    script = project / "scripts" / "agent-team" / "handoff.py"
    if not ((project / LEDGER).is_file() and script.is_file()):
        return None
    try:
        proc = runner(
            [sys.executable, str(script), "route"],
            capture_output=True,
            text=True,
            timeout=ROUTE_TIMEOUT_SECONDS,
            cwd=project_dir,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    try:
        decision = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None
    return decision if isinstance(decision, dict) else None


def owed_agents(decision: dict[str, object] | None) -> list[str]:
    """Return the agents a dispatch decision names; every other answer names none."""
    if not decision or decision.get("decision") != "dispatch":
        return []
    named = decision.get("next")
    return [a for a in named if isinstance(a, str)] if isinstance(named, list) else []


def ledger_position(lines: Iterable[str]) -> tuple[int, str, datetime]:
    """Return the record count and the latest record's type and time; raise when there is none."""
    records = [line for line in lines if line.strip()]
    latest = json.loads(records[-1])
    return len(records), latest.get("type"), datetime.fromisoformat(latest["ts"])


def dispatch_in_flight(latest_type: str, latest: datetime, now: datetime) -> bool:
    """Return whether the latest record is a dispatch started inside the stall window."""
    return latest_type == DISPATCH_START and now - latest < STALL_WINDOW


def read_state(path: Path) -> dict[str, dict[str, int]]:
    """Return the well-formed session entries; an unreadable or damaged file holds none."""
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(stored, dict):
        return {}
    return {
        session: entry
        for session, entry in stored.items()
        if isinstance(entry, dict)
        and all(type(entry.get(key)) is int for key in ("nudges", "position"))
    }


def write_state(path: Path, sessions: dict[str, dict[str, int]]) -> None:
    """Replace the state file in one step, so a reader never sees half a write."""
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(json.dumps(sessions) + "\n")
        Path(temp).replace(path)
    except OSError:
        Path(temp).unlink(missing_ok=True)
        raise


def _from_a_machine(holder: dict[str, object]) -> bool:
    origin = holder.get("origin")
    kind = origin.get("kind") if isinstance(origin, dict) else origin
    return kind in MACHINE_ORIGINS


def typed_by_a_human(row: object) -> bool:
    """Return whether a transcript row is a message a human typed."""
    if not isinstance(row, dict) or _from_a_machine(row):
        return False
    if any(row.get(mark) for mark in NOT_TYPED):
        return False
    if row.get("type") == "attachment":
        # A message typed while a turn runs is queued as an attachment row.
        queued = row.get("attachment")
        return (
            isinstance(queued, dict)
            and queued.get("type") == QUEUED_COMMAND
            and not _from_a_machine(queued)
        )
    if row.get("type") != "user":
        return False
    content = row.get("message", {}).get("content")
    return isinstance(content, str) or not any(
        isinstance(block, dict) and block.get("type") == "tool_result"
        for block in content
    )


def human_spoke_since(transcript: Iterable[str], latest_record: datetime) -> bool:
    """Return whether the last human message is later than the record; none found counts as later."""
    last = None
    for line in transcript:
        row = json.loads(line) if line.strip() else None
        if typed_by_a_human(row):
            last = datetime.fromisoformat(row["timestamp"])
    return last is None or last > latest_record


def nudge(
    project_dir: str,
    session: object,
    human_spoke: Callable[[datetime], bool],
    outside: Outside,
) -> str | None:
    """Return the nudge text when a dispatch is owed and the session's bounds leave room."""
    decision = route_decision(project_dir, outside.runner)
    agents = owed_agents(decision)
    if not (decision and agents):
        return None
    if not (isinstance(session, str) and session):
        return None
    project = Path(project_dir)
    position, latest_type, latest = ledger_position(
        (project / LEDGER).read_text().splitlines()
    )
    sessions = read_state(project / STATE)
    own = sessions.pop(session, {"nudges": 0, "position": 0})
    repeat = own["nudges"] and own["position"] == position
    if repeat or own["nudges"] >= MAX_NUDGES_PER_SESSION:
        return None
    if dispatch_in_flight(latest_type, latest, outside.clock()) or human_spoke(latest):
        return None
    # The caller's entry moves to the end, and the oldest entries fall off.
    sessions[session] = {"nudges": own["nudges"] + 1, "position": position}
    kept = dict(list(sessions.items())[-KEPT_SESSIONS:])
    write_state(project / STATE, kept)
    return (
        f"The router names a dispatch: {', '.join(agents)} (rule {decision.get('rule')}). "
        "Run the loop, or tell the human why not."
    )


def _claude_stop(
    payload: dict[str, object], project_dir: str, outside: Outside
) -> Verdict:
    if not project_dir:
        return ALLOW

    def human_spoke(latest_record: datetime) -> bool:
        with Path(str(payload["transcript_path"])).open(encoding="utf-8") as rows:
            return human_spoke_since(rows, latest_record)

    text = nudge(project_dir, payload["session_id"], human_spoke, outside)
    return (BLOCK_EXIT, "", text) if text else ALLOW


def _vibe_post_agent(payload: dict[str, object], outside: Outside) -> Verdict:
    # Vibe's transcript rows carry no time, so no human message can be placed.
    if payload.get("parent_session_id"):
        return ALLOW
    cwd, session = str(payload["cwd"]), payload["session_id"]
    text = nudge(cwd, session, lambda _latest: False, outside)
    return (
        (ALLOW_EXIT, json.dumps({"decision": "deny", "reason": text}), "")
        if text
        else ALLOW
    )


def decide(
    payload_text: str,
    project_dir: str,
    runner: Runner = subprocess.run,
    clock: Clock = utc_now,
) -> Verdict:
    """Return the exit code, stdout and stderr for one hook payload of either tool."""
    outside = Outside(runner, clock)
    try:
        payload = json.loads(payload_text)
        if payload.get("hook_event_name") == VIBE_EVENT:
            return _vibe_post_agent(payload, outside)
        return _claude_stop(payload, project_dir, outside)
    except Exception:  # noqa: BLE001 — a backstop never holds a session on its own failure
        return ALLOW


def main() -> int:
    """Decide for the payload on stdin and print what the calling tool reads."""
    code, out, err = decide(sys.stdin.read(), os.environ.get("CLAUDE_PROJECT_DIR", ""))
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
