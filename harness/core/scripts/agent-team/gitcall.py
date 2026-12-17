"""The git operations every engine runs: one function each, one argument list, one canonical environment, never a shell.

Each operation owns its argument list; a caller passes paths, revisions and a
root, never a git option. A revision that is empty or begins with a dash is
refused before git starts: an operation that answers None on failure answers
None, any other raises GitError. A pathspec follows the "--" separator and
keeps git's pathspec magic, which the change set's exclusions use. The
environment drops every variable that names another repository, index, object
store or configuration, or rewrites a diff. Every command runs with
core.fsmonitor=false, core.hooksPath=/dev/null and log.showSignature=false, so
git starts no monitor program, no hook and no signature verifier. The
environment sets GIT_NO_LAZY_FETCH=1, so a partial clone answers a missing
object as a failure and starts no fetch; git older than 2.45 ignores the
variable and fetches it through the promisor remote's transport. Git still
runs what the repository's own configuration names for the commands used: the
clean filter, or the process filter, of a path's filter attribute, when add
stages the path or diff compares it with the working tree, and the smudge
filter, or the process filter, when the rewind writes a path. The
environment sets GIT_NO_REPLACE_OBJECTS=1, so a replace ref never stands in
for the object a caller names; a history a project grafts with replace refs
is read as its commits record it. The runner beneath them is private to
this module. A missing git binary raises OSError from every
operation; the caller decides what that means.

Reading, the repository's state:
    inside_repository, has_commits, head_commit, head_commit_seconds,
    commit_messages, commit_of, tree_of, merge_base, is_ancestor_of_head,
    commit_authors, top_level, git_path.
Reading, the files:
    path_prefix, committed_at_head, lines_at_head, paths_changed_since_head,
    untracked_paths, ignored_paths, last_commit_time, tracked_files,
    ignored_untracked_files, is_ignored, unignored_files, ignored_entries,
    ignore_rules_for, reported_ignore_rules.
Reading, the change between two objects:
    changed_paths, changed_path_listing, line_counts, patch.

Writing, two operations, and no other operation writes anything:
    tree_of_working_copy stages the working tree into a scratch index and
    writes the blob and tree objects into the repository's object store. The
    repository's index and working tree stay unchanged.
    rewind_unpublished_commits moves the current branch, the index and the
    working tree back to an earlier commit, the only operation that moves a
    branch. It refuses before anything moves unless every check of its
    docstring holds, moves with a checkout that overwrites no file outside
    a commit, and records the commit it left under REWIND_BACKUP_REF.
"""

import sys

# Every file at the top of the engine directory answers an older interpreter
# in one line, whichever of them is started. Everything down to the exit
# stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "gitcall.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import os
import re
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

# A diff driver or diff option taken from the caller's environment would
# rewrite what every reader of the change set sees. A repository, work tree,
# index, object store, namespace or configuration named there would replace
# the one the root names. The scratch index arrives through extra_env, after
# the drop. Author, committer, ceiling and the global and system
# configuration files stay: they name no other repository.
_DROPPED_ENV = frozenset(
    (
        "GIT_EXTERNAL_DIFF",
        "GIT_DIFF_OPTS",
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_COMMON_DIR",
        "GIT_NAMESPACE",
        "GIT_CONFIG",
        "GIT_CONFIG_COUNT",
        "GIT_CONFIG_PARAMETERS",
    )
)
# The numbered pairs GIT_CONFIG_COUNT announces.
_DROPPED_ENV_PREFIXES = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")
# A configured file-system monitor, every hook, and the signature verifier
# log starts for a signed commit are programs the repository names. No
# operation needs one, and turning all three off changes no output.
_NO_PROGRAMS = (
    "-c",
    "core.fsmonitor=false",
    "-c",
    "core.hooksPath=/dev/null",
    "-c",
    "log.showSignature=false",
)
# The change set's reads spell every path as stored and pair renames.
_CHANGE_SET_CONFIG = ("-c", "core.quotepath=false", "-c", "core.renames=true")
# Every change-set diff reads the stored content, whatever driver or
# converter the user's configuration names.
_DIFF = ("diff", "--no-ext-diff", "--no-textconv")
# merge-base --is-ancestor answers 1 for "not an ancestor"; any other
# non-zero exit is git's own failure.
_NOT_AN_ANCESTOR = 1
# check-ignore answers 1 when no path is ignored.
_NONE_IGNORED = 1
# check-ignore --verbose -z prints four fields a path: source, line, pattern, path.
_RULE_FIELDS = 4
# git would read a dash-led revision as an option, and an empty one as HEAD or
# as nothing, depending on the command.
_REFUSED_REVISION = "a revision is empty or begins with a dash, so git was not run"

