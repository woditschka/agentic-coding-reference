#!/usr/bin/env python3
"""Print the range a feature has not published, or the reason it cannot be regrouped.

  python3 scripts/agent-team/unpublished_range.py [--published <ref>]
      [--adr-dir <folder>] [--docs <path>]...

The published ref is the remote's default branch, `origin/HEAD` unless named.
The command prints, one fact a line:

  head <commit>              the commit checked out
  published <commit>         the merge base with the published ref: the fold boundary
  unpushed <commit>          the merge base with the upstream, else the fold boundary:
                             the regroup boundary
  fold <n>                   commits after the fold boundary
  regroup <n>                commits after the regroup boundary
  commit <id> <date> <subject>   each commit after the fold boundary, oldest first
  adr <path> draft|published     each ADR file the fold range touched

With --docs, once for each current-state doc or folder, two searches follow:

  transitional <path>: <line>        a line the fold range added there, outside
                                     the ADR folder, that words a change of state
  names-commit <path>:<n>: <line>    a line there that holds the first seven
                                     characters of a regroup-range commit id

Exit 0 when the range can be folded and regrouped. Exit 1 with one reason when
a precondition fails: the command runs below the top folder, a file differs
from HEAD, no branch is checked out, the
published ref names no commit, nothing is unpublished, or the regroup range
holds a merge, a commit a remote holds, a tag, or a commit of another author.
Exit 2 on a usage error. It reads git and changes nothing. The composition
root over the git module's range readers; stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "unpublished_range.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import argparse
import re
from pathlib import Path
from typing import NamedTuple

# Bytecode beside the engines is an entry the plugin's checksum list does not
# name, and a stale file can load in place of its source. The assignment sits
# in a block, which keeps the imports below it lint-clean.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True

# The module resolves through this script's own directory, which python puts
# on sys.path only when the script runs as a script; a loader by path from
# another working directory needs the entry added.
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

import gitcall
from gitcall import GitError

NAME = "unpublished_range.py"
PUBLISHED_REF = "origin/HEAD"
UPSTREAM = "@{upstream}"
ADR_FOLDER = "docs/adr"
ADR_INDEX = "README.md"
# A ref name the command passes to git: no option, no range, no object path.
_REF_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
# A subject is the range's own text, so it is shown as one line without the
# characters that drive a terminal: control, zero-width and direction ones.
_UNPRINTABLE = re.compile(
    r"[\x00-\x1f\x7f-\x9f\u061c\u200b\u200e\u200f\u2028-\u202e\u2066-\u2069\ufeff]"
)


# The words that mark a sentence as the history of a change, not its state.
_TRANSITION = re.compile(
    r"no longer|formerly|previously|used to|since 20|amendment", re.IGNORECASE
)
SHORT_ID = 7
# A doc is text of a few hundred lines: a larger file is not searched.
MAX_DOC_BYTES = 4 << 20


class RangeRefusedError(ValueError):
    """Raised when a precondition of the fold or the regroup does not hold."""


class Boundaries(NamedTuple):
    """The commit checked out, the fold boundary and the regroup boundary."""

    head: str
    published: str
    unpushed: str


def boundaries(published_ref: str) -> Boundaries:
    """Return the three commits the skill works between; raise RangeRefusedError where the tree, the branch or the published ref does not allow a fold."""
    if gitcall.path_prefix() != "":
        raise RangeRefusedError("run the command from the repository's top folder")
    if gitcall.has_uncommitted_changes():
        raise RangeRefusedError(
            "a file or the index differs from HEAD; commit it first"
        )
    head = gitcall.head_commit()
    if head is None or gitcall.current_branch() is None:
        raise RangeRefusedError("no branch with a commit is checked out")
    if not _REF_NAME.fullmatch(published_ref) or ".." in published_ref:
        raise RangeRefusedError("the published ref is no plain ref name")
    if gitcall.commit_of(published_ref) is None:
        raise RangeRefusedError(
            "the published ref names no commit; `git remote set-head origin -a` "
            "sets origin/HEAD"
        )
    published = gitcall.merge_base(published_ref, "HEAD")
    if published is None:
        raise RangeRefusedError("the branch shares no commit with the published ref")
    if published == head:
        raise RangeRefusedError("the branch is published; there is nothing to fold")
    unpushed = gitcall.merge_base(UPSTREAM, "HEAD") or published
    return Boundaries(head, published, unpushed)


def require_regroupable(found: Boundaries) -> None:
    """Raise RangeRefusedError when the regroup range holds a merge, a pushed commit, a tag or another author's commit."""
    commits = gitcall.range_commits(found.unpushed, found.head)
    if any(len(commit.parents) != 1 for commit in commits):
        raise RangeRefusedError("the regroup range holds a merge")
    if len(gitcall.commits_no_remote_holds(found.unpushed, found.head)) != len(commits):
        raise RangeRefusedError("a remote holds a commit of the regroup range")
    if gitcall.tags_in_range(found.unpushed, found.head):
        raise RangeRefusedError(
            "a tag names a commit of the regroup range, and would keep naming it"
        )
    own = gitcall.configured_email()
    authors = {commit.email for commit in gitcall.range_log(found.unpushed, found.head)}
    if authors - {own}:
        raise RangeRefusedError(
            "the regroup range holds a commit of another author than "
            "user.email, or user.email is not set"
        )


