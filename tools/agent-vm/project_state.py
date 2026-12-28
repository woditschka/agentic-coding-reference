#!/usr/bin/env python3
"""Capture a project folder as one git commit, and bring the folder to another captured state.

The same module runs on both machines, so both name one state by one commit id.
"""

import contextlib
import hashlib
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unicodedata
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import IO, NamedTuple

STATE_NAME = "claude-vm"
STATE_IDENTITY = f"{STATE_NAME} <{STATE_NAME}@localhost>"
# One fixed moment: a state's commit id depends on its content alone, so two
# machines holding the same folder compute the same id.
STATE_DATE = "1 +0000"
STATE_SUBJECT = "claude-vm state"
OBJECT_ID = re.compile(r"[0-9a-f]{40}")
NO_OBJECT = "0" * 40
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
MODE_SYMLINK = "120000"
MODE_SUBMODULE = "160000"
MODE_EXECUTABLE = "100755"
SHOWN_PATHS = 5
ADD_TRIES = 3
UNREAD = re.compile(r"error: |warning: could not open directory|.*: Permission denied")
MAX_LINK_BYTES = 4096
# Files git leaves in its folder while an operation waits for the person.
UNFINISHED = (
    "MERGE_HEAD",
    "CHERRY_PICK_HEAD",
    "REVERT_HEAD",
    "rebase-merge",
    "rebase-apply",
    "BISECT_LOG",
)
# Settings every git call here runs under. A hook or a monitor command may live
# in the project folder, where the other machine can write.
NEUTRAL_SETTINGS = {
    "core.hooksPath": "/dev/null",
    "core.fsmonitor": "false",
    "core.splitIndex": "false",
    "core.protectHFS": "true",
    "core.protectNTFS": "true",
    "gc.auto": "0",
    "maintenance.auto": "false",
    "submodule.recurse": "false",
    # A state holds a file's bytes as they lie on disk.
    "core.autocrlf": "false",
    "core.attributesFile": "/dev/null",
    "core.fileMode": "true",
    "i18n.commitEncoding": "UTF-8",
    "safe.bareRepository": "explicit",
}
# The most characters shown of one name or subject the other machine chose.
MAX_SHOWN_TEXT = 200
# The same for an error message, which may name several files.
MAX_SHOWN_MESSAGE = 1000
# Where the person's own git settings lie, when the environment says so.
PERSONAL_VARIABLES = ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM")
# What one state from the other machine may unpack to, and the most memory git
# may ask for at once while it reads one.
MAX_STATE_BYTES = 16 << 30
MAX_STATE_FILES = 1_000_000
MAX_NAME_BYTES = 256 << 20
ALLOCATION_LIMIT = "512m"
# The history of each branch the local side is known to hold, recorded in the VM.
SEEN = "refs/claude-vm/seen"
# What a branch may be called to travel: names a shell reads as plain text.
BRANCH_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/+@#%=,-]*")
# The last common state with each machine.
BASES = "refs/claude-vm/machine/*/*/base"
# Every set of ignore rules this folder had, recorded on the local side.
RULES = "refs/claude-vm/rules"
# The names that were ignored here at some start, or marked to be passed over.
PRIVATE = "refs/claude-vm/private"
MAX_LINKS = 40
IGNORE_FILE = ".gitignore"
# Parts of a git folder that would show another repository's content as a link.
OWN_PARTS = (
    "HEAD",
    "objects",
    "refs",
    "reftable",
    "packed-refs",
    "info",
    "config",
    "index",
)
FILTER_COMMANDS = ("clean", "smudge", "process")


class StateError(Exception):
    """A state that cannot be captured, carried or applied, phrased for a person."""


class Change(NamedTuple):
    """One path that differs between two trees."""

    path: str
    old_mode: str
    new_mode: str
    new_object: str

    @property
    def is_added(self) -> bool:
        """Tell whether the path exists only in the newer tree."""
        return self.old_mode == "000000"

    @property
    def is_deleted(self) -> bool:
        """Tell whether the path exists only in the older tree."""
        return self.new_mode == "000000"


@dataclass(frozen=True, slots=True)
class State:
    """One captured folder: its commit, the branch and the files as they lie on disk."""

    commit: str
    tree: str
    # None before the first commit.
    head: str | None
    # Empty while no branch is checked out.
    branch: str
    # What git could not read, in its own words; only the VM's side goes on then.
    left_out: tuple[str, ...] = field(default=(), compare=False)
    # New files here that an earlier ignore rule covers and nobody agreed to send.
    withheld: tuple[str, ...] = field(default=(), compare=False)

    @property
    def is_empty(self) -> bool:
        """Tell whether the state holds neither a commit nor a file."""
        return self.head is None and self.tree == EMPTY_TREE


@dataclass(frozen=True)
class Repository:
    """One git working tree, reached only through commands that run no project code."""

    root: Path
    git_dir: Path
    settings: dict[str, str] = field(default_factory=dict)
    # The VM's copy: it has no private files, and what it was sent goes on travelling
    # whatever its ignore rules say.
    is_copy: bool = False

    def environment(self, index: Path | None = None) -> dict[str, str]:
        """Return the environment of one git call, its settings included."""
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith("GIT_") or k in PERSONAL_VARIABLES
        }
        env.update(
            LC_ALL="C",
            GIT_TERMINAL_PROMPT="0",
            GIT_NO_LAZY_FETCH="1",
            GIT_OPTIONAL_LOCKS="0",
            GIT_NO_REPLACE_OBJECTS="1",
            GIT_ALLOW_PROTOCOL="none",
            GIT_CONFIG_COUNT=str(len(self.settings)),
        )
        # Settings travel in the environment: a name with an equals sign in it
        # would be cut at that sign on a command line.
        for number, (name, value) in enumerate(self.settings.items()):
            env[f"GIT_CONFIG_KEY_{number}"] = name
            env[f"GIT_CONFIG_VALUE_{number}"] = value
        if index is not None:
            env["GIT_INDEX_FILE"] = str(index)
        return env

    def git(
        self, *args: str, stdin: bytes | None = None, index: Path | None = None
    ) -> bytes:
        """Run one git command and return its output, raising with git's own words."""
        done = self.try_git(*args, stdin=stdin, index=index)
        if done.returncode != 0:
            raise StateError(f"git {args[0]} failed: {last_line(done.stderr)}")
        return done.stdout

    def try_git(
        self, *args: str, stdin: bytes | None = None, index: Path | None = None
    ) -> subprocess.CompletedProcess[bytes]:
        """Run one git command whose failure is an answer."""
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            input=stdin if stdin is not None else b"",
            capture_output=True,
            env=self.environment(index),
            check=False,
        )

    def line(self, *args: str) -> str:
        """Run one git command that answers with one line."""
        return self.git(*args).decode("utf-8", "surrogateescape").strip()


def printable(text: str) -> str:
    """Reduce text the other machine chose to printable ASCII."""
    return "".join(c if " " <= c <= "~" else "?" for c in text)


def clipped(text: str, limit: int = MAX_SHOWN_TEXT) -> str:
    """Reduce a text the other machine chose to one short line."""
    # A run of spaces could push the rest onto a line that looks like this tool's.
    line = " ".join(printable(text).split())
    return line if len(line) <= limit else f"{line[:limit]}..."


def last_line(output: bytes) -> str:
    """Return the last line a command printed, reduced to printable ASCII."""
    lines = output.decode("utf-8", "replace").strip().splitlines()
    return clipped(lines[-1], MAX_SHOWN_MESSAGE) if lines else "no message"


def some_paths(paths: Sequence[str]) -> str:
    """Name the first paths and count the rest."""
    shown = ", ".join(clipped(path) for path in paths[:SHOWN_PATHS])
    rest = len(paths) - SHOWN_PATHS
    return f"{shown} and {rest} more" if rest > 0 else shown


def is_object_id(value: object) -> bool:
    """Tell whether a value is a full object id and nothing else."""
    return isinstance(value, str) and OBJECT_ID.fullmatch(value) is not None


