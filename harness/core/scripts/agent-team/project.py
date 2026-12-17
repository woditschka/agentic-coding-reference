"""Locate the project an engine works on: the nearest directory holding the layout file, from the working directory up to the top of its git repository. Name the folders its skills sit in, from the tools it chose."""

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

import hashlib
import os
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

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


# The two folders a project's skills sit in. Copilot CLI, OpenCode, Mistral
# Vibe and Codex CLI read the shared folder themselves, so it is the home for
# every tool set. Claude Code reads its own folder alone.
SHARED_SKILLS = ".agents/skills"
CLAUDE_SKILLS = ".claude/skills"
SKILLS_FOLDERS = (SHARED_SKILLS, CLAUDE_SKILLS)
CLAUDE_TOOL = "claude"


class SkillsFolders(NamedTuple):
    """Where one project's skills sit: the home, and the generated copy of it when one exists."""

    home: str
    # A copy of the home in real files, which the installer rewrites on every
    # run; None when the project's tools need none.
    mirror: str | None

    @property
    def present(self) -> tuple[str, ...]:
        """Return the folders the project holds, the home first."""
        return (self.home,) if self.mirror is None else (self.home, self.mirror)

    @property
    def absent(self) -> tuple[str, ...]:
        """Return the folders the project does not hold."""
        return tuple(folder for folder in SKILLS_FOLDERS if folder not in self.present)


# The file the installer leaves in Claude Code's copy: what it wrote there,
# one digest per file. A file of the copy that still has its recorded digest
# was not touched since, so a difference from the home is the home's edit.
COPY_RECORD = ".copy-of-agents-skills"
COPY_RECORD_HEAD = (
    f"# Generated copy of {SHARED_SKILLS}/. Edit a skill there: an install "
    "rewrites this folder.\n"
)
# A record is read from a project, so its size and its lines are held to the
# form the installer writes; anything else counts as no record.
COPY_RECORD_LIMIT = 1_048_576
_RECORD_LINE = re.compile(r"([0-9a-f]{64})  (\S.*)")
_CACHE_DIRS = frozenset({"__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache"})
# Files an operating system's file browser leaves in a folder it showed.
_OS_FILES = frozenset({".DS_Store", "Thumbs.db", "desktop.ini"})


class CopyState(NamedTuple):
    """How Claude Code's copy stands against the home: the files only the home changed, and the files written in the copy."""

    # Paths the home changed, added or dropped since the copy was written.
    stale: tuple[str, ...]
    # Paths of the copy with no record or another digest than recorded.
    edited: tuple[str, ...]


def skill_files(folder: Path) -> list[str]:
    """Return the path below folder of each regular skill file.

    Left out, as no content of a skill: the record of the copy, generated
    bytecode and tool caches, a file browser's own files, and a folder that
    holds no file. A rewrite of
    the copy therefore drops them without a line. A link is left out as
    well: `copy_state` counts one as written in the copy.
    """
    found = []
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if path.is_symlink() or not path.is_file() or path.suffix == ".pyc":
            continue
        if _CACHE_DIRS.intersection(rel.parts) or rel.as_posix() == COPY_RECORD:
            continue
        if path.name in _OS_FILES:
            continue
        found.append(rel.as_posix())
    return found


def file_digest(path: Path) -> str:
    """Return the SHA-256 of one file's bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_record_text(digests: Mapping[str, str]) -> str:
    """Return the record of a copy that holds these files, as the installer writes it."""
    lines = [f"{digest}  {rel}\n" for rel, digest in sorted(digests.items())]
    return COPY_RECORD_HEAD + "".join(lines)


def read_copy_record(copy: Path) -> dict[str, str]:
    """Return the recorded digest of each file of a copy; empty when no usable record exists.

    The record guards against an accident, not against a project that means
    harm: whoever can write the copy can write the record beside it. A line
    in another form is skipped, and so is a path that leaves the folder.
    """
    record = copy / COPY_RECORD
    try:
        if record.is_symlink() or not record.is_file():
            return {}
        if record.stat().st_size > COPY_RECORD_LIMIT:
            return {}
        text = record.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    recorded = {}
    for line in text.splitlines():
        match = _RECORD_LINE.fullmatch(line)
        if match is None:
            continue
        rel = match.group(2)
        parts = Path(rel).parts
        if Path(rel).is_absolute() or ".." in parts or "\\" in rel:
            continue
        recorded[rel] = match.group(1)
    return recorded


def copy_state(home: Path, copy: Path) -> CopyState:
    """Compare Claude Code's copy with the home, by content alone.

    A file equal in both folders is settled. A file of the copy that differs
    from the home, or that the home lacks, is stale when it still has its
    recorded digest: the home changed. With another digest, or with no
    record, it was written in the copy. A file the copy lacks is stale. A
    link in either folder is never read and counts as written in the copy.
    """
    record = read_copy_record(copy)
    ours, theirs = set(skill_files(home)), set(skill_files(copy))
    stale = []
    edited = [
        path.relative_to(folder).as_posix()
        for folder in (home, copy)
        for path in sorted(folder.rglob("*"))
        if path.is_symlink()
    ]
    for rel in sorted(ours | theirs):
        mine = file_digest(home / rel) if rel in ours else None
        held = file_digest(copy / rel) if rel in theirs else None
        if mine == held:
            continue
        if held is None or record.get(rel) == held:
            stale.append(rel)
        else:
            edited.append(rel)
    return CopyState(tuple(stale), tuple(sorted(set(edited))))


def skills_folders(tools: Sequence[str]) -> SkillsFolders:
    """Return where the skills of a project with these tools sit.

    The one statement of the rule; the installer, the doctor and the battery
    read it here. The tools are the project's `[harness] tools`; a project
    without the list is read as Claude Code and the tool surfaces on disk.
    The home is the shared folder for every tool set, and every shipped
    reference to a skill file names it. The Claude folder exists exactly
    when Claude Code is chosen, as a copy of the home.
    """
    return SkillsFolders(SHARED_SKILLS, CLAUDE_SKILLS if CLAUDE_TOOL in tools else None)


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
