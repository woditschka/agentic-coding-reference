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

Reading, a range of commits:
    range_commits, range_log, range_messages, commits_no_remote_holds,
    tags_in_range, holds_path, reached_by_a_ref, current_branch,
    has_uncommitted_changes, configured_email.

Writing, five operations, and no other operation writes anything:
    tree_of_working_copy stages the working tree into a scratch index and
    writes the blob and tree objects into the repository's object store. The
    repository's index and working tree stay unchanged.
    rehearsed_commits builds the commits a regroup would make and writes
    their blob, tree and commit objects into the object store. No ref, index
    or working file changes, no ref names what it writes, and it starts no
    merge driver and no filter.
    add_gate_checkout and remove_gate_checkout, one operation in two halves,
    check a rehearsed commit out into a new folder and remove that folder.
    The folder is a worktree of the repository at a commit no ref reaches;
    no branch and no ref of the repository changes, and no hook runs. Git
    keeps the folder's own HEAD beside its other worktree records.
    rewind_unpublished_commits moves the current branch, the index and the
    working tree back to an earlier commit, the only operation that moves a
    branch. It refuses before anything moves unless every check of its
    docstring holds, moves with a checkout that overwrites no file outside
    a commit, and records the commit it left under REWIND_BACKUP_REF.
    abandon_rewrite gives up a regroup that stopped after the rewind: it
    ends a cherry-pick in progress, discards what the picks staged, and
    returns the branch to the commit the rewind left. It refuses unless the
    last rewind started a regroup of the branch checked out and that
    regroup is unfinished. Before it discards, it writes the working tree
    as a commit and names it with DISCARDED_REF.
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
# A range line holds a commit and its tree, then the parents.
_COMMIT_AND_TREE = 2
# A logged commit holds an id, an address, a date and a subject.
_LOGGED_FIELDS = 4
# merge-tree answers 1 when the two sides do not merge cleanly.
_NOT_A_CLEAN_MERGE = 1
# A rehearsed commit is read for its tree alone, so its message and its
# identity are fixed: no file and no user setting reaches it.
_REHEARSED_COMMIT = "rehearsed"
_REHEARSAL_IDENTITY = {
    "GIT_AUTHOR_NAME": "rehearsal",
    "GIT_AUTHOR_EMAIL": "rehearsal@invalid",
    "GIT_COMMITTER_NAME": "rehearsal",
    "GIT_COMMITTER_EMAIL": "rehearsal@invalid",
}
# The first git on which every guard of the rehearsal holds: lazy fetch is
# off from 2.45, and merge-tree takes a merge base and an attribute source
# from 2.40 and 2.41.
REHEARSAL_NEEDS_GIT = (2, 45)
# `git version` prints "git version <number>"; the number is the third word.
_VERSION_WORD = 2
_MERGE_DRIVER_KEYS = r"^merge\..*\.driver$"
# git config answers 1 when no key matches.
_NO_SUCH_KEY = 1
# git would read a dash-led revision as an option, and an empty one as HEAD or
# as nothing, depending on the command.
_REFUSED_REVISION = "a revision is empty or begins with a dash, so git was not run"

# Where the rewind records the commit it leaves. One ref, replaced by each run.
REWIND_BACKUP_REF = "refs/prepare-ship/backup"
# Under this prefix, a ref named after a branch holds the commit that branch
# left when a rewind started its regroup.
REGROUP_REF_PREFIX = "refs/prepare-ship/regroup/"
# The commit that holds what the last abandon_rewrite discarded.
DISCARDED_REF = "refs/prepare-ship/discarded"
_DISCARDED_COMMIT = "discarded by abandon_rewrite"
# The scratch index git stages the kept commit in, inside the git folder.
_KEPT_INDEX = "prepare-ship-index"
# The state a cherry-pick keeps, which abandon_rewrite ends itself.
_PICK_STATE = ("CHERRY_PICK_HEAD", "sequencer")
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


class RegroupRefusedError(RuntimeError):
    """A regroup the rehearsal did not build; the message is the reason."""