# Where the rewind records the commit it leaves. One ref, replaced by each run.
REWIND_BACKUP_REF = "refs/prepare-ship/backup"
# The rewind takes a full SHA-1 commit id and no other spelling of a commit.
_FULL_COMMIT_ID = re.compile(r"[0-9a-f]{40}")
# A branch's full ref name starts with this; the short form git prints can
# name a tag or a remote branch of the same name.
_BRANCH_PREFIX = "refs/heads/"
# The files and folders git keeps while an operation waits to be continued.
_UNFINISHED_OPERATION_STATE = (
    ("CHERRY_PICK_HEAD", "a cherry-pick"),
    ("REVERT_HEAD", "a revert"),
    ("MERGE_HEAD", "a merge"),
    ("sequencer", "a cherry-pick or revert of several commits"),
    ("rebase-merge", "a rebase"),
    ("rebase-apply", "a rebase or a patch series"),
    ("BISECT_LOG", "a bisect"),
)
Root = str | Path | None


class GitError(RuntimeError):
    """A git command that exited non-zero; the message names the command, `stderr` holds git's words."""

    def __init__(self, command: str, stderr: str) -> None:
        """Record the failed command and git's stripped stderr."""
        self.stderr = stderr.strip()
        super().__init__(f"git {command} failed: {self.stderr}")


class RewindError(RuntimeError):
    """A rewind that did not happen: refused by a check, or not made by git."""


class RewindRefusedError(RewindError):
    """A rewind a check refused before git was asked to move; the message is the reason and the way on."""


class RewindFailedError(RewindError):
    """A move git was asked to make and did not; `stderr` holds git's words, `old` the starting commit, `head` the commit checked out afterwards."""

    def __init__(self, stderr: str, old: str, head: str | None) -> None:
        """Record git's stripped stderr, the starting commit and the commit HEAD names now."""
        self.stderr = stderr.strip()
        super().__init__(f"git checkout did not land: {self.stderr}")
        self.old = old
        self.head = head


class Rewind(NamedTuple):
    """A finished rewind: the branch that moved, the commit it left, and whether REWIND_BACKUP_REF names that commit."""

    branch: str
    old: str
    backed_up: bool


class IgnoreRule(NamedTuple):
    """The ignore rule git names for one path: the file, its line, the pattern, and the path."""

    source: str
    line: str
    pattern: str
    path: str


class Comparison(NamedTuple):
    """Two objects of one repository to compare, and the pathspecs that narrow the comparison."""

    left: str
    right: str
    pathspecs: Sequence[str] = ()
    root: Root = None


def git_environment(environ: Mapping[str, str]) -> dict[str, str]:
    """Return the canonical git environment over the given one, without the variables that redirect a diff or name another repository, and with lazy fetch off."""
    kept = {
        k: v
        for k, v in environ.items()
        if k not in _DROPPED_ENV and not k.startswith(_DROPPED_ENV_PREFIXES)
    }
    # GIT_NO_LAZY_FETCH keeps a partial clone from fetching a missing object
    # through its promisor remote's transport. Git reads it from 2.45 on;
    # older git ignores it and fetches.
    return {
        **kept,
        "LC_ALL": "C",
        "TZ": "UTC",
        "GIT_PAGER": "cat",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_NO_REPLACE_OBJECTS": "1",
    }