def _config_groups(repo: Repository, section: str) -> set[str]:
    """Name every configured group of a section, such as filter.lfs."""
    listed = repo.try_git(
        "config", "--null", "--name-only", "--get-regexp", f"^{section}[.].*[.]"
    )
    keys = listed.stdout.decode("utf-8", "surrogateescape").split("\0")
    return {key.rpartition(".")[0] for key in keys if key}


def _program_settings(repo: Repository) -> dict[str, str]:
    """Return settings that switch every configured content filter and hook off."""
    # An attribute file from the other machine chooses which configured
    # program runs over a file, so none is left to choose.
    filters = _config_groups(repo, "filter")
    settings = {f"{name}.{verb}": "" for name in filters for verb in FILTER_COMMANDS}
    settings.update({f"{name}.required": "false" for name in filters})
    # A hook named in the settings runs whatever core.hooksPath says.
    hooks = _config_groups(repo, "hook")
    settings.update({f"{name}.enabled": "false" for name in hooks})
    return settings


def _git_path(repo: Repository, *question: str) -> Path:
    """Ask git for one path and return it without links."""
    return Path(os.path.realpath(repo.root / repo.line("rev-parse", *question)))


def common_dir(repo: Repository) -> Path:
    """Return the git folder that linked working trees share."""
    return _git_path(repo, "--git-common-dir")


def _has_foreign_parts(repo: Repository, git_dir: Path) -> bool:
    """Tell whether the git folder shows another repository's references as its own."""
    # Without its references another repository's objects stay unnamed, so
    # shared objects, as `git clone --shared` makes them, are no way in.
    common = common_dir(repo)
    storage = repo.try_git("config", "--get", "extensions.refStorage").stdout
    if b":" in storage:
        return True
    if any(
        (folder / part).is_symlink()
        for folder in (git_dir, common)
        for part in OWN_PARTS
    ):
        return True
    return any(
        (Path(above) / name).is_symlink()
        for part in ("refs", "reftable")
        for above, folders, files in os.walk(common / part)
        for name in (*folders, *files)
    )


def personal_ignore_file(repo: Repository) -> Path:
    """Return the ignore file the person's git settings name, or git's usual one."""
    listed = repo.try_git(
        "config", "--show-scope", "--null", "--path", "--get", "core.excludesFile"
    )
    scope, _, value = listed.stdout.decode("utf-8", "surrogateescape").partition("\0")
    if scope in ("local", "worktree"):
        # The file it names would be read and sent, and it may be any file.
        raise StateError(
            "the repository's own settings name an ignore file (core.excludesFile). "
            "Move its rules into .git/info/exclude and remove the setting."
        )
    named = value.rstrip("\0")
    return repo.root / named if named else _settings_folder() / "ignore"


def _settings_folder() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "git"


def _passes_through(file: Path, folder: Path) -> bool:
    """Tell whether a path, or a link on its way, lies inside a folder."""
    # Compared as files and not as names: a Mac's disk knows one under several.
    for _ in range(MAX_LINKS):
        steps = [*reversed(file.parents), file]
        if any(step.exists() and step.samefile(folder) for step in steps):
            return True
        link = next((step for step in steps if step.is_symlink()), None)
        if link is None:
            return False
        rest = file.relative_to(link)
        file = Path(os.path.normpath(link.parent.resolve() / link.readlink() / rest))
    return True


def _refuse_settings_inside(repo: Repository) -> None:
    """Refuse a project that holds the person's own git settings, as a dotfiles folder does."""
    # The other machine could then name a program to run, or a file to send.
    for file in (
        Path(os.environ.get("GIT_CONFIG_SYSTEM") or "/etc/gitconfig"),
        Path(os.environ.get("GIT_CONFIG_GLOBAL") or Path.home() / ".gitconfig"),
        _settings_folder() / "config",
        personal_ignore_file(repo),
    ):
        if _passes_through(file, repo.root):
            raise StateError(
                f"{file} lies inside this project, so a session in the VM could "
                "change the git settings of this account. Nothing was carried."
            )


def _refuse_includes(repo: Repository) -> None:
    """Refuse settings that a file of the project, or the next branch, could extend."""
    # Hooks and filters are switched off by name, so no name may appear later.
    listed = repo.try_git(
        "config",
        "--null",
        "--show-scope",
        "--show-origin",
        "--get-regexp",
        r"^include(if[.].*)?[.]path$",
    )
    fields = listed.stdout.decode("utf-8", "surrogateescape").split("\0")
    for scope, origin, entry in zip(
        fields[0::3], fields[1::3], fields[2::3], strict=False
    ):
        name, _, named = entry.partition("\n")
        source = repo.root / origin.removeprefix("file:")
        target = source.parent / Path(named).expanduser()
        if (
            scope in ("local", "worktree")
            or _passes_through(target, repo.root)
            # The other machine chooses the branch.
            or name.startswith("includeif.onbranch:")
        ):
            raise StateError(
                f"git's settings include another file ({printable(named)}), which "
                "could name a program to run during a sync. Copy its settings into "
                "~/.gitconfig, and remove the include."
            )


def _belongs(repo: Repository) -> bool:
    """Tell whether the git folder and the working tree name each other."""
    marker = repo.root / ".git"
    git_dir = Path(os.path.realpath(repo.git_dir))
    if marker.is_symlink():
        return False
    if _has_foreign_parts(repo, git_dir):
        return False
    if marker.is_dir():
        return git_dir == Path(os.path.realpath(marker)) == common_dir(repo)
    if not marker.is_file():
        return False
    back = git_dir / "gitdir"
    if back.is_file():
        named = back.read_text("utf-8", "surrogateescape").strip()
        return (
            os.path.realpath(git_dir / named) == os.path.realpath(marker)
            and git_dir.parent == common_dir(repo) / "worktrees"
        )
    tree = repo.try_git("config", "--file", str(git_dir / "config"), "core.worktree")
    named = tree.stdout.decode("utf-8", "surrogateescape").strip()
    return (
        bool(named)
        and os.path.realpath(git_dir / named) == str(repo.root)
        and git_dir == common_dir(repo)
    )


def open_repository(folder: Path) -> Repository:
    """Open the working tree a folder belongs to."""
    probe = Repository(folder, folder, dict(NEUTRAL_SETTINGS))
    if shutil.which("git") is None:
        raise StateError("git is not installed. Install it and repeat the command.")
    found = probe.try_git("rev-parse", "--show-toplevel", "--absolute-git-dir")
    if found.returncode != 0:
        raise StateError(
            f"{folder} is not inside a git working tree, so there is nothing to carry "
            "to the VM. Create one with: git init"
        )
    top, git_dir = found.stdout.decode("utf-8", "surrogateescape").splitlines()
    repo = Repository(Path(top), Path(git_dir), dict(NEUTRAL_SETTINGS))
    # A git folder that came with an archive may point anywhere on this disk,
    # and everything it points at would be sent.
    if not _belongs(repo):
        raise StateError(
            f"the .git of {folder} points at another repository or another folder, "
            "so nothing was read. A clone made with git clone has its own."
        )
    _refuse_includes(repo)
    _refuse_settings_inside(repo)
    return Repository(
        repo.root, repo.git_dir, {**NEUTRAL_SETTINGS, **_program_settings(repo)}
    )


def unfinished_operation(repo: Repository) -> str | None:
    """Name the git operation that waits for the person, if one does."""
    if repo.git("ls-files", "--unmerged"):
        return "unresolved conflicts"
    return next((name for name in UNFINISHED if (repo.git_dir / name).exists()), None)


def refuse_unsupported(repo: Repository) -> None:
    """Refuse a working tree whose content a capture would not carry faithfully."""
    if repo.line("rev-parse", "--show-object-format") != "sha1":
        raise StateError(
            "the repository uses SHA-256 object ids, which are not supported."
        )
    if repo.line("rev-parse", "--is-shallow-repository") == "true":
        raise StateError(
            "the repository is a shallow clone, so its history cannot be carried. "
            "Complete it with: git fetch --unshallow"
        )
    if (
        repo.try_git("config", "--bool", "core.sparseCheckout").stdout.strip()
        == b"true"
    ):
        raise StateError(
            "the repository uses a sparse checkout, so files would be missing in the "
            "VM. Turn it off with: git sparse-checkout disable"
        )
    branch = repo.try_git("symbolic-ref", "--quiet", "--short", "HEAD")
    name = branch.stdout.decode("utf-8", "surrogateescape").strip()
    if name and BRANCH_NAME.fullmatch(name) is None:
        raise StateError(
            f"the branch {printable(name)} has characters a shell would interpret. "
            "Rename it with: git branch -m <name>"
        )
    waiting = unfinished_operation(repo)
    if waiting is not None:
        raise StateError(
            f"a git operation is not finished ({waiting}). Finish or abort it, then "
            "repeat the command."
        )
    filtered = _filtered_paths(repo)
    if filtered:
        raise StateError(
            "the repository passes files through a content filter such as Git LFS, "
            f"which is not supported: {some_paths(filtered)}"
        )