class Abandoned(NamedTuple):
    """A regroup given up: the branch that moved back, the commit it left, and the commit that keeps what was discarded."""

    branch: str
    old: str
    kept: str


class Rewind(NamedTuple):
    """A finished rewind: the branch that moved, the commit it left, whether REWIND_BACKUP_REF names that commit, and whether the branch's regroup ref is as the call asked."""

    branch: str
    old: str
    backed_up: bool
    marked: bool = True


class CheckoutRefusedError(RuntimeError):
    """A gate checkout that was not made or not removed; the message is the reason."""


class LoggedCommit(NamedTuple):
    """One commit as a log shows it: its id, its author's address, its author date and its subject."""

    commit: str
    email: str
    date: str
    subject: str


class RangeCommit(NamedTuple):
    """One commit of a range: its id, its tree and its parents."""

    commit: str
    tree: str
    parents: tuple[str, ...]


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


def range_commits(base: str, tip: str, root: Root = None) -> list[RangeCommit]:
    """Return the commits reachable from the tip and not from the base, oldest first; raise GitError when git fails or either is empty or dash-led."""
    if _refused(base, tip):
        raise GitError("log", _REFUSED_REVISION)
    log = _checked("log", "--reverse", "--format=%H %T %P", f"{base}..{tip}", root=root)
    return [
        RangeCommit(fields[0], fields[1], tuple(fields[2:]))
        for fields in (line.split() for line in log.splitlines())
        if len(fields) >= _COMMIT_AND_TREE
    ]


def current_branch(root: Root = None) -> str | None:
    """Return the name of the branch checked out; None on a detached HEAD or when git fails."""
    ref = _answer("symbolic-ref", "--quiet", "HEAD", root=root)
    if ref is None or not ref.startswith(_BRANCH_PREFIX):
        return None
    return ref.removeprefix(_BRANCH_PREFIX)


def has_uncommitted_changes(root: Root = None) -> bool:
    """Return whether any file, tracked or not, or the index differs from HEAD; raise GitError when git fails."""
    status = _checked("status", "--porcelain", "--ignore-submodules=none", root=root)
    return bool(status.strip())


def configured_email(root: Root = None) -> str | None:
    """Return the address git's configuration gives the user; None when it gives none."""
    return _answer("config", "user.email", root=root)


def commits_no_remote_holds(base: str, tip: str, root: Root = None) -> list[str]:
    """Return the commits of a range that no remote-tracking branch reaches; raise GitError when git fails or either end is empty or dash-led."""
    if _refused(base, tip):
        raise GitError("rev-list", _REFUSED_REVISION)
    listing = _checked(
        "rev-list", tip, f"^{base}", "--not", "--remotes", "--", root=root
    )
    return listing.split()


def tags_in_range(base: str, tip: str, root: Root = None) -> list[str]:
    """Return the tags that name a commit reachable from the tip and not from the base; raise GitError when git fails or either end is empty or dash-led."""
    if _refused(base, tip):
        raise GitError("tag", _REFUSED_REVISION)
    listing = _checked("tag", "--merged", tip, "--no-merged", base, root=root)
    return listing.split()


def range_log(base: str, tip: str, root: Root = None) -> list[LoggedCommit]:
    """Return each commit of a range with its author's address, author date and subject, oldest first; raise GitError when git fails or either end is empty or dash-led."""
    if _refused(base, tip):
        raise GitError("log", _REFUSED_REVISION)
    log = _checked(
        "log",
        "--reverse",
        "-z",
        "--format=%H%x1f%ae%x1f%aI%x1f%s",
        f"{base}..{tip}",
        root=root,
    )
    rows = (entry.split("\x1f") for entry in log.split("\0") if entry)
    return [LoggedCommit(*row) for row in rows if len(row) == _LOGGED_FIELDS]


def range_messages(base: str, tip: str, root: Root = None) -> str:
    """Return the message of every commit of a range; raise GitError when git fails or either end is empty or dash-led."""
    if _refused(base, tip):
        raise GitError("log", _REFUSED_REVISION)
    return _checked("log", "--format=%B", f"{base}..{tip}", root=root)


