#!/usr/bin/env python3
"""Deny a redirect, a `tee`, or a write-tool call onto the handoff log, and defer everything else.

A PreToolUse backstop over the write tools and Bash: the only sanctioned write
is `python3 scripts/handoff.py append`, and a malformed payload defers. Other
writers (`cp`, `mv`, `rm`, `sed -i`) and a quoted, escaped, or expanded
spelling of the path are not read. The path is matched without regard to case,
repeated slashes, or `.` segments. The deterministic control on every tool is
`handoff.py validate` in the quality gate.
"""

import json
import os.path
import re
import sys

DENY_REASON = (
    "Raw writes to .scratch/handoff.jsonl are prohibited. Append through the "
    "logic layer instead: python3 scripts/handoff.py append <type> with the "
    "record on stdin via a quoted heredoc (see the handoff-append skill)."
)

DENY_DECISION = json.dumps(
    {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": DENY_REASON,
        }
    },
    separators=(",", ":"),
)

WRITE_TOOLS = frozenset(("Write", "Edit", "MultiEdit", "NotebookEdit"))

# The log path as a file-path target, matched per line after normalising and
# case-folding: absolute and nested forms count, foo.scratch/... does not. A
# path argument carrying the log name after a newline still denies.
FILE_PATH_TARGET = re.compile(r"(^|/)\.scratch/handoff\.jsonl$")

# The log path as a shell token, scanned per physical line: preceded by a
# token start or a slash, followed by a hard token end. Repeated slashes and
# `.` segments between the directory and the file name count as one slash.
_WS = r"[^\S\n]"
PATH_SEG = r"(\S*/)?\.scratch(?:/+\.)*/+handoff\.jsonl(" + _WS + r"|[;&|)]|$)"
# `>`, `>>`, the clobber form `>|`, and the duplicating form `>&`; `&>` and
# `&>>` end in the first two.
REDIRECT_SIGNATURE = re.compile(r">{1,2}[|&]?" + _WS + r"*" + PATH_SEG, re.IGNORECASE)
# `tee` writes every operand, so any options and operands may precede the log.
# An operator or an input redirect ends the operands.
TEE_SIGNATURE = re.compile(
    r"(^|[;&|]|" + _WS + r")tee" + _WS + r"+(?:[^\s;&|<]+" + _WS + r"+)*" + PATH_SEG,
    re.IGNORECASE,
)

SANCTIONED_PREFIX = "python3 scripts/handoff.py "
SANCTIONED_LINE_METACHARS = re.compile(r"[;&|>()$`]")

# One left-to-right pass over a line: an escaped character, a heredoc
# operator, or a quoted segment, whichever starts first. An operator or a quote
# character inside a quoted segment is therefore never read as its own lexeme.
# `<<<` is a here-string and opens no body. A quote pair spanning a newline is
# no lexeme, so a multi-line quoted mention still denies: a recoverable false
# positive, never a bypass. The shell reads a delimiter up to the end of its
# word, so an operator is one only when a token end follows the delimiter.
_LEXEMES = (
    r"\\."
    r"|(?<!<)<<(?P<dash>-?)(?P<quote>['\"]?)(?P<delim>[A-Za-z_][A-Za-z0-9_]*)(?P=quote)"
    r"(?=[\s;&|()<>]|$)"
    r"|(?P<quoted>'[^'\n]*'|\"(?:\\.|[^\"\\\n])*\")"
)
SHELL_LEXEME = re.compile(_LEXEMES)
# The heredoc reading also stops at a comment: an unquoted `#` at the line
# start, or after a blank or a command separator, runs to the end of the line.
# The redirect scan still reads a comment, so a misread `#` hides nothing.
HEREDOC_LEXEME = re.compile(_LEXEMES + r"|(?:^|(?<=[ \t;&|(]))#.*")


def drop_quoted_heredoc_body(first: str, rest: str) -> str:
    """Return `rest` without the body of each quoted heredoc that `first` opens and `rest` closes."""
    # A quoted heredoc's body is inert data; `<<-` closes on a tab-indented
    # delimiter. An unquoted body expands and stays scanned, as do the lines
    # after a closing delimiter and a body whose delimiter never comes.
    lines = rest.split("\n") if rest else []
    kept = []
    start = 0
    for marker in HEREDOC_LEXEME.finditer(first):
        delimiter = marker.group("delim")
        if delimiter is None:
            continue
        indent = "\t" if marker.group("dash") else ""
        closer = next(
            (
                index
                for index in range(start, len(lines))
                if lines[index].lstrip(indent) == delimiter
            ),
            None,
        )
        if closer is None:
            break
        if not marker.group("quote"):
            kept.extend(lines[start : closer + 1])
        start = closer + 1
    kept.extend(lines[start:])
    return "\n".join(kept)


def strip_quoted(line: str) -> str:
    """Return the line with its single-line quoted segments removed."""
    # A quoted-path redirect is therefore missed by design; the gate's
    # validate step catches it.
    return SHELL_LEXEME.sub(
        lambda lexeme: "" if lexeme.group("quoted") else lexeme.group(0), line
    )


def bash_command_denies(command: str) -> bool:
    """Report whether the command carries a raw redirect or tee onto the log."""
    first, _, rest = command.partition("\n")
    first = first.lstrip()
    rest = drop_quoted_heredoc_body(first, rest)
    # A sanctioned handoff.py first line free of shell metacharacters is the
    # allow hook's jurisdiction and leaves the scan with its inert record
    # body; its trailing lines stay, so a redirect chained after the heredoc
    # closer still denies.
    if first.startswith(SANCTIONED_PREFIX) and not SANCTIONED_LINE_METACHARS.search(
        first
    ):
        scan = rest
    else:
        scan = first + "\n" + rest if rest else first
    return any(_line_writes_log(strip_quoted(line)) for line in scan.split("\n"))


def _line_writes_log(line: str) -> bool:
    return bool(REDIRECT_SIGNATURE.search(line) or TEE_SIGNATURE.search(line))


def decide(payload_text: str) -> str | None:
    """Return the deny decision for one hook payload, or None to defer."""
    try:
        payload = json.loads(payload_text)
        tool = payload.get("tool_name", "")
        tool_input = payload.get("tool_input", {})
    except (json.JSONDecodeError, AttributeError):
        return None
    if not isinstance(tool, str) or not isinstance(tool_input, dict):
        return None
    if tool in WRITE_TOOLS:
        denies = _write_targets_log(tool_input)
    elif tool == "Bash":
        denies = _bash_writes_log(tool_input)
    else:
        denies = False
    return DENY_DECISION if denies else None


def _write_targets_log(tool_input: dict[str, object]) -> bool:
    return any(
        isinstance(path, str) and _names_log(path)
        for path in (tool_input.get("file_path"), tool_input.get("notebook_path"))
    )


def _names_log(path: str) -> bool:
    # normpath collapses repeated slashes and `.` and `..` segments.
    return any(
        FILE_PATH_TARGET.search(os.path.normpath(line).casefold()) is not None
        for line in path.split("\n")
    )


def _bash_writes_log(tool_input: dict[str, object]) -> bool:
    command = tool_input.get("command", "")
    return isinstance(command, str) and bool(command) and bash_command_denies(command)


def main() -> int:
    """Print the decision for the payload on stdin, or nothing to defer."""
    try:
        decision = decide(sys.stdin.read())
    except Exception:  # noqa: BLE001 — a backstop never crashes the permission chain; it defers
        return 0
    if decision is not None:
        print(decision)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
