#!/usr/bin/env python3
"""Check a project's installed harness against the oldest release this one upgrades.

    upgrade_floor.py check <target-dir> <floor-file> [--fresh]

A release upgrades a project from its own minor line or the line before. The
floor file names the first release of that earlier line and its date. The
project's rules file carries the release date of its installed harness. A
date before the floor, or a rules file with no readable date beside an
installed runtime, exits 3 with nothing written; --fresh skips the comparison.
The installers import the check or run it before their first write. Stdlib
only.
"""

import datetime
import re
import sys
from dataclasses import dataclass
from pathlib import Path

USAGE = "usage: upgrade_floor.py check <target-dir> <floor-file> [--fresh]"
CHECK_ARGS = 4
USAGE_EXIT = 2
OUTSIDE_WINDOW_EXIT = 3
FRESH_FLAG = "--fresh"
GUIDE = "docs/adoption-guide.md § The upgrade window, in the reference"

# The rules file a project carries today, then the names it had before v0.5.0.
RULES_FILES = ("AGENTS.md", "CLAUDE.md", ".claude/CLAUDE.md")
# An engine every release has shipped, at its current and its former path.
RUNTIME_MARKERS = ("scripts/agent-team/handoff.py", "scripts/handoff.py")
# A project file is untrusted input, and the stamp is its first line.
RULES_FILE_READ_LIMIT = 65536
_STAMP_RE = re.compile(
    r"^[ \t]*<!--[ \t]*harness:[ \t]*(\d{4}-\d{2}-\d{2})[ \t]*-->[ \t]*$"
)
_FLOOR_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (v\d+\.\d+\.\d+)$")
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")


class FloorError(Exception):
    """A floor file that is missing or does not hold one date and one release name."""


@dataclass(frozen=True, slots=True)
class Floor:
    """The first release of the previous minor line: the oldest install this release upgrades."""

    date: datetime.date
    release: str


@dataclass(frozen=True, slots=True)
class Verdict:
    """Whether the install may proceed, and the lines to show when it may not."""

    proceed: bool
    lines: tuple[str, ...] = ()


def read_floor(path: Path) -> Floor:
    """Return the floor a release ships, and raise FloorError on a missing or malformed file."""
    try:
        text = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError) as exc:
        raise FloorError(f"cannot read {path}: {exc}") from exc
    match = _FLOOR_RE.fullmatch(text)
    if match is None:
        raise FloorError(f"{path} does not hold '<YYYY-MM-DD> v<MAJOR.MINOR.PATCH>'")
    try:
        date = datetime.date.fromisoformat(match.group(1))
    except ValueError as exc:
        raise FloorError(f"{path} holds no calendar date: {exc}") from exc
    return Floor(date, match.group(2))


def rules_file(target: Path) -> Path | None:
    """Return the project's rules file under its current or a former name, or None."""
    for name in RULES_FILES:
        candidate = target / name
        if candidate.is_file():
            return candidate
    return None


def installed_date(path: Path) -> datetime.date | None:
    """Return the release date stamped in a rules file, or None when no line carries one."""
    try:
        with path.open("rb") as handle:
            head = handle.read(RULES_FILE_READ_LIMIT)
    except OSError:
        return None
    for line in head.decode("utf-8", "replace").lstrip("﻿").splitlines():
        match = _STAMP_RE.match(line)
        if match is None:
            continue
        try:
            return datetime.date.fromisoformat(match.group(1))
        except ValueError:
            return None
    return None


def has_runtime(target: Path) -> bool:
    """Report whether the project holds an installed harness engine."""
    return any((target / marker).is_file() for marker in RUNTIME_MARKERS)


def check(target: Path, floor: Floor, *, fresh: bool) -> Verdict:
    """Decide whether this release upgrades the project as it stands."""
    if fresh:
        return Verdict(proceed=True)
    rules = rules_file(target)
    # No rules file leaves nothing to compare: /init scaffolds one next.
    if rules is None:
        return Verdict(proceed=True)
    installed = installed_date(rules)
    window = (
        f"This release upgrades an install of {floor.release} "
        f"({floor.date.isoformat()}) or later."
    )
    name = _printable(str(rules.relative_to(target)))
    if installed is None:
        # A rules file without a runtime is a project that has never installed.
        if not has_runtime(target):
            return Verdict(proceed=True)
        found = f"{name} carries no harness date beside an installed runtime."
    elif installed < floor.date:
        found = f"{name} records a harness of {installed.isoformat()}."
    else:
        return Verdict(proceed=True)
    return Verdict(
        proceed=False,
        lines=(
            found,
            window,
            "Nothing was written.",
            "A fresh install replaces the harness runtime, keeps every "
            "project-owned file, and runs no cleanup for the releases in "
            f"between: run again with {FRESH_FLAG}.",
            f"Both ways forward: {GUIDE}",
        ),
    )


def _printable(text: str) -> str:
    return "".join(ch for ch in _CTRL_RE.sub("", text) if ch.isprintable())


def main(argv: list[str]) -> int:
    """Run the check from the command line and return the exit code."""
    fresh = FRESH_FLAG in argv
    positional = [a for a in argv if a != FRESH_FLAG]
    if len(positional) != CHECK_ARGS or positional[1] != "check":
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    target = Path(positional[2])
    try:
        floor = read_floor(Path(positional[3]))
    except FloorError as exc:
        print(f"upgrade-floor: {exc}", file=sys.stderr)
        return USAGE_EXIT
    verdict = check(target, floor, fresh=fresh)
    for line in verdict.lines:
        print(f"upgrade-floor: {line}", file=sys.stderr)
    return 0 if verdict.proceed else OUTSIDE_WINDOW_EXIT


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