def holds_path(revision: str, path: str, root: Root = None) -> bool:
    """Return whether the revision's tree holds the repository-relative path; False when it holds none, git fails, or the revision is empty or dash-led."""
    if _refused(revision) or not path or ":" in revision:
        return False
    return _run("cat-file", "-e", f"{revision}:{path}", root=root).returncode == 0


def reached_by_a_ref(commit: str, root: Root = None) -> bool:
    """Return whether a branch, a tag, any other ref or HEAD reaches the commit; raise GitError when git fails or the commit is empty or dash-led."""
    if _refused(commit):
        raise GitError("for-each-ref", _REFUSED_REVISION)
    named = _checked("for-each-ref", "--count=1", "--contains", commit, root=root)
    return bool(named.strip()) or is_ancestor_of_head(commit, root) is not False


# --- The rehearsal of a regroup: writes objects, moves nothing ---


def _picked_onto(tip: str, commit: str, root: Root) -> str:
    """Return a commit holding the tip's tree with one commit's change applied; raise RegroupRefusedError where it does not apply cleanly."""
    merged = _run(
        f"--attr-source={tip}",
        "-c",
        "merge.renormalize=false",
        "merge-tree",
        "--write-tree",
        "--merge-base",
        f"{commit}^",
        tip,
        commit,
        root=root,
        errors="replace",
    )
    if merged.returncode == _NOT_A_CLEAN_MERGE:
        raise RegroupRefusedError(
            f"{commit} does not apply cleanly in the order the plan gives it"
        )
    tree = merged.stdout.split()[0] if merged.stdout.split() else ""
    if merged.returncode != 0 or not _FULL_COMMIT_ID.fullmatch(tree):
        raise GitError("merge-tree", merged.stderr)
    return _rehearsed_commit(tree, tip, root)


def _rehearsed_commit(tree: str, parent: str, root: Root) -> str:
    """Write a commit of the tree on the parent, under a fixed message and a fixed identity, and return its id."""
    return _checked(
        "commit-tree",
        tree,
        "-p",
        parent,
        "-m",
        _REHEARSED_COMMIT,
        root=root,
        extra_env=_REHEARSAL_IDENTITY,
    ).strip()


def _require_a_git_that_rehearses(root: Root) -> None:
    """Refuse a git older than the rehearsal needs, and a repository whose configuration names a merge driver."""
    words = _checked("version", root=root).split()
    numbers = words[2].split(".")[:2] if len(words) > _VERSION_WORD else []
    if len(numbers) != len(REHEARSAL_NEEDS_GIT) or not all(
        number.isdigit() for number in numbers
    ):
        raise GitError("version", "git names no version")
    if (int(numbers[0]), int(numbers[1])) < REHEARSAL_NEEDS_GIT:
        raise RegroupRefusedError(
            "the rehearsal needs git "
            f"{REHEARSAL_NEEDS_GIT[0]}.{REHEARSAL_NEEDS_GIT[1]} or later"
        )
    drivers = _run("config", "--get-regexp", _MERGE_DRIVER_KEYS, root=root)
    if drivers.returncode == 0 and drivers.stdout.strip():
        raise RegroupRefusedError(
            "git's configuration names a merge driver, a program the rehearsal "
            "does not start"
        )
    if drivers.returncode not in (0, _NO_SUCH_KEY):
        raise GitError("config", drivers.stderr)


def _require_a_plan(base: str, groups: Sequence[Sequence[str]], root: Root) -> None:
    """Refuse a plan with no group, an empty group, or a commit that is no full id of this repository."""
    if not groups or not all(groups):
        raise RegroupRefusedError("the plan names no group, or an empty one")
    for commit in (base, *(commit for group in groups for commit in group)):
        if not _FULL_COMMIT_ID.fullmatch(commit) or commit_of(commit, root) != commit:
            raise RegroupRefusedError(
                "the plan names a commit that is no full commit id of this repository"
            )


