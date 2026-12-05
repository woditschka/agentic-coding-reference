"""Run every git command of the change set under one canonical environment, and resolve the set itself.

The gateway: refs and tree names are hardened before they reach git argv, the
working tree is snapshotted without touching the real index, and the base
narrows to the merge-base so a diff is the delta and never a superset.
"""

import fnmatch
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

WORKTREE = "WORKTREE"
PARENT_STEP = ".."
HeadKind = Literal["worktree", "commit"]

# 40 (SHA-1) or 64 (SHA-256) lowercase hex digits: the only accepted tree name,
# so an agent-authored value can neither smuggle an option nor name a symbolic
# revision.
_TREE_SHA = re.compile(r"^[0-9a-f]{40,64}$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
# A diff driver or diff option taken from the caller's environment would
# rewrite what every reader of the change set sees.
_DROPPED_ENV = ("GIT_EXTERNAL_DIFF", "GIT_DIFF_OPTS")


def git_environment(environ: Mapping[str, str]) -> dict[str, str]:
    """Return the canonical git environment over the given one, without the variables that redirect a diff."""
    kept = {k: v for k, v in environ.items() if k not in _DROPPED_ENV}
    return {**kept, "LC_ALL": "C", "TZ": "UTC", "GIT_PAGER": "cat"}


_GIT_ENV = git_environment(os.environ)
_SNAPSHOT_DIR = Path(".scratch") / "tmp"
_NUMSTAT_COLUMNS = 3
# Every diff the engine runs reads the stored content under fixed header
# prefixes, whatever driver, converter, or prefix the user's configuration names.
_DIFF = ("diff", "--no-ext-diff", "--no-textconv")
_GITLINK_MODE = "160000"
_RAW_MODES = 2
_RENAME_STATUSES = ("R", "C")
# The two files that hide or rewrite paths for one clone only; no commit carries them.
LOCAL_EXCLUDE = "info/exclude"
LOCAL_OVERRIDE_FILES = (LOCAL_EXCLUDE, "info/attributes")
# git check-ignore --verbose -z prints four fields a path: source, line, pattern, path.
_VERBOSE_FIELDS = 4
LAYOUT_FILES = ("scripts/layout.toml", "scripts/agent-team/layout-defaults.toml")


@dataclass(frozen=True, slots=True)
class ChangeSet:
    """The change set under review: its resolved ends, the commit the head sits on, and the paths every diff drops.

    The head is a commit, or the tree of a working-tree snapshot; the tip is
    the commit the head sits on, which bounds the churn log. The base is the
    merge-base of the requested base and the tip when one exists.
    """

    base: str | None
    head: str | None
    tip: str | None
    head_kind: HeadKind
    merge_base: str | None
    exclude_globs: tuple[str, ...]
    # A member's set names the member's directory relative to the project;
    # the project's own set names none.
    member_path: str | None = None
    # Why the set fails closed to the full roster; empty when nothing forces it.
    forced: tuple[str, ...] = ()

    @property
    def resolved(self) -> bool:
        """Return whether both ends name an object."""
        return self.base is not None and self.head is not None

    @property
    def root(self) -> Path | None:
        """Return the repository every git call of this set runs in; None for the project itself."""
        return None if self.member_path is None else Path(self.member_path)

    @property
    def prefix(self) -> str:
        """Return what every path of this set carries in front of git's own spelling."""
        return "" if self.member_path is None else f"{self.member_path}/"

    @property
    def pathspecs(self) -> list[str]:
        """Return the git pathspec arguments that drop the excluded paths, spelled for this set's repository."""
        return exclude_pathspecs(globs_for(self.exclude_globs, self.prefix))

    @property
    def diff_options(self) -> list[str]:
        """Return the diff options that make git spell this set's paths with the prefix."""
        return diff_prefix_options(self.prefix)


def globs_for(globs: Sequence[str], prefix: str) -> tuple[str, ...]:
    """Return the globs that apply inside one set's repository, with the set's prefix removed.

    A project-relative glob applies to the project's own set. A glob under a
    parent step applies to the members whose path its first segment matches,
    spelled relative to each; the segment may carry a wildcard, so one glob
    can reach every member of one product.
    """
    if not prefix:
        return tuple(g for g in globs if not g.startswith(f"{PARENT_STEP}/"))
    member = prefix.rstrip("/")
    applicable = []
    for glob in globs:
        if not glob.startswith(f"{PARENT_STEP}/"):
            continue
        head, separator, rest = glob[len(PARENT_STEP) + 1 :].partition("/")
        if separator and rest and fnmatch.fnmatchcase(member, f"{PARENT_STEP}/{head}"):
            applicable.append(rest)
    return tuple(applicable)


def diff_prefix_options(prefix: str) -> list[str]:
    """Return the git diff options spelling every header path under a/ and b/, then the prefix."""
    return [f"--src-prefix=a/{prefix}", f"--dst-prefix=b/{prefix}"]


def prefix_listing(listing: str, prefix: str) -> str:
    """Return a name-only listing with the prefix in front of every path."""
    if not prefix:
        return listing
    return "".join(f"{prefix}{line}\n" for line in listing.splitlines() if line)


def prefix_numstat(numstat: str, prefix: str) -> str:
    """Return a numstat listing with the prefix in front of every path column."""
    if not prefix:
        return numstat
    rows = []
    for line in numstat.splitlines():
        columns = line.split("\t", _NUMSTAT_COLUMNS - 1)
        if len(columns) == _NUMSTAT_COLUMNS:
            columns[-1] = f"{prefix}{columns[-1]}"
        rows.append("\t".join(columns))
    return "".join(f"{row}\n" for row in rows)


def run_git(
    *args: str,
    check: bool = True,
    env: dict[str, str] | None = None,
    root: Path | None = None,
) -> str:
    """Run one git command under the canonical environment, in the root's repository, and return its stdout.

    Output decodes with replacement, so a file git reads as text in another
    encoding never takes the command down.
    """
    location = [] if root is None else ["-C", str(root)]
    result = subprocess.run(
        [
            "git",
            *location,
            "-c",
            "core.quotepath=false",
            "-c",
            "core.renames=true",
            *args,
        ],
        capture_output=True,
        text=True,
        errors="replace",
        env=_GIT_ENV if env is None else env,
        check=False,
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def run_diff(*args: str, root: Path | None = None) -> str:
    """Run one git diff over stored content: no external driver, no text conversion."""
    return run_git(*_DIFF, *args, root=root)


def numstat(
    left: str, right: str, pathspecs: Sequence[str], root: Path | None = None
) -> str:
    """Return the numstat between two objects, one path per line, both sides of a rename listed.

    A renamed file yields its new path with the counts and its old path with
    none, so a classifier sees both. A gitlink reads as binary: its one-line
    diff says nothing about the repository behind it. A path carrying a
    control character is quoted, so it never shifts a column.
    """
    out = run_diff(
        "--raw", "--numstat", "-z", "--find-renames", left, right, *pathspecs, root=root
    )
    tokens = out.split("\0")
    gitlinks, position = _raw_gitlinks(tokens)
    rows: list[str] = []
    while position < len(tokens) and tokens[position]:
        added, _, rest = tokens[position].partition("\t")
        deleted, _, path = rest.partition("\t")
        position += 1
        old: str | None = None
        if not path and position + 1 < len(tokens):
            old, path = tokens[position], tokens[position + 1]
            position += 2
        if path in gitlinks:
            added = deleted = "-"
        rows.append(f"{added}\t{deleted}\t{_column_safe(path)}\n")
        if old is not None:
            rows.append(f"0\t0\t{_column_safe(old)}\n")
    return "".join(rows)


def _raw_gitlinks(tokens: Sequence[str]) -> tuple[set[str], int]:
    """Return the gitlink paths the raw entries name, and the index of the first numstat token."""
    gitlinks: set[str] = set()
    position = 0
    while position < len(tokens) and tokens[position].startswith(":"):
        fields = tokens[position].split(" ")
        renamed = fields[-1].startswith(_RENAME_STATUSES)
        paths = tokens[position + 1 : position + (3 if renamed else 2)]
        if _GITLINK_MODE in (f.lstrip(":") for f in fields[:_RAW_MODES]):
            gitlinks.update(paths)
        position += 1 + len(paths)
    return gitlinks, position


def _column_safe(path: str) -> str:
    """Return the path, quoted when a control character in it would break the line form."""
    return json.dumps(path) if _CONTROL.search(path) else path


def changed_names(left: str, right: str, root: Path | None = None) -> list[str]:
    """Return every path changed between two objects, with no exclude filter and no rename pairing."""
    out = run_diff("--name-only", "-z", "--no-renames", left, right, root=root)
    return [name for name in out.split("\0") if name]


def local_overrides(root: Path | None = None) -> tuple[str, ...]:
    """Return the clone-local rule files that change what a snapshot of this clone holds; no commit shows either.

    An attribute rule rewrites content, so any rule names the file. An
    exclude rule names the file only when it hides an existing untracked
    path that no other ignore rule hides.
    """
    found: list[str] = []
    for name in LOCAL_OVERRIDE_FILES:
        path = _git_path(name, root)
        if path is None or not _carries_a_rule(path):
            continue
        if name != LOCAL_EXCLUDE or _hides_a_path(path, root):
            found.append(name)
    return tuple(found)


def _git_path(name: str, root: Path | None) -> Path | None:
    """Return the absolute path git reads one of its own files from, or None when git names none."""
    located = run_git("rev-parse", "--git-path", name, check=False, root=root).strip()
    if not located:
        return None
    return (Path.cwd() if root is None else root.resolve()) / located


def _carries_a_rule(path: Path) -> bool:
    """Return whether the file holds a line that is neither blank nor a comment; an unreadable file counts as one."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return any(
        line.strip() and not line.lstrip().startswith("#") for line in text.splitlines()
    )


def _hides_a_path(exclude: Path, root: Path | None) -> bool:
    """Return whether the clone's exclude file decides the ignoring of an existing untracked path; a git failure counts as one.

    Git names the rule that decides each ignored path, under its own
    precedence. A path a committed ignore file hides anyway is decided
    there, so it is not counted.
    """
    try:
        top = Path(run_git("rev-parse", "--show-toplevel", root=root).strip())
        ignored = run_git(
            "ls-files",
            "--others",
            "--ignored",
            "--exclude-standard",
            "--directory",
            "-z",
            root=top,
        )
        if not ignored:
            return False
        deciding = _deciding_rules(ignored, top)
    except (RuntimeError, OSError):
        return True
    return any(
        not pattern.startswith("!") and _same_file(top / source, exclude)
        for source, pattern in deciding
    )


def _deciding_rules(paths: str, top: Path) -> list[tuple[str, str]]:
    """Return the (source file, pattern) git names as deciding each of the NUL-separated paths."""
    done = subprocess.run(
        ["git", "-C", str(top), "check-ignore", "--verbose", "-z", "--stdin"],
        input=paths,
        capture_output=True,
        text=True,
        errors="replace",
        env=_GIT_ENV,
        check=False,
    )
    # Exit 1 says no path is ignored; any other failure is git's own.
    if done.returncode not in (0, 1):
        raise RuntimeError(f"git check-ignore failed: {done.stderr.strip()}")
    fields = done.stdout.split("\0")
    return [
        (fields[i], fields[i + 2])
        for i in range(0, len(fields) - _VERBOSE_FIELDS + 1, _VERBOSE_FIELDS)
    ]


def _same_file(left: Path, right: Path) -> bool:
    """Return whether two paths name one existing file."""
    try:
        return left.samefile(right)
    except OSError:
        return False


def resolve_ref(ref: str | None, root: Path | None = None) -> str | None:
    """Return the commit a ref names, or None; a dash-prefixed value is refused before git sees it."""
    if not ref or ref.startswith("-"):
        return None
    out = run_git(
        "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False, root=root
    )
    return out.strip() or None


def resolve_commit(sha: object, root: Path | None = None) -> str | None:
    """Return the commit a bare hexadecimal object name resolves to, or None for any other shape."""
    if not isinstance(sha, str) or not _TREE_SHA.fullmatch(sha):
        return None
    out = run_git(
        "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}", check=False, root=root
    )
    return out.strip() or None


def git_exit(*args: str, root: Path | None = None) -> int:
    """Return the exit code of one git command under the canonical environment; the caller reads what each code says."""
    location = [] if root is None else ["-C", str(root)]
    done = subprocess.run(
        ["git", *location, *args], capture_output=True, env=_GIT_ENV, check=False
    )
    return done.returncode


def resolve_tree(sha: object, root: Path | None = None) -> str | None:
    """Return the tree a bare hexadecimal object name resolves to, or None for any other shape."""
    if not isinstance(sha, str) or not _TREE_SHA.fullmatch(sha):
        return None
    out = run_git(
        "rev-parse", "--verify", "--quiet", f"{sha}^{{tree}}", check=False, root=root
    )
    return out.strip() or None


def snapshot_worktree(root: Path | None = None) -> str | None:
    """Write a working tree, untracked files included, as a tree object and return its name; None on failure.

    The staging happens in a throwaway index under the project's .scratch/tmp,
    so no real index and no working tree is ever read or written. Each call
    owns a directory of its own there: reviewers run in parallel, and a shared
    index would hand one of them another's half-built tree.
    """
    try:
        _SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
        holder = Path(tempfile.mkdtemp(prefix="snapshot-", dir=_SNAPSHOT_DIR))
    except OSError:
        return None
    # git resolves a relative GIT_INDEX_FILE against the repository top level,
    # not the working directory; the index itself must not exist beforehand.
    env = {**_GIT_ENV, "GIT_INDEX_FILE": str((holder / "index").resolve())}
    try:
        run_git("add", "-A", env=env, root=root)
        tree = run_git("write-tree", env=env, root=root).strip()
    except RuntimeError:
        return None
    finally:
        shutil.rmtree(holder, ignore_errors=True)
    return tree or None


def head_kind(head: str) -> HeadKind:
    """Return whether the head argument names the working tree or a commit."""
    return "worktree" if head == WORKTREE else "commit"


def resolve_changeset(
    base: str,
    head: str,
    exclude_globs: Sequence[str],
    member_path: str | None = None,
) -> ChangeSet:
    """Resolve both ends of one repository's change set, snapshotting a working-tree head, and narrow the base to the merge-base."""
    root = None if member_path is None else Path(member_path)
    base_sha = resolve_ref(base, root)
    tip = resolve_ref("HEAD", root) if head == WORKTREE else resolve_ref(head, root)
    head_sha = snapshot_worktree(root) if head == WORKTREE else tip
    merge_base = None
    if base_sha and tip:
        merge_base = (
            run_git("merge-base", base_sha, tip, check=False, root=root).strip() or None
        )
    return ChangeSet(
        base=merge_base or base_sha,
        head=head_sha,
        tip=tip,
        head_kind=head_kind(head),
        merge_base=merge_base,
        exclude_globs=tuple(exclude_globs),
        member_path=member_path,
    )


def exclude_pathspecs(globs: Sequence[str]) -> list[str]:
    """Return the pathspec arguments dropping the globs from a diff; none for no globs.

    Top-level and glob magic make the filter the same from any working
    directory, with `/` significant and `**` crossing directories as the
    layout documents for every other list.
    """
    if not globs:
        return []
    return ["--", ":(top)", *(f":(top,glob,exclude){g}" for g in globs)]
