#!/usr/bin/env python3
"""Constrain SendMessage to a bare "continue", the resume of an interrupted sub-agent.

A PreToolUse backstop that fails closed: anything but the literal continuation,
malformed input included, exits 2 with the reason on stderr, so no phrasing can
carry new work through the resume channel.

Where this file sits decides which channel installed it. A project's settings
register the guard in that project alone, from .claude/hooks/. A plugin's hooks,
in hooks/ at the plugin's root, run in every project where it is enabled, so
there the guard keeps to a harness project. A folder lies in one when a
scripts/layout.toml sits in it or above it within its git repository, or in it
alone outside a repository. The guard holds the message when the session's
project folder, CLAUDE_PROJECT_DIR, or the payload's working directory lies in
one, so a change of folder lets nothing through. It lets the message through
without a word only when neither does. A working directory that cannot be read
counts as inside, so the guard still fails closed.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "sendmessage-continue-only.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    # The deny code: this guard fails closed, and any other non-zero exit
    # lets the call through.
    raise SystemExit(2)

import json
import os
import re
from pathlib import Path

ALLOW_EXIT = 0
# Claude Code surfaces the stderr of exit 2 to the model and treats any other
# non-zero exit as a non-blocking error, so the deny is 2 and nothing else.
DENY_EXIT = 2

DENY_MESSAGE = (
    "sendmessage-continue-only.py: a SendMessage carries only the word "
    "'continue', which resumes an interrupted sub-agent, so this message was "
    "not sent and nothing changed. Send new instructions as a new Agent "
    "dispatch instead."
)

# Where this file sits says which channel installed it, never a variable or a
# project file. A project install keeps the hooks in .claude/hooks/, which
# Mistral Vibe reads too; a plugin keeps them in hooks/ at its root. A project
# can place files, but cannot move this one.
PROJECT_TOOL_FOLDERS = frozenset((".claude", ".vibe"))
PLUGIN_HOOK_FOLDER = "hooks"
# The rule of scripts/agent-team/project.py; a hook imports no engine module,
# and a producer-side suite holds the two together.
LAYOUT = Path("scripts") / "layout.toml"
REPOSITORY_MARK = ".git"

ALLOWED = frozenset(("continue", "continue."))

# ASCII whitespace only: str.split() would also collapse Unicode whitespace
# and widen the allowlist to decorated forms it never vetted.
_ASCII_WS = re.compile(r"[ \t\r\n\f\v]+")


def plugin_root(hook_file: str) -> Path | None:
    """Return the plugin's root when the hook file sits in a plugin's hooks folder, or None in a project install."""
    # Not resolved: a link at .claude/hooks/ leaves the file in the project's
    # folder, and its parent's name stays the tool's.
    folder = Path(hook_file).absolute().parent
    if folder.name != PLUGIN_HOOK_FOLDER or folder.parent.name in PROJECT_TOOL_FOLDERS:
        return None
    return folder.parent


PLUGIN_ROOT = plugin_root(__file__)


def in_harness_project(cwd: object) -> bool:
    """Report whether a harness project holds the working directory; one that cannot be read counts as inside."""
    if not isinstance(cwd, str) or not cwd:
        return True
    try:
        origin = Path(cwd).resolve()
        upwards = (origin, *origin.parents)
        searched: tuple[Path, ...] = (origin,)
        for count, directory in enumerate(upwards, start=1):
            if (directory / REPOSITORY_MARK).exists():
                searched = upwards[:count]
                break
        return any((directory / LAYOUT).is_file() for directory in searched)
    except (OSError, ValueError, RuntimeError):
        return True


def payload_cwd(payload_text: str) -> object:
    """Return the payload's working directory as sent, or None when the payload is no JSON object."""
    try:
        payload = json.loads(payload_text)
    except (ValueError, RecursionError):
        return None
    return payload.get("cwd") if isinstance(payload, dict) else None


def normalized_message(payload_text: str) -> str:
    """Return the message lowercased and whitespace-collapsed, or '' on any malformation."""
    try:
        payload = json.loads(payload_text)
        message = payload.get("tool_input", {}).get("message", "")
    except (json.JSONDecodeError, AttributeError):
        return ""
    if not isinstance(message, str):
        return ""
    return _ASCII_WS.sub(" ", message).strip(" ").lower()


def guarded(project_dir: str, cwd: object) -> bool:
    """Report whether the session's project folder or the working directory lies in a harness project; an unset project folder lies in none."""
    return bool(project_dir and in_harness_project(project_dir)) or in_harness_project(
        cwd
    )


def decide(
    payload_text: str, plugin: Path | None = PLUGIN_ROOT, project_dir: str = ""
) -> int:
    """Return the exit code for one payload: allow the bare continuation, deny anything else; in a plugin, allow where neither folder lies in a harness project."""
    if plugin is not None and not guarded(project_dir, payload_cwd(payload_text)):
        return ALLOW_EXIT
    return ALLOW_EXIT if normalized_message(payload_text) in ALLOWED else DENY_EXIT


def main() -> int:
    """Decide for the payload on stdin and print the reason when denying."""
    try:
        code = decide(
            sys.stdin.read(), project_dir=os.environ.get("CLAUDE_PROJECT_DIR", "")
        )
    except Exception:  # noqa: BLE001 — an unexpected failure still fails closed
        code = DENY_EXIT
    if code != ALLOW_EXIT:
        print(DENY_MESSAGE, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
