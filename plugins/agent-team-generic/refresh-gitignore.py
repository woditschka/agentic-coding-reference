#!/usr/bin/env python3
"""Ensure the harness runtime ignore lines are present in a consumer's .gitignore.

    refresh-gitignore.py <target-gitignore> <block-source> <channel>

The channel word `copy` ensures the lines above the block's runtime section:
the ledger, the agent tools' local files, bytecode and operating-system
metadata. Any other word ensures every line of the block, as the suites block
needs on the copy channel. The
marker-free analogue of the chapter refresh: ownership is exact match
against the shipped block, so no sentinel and no recorded version enter the
project file. Ensure-present only: a missing line is appended, and a
project's own ignores and re-includes are never touched. Stdlib only.
"""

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


def refreshed_text(
    existing_text: str, template_text: str, channel: str
) -> tuple[str, int]:
    """Return the target's new content and the number of lines appended."""
    existing = set(existing_text.splitlines())
    missing = [
        line for line in desired_lines(template_text, channel) if line not in existing
    ]
    if not missing:
        return existing_text, 0
    out = existing_text
    # A missing path must never merge onto an unterminated final line.
    if out and not out.endswith("\n"):
        out += "\n"
    if MARKER not in out.lower():
        out += HEADER
    out += "\n".join(missing) + "\n"
    return out, len(missing)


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
    existing_text = target.read_text(encoding="utf-8") if target.is_file() else ""
    out, added = refreshed_text(
        existing_text, source.read_text(encoding="utf-8"), channel
    )
    if added or not target.is_file():
        target.write_text(out, encoding="utf-8")
    print(f"gitignore: {added} path(s) added")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
