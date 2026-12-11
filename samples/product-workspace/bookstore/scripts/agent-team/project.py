"""Locate the project an engine works on: the nearest directory holding the layout file, from the working directory up to the top of its git repository."""

import sys

# Every file at the top of the engine directory answers an older interpreter
# in one line, whichever of them is started. Everything down to the exit
# stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "project.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import os
from pathlib import Path

LAYOUT = Path("scripts") / "layout.toml"
# The top directory of a git repository holds this name: a directory in a
# clone, a file in a linked worktree and in a submodule.
REPOSITORY_MARK = ".git"
# The exit code of an engine run with no project above it.
NO_PROJECT_EXIT = 2
# The install step scaffolds the layout file, so the message names it in both
# spellings: from a clone of the reference, and as the plugin's skill.
SET_UP_HINT = (
    "Run /materialize to set one up, or /agent-team:materialize on a plugin install."
)


class NoProjectError(LookupError):
    """No directory the search covers holds a layout file."""


def printable(text: str) -> str:
    """Return the text without its line breaks, control characters and direction marks."""
    # A path reaches a message as the file system spells it, and a directory
    # name may hold any character but the separator and NUL.
    return "".join(ch for ch in text if ch.isprintable())


def _searched(origin: Path) -> tuple[Path, ...]:
    # A layout above the repository belongs to another project. The mark is
    # read from the file system, so the search runs no program.
    upwards = (origin, *origin.parents)
    for count, directory in enumerate(upwards, start=1):
        if (directory / REPOSITORY_MARK).exists():
            return upwards[:count]
    return (origin,)


def find_project_root(start: Path) -> Path:
    """Return the nearest directory holding the layout file, from the start up to the top of its git repository; outside a repository, the start alone."""
    origin = start.resolve()
    searched = _searched(origin)
    for directory in searched:
        if (directory / LAYOUT).is_file():
            return directory
    place = printable(str(origin))
    if (searched[-1] / REPOSITORY_MARK).exists():
        reach = f"in {place} or above it within its git repository"
    else:
        reach = f"in {place}, which is in no git repository"
    raise NoProjectError(
        f"no harness project found, so nothing was done: no "
        f"{LAYOUT.as_posix()} {reach}. {SET_UP_HINT}"
    )


def enter_project() -> Path:
    """Make the project of the working directory the working directory, and return it."""
    root = find_project_root(Path.cwd())
    os.chdir(root)
    return root


def from_origin(argument: str, origin: Path) -> str:
    """Return a path argument so that it names, from the working directory, what it named from the origin."""
    if Path(argument).is_absolute() or origin == Path.cwd():
        return argument
    return str(origin / argument)