def rehearsed_commits(
    base: str, groups: Sequence[Sequence[str]], root: Root = None
) -> list[str]:
    """Build one commit a group on top of the base, and return their ids in order.

    Each group's commit holds the tree its picks leave, in the order given.
    A pick is a three-way merge of the commit against its own parent, as
    cherry-pick makes it, computed without an index or a working tree. It
    reads the attributes of the tree it picks onto, never a working file.

    Blob, tree and commit objects are written, and nothing else: no ref,
    index or working file changes, and no ref names the objects, so git
    removes them in time. The commits carry a fixed message and a fixed
    identity; only their trees are of use.

    No program starts. A repository whose configuration names a merge
    driver is refused before any object is written, and content is merged
    as stored, with no clean or smudge filter.

    Raise RegroupRefusedError, with nothing written, on a git older than
    REHEARSAL_NEEDS_GIT, a configured merge driver or a malformed plan.
    Raise it as well when a pick does not apply cleanly, or when a group's
    picks leave the tree of its parent, which `git commit` refuses as
    empty. Raise GitError when git fails.
    """
    _require_a_git_that_rehearses(root)
    _require_a_plan(base, groups, root)
    built: list[str] = []
    parent = base
    for group in groups:
        tip = parent
        for commit in group:
            tip = _picked_onto(tip, commit, root)
        tree = tree_of(tip, root)
        if tree is None:
            raise GitError("rev-parse", "a rehearsed pick has no tree")
        if tree == tree_of(parent, root):
            raise RegroupRefusedError(
                f"the group that ends with {group[-1]} leaves no change, and "
                "git commits no empty group"
            )
        parent = _rehearsed_commit(tree, parent, root)
        built.append(parent)
    return built


# --- The checkout a gate runs in: one folder made, and the same folder removed ---


def _gate_commit(commit: str, root: Root) -> None:
    """Refuse a commit that is no full id of this repository, or that a ref or HEAD reaches."""
    if not _FULL_COMMIT_ID.fullmatch(commit) or commit_of(commit, root) != commit:
        raise CheckoutRefusedError(
            "the commit is no full commit id of this repository, and nothing was written"
        )
    if reached_by_a_ref(commit, root) or not is_rehearsed(commit, root):
        raise CheckoutRefusedError(
            "the commit is not one the rehearsal built that no ref reaches, "
            "and nothing was written"
        )


def is_rehearsed(commit: str, root: Root = None) -> bool:
    """Return whether the commit carries the identity and the message the rehearsal gives its commits."""
    stamp = _answer(
        "log",
        "-1",
        "--encoding=UTF-8",
        "--format=%ae%x1f%ce%x1f%B",
        commit,
        "--",
        root=root,
    )
    address = _REHEARSAL_IDENTITY["GIT_AUTHOR_EMAIL"]
    return stamp == f"{address}\x1f{address}\x1f{_REHEARSED_COMMIT}"


def add_gate_checkout(commit: str, folder: Path, root: Root = None) -> Path:
    """Check a rehearsed commit out into a new folder, detached, and return the folder.

    Refused, with nothing written, unless the commit is a full id that
    carries the rehearsal's identity and message and that no ref and no
    HEAD of this worktree reaches, the folder does not exist, and the
    folder above it does. Git writes the commit's files there and registers the folder
    as a worktree of the repository; no branch and no ref of the repository
    changes. No hook runs. Git runs the smudge filter, or the process
    filter, the repository's configuration names for a path it writes.
    Raise CheckoutRefusedError on a refusal, GitError when git fails.
    """
    _gate_commit(commit, root)
    target = Path(folder).absolute()
    if target.exists() or target.is_symlink() or not target.parent.is_dir():
        raise CheckoutRefusedError(
            "the folder exists already, or the folder above it does not, "
            "and nothing was written"
        )
    store = _checked(
        "rev-parse", "--path-format=absolute", "--git-common-dir", root=root
    ).strip()
    if target.resolve().is_relative_to(Path(store).resolve()):
        raise CheckoutRefusedError(
            "the folder lies in the repository's own git folder, and nothing "
            "was written"
        )
    _checked("worktree", "add", "--quiet", "--detach", str(target), commit, root=root)
    return target


