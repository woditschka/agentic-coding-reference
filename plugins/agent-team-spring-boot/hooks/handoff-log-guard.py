#!/usr/bin/env python3
"""Deny a redirect, a `tee`, or a write-tool call onto the handoff log, and defer everything else.

A PreToolUse backstop over the write tools and Bash: the only sanctioned write
is `python3 scripts/agent-team/handoff.py append`, and a malformed payload defers. Other
writers (`cp`, `mv`, `rm`, `sed -i`) and a quoted, escaped, or expanded
spelling of the path are not read. The path is matched without regard to case,
repeated slashes, or `.` segments. A write tool's target is also resolved
through the symbolic links that exist when the hook runs; a Bash redirect
through a link is not. Codex CLI's write tool is `apply_patch`,
whose one argument is the patch text: there the files the patch's header lines
name are read. The deterministic control on every tool is `handoff.py
validate` in the quality gate.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "handoff-log-guard.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(1)

import json
import os.path
import re

DENY_REASON = (
    "handoff-log-guard.py: a direct write to .scratch/handoff.jsonl was "
    "refused, and the log is unchanged. Append the record with python3 "
    "scripts/agent-team/handoff.py append <type>, the record on stdin through "
    "a quoted heredoc, as the handoff-append skill shows."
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
# Codex CLI's write tool. The patch text arrives as `command`, and a header
# line names each file the patch adds, updates, deletes or moves a file to.
# A line of file content opens with `+` or `-`. Whether Codex trims a header
# line is not known, so one behind spaces or tabs counts: a context line of
# that shape is denied too, which errs toward the log.
PATCH_TOOL = "apply_patch"
PATCH_TARGET = re.compile(
    r"^[ \t]*\*\*\* (?:Add File|Update File|Delete File|Move to): (.*)$",
    re.MULTILINE,
)

# The log path as a file-path target, matched per line after normalising and
# case-folding: absolute and nested forms count, foo.scratch/... does not. A
# path argument carrying the log name after a newline still denies.
FILE_PATH_TARGET = re.compile(r"(^|/)\.scratch/handoff\.jsonl$")
LOG_FILE = ".scratch/handoff.jsonl"

# A physical line is read once, as its whitespace-delimited tokens, so the scan
# stays linear in the command's length: the hook has a time limit, and a hook
# that runs out of it denies nothing.
#
# The log path inside one token, followed by a hard token end. Repeated slashes
# and `.` segments between the directory and the file name count as one slash.
LOG_PATH = re.compile(r"\.scratch(?:/+\.)*/+handoff\.jsonl(?=[;&|)]|\Z)", re.IGNORECASE)
REDIRECT = ">"
# A redirect operator with nothing after it takes what follows as its target:
# `>`, the clobber form `>|`, and the duplicating form `>&`; `>>`, `&>` and
# `&>>` end in the first.
OPEN_REDIRECT = re.compile(r">[|&]?\Z")
# `tee` as a command word: a whole token, or the end of one after an operator.
TEE_WORD = re.compile(r"(?:\A|[;&|])tee\Z", re.IGNORECASE)
# `tee` writes every operand, so any options and operands may precede the log.
# An operator or an input redirect ends the operands.
OPERAND_END = re.compile(r"[;&|<]")

SANCTIONED_PREFIX = "python3 scripts/agent-team/handoff.py "
SANCTIONED_LINE_METACHARS = re.compile(r"[;&|>()$`]")

# One left-to-right pass over a line: an escaped character, a heredoc
# operator, or a quoted segment, whichever starts first. An operator or a quote
# character inside a quoted segment is therefore never read as its own lexeme.
# `<<<` is a here-string and opens no body. A quote pair spanning a newline is
# no lexeme, so a multi-line quoted mention still denies: a recoverable false
# positive. The shell reads a delimiter up to the end of its word, so an
# operator is one only when a token end follows the delimiter.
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
# A quote the line leaves open starts a string that spans lines. The shell
# reads no operator there, except inside a `$(` of a double-quoted string.
HEREDOC_LEXEME = re.compile(
    _LEXEMES + r"|(?:^|(?<=[ \t;&|(]))#.*" + r"|(?P<open>['\"])"
)
# A backslash before a line break joins the two lines, unless it is itself escaped.
CONTINUED_LINE = re.compile(r"(?<!\\)((?:\\\\)*)\\\n")
# A line that ends in an odd number of backslashes runs on in the next one.
CONTINUED_END = re.compile(r"(?<!\\)(?:\\\\)*\\\Z")
COMMAND_SUBSTITUTION = "$("


def _runs_on(line: str) -> bool:
    """Tell whether a backslash at the line's end joins the next line to it."""
    # A backslash that ends a comment joins nothing: the shell runs the next line.
    in_comment = any(
        found.group().startswith("#") for found in HEREDOC_LEXEME.finditer(line)
    )
    return bool(CONTINUED_END.search(line)) and not in_comment


def first_line_and_rest(command: str) -> tuple[list[str], str]:
    """Split the command after its first line, given as the lines a backslash before a line break joins."""
    lines = command.lstrip().split("\n")
    last = 0
    while last + 1 < len(lines) and _runs_on(lines[last]):
        last += 1
    return lines[: last + 1], "\n".join(lines[last + 1 :])


