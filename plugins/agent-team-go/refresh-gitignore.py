#!/usr/bin/env python3
"""Ensure the harness runtime ignore lines are present in a consumer's .gitignore.

    refresh-gitignore.py <target-gitignore> <block-source> <channel>

The channel word `copy` ensures the lines above the block's runtime section:
the ledger, the agent tools' local files, bytecode and operating-system
metadata. Any other word ensures every line of the block, as the suites block
needs on the copy channel. The
marker-free analogue of the chapter refresh: ownership is exact match
against the shipped block, so no sentinel and no recorded version enter the
project file. A missing line is appended, or placed above the project's first
re-include of a path in the folder it ignores, and a project's own ignores and
re-includes are never touched. The file keeps its line ending. One migration
removes lines: releases up to
v0.6.6 listed each file of scripts/agent-team/, and the one line for the
folder takes their place, down to the project's first re-include of a path in
that folder. Stdlib only.
"""

import re
import sys
from pathlib import Path

USAGE = "usage: refresh-gitignore.py <target-gitignore> <block-source> <channel>"
ARGS = 4
USAGE_EXIT = 2
FAILURE_EXIT = 1
# The comment that opens the runtime section, which the copy channel commits.
RUNTIME_SECTION = "# harness runtime"

# Added once, the first time a line is appended to a file with no runtime
# marker yet, so a minimal .gitignore never gains a bare, contextless path.
# The copy channel's lines are local files, not runtime; the header names both.
HEADER = (
    "\n# harness runtime and local files (harness-owned; kept current on upgrade)\n"
)
MARKER = "harness runtime"

# The folder holds the engines and nothing of the project's.
ENGINE_FOLDER = "scripts/agent-team/"
ENGINE_LINE = f"{ENGINE_FOLDER}*"
# The copy channel's line for the installed suites, which is no engine file's.
SUITES_LINE = f"{ENGINE_FOLDER}tests/"
ENGINE_REINCLUDE = re.compile(rf"!/?{re.escape(ENGINE_FOLDER)}").match
# The form of a runtime line that leaves room for a re-include below it.
FOLDER_SUFFIX = "/*"


def _newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def desired_lines(template_text: str, channel: str) -> list[str]:
    """Return the template lines this channel must carry, comments and blanks skipped."""
    # Under copy the runtime is committed, so the runtime section is skipped.
    lines: list[str] = []
    for line in template_text.splitlines():
        if channel == "copy" and line.lower().startswith(RUNTIME_SECTION):
            break
        if line and not line.startswith("#"):
            lines.append(line)
    return lines


def with_one_engine_line(text: str) -> tuple[str, int]:
    """Put the engine folder's line in place of the listed files, and return the new text with their number."""
    # Git lets the last match win, so a line below a project's own re-include
    # stays as it is.
    lines = text.splitlines(keepends=True)
    bare = [line.rstrip() for line in lines]
    end = next((i for i, line in enumerate(bare) if ENGINE_REINCLUDE(line)), len(bare))
    listed = [
        i
        for i, line in enumerate(bare[:end])
        if line.startswith(ENGINE_FOLDER) and line not in (ENGINE_LINE, SUITES_LINE)
    ]
    if ENGINE_LINE not in bare and listed:
        lines.insert(listed[0], ENGINE_LINE + _newline(text))
        listed = [i + 1 for i in listed]
    dropped = set(listed)
    return "".join(line for i, line in enumerate(lines) if i not in dropped), len(
        listed
    )


def refreshed_text(
    existing_text: str, template_text: str, channel: str
) -> tuple[str, int]:
    """Return the target's new content and the number of lines added."""
    existing = {line.rstrip() for line in existing_text.splitlines()}
    missing = [
        line for line in desired_lines(template_text, channel) if line not in existing
    ]
    if not missing:
        return existing_text, 0
    newline = _newline(existing_text)
    lines = existing_text.splitlines(keepends=True)
    # A missing path must never merge onto an unterminated final line.
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += newline
    appended = []
    for line in missing:
        above = _first_reinclude_below(lines, line)
        if above is None:
            appended.append(line)
        else:
            lines.insert(above, line + newline)
    out = "".join(lines)
    if appended and MARKER not in out.lower():
        out += HEADER.replace("\n", newline)
    return out + "".join(line + newline for line in appended), len(missing)


def _first_reinclude_below(lines: list[str], line: str) -> int | None:
    # Git lets the last match win, so a folder's line below a re-include of a
    # path in that folder would ignore the path again.
    if not line.endswith(FOLDER_SUFFIX):
        return None
    folder = line.removesuffix("*")
    reincludes = (f"!{folder}", f"!/{folder}")
    return next(
        (i for i, held in enumerate(lines) if held.startswith(reincludes)), None
    )


def _stays_inside(path: Path, root: Path) -> bool:
    # A dangling or self-referential link is refused with the escaping ones.
    if path.is_symlink() and not path.exists():
        return False
    try:
        return path.resolve().is_relative_to(root)
    except (OSError, RuntimeError):
        return False


def main(argv: list[str]) -> int:
    """Refresh the target from the command line and return the exit code."""
    if len(argv) != ARGS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    target, source, channel = Path(argv[1]), Path(argv[2]), argv[3]
    if not source.is_file():
        print(f"refresh-gitignore: missing block source {source}", file=sys.stderr)
        return FAILURE_EXIT
    # A committed .gitignore symlink, dangling or live, would create or
    # extend a file outside the project.
    if not _stays_inside(target, target.parent.resolve()):
        print(
            "refresh-gitignore: .gitignore is a broken symlink, or leads out "
            "of the project through one, so it was not changed. Replace it "
            "with a real file.",
            file=sys.stderr,
        )
        return FAILURE_EXIT
    try:
        # Read without newline translation, so the file keeps its line ending.
        existing = target.read_bytes().decode("utf-8") if target.is_file() else ""
    except UnicodeDecodeError:
        print(
            "refresh-gitignore: .gitignore is not UTF-8 text, so it was not "
            "changed and the harness's ignore lines are not in it. Save the "
            "file as UTF-8, then run the install again.",
            file=sys.stderr,
        )
        return FAILURE_EXIT
    text = existing
    block = source.read_text(encoding="utf-8")
    replaced = 0
    if ENGINE_LINE in desired_lines(block, channel):
        text, replaced = with_one_engine_line(text)
    out, added = refreshed_text(text, block, channel)
    if out != existing or not target.is_file():
        target.write_bytes(out.encode("utf-8"))
    print(f"gitignore: {added} path(s) added")
    if replaced:
        print(f"gitignore: {ENGINE_LINE} replaces {replaced} line(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
