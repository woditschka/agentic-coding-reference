#!/usr/bin/env python3
"""Auto-allow a Bash command that is solely a handoff.py invocation, and defer everything else.

A PreToolUse backstop: it never denies, and a malformed payload defers, so the
worst case is the permission prompt the pipeline had before it existed. The
approval assumes the project root as the working directory, where the relative
`scripts/agent-team/handoff.py` is the project's own engine. A command naming another
log, schema directory, or layout file defers.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "handoff-allow.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(1)

import json
import re
import shlex

ALLOW_DECISION = json.dumps(
    {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
        }
    },
    separators=(",", ":"),
)

SANCTIONED_PREFIX = "python3 scripts/agent-team/handoff.py "

# No chaining, output redirection, or substitution metacharacter may appear
# on the command line.
FORBIDDEN_METACHARS = frozenset("$`;&|>()")

# Outside the canonical heredoc line, `<` is an input redirect from a
# caller-chosen file. `{` and the glob characters `*`, `?` and `[` may expand
# into an option after this check.
PLAIN_LINE_METACHARS = frozenset("<{*?[")

# Every subcommand accepts these three, and each one moves a read or a write
# to a caller-chosen path. argparse also accepts a prefix of a long option.
PATH_OPTIONS = ("--file", "--schemas", "--layout")

# `<<` is a heredoc operator only when unquoted: a `<<'EOF'` inside a quoted
# argument is a literal string, and the lines after it are real commands. No
# substring test can tell the two apart, so only the canonical append line,
# matched whole with the quoted delimiter as its tail, counts as a heredoc.
HEREDOC_APPEND_LINE = re.compile(
    r"^python3 scripts/agent-team/handoff\.py append [A-Za-z0-9][A-Za-z0-9_-]* "
    r"<<(?P<quote>['\"])(?P<delim>[A-Za-z_][A-Za-z0-9_]*)(?P=quote)$"
)


def body_ends_at_delimiter(body: str, delimiter: str) -> bool:
    """Report whether the heredoc body closes at its delimiter with nothing executable after it."""
    # Even a genuine heredoc runs any line after the closing delimiter.
    seen = False
    for line in body.split("\n"):
        if seen:
            if line.strip(" \t"):
                return False
        elif line == delimiter:
            seen = True
    return seen


def names_path_option(token: str) -> bool:
    """Report whether argparse could read the token as one of the path options."""
    # An ambiguous prefix counts too: the engine rejects it, and a prompt is
    # the cheaper error.
    name = token.partition("=")[0]
    return len(name) > len("--") and any(
        option.startswith(name) for option in PATH_OPTIONS
    )


def plain_line_is_sanctioned(line: str) -> bool:
    """Report whether a line without a heredoc keeps to the default paths and stdin."""
    if any(ch in PLAIN_LINE_METACHARS for ch in line):
        return False
    try:
        # The shell's own word splitting, so a quoted option is still read.
        tokens = shlex.split(line)
    except ValueError:
        return False
    return not any(names_path_option(token) for token in tokens)


def is_sanctioned(command: str) -> bool:
    """Report whether the command is exclusively a handoff.py invocation."""
    first, _, rest = command.partition("\n")
    # The shell skips spaces and tabs before a command, and no other character.
    first = first.lstrip(" \t")
    if any(ch in FORBIDDEN_METACHARS for ch in first):
        return False
    if not first.startswith(SANCTIONED_PREFIX):
        return False
    if "<<" in first:
        match = HEREDOC_APPEND_LINE.match(first)
        if not match:
            return False
        return body_ends_at_delimiter(rest, match.group("delim"))
    return rest.strip() == "" and plain_line_is_sanctioned(first)


def decide(payload_text: str) -> str | None:
    """Return the allow decision for one hook payload, or None to defer."""
    try:
        payload = json.loads(payload_text)
        tool = payload.get("tool_name")
        command = payload.get("tool_input", {}).get("command", "")
    except (json.JSONDecodeError, AttributeError):
        return None
    if tool != "Bash":
        return None
    if not isinstance(command, str) or not command:
        return None
    return ALLOW_DECISION if is_sanctioned(command) else None


def main() -> int:
    """Print the decision for the payload on stdin, or nothing to defer."""
    try:
        decision = decide(sys.stdin.read())
    except Exception:  # noqa: BLE001 — a backstop never breaks the permission chain; it defers
        return 0
    if decision is not None:
        print(decision)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