def drop_quoted_heredoc_body(first: str, rest: str) -> str:
    """Return `rest` without the body of each quoted heredoc that `first` opens and `rest` closes."""
    # A quoted heredoc's body is inert data; `<<-` closes on a tab-indented
    # delimiter. An unquoted body expands and stays scanned, as do the lines
    # after a closing delimiter and a body whose delimiter never comes.
    lines = rest.split("\n") if rest else []
    kept = []
    start = 0
    string_start = None
    for marker in HEREDOC_LEXEME.finditer(first):
        if marker.group("open"):
            string_start = string_start or marker
            continue
        delimiter = marker.group("delim")
        if delimiter is None:
            continue
        if string_start and not (
            string_start.group("open") == '"'
            and COMMAND_SUBSTITUTION in first[string_start.end() : marker.start()]
        ):
            break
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
    parts, rest = first_line_and_rest(command)
    first = "".join(part[:-1] for part in parts[:-1]) + parts[-1]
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
    # The later lines are joined after the heredoc bodies went: a quoted body
    # keeps its line breaks, and a join there could hide the line that closes
    # it. The lines count as written too: a comment does not run on, and
    # joined to the next line it could hide a write there.
    joined = CONTINUED_LINE.sub(r"\1", scan)
    lines = parts + scan.split("\n") + joined.split("\n")
    return any(_line_writes_log(strip_quoted(line)) for line in lines)


def _line_writes_log(line: str) -> bool:
    """Report whether one line redirects or tees onto the log, in one pass over its tokens."""
    redirect_open = tee_open = False
    for token in line.split():
        if _token_writes_log(token, takes_a_target=redirect_open or tee_open):
            return True
        redirect_open = OPEN_REDIRECT.search(token) is not None
        tee_open = TEE_WORD.search(token) is not None or (
            tee_open and OPERAND_END.search(token) is None
        )
    return False


def _token_writes_log(token: str, *, takes_a_target: bool) -> bool:
    """Report whether a token names the log as the target of a redirect or of an open `tee`.

    The log is a target at the start of its path or under a directory of it.
    A redirect inside the token reaches it from directly before the path, or
    from anywhere before the directory.
    """
    first_redirect = token.find(REDIRECT)
    for found in LOG_PATH.finditer(token):
        at = found.start()
        under_a_directory = token[at - 1 : at] == "/"
        if takes_a_target and (at == 0 or under_a_directory):
            return True
        if under_a_directory and 0 <= first_redirect < at - 1:
            return True
        if OPEN_REDIRECT.search(token[max(at - 2, 0) : at]) is not None:
            return True
    return False


def decide(payload_text: str) -> str | None:
    """Return the deny decision for one hook payload, or None to defer."""
    try:
        payload = json.loads(payload_text)
        tool = payload.get("tool_name", "")
        tool_input = payload.get("tool_input", {})
        cwd = payload.get("cwd")
    except (json.JSONDecodeError, AttributeError):
        return None
    # A payload field is untrusted: a cwd that is no text is read as absent.
    cwd = cwd if isinstance(cwd, str) else ""
    if not isinstance(tool, str) or not isinstance(tool_input, dict):
        return None
    if tool in WRITE_TOOLS:
        denies = _write_targets_log(tool_input, cwd)
    elif tool == PATCH_TOOL:
        denies = _patch_targets_log(tool_input.get("command"), cwd)
    elif tool == "Bash":
        denies = _bash_writes_log(tool_input, cwd)
    else:
        denies = False
    return DENY_DECISION if denies else None


def _write_targets_log(tool_input: dict[str, object], cwd: str) -> bool:
    return any(
        isinstance(path, str) and _names_log(path, cwd)
        for path in (tool_input.get("file_path"), tool_input.get("notebook_path"))
    )


def _patch_targets_log(patch: object, cwd: str) -> bool:
    return isinstance(patch, str) and any(
        _names_log(target.strip(), cwd) for target in PATCH_TARGET.findall(patch)
    )


def _names_log(path: str, cwd: str = "") -> bool:
    # normpath collapses repeated slashes and `.` and `..` segments. A
    # relative path is read from the working folder the payload names, so a
    # bare file name written from inside .scratch/ counts.
    return any(
        FILE_PATH_TARGET.search(os.path.normpath(_from(cwd, line)).casefold())
        is not None
        or _resolves_to_log(_from(cwd, line), cwd)
        for line in path.split("\n")
    )


def _resolves_to_log(path: str, cwd: str) -> bool:
    """Report whether the path reaches the log through a symbolic link.

    The path is resolved as the file system holds it now: a link to the
    scratch folder, or to the log, names the log although its spelling does
    not. The file a path resolves to is the log when it ends in the log's
    path, or when it is the file the working folder's own log resolves to.
    A path that cannot be resolved is left to its spelling.
    """
    try:
        resolved = os.path.realpath(path)
        own_log = os.path.realpath(_from(cwd, LOG_FILE))
    except (OSError, ValueError):
        return False
    return FILE_PATH_TARGET.search(resolved.casefold()) is not None or (
        resolved == own_log
    )


def _from(cwd: str, path: str) -> str:
    return path if not cwd or path.startswith("/") else f"{cwd}/{path}"


def _bash_writes_log(tool_input: dict[str, object], cwd: str) -> bool:
    command = tool_input.get("command", "")
    if not (isinstance(command, str) and command):
        return False
    # A shell command can call the patch tool with the patch as a heredoc.
    patches = PATCH_TOOL in command and _patch_targets_log(command, cwd)
    return patches or bash_command_denies(command)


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
