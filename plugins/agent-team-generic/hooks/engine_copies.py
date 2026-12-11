#!/usr/bin/env python3
"""Compare the engines a project holds with the plugin's checksum list.

    python3 engine_copies.py <plugin-root> <project-dir>
    python3 engine_copies.py --check <plugin-root> <project-dir>

A module beside the hooks, never registered as one, and shipped with them on
every channel. In a plugin it sits at hooks/engine_copies.py: the approval
hook and the stop guard load it there, as do the engines notice, the install
check, the preview of setup.sh and the doctor. A hook in a project install
never loads it. The plugin ships engine.sha256: the checksum of each file its
install step copies into a project. A copied path differs when it is missing, holds other
bytes, or is no regular file. A link at a copied path differs and is never
followed, and so does a copy whose folder resolves outside the project. Under
scripts/agent-team/, the folder the engines import from, and schemas/scratch/,
the folder the handoff command reads its record types from, every entry the
list does not name differs too: a file, a link, a bytecode folder, or a folder
that holds no listed file. Either folder differs whole when it is a link or
resolves outside the project. A regular file named .DS_Store, which Finder
writes, is the one entry left out. Elsewhere, files the list does not name are
ignored. The command is the install step's preview. It prints one line for
each copied file that exists and differs, one line naming the entries the list
does not name, then one closing line. Exit 0, 1 an unreadable list, 2 usage.
With --check it is the doctor's gate: it leaves nothing out. It prints one
line, and exits 0 when nothing differs, 1 when anything differs or the list is
unreadable, 2 on usage. Writes nothing; stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "engine_copies.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(1)

import errno
import fnmatch
import hashlib
import importlib.util
import os
import stat
from pathlib import Path, PurePosixPath
from typing import NamedTuple

USAGE = "usage: engine_copies.py [--check] <plugin-root> <project-dir>"
ARGS = 3
CHECK_FLAG = "--check"
USAGE_EXIT = 2
FAILURE_EXIT = 1
MANIFEST = "engine.sha256"
# The folder the engines import from: Python puts a started script's own
# folder first on the import path, so any file there can stand in for a module.
ENGINE_DIR = "scripts/agent-team"
# The folder the handoff command reads every record type's schema from: a
# schema there defines a record type, with patterns of its own.
SCHEMA_DIR = "schemas/scratch"
# The folders that hold the plugin's listed files and nothing else.
WATCHED_DIRS = (ENGINE_DIR, SCHEMA_DIR)
# The one exception: Finder writes this file into any folder opened on macOS,
# and Python imports no file of that name. A link or a folder of it differs.
FINDER_FILE = ".DS_Store"
# The install step's prune of the paths an earlier release installed.
PRUNER = "prune-retired.py"
SHOWN_UNLISTED = 5
# The preview's last line when it names a file to replace: nothing is written
# yet, and an edit survives only as a copy kept outside the engine directory.
PREVIEW_CLOSING = (
    "setup: nothing was written. To keep an edit, copy the file out of the "
    "project's engine folders first, then run setup.sh without --preview."
)
NOTHING_REPLACED = "setup: nothing would be replaced, and nothing was written."
UNLISTED_NOTICE = (
    "{count} file(s) or folder(s) in scripts/agent-team/ or schemas/scratch/ are "
    "not the plugin's, and setup leaves them in place: {names}. Until each is gone, the handoff "
    "command asks before it runs and setup stops before it starts the engines. "
    "Move or remove each one, then run the plugin's materialize skill again."
)
CHECK_PASSED = "agent-team: the project's harness engines match the plugin."
CHECK_FAILED = (
    "agent-team: {count} harness engine file(s) or folder(s) in the project "
    "differ from the plugin's or are not the plugin's: {names}. Run "
    "/agent-team:materialize to replace the differing copies, and move out of "
    "the engine folders each entry it names as not the plugin's."
)
# A link or a pipe fails the open instead of being followed or waited on.
_OPEN_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


class ManifestError(Exception):
    """A checksum list that cannot be read."""


class Entry(NamedTuple):
    """One engine file of the list: its checksum and its project-relative path."""

    digest: str
    rel: str


def read_manifest(path: Path) -> list[Entry]:
    """Return the list's entries, refusing a line that is no checksum of a path inside the project."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise ManifestError(
            f"the plugin's engine list {path} is unreadable ({exc}). "
            "Reinstall the plugin."
        ) from exc
    entries = []
    for line in lines:
        digest, _, rel = line.partition("  ")
        parts = PurePosixPath(rel).parts
        if not digest or not rel or ".." in parts or PurePosixPath(rel).is_absolute():
            raise ManifestError(
                f"the plugin's engine list {path} has a malformed line, "
                f"{line!r}. Reinstall the plugin."
            )
        entries.append(Entry(digest, rel))
    if not entries:
        raise ManifestError(
            f"the plugin's engine list {path} lists no engine file. "
            "Reinstall the plugin."
        )
    return entries


