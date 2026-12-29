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
absent. Codex CLI runs it as a Stop hook too, told apart by the `turn_id` its
payloads carry. There the human-message rule is absent as well, the nudge is
the `block` decision on stdout, and the project is the folder two above this
file's, so a session started in a subdirectory is held too. A scratch folder or ledger that
leads out of the project stands it down, so it writes nowhere else. Of the
router's answer, only names of the agent-name form reach the session.

Where this file sits decides which channel installed it. In a plugin, hooks/ at
the plugin's root, the guard first compares the project's engine folders with
the plugin's checksum list, through engine_copies.py beside it. It starts the
project's engine only over a comparison that found no difference; any other
answer ends the turn silently. In a project install, .claude/hooks/, it
compares nothing.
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

import importlib
import json
import os
import re
import subprocess
import tempfile
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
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
# Codex CLI names its event as Claude Code does. Every Codex payload carries a
# turn id, which no Claude Code payload does.
CODEX_EVENT = "Stop"
CODEX_MARK = "turn_id"
# Transcript marks of a row no human typed.
NOT_TYPED = ("isMeta", "isSidechain", "isCompactSummary", "toolUseResult")
# The queued-command row and the `origin` kinds are read from this hook's test
# fixtures, not from a recorded transcript. An origin without a kind, or of a
# kind outside this set, counts as typed.
QUEUED_COMMAND = "queued_command"
MACHINE_ORIGINS = frozenset(("task-notification", "coordinator", "channel", "peer"))

ROUTE_TIMEOUT_SECONDS = 30
# The router's answer comes from a project file. Only a name of the form agent
# names and rule ids take reaches the session; any other value is replaced.
NAME_FORM = re.compile(r"[a-z0-9][a-z0-9-]{0,63}", re.ASCII)
UNNAMED = "unnamed"

# Where this file sits says which channel installed it, never a variable or a
# project file. A project install keeps the hooks in .claude/hooks/, which
# Mistral Vibe reads too; a plugin keeps them in hooks/ at its root, beside its
# engine list. Codex CLI runs the copy in .claude/hooks/ as well. A project
# can place files, but cannot move this one.
PROJECT_TOOL_FOLDERS = frozenset((".claude", ".vibe"))
PLUGIN_HOOK_FOLDER = "hooks"
COMPARISON_MODULE = "engine_copies"

Runner = Callable[[Path, str], "subprocess.CompletedProcess[str]"]
Clock = Callable[[], datetime]
Verdict = tuple[int, str, str]


def utc_now() -> datetime:
    """Return the current time, aware and in UTC."""
    return datetime.now(UTC)


def run_router(script: Path, project_dir: str) -> subprocess.CompletedProcess[str]:
    """Run the engine's route command in the project and return the finished process."""
    return subprocess.run(
        # Isolated: no PYTHON* variable and no user site folder reaches
        # the engine, which puts its own folder on the import path.
        [sys.executable, "-I", "-B", str(script), "route"],
        capture_output=True,
        text=True,
        timeout=ROUTE_TIMEOUT_SECONDS,
        cwd=project_dir,
        check=False,
    )


class Outside(NamedTuple):
    """What the guard reaches outside its process: the router run and the clock."""

    runner: Runner = run_router
    clock: Clock = utc_now


def plugin_root(hook_file: str) -> Path | None:
    """Return the plugin's root when the hook file sits in a plugin's hooks folder, or None in a project install."""
    # Not resolved: a link at .claude/hooks/ leaves the file in the project's
    # folder, and its parent's name stays the tool's.
    folder = Path(hook_file).absolute().parent
    if folder.name != PLUGIN_HOOK_FOLDER or folder.parent.name in PROJECT_TOOL_FOLDERS:
        return None
    return folder.parent


PLUGIN_ROOT = plugin_root(__file__)
# The project a project install sits in. Codex CLI names no project folder to
# a hook, and its payload's cwd is the folder the session started in.
OWN_PROJECT = str(Path(__file__).absolute().parent.parent.parent)


def engines_match(project: Path, plugin: Path | None = PLUGIN_ROOT) -> bool:
    """Report whether the project's engine may start: always in a project install, in a plugin only over a clean comparison."""
    if plugin is None:
        return True
    try:
        return not _comparison(plugin).differing(plugin, project)
    except Exception:  # noqa: BLE001 — an engine that cannot be checked is not started
        return False