def _linked_worktrees(root: Root) -> dict[Path, str | None]:
    """Return each worktree git lists after the first, by its folder: the commit of a detached one, None for one on a branch."""
    listing = _checked("worktree", "list", "--porcelain", "-z", root=root)
    found: dict[Path, str | None] = {}
    for entry in listing.split("\0\0")[1:]:
        fields = dict(line.partition(" ")[::2] for line in entry.split("\0") if line)
        if "worktree" in fields:
            detached = "detached" in fields
            found[Path(fields["worktree"]).resolve()] = (
                fields.get("HEAD", "") if detached else None
            )
    return found


def _require_nothing_else_in(target: Path, others: Sequence[Path], root: Root) -> None:
    """Refuse a folder that holds the working directory or another worktree."""
    here = (Path() if root is None else Path(root)).resolve()
    if here.is_relative_to(target):
        raise CheckoutRefusedError(
            "the command runs inside the folder, and nothing was removed. Run "
            "it from the project's own checkout."
        )
    if any(other != target and other.is_relative_to(target) for other in others):
        raise CheckoutRefusedError(
            "the folder holds another worktree, and nothing was removed"
        )


def remove_gate_checkout(folder: Path, root: Root = None) -> None:
    """Remove a folder add_gate_checkout made, with every file the gate left in it.

    Refused, with nothing removed, unless git lists the folder as a detached
    worktree of the repository, other than its first, at a commit that
    carries the rehearsal's identity and message and that no ref reaches. A
    folder git does not list, a worktree on a branch, a worktree at a commit
    of the history, and a worktree at a commit made by hand or by the gate
    are never removed; nor is a folder that holds the working directory or
    another worktree. The identity is a mark any commit can carry, so the
    command recognises a gate checkout and proves none. Raise
    CheckoutRefusedError on a refusal, GitError when git fails.
    """
    target = Path(folder).resolve()
    listed = _linked_worktrees(root)
    commit = listed.get(target)
    if commit is None:
        raise CheckoutRefusedError(
            "git lists no detached worktree at the folder, and nothing was removed"
        )
    _require_nothing_else_in(target, list(listed), root)
    if (
        not _FULL_COMMIT_ID.fullmatch(commit)
        or reached_by_a_ref(commit, root)
        or not is_rehearsed(commit, root)
    ):
        raise CheckoutRefusedError(
            "the folder holds no commit the rehearsal built that no ref "
            "reaches, so it is no gate checkout, and nothing was removed"
        )
    _checked("worktree", "remove", "--force", str(target), root=root)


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


# --- The scratch tree and the rewind; the rehearsal and the gate checkout stand above ---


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


def _require_no_unfinished_operation(root: Root, besides: tuple[str, ...] = ()) -> None:
    """Refuse while git holds the state of a cherry-pick, revert, merge, rebase or bisect, the named state files aside."""
    base = Path() if root is None else Path(root)
    for name, operation in _UNFINISHED_OPERATION_STATE:
        kept = None if name in besides else git_path(name, root)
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


def rewind_unpublished_commits(
    target: str, root: Root = None, *, starts_regroup: bool = False
) -> Rewind:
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
    A rewind that starts a regroup records the same commit under the
    branch's name below REGROUP_REF_PREFIX, which abandon_rewrite asks for;
    any other rewind of the branch removes that ref.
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
    mark = REGROUP_REF_PREFIX + branch
    wanted = old if starts_regroup and backup.returncode == 0 else None
    _run(
        *("update-ref", mark, wanted) if wanted else ("update-ref", "-d", mark),
        root=root,
        errors="replace",
    )
    return Rewind(
        branch=branch,
        old=old,
        backed_up=backup.returncode == 0,
        marked=commit_of(mark, root) == wanted,
    )


