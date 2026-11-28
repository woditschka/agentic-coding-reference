#!/usr/bin/env python3
"""Hold the main session while route names a dispatch, and allow otherwise.

A backstop that fails open, from intake to the last review: a turn that ends
while the router names agents to dispatch is nudged once per ledger position,
at most five times per session. It stands down when a human message is later
than the latest record, and on every other route answer. Every malfunction
allows, so a session is never trapped on an infrastructure error. Claude
Code's `stop_hook_active` is not read: one turn chain spans a whole headless
run, so it would cap the run at one nudge. Claude Code runs the guard as a Stop
hook; Mistral Vibe runs it as a post_agent hook, where the stand-down rule is
absent.
"""

import json
import os
import subprocess
import sys
from collections.abc import Callable, Iterable
from datetime import datetime
from pathlib import Path

ALLOW_EXIT = 0
BLOCK_EXIT = 2
ALLOW = (ALLOW_EXIT, "", "")

LEDGER = Path(".scratch") / "handoff.jsonl"
# The session, its nudge count and the record count of its last nudge.
STATE = Path(".scratch") / "stop-guard.json"
MAX_NUDGES_PER_SESSION = 5
VIBE_EVENT = "post_agent"
# Transcript marks of a user row no human typed.
NOT_TYPED = ("isMeta", "isSidechain", "isCompactSummary", "origin", "toolUseResult")

ROUTE_TIMEOUT_SECONDS = 30

Runner = Callable[..., "subprocess.CompletedProcess[str]"]
Verdict = tuple[int, str, str]


def route_decision(
    project_dir: str, runner: Runner = subprocess.run
) -> dict[str, object] | None:
    """Return the parsed route decision, or None on any malfunction."""
    project = Path(project_dir)
    script = project / "scripts" / "handoff.py"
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


def ledger_position(lines: Iterable[str]) -> tuple[int, datetime]:
    """Return the record count and the latest record's time; raise when there is none."""
    records = [line for line in lines if line.strip()]
    return len(records), datetime.fromisoformat(json.loads(records[-1])["ts"])


def typed_by_a_human(row: object) -> bool:
    """Return whether a transcript row is a message a human typed."""
    if not isinstance(row, dict) or row.get("type") != "user":
        return False
    if any(row.get(mark) for mark in NOT_TYPED):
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
    runner: Runner = subprocess.run,
) -> str | None:
    """Return the nudge text when a dispatch is owed and the session's bounds leave room."""
    decision = route_decision(project_dir, runner)
    agents = owed_agents(decision)
    if not (decision and agents):
        return None
    project = Path(project_dir)
    position, latest = ledger_position((project / LEDGER).read_text().splitlines())
    stored = (
        json.loads((project / STATE).read_text()) if (project / STATE).exists() else {}
    )
    nudges = stored["nudges"] if stored.get("session") == session else 0
    repeat = nudges and stored["position"] == position
    if not session or repeat or nudges >= MAX_NUDGES_PER_SESSION or human_spoke(latest):
        return None
    state = {"session": session, "nudges": nudges + 1, "position": position}
    (project / STATE).write_text(json.dumps(state) + "\n")
    return (
        f"The router names a dispatch: {', '.join(agents)} (rule {decision.get('rule')}). "
        "Run the loop, or tell the human why not."
    )


def _claude_stop(
    payload: dict[str, object], project_dir: str, runner: Runner
) -> Verdict:
    if not project_dir:
        return ALLOW

    def human_spoke(latest_record: datetime) -> bool:
        with Path(str(payload["transcript_path"])).open(encoding="utf-8") as rows:
            return human_spoke_since(rows, latest_record)

    text = nudge(project_dir, payload["session_id"], human_spoke, runner)
    return (BLOCK_EXIT, "", text) if text else ALLOW


def _vibe_post_agent(payload: dict[str, object], runner: Runner) -> Verdict:
    # Vibe's transcript rows carry no time, so no human message can be placed.
    if payload.get("parent_session_id"):
        return ALLOW
    cwd, session = str(payload["cwd"]), payload["session_id"]
    text = nudge(cwd, session, lambda _latest: False, runner)
    return (
        (ALLOW_EXIT, json.dumps({"decision": "deny", "reason": text}), "")
        if text
        else ALLOW
    )


def decide(
    payload_text: str, project_dir: str, runner: Runner = subprocess.run
) -> Verdict:
    """Return the exit code, stdout and stderr for one hook payload of either tool."""
    try:
        payload = json.loads(payload_text)
        if payload.get("hook_event_name") == VIBE_EVENT:
            return _vibe_post_agent(payload, runner)
        return _claude_stop(payload, project_dir, runner)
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
