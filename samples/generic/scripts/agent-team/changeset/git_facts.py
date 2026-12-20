"""Resolve the change set under review through the git operations of `gitcall.py`.

The gateway: tree names are hardened before they reach git, the working
tree is snapshotted without touching the real index, and the base narrows to
the merge-base so a diff is the delta and never a superset.
"""

import fnmatch
import json
import re
import shutil
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import gitcall

WORKTREE = "WORKTREE"
PARENT_STEP = ".."
HeadKind = Literal["worktree", "commit"]

# 40 (SHA-1) or 64 (SHA-256) lowercase hex digits: the only accepted tree name,
# so an agent-authored value can neither smuggle an option nor name a symbolic
# revision.
_TREE_SHA = re.compile(r"^[0-9a-f]{40,64}$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_SNAPSHOT_DIR = Path(".scratch") / "tmp"
_NUMSTAT_COLUMNS = 3
_GITLINK_MODE = "160000"
_RAW_MODES = 2
_RENAME_STATUSES = ("R", "C")
# The two files that hide or rewrite paths for one clone only; no commit carries them.
LOCAL_EXCLUDE = "info/exclude"
LOCAL_OVERRIDE_FILES = (LOCAL_EXCLUDE, "info/attributes")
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
    # How many changed paths lie outside the project folder, which the set
    # leaves out; nonzero only for a project below its repository's top.
    outside_paths: int = 0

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
        """Return the pathspecs that drop the excluded paths, spelled for this set's repository."""
        return exclude_pathspecs(globs_for(self.exclude_globs, self.prefix))

    @property
    def span(self) -> gitcall.Comparison:
        """Return the comparison of this set's two ends, narrowed by its pathspecs, in its repository."""
        return gitcall.Comparison(
            str(self.base), str(self.head), self.pathspecs, self.root
        )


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


def prefix_listing(names: Sequence[str], prefix: str) -> str:
    """Return the names one a line, the prefix in front of each, spelled as the numstat spells its path column."""
    return "".join(f"{prefix}{_column_safe(name)}\n" for name in names)


def prefix_numstat(numstat: str, prefix: str) -> str:
    """Return a numstat listing with the prefix in front of every path column."""
    if not prefix:
        return numstat
    rows = []
    for line in gitcall.output_lines(numstat):
        columns = line.split("\t", _NUMSTAT_COLUMNS - 1)
        if len(columns) == _NUMSTAT_COLUMNS:
            columns[-1] = f"{prefix}{columns[-1]}"
        rows.append("\t".join(columns))
    return "".join(f"{row}\n" for row in rows)


def numstat(
    left: str, right: str, pathspecs: Sequence[str], root: Path | None = None
) -> str:
    """Return the numstat between two objects, one path per line, both sides of a rename listed.

    A renamed file yields its new path with the counts and its old path with
    none, so a classifier sees both. A gitlink reads as binary: its one-line
    diff says nothing about the repository behind it. A path carrying a
    control character is quoted, so it never shifts a column.
    """
    out = gitcall.line_counts(gitcall.Comparison(left, right, pathspecs, root))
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
    located = gitcall.git_path(name, root)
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
        top = gitcall.top_level(root)
        ignored = gitcall.ignored_entries(top)
        if not ignored:
            return False
        deciding = gitcall.ignore_rules_for(ignored, top)
    except (RuntimeError, OSError):
        return True
    return any(
        not rule.pattern.startswith("!") and _same_file(top / rule.source, exclude)
        for rule in deciding
    )


def _same_file(left: Path, right: Path) -> bool:
    """Return whether two paths name one existing file."""
    try:
        return left.samefile(right)
    except OSError:
        return False


def resolve_ref(ref: str | None, root: Path | None = None) -> str | None:
    """Return the commit a ref names, or None; a dash-prefixed value is refused before git sees it."""
    return gitcall.commit_of(ref, root) if ref else None


def resolve_commit(sha: object, root: Path | None = None) -> str | None:
    """Return the commit a bare hexadecimal object name resolves to, or None for any other shape."""
    if not isinstance(sha, str) or not _TREE_SHA.fullmatch(sha):
        return None
    return gitcall.commit_of(sha, root)


def resolve_tree(sha: object, root: Path | None = None) -> str | None:
    """Return the tree a bare hexadecimal object name resolves to, or None for any other shape."""
    if not isinstance(sha, str) or not _TREE_SHA.fullmatch(sha):
        return None
    return gitcall.tree_of(sha, root)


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
    try:
        tree = gitcall.tree_of_working_copy((holder / "index").resolve(), root)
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
        merge_base = gitcall.merge_base(base_sha, tip, root)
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
    """Return the pathspecs dropping the globs from a diff; none for no globs.

    A glob is read from the folder git runs in, the project's or a member's,
    as every diff spells its paths. Glob magic keeps `/` significant and lets
    `**` cross directories, as the layout documents for every other list.
    """
    if not globs:
        return []
    return [".", *(f":(glob,exclude){g}" for g in globs)]