def _stop_a_pick(root: Root) -> None:
    """End a cherry-pick git holds the state of: abort it, and where git cannot, forget its state."""
    base = Path() if root is None else Path(root)

    def held() -> bool:
        kept = (git_path(name, root) for name in _PICK_STATE)
        return any(path is not None and (base / path).exists() for path in kept)

    if held():
        _run("cherry-pick", "--abort", root=root, errors="replace")
    if held():
        _run("cherry-pick", "--quit", root=root, errors="replace")


def _rewrite_under_way(root: Root) -> str:
    """Return the commit the regroup of the branch checked out started from; refuse unless that regroup is unfinished."""
    backup = commit_of(REWIND_BACKUP_REF, root)
    ref = _answer("symbolic-ref", "--quiet", "HEAD", root=root)
    branch = (ref or "").removeprefix(_BRANCH_PREFIX)
    if backup is None or not branch or branch == ref:
        raise RewindRefusedError(
            "no branch is checked out, or no rewind left a commit: no rewrite "
            "is under way, and nothing changed"
        )
    if commit_of(REGROUP_REF_PREFIX + branch, root) != backup:
        raise RewindRefusedError(
            "the last rewind started no regroup of the branch checked out "
            "here: no rewrite is under way, and nothing changed"
        )
    base = merge_base("HEAD", backup, root)
    if base is None or is_ancestor_of_head(backup, root) is not False:
        raise RewindRefusedError(
            "the branch holds the commit the last rewind left: no rewrite is "
            "under way, and nothing changed"
        )
    folded = tree_of(backup, root)
    if any(commit.tree == folded for commit in range_commits(base, "HEAD", root)):
        raise RewindRefusedError(
            "a commit of the branch holds the tree the rewind left, so the "
            "regroup is complete, and nothing changed. The undo line the rewind "
            "printed returns the branch."
        )
    return backup


def _require_nothing_in_the_way(root: Root) -> None:
    """Refuse where a file lies at a path the current commit holds and the index lacks, since the discard would overwrite it."""
    base = Path() if root is None else Path(root)
    top = base / (_answer("rev-parse", "--show-cdup", root=root) or "")
    gone = _checked(
        *("diff", "--cached", "--name-only", "-z", "--no-renames"),
        *("--diff-filter=D", "HEAD", "--"),
        root=root,
    )
    for path in filter(None, gone.split("\0")):
        if os.path.lexists(top / path):
            raise RewindRefusedError(
                "a file no commit holds lies where the current commit holds "
                f"one, at {path!r}, and nothing changed. Move it, then run the "
                "command again."
            )


def _tree_of_tracked_files(root: Root) -> str:
    """Stage the working version of every file the index or the current commit names into a scratch index and return its tree."""
    base = Path() if root is None else Path(root)
    top = base / (_answer("rev-parse", "--show-cdup", root=root) or "")
    held = (base / (git_path(_KEPT_INDEX, root) or _KEPT_INDEX)).resolve()
    scratch = {"GIT_INDEX_FILE": str(held), "GIT_LITERAL_PATHSPECS": "1"}
    _checked("read-tree", "HEAD", root=root, extra_env=scratch)
    _checked("add", "-u", "--", str(top), root=root, extra_env=scratch)
    committed = set(
        _checked("ls-tree", "-r", "--name-only", "-z", "HEAD", root=root).split("\0")
    )
    staged = [
        name
        for name in _checked("ls-files", "-z", root=root).split("\0")
        if name and name not in committed and (top / name).is_file()
    ]
    if staged:
        added = _run(
            *("add", "-f", "--pathspec-from-file=-", "--pathspec-file-nul"),
            root=top,
            extra_env=scratch,
            stdin="\0".join(staged) + "\0",
            errors="replace",
        )
        if added.returncode != 0:
            raise GitError("add", added.stderr)
    return _checked("write-tree", root=root, extra_env=scratch).strip()