def _regular_digest(path: Path) -> str | None:
    """Return the SHA-256 of a regular file's bytes, or None for anything else."""
    try:
        fd = os.open(path, _OPEN_FLAGS)
    except OSError as exc:
        if exc.errno in (errno.ENOENT, errno.ELOOP, errno.ENOTDIR, errno.ENXIO):
            return None
        raise
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            return None
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _inside(project: Path, rel: str) -> bool:
    """Report whether the project path resolves inside the project, links followed."""
    root = os.path.realpath(project)
    return os.path.commonpath([root, os.path.realpath(project / rel)]) == root


def changed(entries: list[Entry], project: Path) -> list[str]:
    """Return every listed path whose copy in the project differs from its checksum or sits in a folder outside the project."""
    parents = {PurePosixPath(entry.rel).parent.as_posix() for entry in entries}
    outside = {parent for parent in parents if not _inside(project, parent)}
    return [
        entry.rel
        for entry in entries
        if PurePosixPath(entry.rel).parent.as_posix() in outside
        or _regular_digest(project / entry.rel) != entry.digest
    ]


def unlisted(entries: list[Entry], project: Path) -> list[str]:
    """Return every entry under the watched folders the list does not name; a folder ends in a slash."""
    found: list[str] = []
    for watched in WATCHED_DIRS:
        found.extend(_unlisted_in(entries, project, watched))
    return sorted(found)


def _unlisted_in(entries: list[Entry], project: Path, watched: str) -> list[str]:
    listed = {entry.rel for entry in entries}
    # A folder that holds a listed file is searched; any other is named whole.
    folders = {
        parent.as_posix()
        for entry in entries
        for parent in PurePosixPath(entry.rel).parents
        if parent.is_relative_to(watched)
    }
    try:
        mode = os.lstat(project / watched).st_mode
    except FileNotFoundError:
        return []
    # A folder reached through a link out of the project holds files the
    # project's own tree does not.
    if stat.S_ISLNK(mode) or not _inside(project, watched):
        return [watched]
    if not stat.S_ISDIR(mode):
        return []
    found: list[str] = []
    pending = [watched]
    while pending:
        folder = pending.pop()
        for name in sorted(
            (p.name for p in (project / folder).iterdir()), reverse=True
        ):
            rel = f"{folder}/{name}"
            if rel in listed:
                continue
            mode = os.lstat(project / rel).st_mode
            if name == FINDER_FILE and stat.S_ISREG(mode):
                continue
            if stat.S_ISDIR(mode) and rel in folders:
                pending.append(rel)
            else:
                found.append(f"{rel}/" if stat.S_ISDIR(mode) else rel)
    return found


def differing(plugin_root: Path, project: Path) -> list[str]:
    """Return every copied path that differs from the plugin's list, then every engine-folder entry it does not name."""
    # An unreadable copy or folder raises: a caller that cannot compare
    # decides alone whether that opens or closes its gate.
    entries = read_manifest(plugin_root / MANIFEST)
    return changed(entries, project) + unlisted(entries, project)