def touched_adrs(found: Boundaries, folder: str) -> list[str]:
    """Return the ADR files the fold range changed, the index left out."""
    prefix = folder.strip("/") + "/"
    return sorted(
        path
        for path in gitcall.changed_paths(found.published, found.head)
        if path.startswith(prefix)
        and path.endswith(".md")
        and "/" not in path.removeprefix(prefix)
        and path != prefix + ADR_INDEX
    )


def report(found: Boundaries, published_ref: str, folder: str) -> None:
    """Print the boundaries, the counts, each commit and each touched ADR."""
    fold = gitcall.range_log(found.published, found.head)
    regroup = gitcall.range_commits(found.unpushed, found.head)
    print(f"head {found.head}")
    print(f"published {found.published}")
    print(f"unpushed {found.unpushed}")
    print(f"fold {len(fold)}")
    print(f"regroup {len(regroup)}")
    for commit in fold:
        print(f"commit {commit.commit} {commit.date} {_shown(commit.subject)}")
    for path in touched_adrs(found, folder):
        state = "published" if gitcall.holds_path(published_ref, path) else "draft"
        print(f"adr {_shown(path)} {state}")


def _shown(text: str) -> str:
    """Return range text as one line without the characters that drive a terminal."""
    return _UNPRINTABLE.sub("", " ".join(text.split()))


def transitional_lines(found: Boundaries, docs: list[str], folder: str) -> list[str]:
    """Return each line the fold range added to the docs, outside the ADR folder, that words a change of state."""
    span = gitcall.Comparison(
        found.published, found.head, [*docs, f":(exclude){folder.strip('/')}"]
    )
    path, lines, after_old_name = "", [], False
    for line in gitcall.patch(span, prefix="", zero_context=True).splitlines():
        # A file's new name follows its old one; an added line that happens
        # to begin with "++ " follows a hunk or another added line.
        if after_old_name and line.startswith("+++ b/"):
            path = line[len("+++ b/") :]
        elif line.startswith("+") and _TRANSITION.search(line):
            lines.append(f"transitional {_shown(path)}: {_shown(line[1:])}")
        after_old_name = line.startswith("--- ")
    return lines


def lines_naming_a_commit(found: Boundaries, docs: list[str]) -> list[str]:
    """Return each line of the tracked docs that holds the short id of a regroup-range commit."""
    ids = [
        commit.commit[:SHORT_ID]
        for commit in gitcall.range_commits(found.unpushed, found.head)
    ]
    lines = []
    for name in gitcall.tracked_files(docs, None) or []:
        file = Path(name)
        try:
            if file.is_symlink() or file.stat().st_size > MAX_DOC_BYTES:
                continue
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if any(short in line for short in ids):
                lines.append(f"names-commit {_shown(name)}:{number}: {_shown(line)}")
    return lines


def searches(found: Boundaries, docs: list[str], folder: str) -> list[str]:
    """Return the lines both searches find in the docs; raise RangeRefusedError on a doc path that is empty, an option or pathspec magic."""
    if any(doc.startswith((":", "-")) or not doc for doc in docs):
        raise RangeRefusedError("--docs takes a plain path, with no magic")
    if not docs:
        return []
    return [
        *transitional_lines(found, docs, folder),
        *lines_naming_a_commit(found, docs),
    ]


def main(argv: list[str] | None = None) -> int:
    """Check the preconditions and print the range."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument(
        "--published", default=PUBLISHED_REF, help="the remote's default branch"
    )
    parser.add_argument("--adr-dir", default=ADR_FOLDER, help="the folder of the ADRs")
    parser.add_argument(
        "--docs",
        action="append",
        default=[],
        help="a current-state doc or folder to search; may repeat",
    )
    arguments = parser.parse_args(argv)
    try:
        found = boundaries(arguments.published)
        require_regroupable(found)
        report(found, arguments.published, arguments.adr_dir)
        for line in searches(found, arguments.docs, arguments.adr_dir):
            print(line)
    except RangeRefusedError as refusal:
        print(f"{NAME}: {refusal}", file=sys.stderr)
        return 1
    except (GitError, OSError):
        print(
            f"{NAME}: a git command failed; nothing was read to the end",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