def _comparison(plugin: Path) -> ModuleType:
    """Import the plugin's comparison module from its hooks folder, ahead of every other place on the import path."""
    # The import system spells a module's file from an absolute path entry.
    folder = (plugin / PLUGIN_HOOK_FOLDER).resolve()
    # A module of the same name imported earlier, or found further down the
    # path, is not the plugin's: the one imported must come from its folder.
    sys.modules.pop(COMPARISON_MODULE, None)
    sys.path.insert(0, str(folder))
    try:
        module = importlib.import_module(COMPARISON_MODULE)
    finally:
        sys.path.remove(str(folder))
    if Path(module.__file__ or "") != folder / f"{COMPARISON_MODULE}.py":
        raise ImportError(f"{COMPARISON_MODULE} did not load from {folder}")
    return module


def route_decision(
    project_dir: str, runner: Runner = run_router
) -> dict[str, object] | None:
    """Return the parsed route decision, or None on any malfunction."""
    project = Path(project_dir)
    script = project / "scripts" / "agent-team" / "handoff.py"
    if not ((project / LEDGER).is_file() and script.is_file()):
        return None
    try:
        proc = runner(script, project_dir)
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


def shown_name(value: object) -> str:
    """Return the value when it has the name form, else the fixed word."""
    return value if isinstance(value, str) and NAME_FORM.fullmatch(value) else UNNAMED


def leads_outside(project: Path) -> bool:
    """Report whether the scratch folder or the ledger resolves outside the project."""
    # The rule of the engine's default-ledger refusal: a link at the folder or
    # at the ledger that leads out, or a loop, keeps every write here away.
    try:
        root = project.resolve()
        places = ((project / LEDGER).resolve(), (project / STATE).parent.resolve())
    except (OSError, RuntimeError):
        return True
    return any(not place.is_relative_to(root) for place in places)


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
        if row is not None and typed_by_a_human(row):
            last = datetime.fromisoformat(row["timestamp"])
    return last is None or last > latest_record


def nudge(
    project_dir: str,
    session: object,
    human_spoke: Callable[[datetime], bool],
    outside: Outside,
) -> str | None:
    """Return the nudge text when a dispatch is owed and the session's bounds leave room."""
    project = Path(project_dir)
    if leads_outside(project) or not engines_match(project):
        return None
    decision = route_decision(project_dir, outside.runner)
    agents = owed_agents(decision)
    if not (decision and agents):
        return None
    if not (isinstance(session, str) and session):
        return None
    # A record ends at the newline alone: its text may hold the other
    # separators that splitlines breaks on.
    position, latest_type, latest = ledger_position(
        (project / LEDGER).read_text(encoding="utf-8").split("\n")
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
    names = ", ".join(shown_name(agent) for agent in agents)
    return (
        f"intake-stop-guard: the turn ended while the router names a dispatch to "
        f"{names} (rule {shown_name(decision.get('rule'))}), so the session was "
        "held. Run the loop, or tell the human why not."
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


def _codex_stop(
    payload: dict[str, object], own_project: str, outside: Outside
) -> Verdict:
    # The format of a Codex transcript is not read, so no human message can
    # be placed. The bounds are the ledger position and the session's count,
    # as on Claude Code; stop_hook_active is not read here either.
    text = nudge(own_project, payload["session_id"], lambda _latest: False, outside)
    return (
        (ALLOW_EXIT, json.dumps({"decision": "block", "reason": text}), "")
        if text
        else ALLOW
    )


def decide(
    payload_text: str,
    project_dir: str,
    runner: Runner = run_router,
    clock: Clock = utc_now,
) -> Verdict:
    """Return the exit code, stdout and stderr for one hook payload of any of the three tools."""
    outside = Outside(runner, clock)
    try:
        payload = json.loads(payload_text)
        if payload.get("hook_event_name") == VIBE_EVENT:
            return _vibe_post_agent(payload, outside)
        if payload.get("hook_event_name") == CODEX_EVENT and CODEX_MARK in payload:
            return _codex_stop(payload, OWN_PROJECT, outside)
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