def removed_by_setup(rel: str, mode: int, retired: frozenset[str]) -> bool:
    """Report whether the install step removes this unlisted entry of the given file mode itself."""
    # setup.sh removes a tests entry at the top and every bytecode folder as
    # a link or a folder, and a test file only as a regular file. Any other
    # kind under those names stays.
    # Each removal acts under scripts/agent-team/ alone.
    path = PurePosixPath(rel)
    linked_or_folder = stat.S_ISLNK(mode) or stat.S_ISDIR(mode)
    in_engines = path.is_relative_to(ENGINE_DIR)
    return (
        (in_engines and linked_or_folder and path.name == "__pycache__")
        or (linked_or_folder and path == PurePosixPath(ENGINE_DIR, "tests"))
        or (
            in_engines
            and stat.S_ISREG(mode)
            and fnmatch.fnmatchcase(path.name, "test_*.py")
        )
        or rel in retired
    )


def retired_removals(plugin_root: Path, project: Path) -> frozenset[str]:
    """Return what the plugin's retired-path prune removes from the project; a prune that cannot load removes nothing, as in setup."""
    pruner = plugin_root / PRUNER
    if not pruner.is_file():
        return frozenset()
    # Loaded by path: its file name holds a hyphen and cannot be imported.
    spec = importlib.util.spec_from_file_location("prune_retired", pruner)
    if spec is None or spec.loader is None:
        return frozenset()
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        removed: frozenset[str] = module.removals(plugin_root, project)
    except Exception:  # noqa: BLE001 — setup warns and goes on when the prune fails
        return frozenset()
    return removed


def unlisted_notice(found: list[str]) -> str:
    """Return the one-line account of the unlisted entries: up to five names and the count."""
    return UNLISTED_NOTICE.format(count=len(found), names=_shown(found))


def _shown(found: list[str]) -> str:
    """Return up to five of the names, then the count of the rest."""
    names = ", ".join(_printable(rel) for rel in found[:SHOWN_UNLISTED])
    if len(found) > SHOWN_UNLISTED:
        names += f" and {len(found) - SHOWN_UNLISTED} more"
    return names


def _printable(text: str) -> str:
    return "".join(ch if ch.isprintable() else "?" for ch in text)


def check(plugin: Path, project: Path) -> int:
    """Print one line on whether any engine entry differs from the plugin's, and return 0 when none does."""
    try:
        found = differing(plugin, project)
    except (ManifestError, OSError) as exc:
        print(f"agent-team: {_printable(str(exc))}", file=sys.stderr)
        return FAILURE_EXIT
    if not found:
        print(CHECK_PASSED)
        return 0
    print(CHECK_FAILED.format(count=len(found), names=_shown(found)))
    return FAILURE_EXIT


def main(argv: list[str]) -> int:
    """Print the install step's preview, or with --check the doctor's gate, and return the exit code."""
    if len(argv) == ARGS + 1 and argv[1] == CHECK_FLAG:
        return check(Path(argv[2]), Path(argv[3]))
    if len(argv) != ARGS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    plugin, project = Path(argv[1]), Path(argv[2])
    try:
        entries = read_manifest(plugin / MANIFEST)
        differ = changed(entries, project)
        retired = retired_removals(plugin, project)
        kept = [
            rel
            for rel in unlisted(entries, project)
            if not removed_by_setup(
                rel, os.lstat(project / rel.rstrip("/")).st_mode, retired
            )
        ]
    except (ManifestError, OSError) as exc:
        print(f"setup: {_printable(str(exc))}", file=sys.stderr)
        return FAILURE_EXIT
    # A missing copy is installed, not replaced.
    replaced = [rel for rel in differ if os.path.lexists(project / rel)]
    for rel in replaced:
        print(f"setup: would replace {_printable(rel)} (differs from the plugin)")
    if kept:
        print(f"setup: {unlisted_notice(kept)}")
    print(PREVIEW_CLOSING if replaced else NOTHING_REPLACED)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
