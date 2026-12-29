#!/usr/bin/env python3
"""Hold a Codex CLI session to starting agents by name, and an agent that changes no file to patching none.

Codex CLI starts an agent from its definition only when a spawn names it as
`agent_type`. Without one the first tool generation starts a copy of the root
session or the built-in default agent; the second generation, the one
observed, was not read. A Codex agent file also grants and withholds no
tool, so every agent holds the patch tool. Three Codex hooks run this script,
each naming its mode as the one argument:

* `session`, on `SessionStart`, prints the rule and the roster as context for
  the session. It is advice, and carries no decision.
* `patch`, on `PreToolUse` for `apply_patch`, denies the call inside an agent
  whose `agent_type` is one of the project's reviewers or one of the agents
  the manifest lists as changing no file, and passes every other call. A
  shell command that writes a file is not read. This mode fails open: a
  payload or a roster that cannot be read passes.
* `spawn`, on `PreToolUse` for the spawn tool, denies a spawn whose
  `agent_type` is not the name of a definition under `.codex/agents/`. This
  mode fails closed: a payload that cannot be read denies. An argument that
  is none of the three is read as `spawn`.

The roster is the directory: every definition under `.codex/agents/`, the
project's own beside the harness's. A definition's name is its `name` key,
which is what Codex CLI starts an agent by; the file's name plays no part.
The hook runs before every spawn, so it reads the first 64 files in name
order, each up to 128 KiB: a definition past either bound is no agent here.
A built-in Codex agent that the project does not define is refused. The
reviewers are the ones the doctor reads: the floor in
`scripts/agent-team/doctor-expectations.toml` and `extra_reviewers` in `scripts/layout.toml`. The other agents that change no file are `no_edit`
under `[agents]` in the same manifest. The project is the folder two above
this file's, so the session's working directory plays no part.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "codex_agent_guard.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    # The deny code: the spawn guard fails closed. The registrations of the
    # other two modes turn a failed run of this script into a pass.
    raise SystemExit(2)

import json
import re
import tomllib
from pathlib import Path

PROGRAM = "codex_agent_guard.py"
SPAWN, PATCH, SESSION = "spawn", "patch", "session"
# Not resolved: a link at .codex/hooks/ leaves the file in the project's folder.
PROJECT = Path(__file__).absolute().parent.parent.parent
AGENTS_DIR = Path(".codex") / "agents"
MANIFEST = Path("scripts") / "agent-team" / "doctor-expectations.toml"
LAYOUT = Path("scripts") / "layout.toml"
# A project file is untrusted input, read to this bound and no further.
READ_LIMIT = 1 << 20

RULE = (
    "Start a harness agent from its definition: call the spawn tool with "
    "agent_type set to the agent's name. A spawn without agent_type loads no "
    "definition, so the agent lacks the definition's instructions and model."
)
SPAWN_REFUSED = (
    f"{PROGRAM}: a spawn without agent_type starts no harness agent, so it "
    "was refused and no agent started. Call the spawn tool again with "
    "agent_type set to the agent's name."
)
SPAWN_UNKNOWN = (
    f"{PROGRAM}: agent_type {{name}} names no definition in "
    f"{AGENTS_DIR.as_posix()}/, so the spawn was refused and no agent "
    "started. Call the spawn tool again with agent_type set to a defined "
    "agent's name."
)
SPAWN_NO_NAME = (
    f"{PROGRAM}: agent_type is not a plain agent name, so the spawn was "
    "refused and no agent started. Call the spawn tool again with agent_type "
    "set to a defined agent's name."
)
PATCH_REFUSED = (
    f"{PROGRAM}: {{agent}} is a reviewer, and a reviewer changes no file, so "
    "the patch was refused and nothing was written. Report the finding in "
    "the review-feedback record instead."
)
PATCH_REFUSED_NO_EDIT = (
    f"{PROGRAM}: {{agent}} changes no file, so the patch was refused and "
    "nothing was written. Return the result in the reply, or append the "
    "agent's record through the engine."
)

# A declared name reaches the model's context, so only a plain name is
# listed or printed, and only so many of them.
_PLAIN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", re.ASCII)
# A spawn waits for this hook, so one call reads this many definition files
# and this much of each. The longest shipped definition is under 20 KiB.
ROSTER_LIMIT = 64
DEFINITION_LIMIT = 128 << 10


def roster(project: Path = PROJECT) -> list[str]:
    """Return the plain names the regular definition files declare, sorted; none when the folder is unreadable."""
    try:
        files = sorted((project / AGENTS_DIR).glob("*.toml"))[:ROSTER_LIMIT]
    except OSError:
        return []
    names = (_table(path, DEFINITION_LIMIT).get("name") for path in files)
    return sorted(
        {
            name
            for name in names
            if isinstance(name, str) and _PLAIN_NAME.fullmatch(name)
        }
    )


def _listed(names: list[str]) -> str:
    return (
        f" Definitions in {AGENTS_DIR.as_posix()}/: {', '.join(names)}."
        if names
        else ""
    )


def _table(path: Path, limit: int = READ_LIMIT) -> dict[str, object]:
    """Return a project TOML file's content; empty when it is absent, too long or unreadable."""
    try:
        if path.is_symlink() or not path.is_file():
            return {}
        with path.open("rb") as handle:
            raw = handle.read(limit + 1)
        return tomllib.loads(raw.decode("utf-8")) if len(raw) <= limit else {}
    except (OSError, ValueError, RecursionError):
        return {}