def _filtered_paths(repo: Repository) -> list[str]:
    """List the tracked files an attribute sends through a content filter."""
    files = repo.git("ls-files", "-z")
    if not files:
        return []
    answers = repo.git("check-attr", "-z", "--stdin", "filter", stdin=files)
    fields = answers.decode("utf-8", "surrogateescape").split("\0")
    return [
        path
        for path, value in zip(fields[0::3], fields[2::3], strict=False)
        if value not in ("unspecified", "unset")
    ]


def _tree_entries(repo: Repository, tree: str) -> dict[str, str]:
    """Return each path of a tree with its mode and object, as update-index reads them."""
    listing = repo.git("ls-tree", "-r", "-z", tree)
    found = {}
    for entry in listing.decode("utf-8", "surrogateescape").split("\0"):
        meta, _, path = entry.partition("\t")
        if path:
            mode, _kind, object_id = meta.split()
            found[path] = f"{mode} {object_id}"
    return found


def parents(path: str) -> list[str]:
    """List the folders above a path, the outermost first."""
    parts = path.split("/")
    return ["/".join(parts[:depth]) for depth in range(1, len(parts))]


class _Disk:
    """A project's folder as it lies on disk, each folder listed once."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._names: dict[Path, frozenset[str]] = {}

    def _listed(self, folder: Path) -> frozenset[str]:
        if folder not in self._names:
            try:
                # What a link leads to is no part of the project.
                through_link = folder != self._root and folder.is_symlink()
                names = [] if through_link else [e.name for e in folder.iterdir()]
            except (FileNotFoundError, NotADirectoryError):
                names = []
            self._names[folder] = frozenset(
                unicodedata.normalize("NFC", name) for name in names
            )
        return self._names[folder]

    def mode(self, path: str) -> int | None:
        """Return the mode of a path, or None when no folder lists it in this spelling.

        A PermissionError means that a closed folder hides the answer.
        """
        # A Mac's disk also finds a file under another spelling of its name.
        target = self._root
        for part in path.split("/"):
            if unicodedata.normalize("NFC", part) not in self._listed(target):
                return None
            target /= part
        try:
            return target.lstat().st_mode
        except FileNotFoundError:
            return None

    def is_closed(self, path: str) -> bool:
        """Tell whether a file is there, or may be, and cannot be read."""
        try:
            mode = self.mode(path)
        except PermissionError:
            return True
        return (
            mode is not None
            and stat.S_ISREG(mode)
            and not os.access(self._root / path, os.R_OK)
        )

    def holds(self, path: str, recorded: str) -> bool:
        """Tell whether a recorded path is still what it was: a file, or a folder of its own."""
        try:
            mode = self.mode(path)
        except PermissionError:
            # What cannot be seen is never taken for deleted.
            return True
        if mode is None:
            return False
        is_folder = stat.S_ISDIR(mode)
        return is_folder if recorded == MODE_SUBMODULE else not is_folder


def _is_unfilled(folder: Path, entry: str) -> bool:
    """Tell whether a nested repository is named here without its content."""
    return entry.startswith(MODE_SUBMODULE) and not (folder / ".git").exists()


def _keep_held(repo: Repository, index: Path, held: str) -> None:
    """Record the files the last common state holds and an ignore rule now hides."""
    # Without this a new ignore rule on one side reads as a deletion on the other.
    disk = _Disk(repo.root)
    recorded, base = _index_entries(repo, index), _tree_at(repo, held)
    # A Mac's git composes the accents of a name; the state keeps the name it came with.
    plain = {unicodedata.normalize("NFC", path): path for path in recorded}
    for path in base.keys() - recorded.keys():
        here = plain.get(unicodedata.normalize("NFC", path))
        if here is not None and here not in base:
            _drop(repo, index, [here])
            recorded[path] = recorded.pop(here)
            _put_index(repo, index, {path: recorded[path]})
            repo.try_git("update-index", "-q", "--refresh", index=index)
    present = set(recorded)
    folders = {parent for path in present for parent in parents(path)}
    missing = {
        path: entry
        for path, entry in base.items()
        if (path not in present or _is_unfilled(repo.root / path, entry))
        and path not in folders
        and present.isdisjoint(parents(path))
        and disk.holds(path, entry.split()[0])
    }
    if not missing:
        return
    _put_index(repo, index, missing)
    if repo.is_copy:
        files = [
            path
            for path, entry in missing.items()
            if not entry.startswith(MODE_SUBMODULE) and not disk.is_closed(path)
        ]
        text = "".join(f"{path}\0" for path in files).encode("utf-8", "surrogateescape")
        repo.git("update-index", "-z", "--stdin", stdin=text, index=index)
    else:
        # On the local side an ignored file's new content stays here; only the
        # version that travelled before is named.
        repo.try_git("update-index", "-q", "--refresh", index=index)


def _put_index(repo: Repository, index: Path, entries: Mapping[str, str]) -> None:
    """Add entries to an index as `_tree_entries` returns them."""
    text = "".join(f"{entry}\t{path}\0" for path, entry in entries.items())
    stdin = text.encode("utf-8", "surrogateescape")
    repo.git("update-index", "-z", "--index-info", stdin=stdin, index=index)


@contextmanager
def _scratch(repo: Repository) -> Iterator[Path]:
    """Provide a folder for throwaway files inside the git folder."""
    with tempfile.TemporaryDirectory(prefix="claude-vm-", dir=repo.git_dir) as name:
        yield Path(name)


def record_rules(repo: Repository, state: State) -> None:
    """Remember the ignore rules of a state, so that no later one takes them back unseen."""
    rules = {
        path: entry
        for path, entry in _tree_entries(repo, state.tree).items()
        if path.rpartition("/")[2].casefold() == IGNORE_FILE
        and entry.split()[0] not in (MODE_SYMLINK, MODE_SUBMODULE)
    }
    # Also without any: then .git/info/exclude and the personal rules stand alone.
    with _scratch(repo) as scratch:
        index = scratch / "index"
        _put_index(repo, index, rules)
        tree = repo.git("write-tree", index=index).decode().strip()
    keep(repo, f"{RULES}/{tree}", tree)


def forget_rules(repo: Repository) -> None:
    """Drop every remembered set of ignore rules: the person agreed to the present one."""
    for name in (*(f"{RULES}/{x}" for x in names_below(repo, RULES)), PRIVATE):
        repo.git("update-ref", "-d", name)


def once_ignored(repo: Repository, paths: Iterable[str]) -> set[str]:
    """Return the paths that some remembered set of ignore rules covers."""
    # The disk may open one file under several spellings, and a rule knows one.
    name_of = _names_of(repo)
    spelled: dict[str, set[str]] = {}
    for path in paths:
        for spelling in (path, name_of(path)):
            spelled.setdefault(spelling, set()).add(path)
    asked = _asked(spelled)
    found: set[str] = set()
    for tree in names_below(repo, RULES) if asked else []:
        with _scratch(repo) as scratch:
            index, folder = scratch / "index", scratch / "rules"
            folder.mkdir()
            repo.git("read-tree", tree, index=index)
            # Written from a folder of their own: the project's attributes could
            # turn the rules into another encoding, and so off.
            there = Repository(folder, repo.git_dir, repo.settings)
            alone = (f"--git-dir={repo.git_dir}", "--work-tree=.")
            there.git(*alone, "checkout-index", "-a", index=index)
            answer = there.try_git(
                *alone,
                "check-ignore",
                "--no-index",
                "-z",
                "--stdin",
                stdin=asked,
                index=index,
            )
        found.update(_answered(answer))
    return {path for x in found for path in spelled[x]}


def _asked(paths: Iterable[str]) -> bytes:
    """Write paths for check-ignore, which reads a leading colon as a pattern."""
    return "".join(f"./{x}\0" for x in paths).encode("utf-8", "surrogateescape")


def _answered(answer: subprocess.CompletedProcess[bytes]) -> set[str]:
    """Read the paths check-ignore named."""
    # 0 names some paths, 1 names none.
    if answer.returncode not in (0, 1):
        raise StateError(f"the ignore rules cannot be read: {last_line(answer.stderr)}")
    named = answer.stdout.decode("utf-8", "surrogateescape").split("\0")
    return {path.removeprefix("./") for path in named if path}


class _Private:
    """The names whose content leaves this computer only as the person staged it.

    A folder's name covers what lies in it. Nothing takes a name out again but the
    person's word for all of them, because git's history cannot tell whose act it holds.
    """

    def __init__(self, repo: Repository) -> None:
        self._name_of = _names_of(repo)
        self.names: set[str] = set()
        if kept(repo, PRIVATE):
            text = repo.git("cat-file", "blob", PRIVATE).decode(
                "utf-8", "surrogateescape"
            )
            self.names = {x for x in text.split("\0") if x}

    def covers(self, path: str) -> bool:
        """Tell whether a path is private."""
        name = self._name_of(path)
        return not self.names.isdisjoint([name, *parents(name)])

    def add(self, paths: Iterable[str]) -> None:
        """Make names private, with everything below them."""
        new = {self._name_of(path) for path in paths}
        self.names = {x for x in self.names if new.isdisjoint(parents(x))} | new

    def write(self, repo: Repository) -> None:
        """Store the names in the project's git folder."""
        text = "".join(f"{x}\0" for x in sorted(self.names))
        stdin = text.encode("utf-8", "surrogateescape")
        blob = repo.git("hash-object", "-w", "--stdin", stdin=stdin).decode().strip()
        keep(repo, PRIVATE, blob)