def _kept_before_the_discard(root: Root) -> str:
    """Record the working version of every tracked file as a commit under DISCARDED_REF and return its id; refuse where that fails."""
    earlier = commit_of(DISCARDED_REF, root)
    try:
        tree = _tree_of_tracked_files(root)
        parents = [
            name for commit in ("HEAD", earlier) if commit for name in ("-p", commit)
        ]
        kept = _checked(
            *("commit-tree", tree, *parents, "-m", _DISCARDED_COMMIT),
            root=root,
            extra_env=_REHEARSAL_IDENTITY,
        ).strip()
        _checked("update-ref", DISCARDED_REF, kept, root=root)
    except (GitError, OSError) as failure:
        raise RewindRefusedError(
            "the tracked files could not be kept as a commit, so nothing was "
            "discarded and nothing moved"
        ) from failure
    return kept


def _moved_back(backup: str, kept: str, root: Root) -> Rewind:
    """Move the branch to the backup; a refusal or failure names the kept commit, since the discard has happened."""
    try:
        return rewind_unpublished_commits(backup, root)
    except RewindError as failure:
        raise RewindRefusedError(
            f"the discard has happened, and the commit {kept} keeps what it "
            f"took; the branch has not moved back: {failure}"
        ) from failure


def abandon_rewrite(root: Root = None) -> Abandoned:
    """Give up a regroup that stopped after the rewind, and return the branch to the commit the rewind left.

    Refused, with nothing changed, unless all of these hold:

    - REWIND_BACKUP_REF names a commit, and the ref of the branch checked
      out below REGROUP_REF_PREFIX names the same one: the last rewind
      started a regroup of this branch.
    - The branch does not hold that commit, and no commit it gained since
      holds its tree: the regroup is unfinished.
    - Git holds no merge, revert, rebase or bisect in progress.
    - No remote-tracking branch reaches a commit the move would drop, and
      every path the move writes takes a write.
    - No file lies at a path the current commit holds and the index lacks:
      the discard would overwrite it.
    - The working version of every file the index or the current commit
      names is written as a commit, and DISCARDED_REF names it. Git stages
      it in a scratch index of its own inside the git folder; the real
      index is not written. Its parents are the current
      commit and the commit DISCARDED_REF named before, so the commits the
      stopped rewrite made and every earlier kept commit stay reachable.

    Then a cherry-pick in progress is ended, and the index and the tracked
    files are set to the current commit. That discards what the stopped
    picks staged or left in conflict, and any other change to a tracked
    file or the index. The kept commit holds the working version of those
    files. It does not hold a staged version that differs from the working
    file, the content of a submodule, or a path marked skip-worktree. No
    untracked file is written, removed or kept. The branch then moves to
    the backup through rewind_unpublished_commits, and the backup ref and
    the branch's regroup ref are removed, so a second call is refused.
    Where that move is refused or fails, as on an untracked file in its
    way or a changed submodule, the discard has happened; the error names
    the kept commit, and the call can be repeated once the cause is gone.
    A regroup finished by hand with another last tree reads as unfinished:
    the command runs there, and the kept commit holds the branch's commits
    and its tracked-file changes. Git runs the clean filter for each file
    it keeps and the smudge or process filter for each path it writes. Raise RewindRefusedError on
    a refusal, RewindFailedError when git did not make the move, GitError
    when git fails.
    """
    backup = _rewrite_under_way(root)
    _require_no_unfinished_operation(root, besides=_PICK_STATE)
    _require_no_published_commit_dropped(backup, root)
    _require_writable_paths(backup, root)
    _require_nothing_in_the_way(root)
    kept = _kept_before_the_discard(root)
    _stop_a_pick(root)
    _checked("read-tree", "--reset", "-u", "HEAD", root=root)
    done = _moved_back(backup, kept, root)
    for ref in (REWIND_BACKUP_REF, REGROUP_REF_PREFIX + done.branch):
        _run("update-ref", "-d", ref, root=root, errors="replace")
    return Abandoned(branch=done.branch, old=done.old, kept=kept)