def _run(
    *args: str,
    root: Root = None,
    stdin: str | None = None,
    errors: str = "strict",
    extra_env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run git with the arguments in the root's repository, or the working directory's, and return the finished process.

    The environment is read at each call, so a variable set after import
    reaches git. Output decodes as text under the given error handler.
    """
    location = [] if root is None else ["-C", str(root)]
    return subprocess.run(
        ["git", *location, *_NO_PROGRAMS, *args],
        input=stdin,
        capture_output=True,
        text=True,
        errors=errors,
        env={**git_environment(os.environ), **(extra_env or {})},
        check=False,
    )


def _refused(*revisions: str) -> bool:
    """Report whether any revision is empty or begins with a dash, which git would not read as a revision."""
    return any(not revision or revision.startswith("-") for revision in revisions)


# --- The repository's state, decoded strictly ---


def inside_repository(root: Root = None) -> bool:
    """Return whether the root lies inside a git repository."""
    return _run("rev-parse", "--git-dir", root=root).returncode == 0


def has_commits(root: Root = None) -> bool:
    """Return whether HEAD names a commit; False on an unborn branch or outside a repository."""
    return _run("rev-parse", "--verify", "--quiet", "HEAD", root=root).returncode == 0


def head_commit(root: Root = None) -> str | None:
    """Return the commit HEAD names; None when there is none."""
    done = _run("rev-parse", "--verify", "--quiet", "HEAD^{commit}", root=root)
    commit = done.stdout.strip()
    return commit if done.returncode == 0 and commit else None


def head_commit_seconds(root: Root = None) -> float | None:
    """Return the commit time of HEAD as POSIX seconds; None when git names none."""
    done = _run("log", "-1", "--format=%ct", "HEAD", root=root)
    stamp = done.stdout.strip()
    return float(stamp) if done.returncode == 0 and stamp.isdigit() else None


def commit_messages(root: Root = None) -> str:
    """Return the subject and body of every commit reachable from HEAD; raise GitError when git fails."""
    done = _run("log", "--pretty=%s%n%b", root=root)
    if done.returncode != 0:
        raise GitError("log", done.stderr)
    return done.stdout


# --- The working directory's files against HEAD, as git spells them, decoded strictly ---


def _lines(*args: str) -> list[str] | None:
    """Return the stdout lines of git in the working directory; None when git fails."""
    done = _run(*args)
    return done.stdout.splitlines() if done.returncode == 0 else None


def path_prefix() -> str | None:
    """Return the working directory's path inside its repository, empty at the top; None when git fails."""
    lines = _lines("rev-parse", "--show-prefix")
    if lines is None:
        return None
    return lines[0].strip() if lines else ""


def committed_at_head(path: str) -> bool | None:
    """Return whether HEAD holds the repository-relative path; None when git fails."""
    lines = _lines("ls-tree", "--full-tree", "--name-only", "HEAD", "--", path)
    return None if lines is None else any(line.strip() for line in lines)


def lines_at_head(path: str) -> list[str] | None:
    """Return the lines of the repository-relative path at HEAD; None when git fails."""
    return _lines("show", f"HEAD:{path}")


def paths_changed_since_head(pathspecs: Sequence[str]) -> list[str] | None:
    """Return the tracked paths under the pathspecs that differ from HEAD, relative to the working directory; None when git fails."""
    return _lines("diff", "--relative", "--name-only", "HEAD", "--", *pathspecs)


def untracked_paths(pathspecs: Sequence[str]) -> list[str] | None:
    """Return the untracked, unignored paths under the pathspecs; None when git fails."""
    return _lines("ls-files", "--others", "--exclude-standard", "--", *pathspecs)


def ignored_paths(pathspecs: Sequence[str]) -> list[str] | None:
    """Return the untracked, ignored paths under the pathspecs; None when git fails."""
    return _lines(
        "ls-files", "--others", "--ignored", "--exclude-standard", "--", *pathspecs
    )


def last_commit_time(pathspecs: Sequence[str]) -> str | None:
    """Return the ISO 8601 commit time of the newest commit touching the pathspecs, empty when none does; None when git fails."""
    lines = _lines("log", "-1", "--format=%cI", "--", *pathspecs)
    if lines is None:
        return None
    return lines[0] if lines else ""


# --- A project's files as stored, for the doctor ---


def _listed(root: Root, *args: str) -> list[str] | None:
    """Return the NUL-separated names git lists, decoded to round-trip; None when git fails."""
    done = _run(*args, root=root, errors="surrogateescape")
    if done.returncode != 0:
        return None
    return [name for name in done.stdout.split("\0") if name]


def tracked_files(pathspecs: Sequence[str], root: Root) -> list[str] | None:
    """Return the tracked files under the pathspecs; None outside a git work tree."""
    return _listed(root, "ls-files", "-z", "--", *pathspecs)


def ignored_untracked_files(pathspecs: Sequence[str], root: Root) -> list[str] | None:
    """Return the untracked files under the pathspecs that git ignores; None outside a git work tree."""
    return _listed(
        root,
        "ls-files",
        "-z",
        "--others",
        "--ignored",
        "--exclude-standard",
        "--",
        *pathspecs,
    )


def is_ignored(path: str, root: Root) -> bool | None:
    """Return whether git ignores the path, a path under an ignored directory included; None when git fails."""
    # Git names a configuration value it cannot read as that file spells it.
    done = _run("check-ignore", "-q", "--", path, root=root, errors="surrogateescape")
    if done.returncode not in (0, _NONE_IGNORED):
        return None
    return done.returncode == 0


def _rules(output: str) -> list[IgnoreRule]:
    """Return the rules of check-ignore's NUL-separated verbose output, a trailing partial record dropped."""
    fields = output.split("\0")
    return [
        IgnoreRule(*fields[i : i + _RULE_FIELDS])
        for i in range(0, len(fields) - _RULE_FIELDS + 1, _RULE_FIELDS)
    ]


def reported_ignore_rules(paths: Sequence[str], root: Root) -> list[IgnoreRule]:
    """Return the ignore rule git reports for each path it ignores, whatever its exit, decoded to round-trip."""
    done = _run(
        "check-ignore",
        "-v",
        "-z",
        "--stdin",
        root=root,
        stdin="\0".join(paths) + "\0",
        errors="surrogateescape",
    )
    return _rules(done.stdout)


# --- The change set's reads: paths as stored, renames paired, output decoded with replacement ---


def _read(
    *args: str, root: Root, extra_env: Mapping[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run one change-set git command; a file git reads in another encoding never takes it down."""
    return _run(
        *_CHANGE_SET_CONFIG, *args, root=root, errors="replace", extra_env=extra_env
    )


def _checked(*args: str, root: Root, extra_env: Mapping[str, str] | None = None) -> str:
    """Return the stdout of one change-set git command; raise GitError when it fails."""
    done = _read(*args, root=root, extra_env=extra_env)
    if done.returncode != 0:
        raise GitError(" ".join(args), done.stderr)
    return done.stdout


def _answer(*args: str, root: Root) -> str | None:
    """Return the stripped stdout of one change-set git command, None when empty, whatever its exit."""
    return _read(*args, root=root).stdout.strip() or None


def top_level(root: Root = None) -> Path:
    """Return the top directory of the root's working tree; raise GitError outside one."""
    return Path(_checked("rev-parse", "--show-toplevel", root=root).strip())


def git_path(name: str, root: Root = None) -> str | None:
    """Return where git reads one of its own files, relative to the root; None when git names none."""
    return _answer("rev-parse", "--git-path", name, root=root)


def commit_of(revision: str, root: Root = None) -> str | None:
    """Return the commit a revision names; None for none, and for an empty or dash-led value, refused before git sees it."""
    if _refused(revision):
        return None
    return _answer(
        "rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}", root=root
    )


def tree_of(name: str, root: Root = None) -> str | None:
    """Return the tree an object name resolves to; None for none, and for an empty or dash-led name."""
    if _refused(name):
        return None
    return _answer("rev-parse", "--verify", "--quiet", f"{name}^{{tree}}", root=root)


def merge_base(left: str, right: str, root: Root = None) -> str | None:
    """Return the best common ancestor of two commits; None when they share none, git fails, or either is empty or dash-led."""
    if _refused(left, right):
        return None
    return _answer("merge-base", left, right, root=root)


def is_ancestor_of_head(commit: str, root: Root = None) -> bool | None:
    """Return whether the commit is an ancestor of HEAD; None when git fails or the commit is empty or dash-led."""
    if _refused(commit):
        return None
    code = _run(
        "merge-base", "--is-ancestor", commit, "HEAD", root=root, errors="replace"
    ).returncode
    if code in (0, _NOT_AN_ANCESTOR):
        return code == 0
    return None


def commit_authors(base: str, tip: str, root: Root = None) -> list[str]:
    """Return the author name of each commit reachable from the tip and not from the base; raise GitError when git fails or either is empty or dash-led."""
    if _refused(base, tip):
        raise GitError("log", _REFUSED_REVISION)
    log = _checked("log", "--format=%an", f"{base}..{tip}", root=root)
    return [author for author in log.splitlines() if author]


def unignored_files(root: Root = None) -> list[str]:
    """Return the tracked files and the untracked, unignored ones; raise GitError when git fails."""
    listing = _checked(
        "ls-files", "-z", "--cached", "--others", "--exclude-standard", root=root
    )
    return [name for name in listing.split("\0") if name]


def ignored_entries(root: Root = None) -> list[str]:
    """Return the untracked paths git ignores, a wholly ignored directory as one entry; raise GitError when git fails."""
    listing = _checked(
        "ls-files",
        "--others",
        "--ignored",
        "--exclude-standard",
        "--directory",
        "-z",
        root=root,
    )
    return [name for name in listing.split("\0") if name]


def ignore_rules_for(paths: Sequence[str], root: Root = None) -> list[IgnoreRule]:
    """Return the rule that decides the ignoring of each path, under git's own precedence; raise GitError when git fails."""
    done = _run(
        "check-ignore",
        "--verbose",
        "-z",
        "--stdin",
        root=root,
        stdin="\0".join(paths) + "\0",
        errors="replace",
    )
    if done.returncode not in (0, _NONE_IGNORED):
        raise GitError("check-ignore", done.stderr)
    return _rules(done.stdout)


def _paths(pathspecs: Sequence[str]) -> list[str]:
    """Return the pathspecs behind the separator that keeps them from reading as options; none for none."""
    return ["--", *pathspecs] if pathspecs else []


def changed_paths(left: str, right: str, root: Root = None) -> list[str]:
    """Return every path changed between two objects, a renamed file under both names; raise GitError when git fails or either is empty or dash-led."""
    if _refused(left, right):
        raise GitError("diff", _REFUSED_REVISION)
    out = _checked(
        *_DIFF, "--name-only", "-z", "--no-renames", left, right, "--", root=root
    )
    return [name for name in out.split("\0") if name]


def _require_revisions(span: Comparison) -> None:
    """Raise GitError when either end of the comparison is empty or dash-led."""
    if _refused(span.left, span.right):
        raise GitError("diff", _REFUSED_REVISION)


def changed_path_listing(span: Comparison, *, pair_renames: bool) -> str:
    """Return the changed paths, one a line; a paired rename lists only its new name. Raise GitError when git fails or an end is empty or dash-led."""
    _require_revisions(span)
    renames = "--find-renames" if pair_renames else "--no-renames"
    return _checked(
        *_DIFF,
        "--name-only",
        renames,
        span.left,
        span.right,
        *_paths(span.pathspecs),
        root=span.root,
    )


def line_counts(span: Comparison) -> str:
    """Return the raw entries, then the added and deleted line counts, NUL-separated, renames paired; raise GitError when git fails or an end is empty or dash-led."""
    _require_revisions(span)
    return _checked(
        *_DIFF,
        "--raw",
        "--numstat",
        "-z",
        "--find-renames",
        span.left,
        span.right,
        *_paths(span.pathspecs),
        root=span.root,
    )


def patch(span: Comparison, *, prefix: str, zero_context: bool) -> str:
    """Return the unified diff, renames paired, every header path under a/ and b/ then the prefix; raise GitError when git fails or an end is empty or dash-led."""
    _require_revisions(span)
    spelling = (f"--src-prefix=a/{prefix}", f"--dst-prefix=b/{prefix}")
    shape = (
        ("--unified=0", "--find-renames", *spelling)
        if zero_context
        else (*spelling, "--find-renames")
    )
    return _checked(
        *_DIFF, *shape, span.left, span.right, *_paths(span.pathspecs), root=span.root
    )


# --- The two writing operations ---


def tree_of_working_copy(index: Path, root: Root = None) -> str:
    """Stage the working tree, untracked files included, into the scratch index and write it as a tree object; return its name.

    The index file must not exist beforehand. The blob and tree objects land
    in the repository's object store, through the clean filters the
    repository configures, so the tree is the one a commit would record.
    Neither the real index nor the working tree is written. Raise GitError
    when git fails.
    """
    scratch = {"GIT_INDEX_FILE": str(index)}
    _checked("add", "-A", root=root, extra_env=scratch)
    return _checked("write-tree", root=root, extra_env=scratch).strip()


# --- The rewind: its checks, then the backup and the move ---


def _require_rewindable_target(target: str, old: str, root: Root) -> None:
    """Refuse a target that is no full commit id, is the current commit, or is neither its ancestor nor the backup."""
    if not _FULL_COMMIT_ID.fullmatch(target):
        raise RewindRefusedError(
            "the target is not a full commit id, forty lower-case hexadecimal "
            "characters, and nothing moved. Print the id with "
            "git rev-parse '<commit>^{commit}'."
        )
    if commit_of(target, root) != target:
        raise RewindRefusedError(
            f"{target} names no commit in this repository, and nothing moved. "
            "Print the id with git rev-parse '<commit>^{commit}'."
        )
    if target == old:
        raise RewindRefusedError(
            f"{target} is the current commit, so there is nothing to rewind, "
            "and nothing moved."
        )
    if (
        is_ancestor_of_head(target, root)
        or commit_of(REWIND_BACKUP_REF, root) == target
    ):
        return
    raise RewindRefusedError(
        f"{target} is neither an ancestor of the current commit {old} nor the "
        f"commit {REWIND_BACKUP_REF} names, and nothing moved. This command "
        "only rewinds; any other move is a plain git command."
    )


def _require_no_unfinished_operation(root: Root) -> None:
    """Refuse while git holds the state of a cherry-pick, revert, merge, rebase or bisect."""
    base = Path() if root is None else Path(root)
    for name, operation in _UNFINISHED_OPERATION_STATE:
        kept = git_path(name, root)
        if kept is not None and (base / kept).exists():
            raise RewindRefusedError(
                f"{operation} is in progress in this repository, and nothing "
                "moved. Finish or abort it, then run the command again."
            )


def _require_clean_tracked_files(root: Root) -> None:
    """Refuse when a tracked file or the index differs from the current commit; untracked content of a submodule does not count."""
    status = _checked(
        "status",
        "--porcelain",
        "--untracked-files=no",
        "--ignore-submodules=untracked",
        root=root,
    )
    if status.strip():
        raise RewindRefusedError(
            "a tracked file or the index differs from the current commit, and "
            "nothing moved. Commit the change or discard it; git status lists it."
        )


def _require_no_published_commit_dropped(target: str, root: Root) -> None:
    """Refuse when a remote-tracking branch reaches a commit the rewind would drop."""
    dropped = _checked("rev-list", "HEAD", f"^{target}", "--", root=root).split()
    unpublished = set(
        _checked(
            "rev-list", "HEAD", f"^{target}", "--not", "--remotes", "--", root=root
        ).split()
    )
    published = [commit for commit in dropped if commit not in unpublished]
    if published:
        raise RewindRefusedError(
            f"a remote-tracking branch holds {published[0]}, which the rewind "
            "would drop, and nothing moved. A published commit is never "
            "rewritten. Rewind no further than the commit git merge-base "
            "'@{upstream}' HEAD prints."
        )


def _takes_no_write(file: Path) -> str | None:
    """Return the file, or the nearest existing folder above it, when it takes no write; None when both do."""
    try:
        folder = next(above for above in file.parents if above.is_dir())
        if not os.access(folder, os.W_OK | os.X_OK):
            return f"the folder {folder}"
        if file.is_file() and not file.is_symlink() and not os.access(file, os.W_OK):
            return f"the file {file}"
    except OSError:
        # Before Python 3.14 a folder that cannot be entered raises here.
        return f"a folder above {file}"
    return None


def _require_writable_paths(target: str, root: Root) -> None:
    """Refuse when a path the rewind writes, or the nearest existing folder above it, takes no write.

    The test asks the system and writes nothing. Git replaces a file through
    its folder, so the folder decides for file permissions. The file is
    asked too, because a sandbox can deny one file by name.
    """
    top = top_level(root)
    for name in changed_paths("HEAD", target, root):
        denied = _takes_no_write(top / name)
        if denied is not None:
            raise RewindRefusedError(
                f"the rewind has to write {name}, but {denied} takes no "
                "write, and nothing moved. Make it writable, or run the "
                "command outside the sandbox that denies it."
            )


def rewind_unpublished_commits(target: str, root: Root = None) -> Rewind:
    """Move the current branch, the index and the working tree back to the target commit; return the branch and the commit it left.

    Every check runs before git is asked to move, and a failed one raises
    RewindRefusedError:

    - A branch is checked out.
    - The target is a full commit id that names a commit, and not the
      current one.
    - The target is an ancestor of the current commit, or the commit
      REWIND_BACKUP_REF names, which is how a rewind is undone.
    - No cherry-pick, revert, merge, rebase or bisect is in progress.
    - The tracked files and the index equal the current commit.
    - No remote-tracking branch reaches a commit the rewind would drop.
    - Every path that differs between the two commits takes a write where
      it exists, and so does the nearest existing folder above it.

    Then one `git checkout --no-overwrite-ignore -B <branch> <target>`
    moves. Git itself refuses that checkout when an untracked or ignored
    file sits where the target holds a path, or a tracked file holds an edit
    the index hides: nothing outside a commit is overwritten, and this
    module predicts none of it.

    The move has landed when HEAD is the same branch at the target. Only
    then is the commit it left recorded under REWIND_BACKUP_REF; where that
    write fails the branch has moved all the same, and the result says so.
    A checkout that did not land raises RewindFailedError with git's words
    and the commit checked out; this module does not judge what git changed
    before it stopped, and moves nothing back. Raise GitError when a read
    fails; nothing has moved then.
    """
    old = head_commit(root)
    ref = _answer("symbolic-ref", "--quiet", "HEAD", root=root)
    if old is None or ref is None or not ref.startswith(_BRANCH_PREFIX):
        raise RewindRefusedError(
            "no branch with a commit is checked out here, and nothing moved. "
            "Check a branch out in the repository, then run the command again."
        )
    branch = ref.removeprefix(_BRANCH_PREFIX)
    _require_rewindable_target(target, old, root)
    _require_no_unfinished_operation(root)
    _require_clean_tracked_files(root)
    _require_no_published_commit_dropped(target, root)
    _require_writable_paths(target, root)
    moved = _run(
        "checkout",
        "--quiet",
        "--no-overwrite-ignore",
        "-B",
        branch,
        target,
        "--",
        root=root,
        errors="replace",
    )
    head = head_commit(root)
    landed = (
        moved.returncode == 0
        and head == target
        and _answer("symbolic-ref", "--quiet", "HEAD", root=root) == ref
    )
    if not landed:
        raise RewindFailedError(moved.stderr, old, head)
    backup = _run("update-ref", REWIND_BACKUP_REF, old, root=root, errors="replace")
    return Rewind(branch=branch, old=old, backed_up=backup.returncode == 0)
