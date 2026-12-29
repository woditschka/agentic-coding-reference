#!/usr/bin/env python3
"""Hold a Mistral Vibe root to starting agents from their definitions.

Vibe loads an agent definition only when a spawn names it as `config_name`.
A spawn that carries a name alone starts a generic subagent, without the
definition's instructions, tool limits or model. Two Vibe hooks run this
script, told apart by the payload's `hook_event_name`:

* `session_start` prints the rule and the roster as context for the session's
  next message. It is advice: Vibe lets a failing `session_start` hook pass.
* `pre_tool` on the spawn call denies a spawn that names no configuration.
  It is registered `strict`, so any failure of this script denies as well.

The roster is the directory: every definition under `.vibe/agents/`, the
project's own beside the harness's. Whether a named configuration exists is
left to Vibe, which rejects an unknown one itself.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "vibe_spawn_guard.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    # The deny code: the spawn guard fails closed. Vibe lets a failing
    # `session_start` hook pass.
    raise SystemExit(2)

import json
import re
from pathlib import Path

# Relative to the session working directory, as the hook commands are.
AGENTS_DIR = Path(".vibe/agents")
SESSION_START = "session_start"

RULE = (
    "Start a harness agent from its definition: call agents.spawn with "
    "config_name set to the agent's name. A spawn without config_name starts "
    "a generic subagent, which lacks the definition's instructions, tool "
    "limits and model."
)

# A definition's file name reaches the model's context, so only a plain name
# is listed, and only so many of them.
_PLAIN_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
ROSTER_LIMIT = 64


def roster(agents_dir: Path = AGENTS_DIR) -> list[str]:
    """Return the names of the agent definitions on disk, sorted; none when unreadable."""
    try:
        files = sorted(agents_dir.glob("*.toml"))
    except OSError:
        return []
    names = [
        path.stem
        for path in files
        if path.is_file() and not path.is_symlink() and _PLAIN_NAME.fullmatch(path.stem)
    ]
    return names[:ROSTER_LIMIT]


def guidance(names: list[str]) -> str:
    """Return the rule, followed by the roster when one is on disk."""
    if not names:
        return RULE
    return f"{RULE} Definitions in {AGENTS_DIR}/: {', '.join(names)}."


def names_configuration(payload: dict[str, object]) -> bool:
    """Tell whether a spawn payload names a configuration to start from."""
    tool_input = payload.get("tool_input")
    config_name = (
        tool_input.get("config_name") if isinstance(tool_input, dict) else None
    )
    return isinstance(config_name, str) and bool(config_name.strip())


def respond(payload_text: str, agents_dir: Path = AGENTS_DIR) -> dict[str, object]:
    """Return the structured response for one hook payload; empty means allow.

    Anything that is not a session start is read as a spawn, so a payload
    that cannot be read denies.
    """
    try:
        payload = json.loads(payload_text)
    except (ValueError, RecursionError):
        payload = None
    if not isinstance(payload, dict):
        payload = {}
    text = guidance(roster(agents_dir))
    if payload.get("hook_event_name") == SESSION_START:
        return {"hook_specific_output": {"additional_context": text}}
    if names_configuration(payload):
        return {}
    return {"decision": "deny", "reason": text}


def main() -> int:
    """Answer the payload on stdin; an allow prints nothing."""
    response = respond(sys.stdin.read())
    if response:
        print(json.dumps(response))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