def _names(table: dict[str, object], section: str, key: str) -> set[str]:
    held = table.get(section)
    listed = held.get(key) if isinstance(held, dict) else None
    if not isinstance(listed, list):
        return set()
    return {
        name for name in listed if isinstance(name, str) and _PLAIN_NAME.fullmatch(name)
    }


def reviewers(manifest: dict[str, object], project: Path = PROJECT) -> set[str]:
    """Return the project's reviewer names: the manifest's floor and the layout's extras."""
    floor = _names(manifest, "reviewers", "floor")
    extras = _names(_table(project / LAYOUT), "harness", "extra_reviewers")
    return floor | extras


def no_edit_agents(manifest: dict[str, object]) -> set[str]:
    """Return the names the manifest lists as changing no file, beside the reviewers."""
    return _names(manifest, "agents", "no_edit")


def denial(reason: str) -> str:
    """Return the PreToolUse output that denies a call with the reason."""
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        },
        separators=(",", ":"),
    )


def _payload(payload_text: str) -> dict[str, object]:
    """Return the payload as a table; empty when it cannot be read as one."""
    try:
        payload = json.loads(payload_text)
    except (ValueError, RecursionError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _patch_response(payload: dict[str, object], project: Path) -> str:
    agent = payload.get("agent_type")
    if not isinstance(agent, str):
        return ""
    manifest = _table(project / MANIFEST)
    if agent in reviewers(manifest, project):
        return denial(PATCH_REFUSED.format(agent=agent))
    if agent in no_edit_agents(manifest):
        return denial(PATCH_REFUSED_NO_EDIT.format(agent=agent))
    return ""


def _spawn_response(payload: dict[str, object], project: Path) -> str:
    tool_input = payload.get("tool_input")
    agent_type = tool_input.get("agent_type") if isinstance(tool_input, dict) else None
    names = roster(project)
    if isinstance(agent_type, str) and agent_type in names:
        return ""
    if not (isinstance(agent_type, str) and agent_type.strip()):
        refusal = SPAWN_REFUSED
    elif _PLAIN_NAME.fullmatch(agent_type):
        # Only a plain name of bounded length is repeated to the session.
        refusal = SPAWN_UNKNOWN.format(name=agent_type)
    else:
        refusal = SPAWN_NO_NAME
    return denial(refusal + _listed(names))


def respond(mode: str, payload_text: str, project: Path = PROJECT) -> str:
    """Return what one mode prints for one payload; nothing lets the call pass."""
    if mode == SESSION:
        return RULE + _listed(roster(project))
    payload = _payload(payload_text)
    if mode == PATCH:
        return _patch_response(payload, project)
    return _spawn_response(payload, project)


def main() -> int:
    """Answer the payload on stdin in the mode the argument names; a passed call prints nothing."""
    mode = sys.argv[1] if len(sys.argv) > 1 else SPAWN
    try:
        response = respond(mode, sys.stdin.read())
    except Exception:  # noqa: BLE001 — only the spawn guard fails closed on its own failure
        response = "" if mode in (PATCH, SESSION) else denial(SPAWN_REFUSED)
    if response:
        print(response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