def without_private(repo: Repository, paths: Iterable[str]) -> list[str]:
    """Leave the private files out of a list."""
    private = _Private(repo)
    return [path for path in paths if not private.covers(path)]


def record_private(repo: Repository) -> None:
    """Remember which files are ignored or marked now."""
    private = _Private(repo)
    listed = repo.git(
        "status",
        "--porcelain",
        "-z",
        "--ignored=matching",
        "--untracked-files=all",
        "--ignore-submodules=all",
        "--no-renames",
    ).decode("utf-8", "surrogateescape")
    lines = [x for x in listed.split("\0") if x]
    private.add([x[3:].rstrip("/") for x in lines if x[:2] == "!!"])
    private.add(_marked(repo))
    private.write(repo)


def _marked(repo: Repository) -> set[str]:
    return {
        path.decode("utf-8", "surrogateescape")
        for paths in _marks(repo).values()
        for path in paths
    }


def _hold_back(repo: Repository, index: Path, held: str | None) -> set[str]:
    """Take the content of private files out of a capture, unless it is known already.

    Known is what the person staged or committed, and what this machine has.
    """
    private = _Private(repo)
    entries = {
        p: e for p, e in _index_entries(repo, index).items() if private.covers(p)
    }
    if not entries:
        return set()
    committed = _tree_at(repo, "HEAD")
    known = [
        _index_entries(repo, repo.git_dir / "index"),
        committed,
        _tree_at(repo, held) if held else {},
    ]
    out = {
        path
        for path, entry in entries.items()
        if all(entry != at.get(path) for at in known)
    }
    _drop(repo, index, out)
    # A committed version the machine lacks goes there; it would read as deleted.
    before = _tree_at(repo, f"{held}^1") if held else {}
    missing = {p: committed[p] for p in out if p in committed}
    missing = {p: entry for p, entry in missing.items() if before.get(p) != entry}
    _put_index(repo, index, missing)
    return out


def _index_entries(repo: Repository, index: Path) -> dict[str, str]:
    """Return each path of an index with its mode and object, none without an index."""
    if not index.exists():
        return {}
    listing = repo.git("ls-files", "-z", "--stage", index=index)
    found = {}
    for entry in listing.decode("utf-8", "surrogateescape").split("\0"):
        meta, _, path = entry.partition("\t")
        if path:
            mode, object_id, _stage = meta.split()
            found[path] = f"{mode} {object_id}"
    return found


def _tree_at(repo: Repository, commit: str) -> dict[str, str]:
    """Return the entries of a commit's tree, none when there is no such commit."""
    found = repo.try_git("rev-parse", "--verify", "--quiet", f"{commit}^{{tree}}")
    return _tree_entries(repo, found.stdout.decode().strip()) if found.stdout else {}


class _Shared:
    """What the last common states hold, by path. Only the local side records them."""

    def __init__(self, repo: Repository) -> None:
        self.files: dict[str, set[str]] = {}
        # The files of their last commits, which a state may lack.
        self.committed: dict[str, set[str]] = {}
        bases = repo.line("for-each-ref", "--format=%(objectname)", BASES).split()
        for state in dict.fromkeys(bases):
            for found, tree in ((self.files, state), (self.committed, f"{state}^1")):
                for path, entry in _tree_at(repo, tree).items():
                    found.setdefault(path, set()).add(entry)


def _forget_strangers(repo: Repository, index: Path, shared: _Shared) -> set[str]:
    """Drop the paths git tracks here only because a commit from the other machine names them.

    No state held a file of that name, so one that lies here now is a new file, and the
    ignore rules decide about it.
    """
    only_committed = shared.committed.keys() - shared.files.keys()
    if not only_committed:
        return set()
    entries = _index_entries(repo, index)
    named = {p for p in only_committed if entries.get(p) in shared.committed[p]}
    if not named:
        return set()
    # With the committed content a file tells the other machine nothing new.
    repo.try_git("update-index", "-q", "--refresh", index=index)
    listing = repo.git("diff-files", "-z", "--name-only", index=index)
    named &= set(listing.decode("utf-8", "surrogateescape").split("\0"))
    _drop(repo, index, named)
    return named


def _drop(repo: Repository, index: Path, paths: Iterable[str]) -> None:
    """Take paths out of an index."""
    text = "".join(f"{path}\0" for path in paths).encode("utf-8", "surrogateescape")
    repo.git("update-index", "-z", "--force-remove", "--stdin", stdin=text, index=index)


def _leave_out(repo: Repository, index: Path, shared: _Shared) -> tuple[str, ...]:
    """Take new files out of a capture that an earlier ignore rule covers.

    The person agrees to a file by staging or committing it. What the other machine
    committed is no such agreement.
    """
    if not names_below(repo, RULES):
        return ()
    present = _tree_at(repo, "HEAD")
    own = _index_entries(repo, repo.git_dir / "index")
    agreed = {p for p, entry in own.items() if entry not in shared.committed.get(p, ())}
    # A file that travelled goes on doing so while the person tracks it.
    agreed |= shared.files.keys() & own.keys()
    # What the present commit or an earlier state holds unchanged is known there.
    new = {
        path
        for path, entry in _index_entries(repo, index).items()
        if path not in agreed
        and present.get(path) != entry
        and entry not in shared.files.get(path, ())
    }
    out = sorted(once_ignored(repo, new))
    _drop(repo, index, out)
    return tuple(out)


def _drop_misspelled(repo: Repository, index: Path) -> None:
    """Forget names the disk spells in another case, so each file is recorded once."""
    if _names_of(repo) is str:
        return
    disk = _Disk(repo.root)
    wrong = []
    for path in _index_entries(repo, index):
        with contextlib.suppress(PermissionError):
            if disk.mode(path) is None and os.path.lexists(repo.root / path):
                wrong.append(path)
    if wrong:
        _drop(repo, index, wrong)


def _record_folder(repo: Repository, index: Path) -> tuple[str, ...]:
    """Bring an index to the folder's content. Returns what git could not read."""
    for _ in range(ADD_TRIES):
        added = repo.try_git("add", "--all", "--ignore-errors", "--", ".", index=index)
        # With 1 git skipped a path. With more it wrote nothing at all, as when a
        # file vanishes while git looks at it.
        if added.returncode in (0, 1):
            return _unread(added)
    raise StateError(f"git cannot read the folder: {last_line(added.stderr)}")


def _unread(added: subprocess.CompletedProcess[bytes]) -> tuple[str, ...]:
    """Return git's own words about each path it could not add."""
    lines = added.stderr.decode("utf-8", "replace").splitlines()
    # A folder it cannot open is no failure to git, only a warning.
    named = [printable(line) for line in lines if UNREAD.match(line)]
    if added.returncode and not named:
        named = [last_line(added.stderr)]
    # A path fails twice: once for its reason, once for its name.
    return tuple(dict.fromkeys(named[:SHOWN_PATHS]))


@contextmanager
def _captured_index(
    repo: Repository, held: str | None
) -> Iterator[tuple[Path, tuple[str, ...], tuple[str, ...]]]:
    """Provide a throwaway index that holds the folder as it lies on disk, and what git could not read."""
    # The project's own index is read and never written, so what the person
    # staged stays staged.
    own = repo.git_dir / "index"
    with _scratch(repo) as scratch:
        index = scratch / "index"
        if own.exists():
            shutil.copy2(own, index)
            _drop_misspelled(repo, index)
        shared = _Shared(repo)
        strangers = _forget_strangers(repo, index, shared)
        left_out = _record_folder(repo, index)
        if left_out and not repo.is_copy:
            raise StateError(f"git cannot read the folder: {'; '.join(left_out)}")
        if left_out and held is not None:
            # An unread file keeps what both sides last had, not the older commit.
            disk, base = _Disk(repo.root), _tree_at(repo, held)
            _put_index(
                repo, index, {p: e for p, e in base.items() if disk.is_closed(p)}
            )
        withheld = {*_leave_out(repo, index, shared), *strangers}
        if withheld:
            withheld -= _index_entries(repo, index).keys()
        if not repo.is_copy:
            withheld |= _hold_back(repo, index, held)
        withheld = {p for p in withheld if os.path.lexists(repo.root / p)}
        if held is not None:
            _keep_held(repo, index, held)
        yield index, left_out, tuple(sorted(withheld))


def capture(repo: Repository, held: str | None = None) -> State:
    """Record the folder, uncommitted and new files included, as one commit.

    Held names the last common state: its files stay recorded when a rule ignores them now.
    In the VM's copy they are recorded as they are today.
    """
    with _captured_index(repo, held) as (
        index,
        unread,
        withheld,
    ):
        return replace(_capture_from(repo, index), left_out=unread, withheld=withheld)


def _capture_from(repo: Repository, index: Path) -> State:
    """Turn a filled index into the state's commit."""
    tree = repo.git("write-tree", index=index).decode().strip()
    found = repo.try_git("rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    head = found.stdout.decode().strip() or None
    named = repo.try_git("symbolic-ref", "--quiet", "HEAD")
    ref = named.stdout.decode("utf-8", "surrogateescape").strip()
    branch = ref.removeprefix("refs/heads/")
    text = _state_text(tree, head, branch)
    commit = repo.git("hash-object", "-t", "commit", "-w", "--stdin", stdin=text)
    return State(commit.decode().strip(), tree, head, branch)


def _state_text(tree: str, head: str | None, branch: str) -> bytes:
    """Write the one text a state's commit may have."""
    lines = [
        f"tree {tree}",
        *([f"parent {head}"] if head else []),
        f"author {STATE_IDENTITY} {STATE_DATE}",
        f"committer {STATE_IDENTITY} {STATE_DATE}",
        "",
        STATE_SUBJECT,
        "",
        f"branch: {branch}",
        "",
    ]
    return "\n".join(lines).encode("utf-8", "surrogateescape")


def read_state(repo: Repository, commit: str) -> State:
    """Read a state back from its commit, refusing any commit of another shape."""
    if not is_object_id(commit):
        raise StateError("the other machine named a state that is not an object id.")
    raw = repo.git("cat-file", "commit", commit)
    text = raw.decode("utf-8", "surrogateescape")
    header, _, message = text.partition("\n\n")
    fields = [line.partition(" ")[::2] for line in header.split("\n")]
    values = {name: value for name, value in fields if name in ("tree", "parent")}
    tree, head = values.get("tree", ""), values.get("parent")
    branch = message.rpartition("branch: ")[2].removesuffix("\n")
    # Rebuilding the text is the whole check: a second parent, another author
    # or a line more makes it differ.
    if _state_text(tree, head, branch) != raw:
        raise StateError(f"{commit} is not a state this tool recorded.")
    ref = f"refs/heads/{branch}"
    if branch and repo.try_git("check-ref-format", ref).returncode != 0:
        raise StateError(f"the state names an invalid branch: {clipped(branch)}")
    return State(commit, tree, head, branch)


def has_commit(repo: Repository, commit: str) -> bool:
    """Tell whether the repository holds a commit."""
    return repo.try_git("cat-file", "-e", f"{commit}^{{commit}}").returncode == 0


def write_pack(repo: Repository, want: str, have: str | None, out: IO[bytes]) -> None:
    """Write every object of one state that another state does not already bring."""
    revisions = f"{want}\n" + (f"^{have}\n" if have else "")
    done = subprocess.run(
        [
            "git",
            "-C",
            str(repo.root),
            "pack-objects",
            "--revs",
            "--stdout",
            "--delta-base-offset",
            "-q",
        ],
        input=revisions.encode(),
        stdout=out,
        stderr=subprocess.PIPE,
        env=repo.environment(),
        check=False,
    )
    if done.returncode != 0:
        raise StateError(f"the project could not be packed: {last_line(done.stderr)}")


def read_pack(
    repo: Repository, pack: IO[bytes], want: str, *, untrusted_limit: int | None
) -> str:
    """Take a pack's objects in and prove the wanted commit is complete. Returns the pack's name.

    With a limit the pack counts as hostile: every object is checked, and a larger one is refused.
    """
    checks, limits = [], {}
    if untrusted_limit is not None:
        checks = ["--strict", f"--max-input-size={untrusted_limit}"]
        limits = {"GIT_ALLOC_LIMIT": ALLOCATION_LIMIT}
    done = subprocess.run(
        ["git", "-C", str(repo.root), "index-pack", "--stdin", *checks],
        stdin=pack,
        capture_output=True,
        env={**repo.environment(), **limits},
        check=False,
    )
    if done.returncode != 0:
        raise StateError(
            f"the project's data was refused and nothing changed: {last_line(done.stderr)}"
        )
    walk = repo.try_git("rev-list", "--objects", "--quiet", want, "--not", "--all")
    if not has_commit(repo, want) or walk.returncode != 0:
        raise StateError("the project's data is incomplete, so nothing changed.")
    return done.stdout.split()[-1].decode()


def _objects(repo: Repository, *span: str) -> set[bytes]:
    listing = repo.git("rev-list", "--objects", "--no-object-names", *span)
    return set(listing.split())


def refuse_unsent(repo: Repository, pack: str, want: str, shared: str | None) -> None:
    """Refuse a commit whose objects are neither in its pack nor in the last common state."""
    # Taken over, it would send them with the next start: a private branch, say.
    index = common_dir(repo) / "objects" / "pack" / f"pack-{pack}.idx"
    listing = repo.git("show-index", stdin=index.read_bytes())
    brought = {line.split()[1] for line in listing.splitlines()}
    lacking = _objects(repo, want, *([f"^{shared}"] if shared else [])) - brought
    if lacking and shared:
        lacking -= _objects(repo, shared)
    if lacking:
        raise StateError(
            "the VM named data of this repository that it was never sent, so nothing "
            "changed."
        )


def refuse_oversized(repo: Repository, state: State) -> None:
    """Refuse a state that holds, or unpacks to, more than a sync carries."""
    # A tree may name one folder many times over, so the listing is read as it
    # comes and never stored. It counts folders too: an empty one costs time.
    listed = ("ls-tree", "-r", "-t", "--format=%(objectsize) %(path)")
    for tree in (state.tree, *([f"{state.head}^{{tree}}"] if state.head else [])):
        with subprocess.Popen(
            ["git", "-C", str(repo.root), *listed, tree],
            stdout=subprocess.PIPE,
            env=repo.environment(),
        ) as listing:
            entries = size = names = 0
            for line in listing.stdout or ():
                number = line.partition(b" ")[0]
                entries, names = entries + 1, names + len(line)
                size += int(number) if number.isdigit() else 0
                if (
                    entries > MAX_STATE_FILES
                    or size > MAX_STATE_BYTES
                    or names > MAX_NAME_BYTES
                ):
                    listing.kill()
                    raise StateError(
                        "the project is larger than a sync carries, which is "
                        f"{MAX_STATE_FILES:,} files and folders and "
                        f"{MAX_STATE_BYTES >> 30} GB."
                    )


def committed_apart(repo: Repository, old: State, new: State) -> list[Change]:
    """List what the newer state's last commit holds and neither folder does."""
    known = [_tree_entries(repo, tree) for tree in (old.tree, new.tree)]
    known.append(_tree_at(repo, old.head) if old.head else {})
    return [
        Change(path, "000000", *entry.split())
        for path, entry in (_tree_at(repo, new.head) if new.head else {}).items()
        if all(entry != entries.get(path) for entries in known)
    ]


def changes(repo: Repository, old: State, new: State) -> list[Change]:
    """List every path that differs between two states."""
    raw = repo.git("diff-tree", "-r", "-z", "--raw", "--no-renames", old.tree, new.tree)
    fields = raw.decode("utf-8", "surrogateescape").split("\0")
    found = []
    for meta, path in zip(fields[0::2], fields[1::2], strict=False):
        old_mode, new_mode, _old, new_object, _status = meta.removeprefix(":").split()
        found.append(Change(path, old_mode, new_mode, new_object))
    return found


def link_target(repo: Repository, change: Change) -> str:
    """Return where a changed symbolic link points."""
    size = int(repo.line("cat-file", "-s", change.new_object))
    if size > MAX_LINK_BYTES:
        return "(a target too long to show)"
    return repo.git("cat-file", "blob", change.new_object).decode(
        "utf-8", "surrogateescape"
    )


def uncarried_folders(repo: Repository, state: State) -> list[str]:
    """List the nested repositories a state names but cannot carry."""
    listing = repo.git("ls-tree", "-r", "-z", state.tree)
    entries = listing.decode("utf-8", "surrogateescape").split("\0")
    return [
        entry.partition("\t")[2]
        for entry in entries
        if entry.startswith(MODE_SUBMODULE)
    ]


def commits_between(
    repo: Repository, old: State, new: State, shown: int
) -> tuple[int, list[str]]:
    """Count the commits one state adds to another, with the newest ones' subjects."""
    if new.head is None or new.head == old.head:
        return 0, []
    span = [new.head, *([f"^{old.head}"] if old.head else []), "--"]
    # Cut by git: a subject may be as long as its commit.
    layout = f"--format=%h %<({MAX_SHOWN_TEXT},trunc)%s"
    listing = repo.git(
        "log", "--no-show-signature", f"--max-count={shown}", layout, *span
    )
    lines = listing.decode("utf-8", "replace").splitlines()
    return int(repo.line("rev-list", "--count", *span)), [clipped(x) for x in lines]


def _is_ancestor(repo: Repository, older: str, newer: str) -> bool:
    answer = repo.try_git("merge-base", "--is-ancestor", older, newer)
    return answer.returncode == 0


def clashing_name(name: str, names: Iterable[str]) -> str | None:
    """Return the first other name that a Mac's disk could not store beside this one."""
    wanted = _folded(name)
    for other in names:
        held = _folded(other)
        if other != name and (
            held == wanted
            or held.startswith(f"{wanted}/")
            or wanted.startswith(f"{held}/")
        ):
            return other
    return None


def names_below(repo: Repository, prefix: str) -> list[str]:
    """List the references below a prefix, without it."""
    listing = repo.line("for-each-ref", "--format=%(refname)", prefix)
    return [name.removeprefix(f"{prefix}/") for name in listing.splitlines()]


def _unusable_branch(repo: Repository, now: State, target: State) -> str | None:
    """Say why this folder cannot take the target's branch, or None when it can."""
    branch = target.branch
    if not branch:
        return None
    if BRANCH_NAME.fullmatch(branch) is None:
        return (
            f"the VM's branch {clipped(branch)} has characters a shell would "
            "interpret; git branch -m <name> there renames it"
        )
    clash = clashing_name(branch, names_below(repo, "refs/heads"))
    if clash is not None:
        return f"this disk cannot hold the branch {branch} beside {clash}"
    held = kept(repo, f"refs/heads/{branch}")
    if target.head is None and branch != now.branch and held:
        return f"the branch {branch} has no commit in the VM and some here"
    return None


def refusal_to_move(repo: Repository, now: State, target: State) -> str | None:
    """Say why the target's branch cannot follow from the folder's, or None when it can."""
    unusable = _unusable_branch(repo, now, target)
    if unusable is not None:
        return unusable
    if target.head is None:
        return None if now.head is None else "the VM's copy has no commit left"
    if not target.branch and now.branch:
        return "no branch is checked out in the VM"
    if target.branch == now.branch:
        start = now.head
    else:
        ref = f"refs/heads/{target.branch}"
        start = repo.line("for-each-ref", "--format=%(objectname)", ref) or None
        if repo.line("for-each-ref", "--format=%(worktreepath)", ref):
            return f"the branch {target.branch} is checked out in another folder"
    if start is not None and not _is_ancestor(repo, start, target.head):
        behind = _is_ancestor(repo, target.head, start)
        how = "is older in the VM" if behind else "was rewritten in the VM"
        return f"the branch {target.branch or '(none)'} {how}"
    return None


def _paths(repo: Repository, state: State) -> set[str]:
    """List every file path of a state."""
    listing = repo.git("ls-tree", "-r", "-z", "--name-only", state.tree)
    return {p for p in listing.decode("utf-8", "surrogateescape").split("\0") if p}


def _folded(path: str) -> str:
    """Reduce a path to what a Mac's file system tells apart."""
    return unicodedata.normalize("NFC", path).casefold()


def _colliding(paths: set[str]) -> set[str]:
    """List the paths a Mac's file system would store as one file."""
    seen: dict[str, str] = {}
    clashing: set[str] = set()
    for path in sorted(paths):
        other = seen.setdefault(_folded(path), path)
        if other != path:
            clashing.update((other, path))
    # A file or link must not share its name with a folder either.
    folders = {path.rpartition("/")[0]: path for path in paths}
    for path in folders.values():
        for folder in parents(path):
            other = seen.get(_folded(folder), path)
            if other != path:
                clashing.update((other, path))
    return clashing


def _names_of(repo: Repository) -> Callable[[str], str]:
    """Return how the disk of a project tells names apart."""
    return _folded if (repo.git_dir / "head").exists() else str


def _occupied(
    root: Path, path: str, known: set[str], name_of: Callable[[str], str]
) -> bool:
    """Tell whether writing a path would replace something the state does not hold."""
    parts = path.split("/")
    for depth in range(1, len(parts)):
        parent = "/".join(parts[:depth])
        try:
            mode = (root / parent).lstat().st_mode
        except FileNotFoundError:
            return False
        if not stat.S_ISDIR(mode):
            return name_of(parent) not in known
    target = root / path
    if not os.path.lexists(target):
        return False
    if target.is_symlink() or not target.is_dir():
        return name_of(path) not in known
    return any(
        name_of(entry.relative_to(root).as_posix()) not in known
        for entry in target.rglob("*")
        if entry.is_symlink() or not entry.is_dir()
    )


def _is_utf8(path: str) -> bool:
    try:
        path.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def nested_with_content(repo: Repository, state: State) -> list[str]:
    """List the nested repositories of a state whose folder is not empty here."""
    found = []
    for path in uncarried_folders(repo, state):
        folder = repo.root / path
        if folder.is_dir() and not folder.is_symlink() and any(folder.iterdir()):
            found.append(path)
    return found


def nested_in_the_way(repo: Repository, now: State, target: State) -> list[str]:
    """List the nested repositories here that the target would replace with files."""
    # No state holds their content, so nothing could bring it back.
    nested = nested_with_content(repo, now)
    if not nested:
        return []
    wanted = _paths(repo, target)
    folders = {parent for path in wanted for parent in parents(path)}
    named = set(uncarried_folders(repo, target))
    return [p for p in nested if p in folders or p in wanted - named]


def turned_repositories(repo: Repository, now: State, target: State) -> list[str]:
    """List the folders with files here that are repositories of their own in the target."""
    # Their files would be deleted here, and no state holds what replaced them.
    folders = {parent for path in _paths(repo, now) for parent in parents(path)}
    return [p for p in uncarried_folders(repo, target) if p in folders]


def lost_by_merge(repo: Repository, target: State) -> list[str]:
    """List the ignored files here that git merge would replace without a word."""
    disk = _Disk(repo.root)
    # What lies behind a link is no file of the project, and git refuses to judge it.
    paths = [p for p in _differing(repo, target) if disk.mode(p) is not None]
    # A tracked file is never named: there git merge refuses by itself.
    asked = ("check-ignore", "-z", "--stdin")
    return sorted(_answered(repo.try_git(*asked, stdin=_asked(paths))))


def blocked_paths(repo: Repository, now: State, target: State) -> list[str]:
    """List the files on disk that no state records and applying the target would replace."""
    known, wanted = _paths(repo, now), _paths(repo, target)
    # Git would track what only the new commit holds, and a file that lies here
    # under that name with it.
    committed = _tree_at(repo, target.head).keys() if target.head else set()
    if now.head:
        committed -= _tree_at(repo, now.head).keys()
    # Each by itself: the folder and the last commit may differ in what is a folder.
    colliding = _colliding(wanted) | _colliding(set(committed))
    wanted |= committed
    added = sorted(wanted - known)
    name_of = _names_of(repo)
    held = {name_of(path) for path in known}
    blocked = [p for p in added if _occupied(repo.root, p, held, name_of)]
    blocked.extend(sorted(colliding - _colliding(known)))
    blocked.extend(p for p in added if not _is_utf8(p))
    blocked.extend(nested_in_the_way(repo, now, target))
    return list(dict.fromkeys(blocked))


def apply(
    repo: Repository,
    expected: State,
    target: State,
    *,
    replaces: bool = False,
) -> list[str]:
    """Bring the folder, its branch and its history from one state to another.

    The folder must still be in the expected state. Replaces skips the checks that protect
    a person's branch and ignored files, for a copy whose state is safe elsewhere.
    A failure on the way puts the folder back. Returns the private files left as they are.
    """
    # Opened anew: a content filter configured since the session began must be
    # switched off as well.
    repo = replace(open_repository(repo.root), is_copy=repo.is_copy)
    with _captured_index(repo, expected.commit) as (index, *_):
        now = _capture_from(repo, index)
        if now.commit != expected.commit:
            raise StateError(
                "the folder changed in the meantime, so nothing was applied."
            )
        if (repo.git_dir / "index.lock").exists():
            raise StateError(
                "another git command is running, or was ended before it finished. "
                f"Nothing was applied. If none runs, delete {repo.git_dir / 'index.lock'}"
            )
        if not replaces:
            _refuse_loss(repo, now, target)
        nested = nested_in_the_way(repo, now, target)
        if nested:
            raise StateError(
                "repositories of their own would be replaced, so nothing was applied: "
                f"{some_paths(nested)}"
            )
        target, private = _without_private(repo, now, target)
        switch = ("read-tree", "-m", "-u")
        repo.git(*switch, "-n", now.tree, target.tree, index=index)
        with _put_back_on_failure(repo, now, target):
            repo.git(*switch, now.tree, target.tree, index=index)
            _respell_folders(repo, now, target)
            _refuse_leftovers(repo, now, target)
            _move_branch(repo, now, target, replaces=replaces)
    return private


def _without_private(
    repo: Repository, now: State, target: State
) -> tuple[State, list[str]]:
    """Take the private files that have content of their own here out of a change."""
    private = _Private(repo)
    # A marked file's new version would never be recorded, so there git refuses.
    marked = _marked(repo) if private.names else set()
    found = {
        c
        for c in changes(repo, now, target)
        if private.covers(c.path) and c.path not in marked
    }
    if not found:
        return target, []
    name_of = _names_of(repo)
    known = {name_of(path) for path in _paths(repo, now)}
    changed = {c.path for c in found if not c.is_added} & _differing(repo, now)
    added = {
        c.path
        for c in found
        if c.is_added and _occupied(repo.root, c.path, known, name_of)
    }
    entries = _tree_entries(repo, now.tree)
    with _scratch(repo) as scratch:
        index = scratch / "index"
        repo.git("read-tree", target.tree, index=index)
        _drop(repo, index, added)
        _put_index(repo, index, {path: entries[path] for path in changed})
        tree = repo.git("write-tree", index=index).decode().strip()
    return replace(target, tree=tree), sorted(changed | added)


def _respell_folders(repo: Repository, now: State, target: State) -> None:
    """Give a folder the target's upper and lower case where an ignored file kept the old one."""
    name_of = _names_of(repo)
    wanted = {parent for path in _paths(repo, target) for parent in parents(path)}
    added = [c.path for c in changes(repo, now, target) if c.is_added]
    disk = _Disk(repo.root)
    # Sorted, so an outer folder has its name before an inner one is looked at.
    for folder in sorted({parent for path in added for parent in parents(path)}):
        place = repo.root / folder
        if disk.mode(folder) is not None or place.is_symlink() or not place.is_dir():
            continue
        for entry in list(place.parent.iterdir()):
            old = entry.relative_to(repo.root).as_posix()
            if name_of(old) == name_of(folder) and old not in wanted:
                entry.rename(place)
                disk = _Disk(repo.root)


def _refuse_leftovers(repo: Repository, now: State, target: State) -> None:
    """Refuse a change that left a file it should have deleted; git only warns."""
    disk = _Disk(repo.root)
    left = [
        change.path
        for change in changes(repo, now, target)
        if change.is_deleted
        and change.old_mode != MODE_SUBMODULE
        and disk.holds(change.path, change.old_mode)
    ]
    if left:
        raise StateError(f"these files could not be deleted: {some_paths(left)}")


@contextmanager
def _put_back_on_failure(repo: Repository, now: State, target: State) -> Iterator[None]:
    """Undo a half-made change of the folder, its branch and its index."""
    ref = f"refs/heads/{target.branch}" if target.branch else None
    held = kept(repo, ref) if ref else None
    own = repo.git_dir / "index"
    staged = own.read_bytes() if own.exists() else None
    try:
        yield
    except BaseException as exc:
        try:
            spared = _restore_files(repo, now, target)
            if (now.head, now.branch) != (target.head, target.branch):
                _restore_branch(repo, now, ref, held)
            if staged is not None:
                own.write_bytes(staged)
        except (StateError, OSError) as second:
            raise StateError(
                f"{exc} The folder is only partly changed and could not be put back "
                f"({printable(str(second))}). Its state before is the commit "
                f"{now.commit}."
            ) from exc
        # An interrupt stays one, so that nothing starts after it.
        kind = StateError if isinstance(exc, StateError | OSError) else type(exc)
        if spared:
            raise kind(
                f"{str(exc).rstrip('.') or 'it was stopped'}, so the folder was put "
                f"back, except files that changed meanwhile: {some_paths(spared)}. "
                f"Their state before is in the commit {now.commit}."
            ) from exc
        if kind is not StateError:
            raise
        raise StateError(
            f"{str(exc).rstrip('.')}, so the folder was put back."
        ) from exc


def _differing(repo: Repository, state: State) -> set[str]:
    """List the paths of a state whose file on disk is another one or gone."""
    with _scratch(repo) as scratch:
        index = scratch / "index"
        repo.git("read-tree", state.tree, index=index)
        repo.try_git("update-index", "-q", "--refresh", index=index)
        listing = repo.git("diff-files", "-z", "--name-only", index=index)
    return {p for p in listing.decode("utf-8", "surrogateescape").split("\0") if p}


def _is_cut_off(repo: Repository, change: Change) -> bool:
    """Tell whether a file is only the beginning of what git was writing."""
    file = repo.root / change.path
    if change.is_deleted or file.is_symlink() or not file.is_file():
        return False
    whole = repo.git("cat-file", "blob", change.new_object)
    return file.stat().st_size < len(whole) and whole.startswith(file.read_bytes())


def _restore_files(repo: Repository, now: State, target: State) -> list[str]:
    """Bring back every file that differs between two states. Returns those left alone."""
    changed = [
        change
        for change in changes(repo, now, target)
        if MODE_SUBMODULE not in (change.old_mode, change.new_mode)
    ]
    # A file that is neither the old nor the new one was saved in the meantime.
    not_old, not_new = _differing(repo, now), _differing(repo, target)
    old = {change.path for change in changed if not change.is_added}
    new = {change.path for change in changed if not change.is_deleted}
    disk = _Disk(repo.root)
    spared = [
        change.path
        for change in changed
        if disk.holds(change.path, "")
        and (change.path not in old or change.path in not_old)
        and (change.path not in new or change.path in not_new)
        and not _is_cut_off(repo, change)
    ]
    for path in new - old - set(spared):
        file = repo.root / path
        if disk.holds(path, ""):
            file.unlink(missing_ok=True)
        for folder in reversed(parents(path)):
            # One that lies behind a link or has another spelling is not listed.
            if disk.mode(folder) is None:
                continue
            if not _removed_if_empty(repo.root / folder):
                break
    back = sorted(old - set(spared))
    text = "".join(f"{path}\0" for path in back).encode("utf-8", "surrogateescape")
    with _scratch(repo) as scratch:
        index = scratch / "index"
        repo.git("read-tree", now.tree, index=index)
        repo.git("checkout-index", "-f", "-z", "--stdin", stdin=text, index=index)
    _respell_folders(repo, target, now)
    return spared


def _removed_if_empty(folder: Path) -> bool:
    """Remove a folder left empty; a path already gone counts as removed."""
    try:
        folder.rmdir()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return True


def _restore_branch(
    repo: Repository, now: State, ref: str | None, held: str | None
) -> None:
    """Bring back the branch a failed change moved, and the one that was checked out."""
    if ref is not None and kept(repo, ref) != held:
        set_refs(repo, {ref: held})
    if now.branch:
        repo.git("symbolic-ref", "HEAD", f"refs/heads/{now.branch}")
    elif now.head:
        repo.git("update-ref", "--no-deref", "HEAD", now.head)


def _refuse_loss(repo: Repository, now: State, target: State) -> None:
    """Refuse a target that would drop commits or replace unrecorded files."""
    waiting = unfinished_operation(repo)
    if waiting is not None:
        raise StateError(f"a git operation here is not finished ({waiting})")
    reason = refusal_to_move(repo, now, target)
    if reason is not None:
        raise StateError(f"{reason}, so nothing was applied.")
    turned = turned_repositories(repo, now, target)
    if turned:
        raise StateError(
            f"{some_paths(turned)} became a repository of its own in the VM, and no "
            "sync carries its files. Nothing was applied, so they stay here"
        )
    blocked = blocked_paths(repo, now, target)
    if blocked:
        raise StateError(
            "files that git ignores here, or names this disk cannot tell apart, are in "
            f"the way, so nothing was applied: {some_paths(blocked)}"
        )


def _move_branch(
    repo: Repository, now: State, target: State, *, replaces: bool
) -> None:
    """Move the branch and reset the project's index to it, when the branch moved."""
    if (now.head, now.branch) == (target.head, target.branch):
        repo.try_git("update-index", "-q", "--refresh")
        return
    if target.branch:
        ref = f"refs/heads/{target.branch}"
        if target.head is not None:
            held = repo.line("for-each-ref", "--format=%(objectname)", ref)
            old = [held or NO_OBJECT] if not replaces else []
            repo.git("update-ref", "-m", STATE_SUBJECT, ref, target.head, *old)
        elif replaces:
            repo.git("update-ref", "-d", ref)
        repo.git("symbolic-ref", "-m", STATE_SUBJECT, "HEAD", ref)
    elif target.head is not None:
        repo.git("update-ref", "--no-deref", "-m", STATE_SUBJECT, "HEAD", target.head)
    # As a fast-forward does: what the person staged or marked in the index
    # stays, unless the new commits change the same file.
    marks = _marks(repo)
    heads = [head for head in (now.head, target.head) if head]
    merged = repo.try_git("read-tree", "-i", "-m", *heads) if len(heads) > 1 else None
    if merged is None or merged.returncode:
        repo.git("read-tree", *([target.head] if target.head else ["--empty"]))
    # Without its mark a file's private content would travel. Git drops one also
    # from a file whose committed version changed.
    tracked = (
        set(repo.git("ls-files", "-z").split(b"\0")) if any(marks.values()) else set()
    )
    for option, paths in marks.items():
        text = b"".join(path + b"\0" for path in paths if path in tracked)
        repo.git("update-index", "-z", option, "--stdin", stdin=text)
    repo.try_git("update-index", "-q", "--refresh")


def _marks(repo: Repository) -> dict[str, list[bytes]]:
    """Read which files the person told git to pass over, by the option that says so."""
    lines = [x for x in repo.git("ls-files", "-v", "-z").split(b"\0") if x]
    return {
        "--skip-worktree": [x[2:] for x in lines if x[:1] in b"Ss"],
        "--assume-unchanged": [x[2:] for x in lines if x[:1].islower()],
    }


def keep(repo: Repository, ref: str, commit: str) -> None:
    """Point a reference at an object, so git keeps it, and log the change."""
    repo.git("update-ref", "--create-reflog", "-m", STATE_SUBJECT, ref, commit)


def once_kept(repo: Repository, ref: str, commit: str) -> bool:
    """Tell whether a reference pointed at a commit at any time git still remembers."""
    logged = repo.try_git("log", "-g", "--format=%H", ref, "--")
    return commit in logged.stdout.decode().split() and has_commit(repo, commit)


def set_refs(repo: Repository, refs: Mapping[str, str | None]) -> None:
    """Point references at their commits, or remove them, all in one step."""
    text = "".join(f"update {ref} {to or NO_OBJECT}\n" for ref, to in refs.items())
    repo.git("update-ref", "-m", STATE_SUBJECT, "--stdin", stdin=text.encode())


def kept(repo: Repository, ref: str) -> str | None:
    """Return the commit a reference points at, if it exists."""
    return repo.line("for-each-ref", "--format=%(objectname)", ref) or None


def other_branches(
    repo: Repository, state: State, *, own_too: bool = False
) -> list[str]:
    """List local branches holding commits that neither the state nor the local side has."""
    seen = [
        *([state.head] if state.head else []),
        *(c for n in names_below(repo, SEEN) if (c := kept(repo, f"{SEEN}/{n}"))),
    ]
    listing = repo.line(
        "for-each-ref",
        "--format=%(refname:lstrip=2)",
        *(f"--no-merged={commit}" for commit in seen),
        "refs/heads",
    )
    return [n for n in listing.splitlines() if own_too or n != state.branch]


def remember_head(repo: Repository, state: State) -> None:
    """Record that the local side holds the history of a state's branch."""
    if state.head is not None:
        name = hashlib.sha256(state.branch.encode("utf-8", "surrogateescape"))
        keep(repo, f"{SEEN}/{name.hexdigest()[:16]}", state.head)


def staged_apart(repo: Repository, now: State) -> str | None:
    """Return the tree of the person's index when no file and no commit holds it."""
    own = repo.git_dir / "index"
    if not own.exists():
        return None
    with tempfile.TemporaryDirectory(dir=repo.git_dir) as scratch:
        index = Path(scratch) / "index"
        shutil.copy2(own, index)
        written = repo.try_git("write-tree", index=index)
    tree = written.stdout.decode().strip()
    head = repo.line("rev-parse", f"{now.head}^{{tree}}") if now.head else ""
    if written.returncode != 0 or tree in (head, now.tree):
        return None
    # A file staged as it lies on disk is in the captured state already.
    lying = _tree_entries(repo, now.tree)
    committed = _tree_entries(repo, head) if head else {}
    apart = any(
        entry not in (lying.get(path), committed.get(path))
        for path, entry in _tree_entries(repo, tree).items()
    )
    return tree if apart else None
