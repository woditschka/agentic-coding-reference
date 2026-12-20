#!/usr/bin/env python3
"""Check a rehearsed regroup against the range it replaces, and name the trees no gate has seen.

  python3 scripts/agent-team/check_regroup.py --base <commit> --folded <commit>
      --rehearsed <commit> --plan <file> [--gated-by <commit>]

The range is the commits after --base up to --folded. The rehearsal is the
commits after --base up to --rehearsed, one a group. The plan file holds one
line a group: the full ids of the range commits the group picks, in pick
order, separated by spaces. The command reads and writes nothing else.

It passes when the rehearsal is a line of commits from the base, the plan
picks every range commit once, the plan has one line a rehearsed commit, and
the last rehearsed tree is the tree of --folded. It then prints one line a
group: `kept` where a range commit already had that tree, `new` where none
had. A `new` tree is one the project's gate has not run on.

With --gated-by, --rehearsed names the rewritten commits and --gated-by the
rehearsal they follow. The check then also fails unless each rewritten commit
holds the tree of the rehearsed commit at its place, every requirement id the
range's messages named is in the rewritten ones, and no file differs from the
rewritten commit.

Exit 0 when the rehearsal passes, 1 when a check fails, 2 on a usage error.
The composition root over the git module; stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "check_regroup.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import argparse
import re
from collections import Counter
from pathlib import Path
from typing import NamedTuple

# Bytecode beside the engines is an entry the plugin's checksum list does not
# name, and a stale file can load in place of its source. The assignment sits
# in a block, which keeps the imports below it lint-clean.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True

# The git module resolves through this script's own directory, which python
# puts on sys.path only when the script runs as a script; a loader by path
# from another working directory needs the entry added.
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

from gitcall import (
    GitError,
    RangeCommit,
    has_uncommitted_changes,
    head_commit,
    is_rehearsed,
    range_commits,
    range_messages,
)

NAME = "check_regroup.py"
_REQUIREMENT_ID = re.compile(r"REQ-[A-Z]+-[0-9]+", re.IGNORECASE)
FULL_COMMIT_ID = re.compile(r"[0-9a-f]{40}")
# A plan is a few lines of commit ids: a larger file is not one.
MAX_PLAN_BYTES = 1 << 20
KEPT, NEW = "kept", "new"


class Regroup(NamedTuple):
    """The commits a check compares, the plan's groups, and the rehearsal a rewrite is held to."""

    base: str
    folded: str
    rehearsed: str
    groups: list[list[str]]
    gated_by: str | None = None


class CheckError(ValueError):
    """Raised when a rehearsal does not reproduce its range."""


def plan_groups(text: str) -> list[list[str]]:
    """Return the groups a plan file names, one a line; raise CheckError on a word that is no full commit id."""
    groups = [line.split() for line in text.splitlines() if line.strip()]
    if any(not FULL_COMMIT_ID.fullmatch(word) for group in groups for word in group):
        raise CheckError("the plan holds a word that is no full commit id")
    return groups


def _require_a_line_from(base: str, commits: list[RangeCommit], name: str) -> None:
    """Raise CheckError unless the commits are one line of single-parent commits from the base."""
    parent = base
    for commit in commits:
        if commit.parents != (parent,):
            raise CheckError(
                f"{name} is no line of commits from the base: {commit.commit} "
                "has another parent, or more than one"
            )
        parent = commit.commit


def _require_every_commit_once(
    groups: list[list[str]], range_: list[RangeCommit]
) -> None:
    """Raise CheckError unless the plan picks each range commit once and nothing else."""
    picked = Counter(commit for group in groups for commit in group)
    wanted = {commit.commit for commit in range_}
    twice = sorted(commit for commit, times in picked.items() if times > 1)
    missing = sorted(wanted - set(picked))
    foreign = sorted(set(picked) - wanted)
    for problem, commits in (
        ("picks a commit twice", twice),
        ("leaves a range commit out", missing),
        ("picks a commit outside the range", foreign),
    ):
        if commits:
            raise CheckError(f"the plan {problem}: {commits[0]}")


def planned_range(regroup: Regroup) -> list[RangeCommit]:
    """Return the range's commits; raise CheckError unless they are one line from the base and the plan picks each once."""
    range_ = range_commits(regroup.base, regroup.folded)
    if not range_:
        raise CheckError("the range holds no commit after the base")
    _require_a_line_from(regroup.base, range_, "the range")
    _require_every_commit_once(regroup.groups, range_)
    return range_


def _line_of_groups(regroup: Regroup, tip: str, name: str) -> list[RangeCommit]:
    """Return the commits from the base to a tip; raise CheckError unless they are one line with one commit a group."""
    commits = range_commits(regroup.base, tip)
    _require_a_line_from(regroup.base, commits, name)
    if len(regroup.groups) != len(commits):
        raise CheckError(
            f"the plan names {len(regroup.groups)} group(s) and {name} "
            f"holds {len(commits)} commit(s)"
        )
    return commits


def new_trees(regroup: Regroup) -> list[tuple[RangeCommit, str]]:
    """Return each rehearsed commit with `kept` or `new`; raise CheckError when the rehearsal does not reproduce the range."""
    range_ = planned_range(regroup)
    rehearsal = _line_of_groups(regroup, regroup.rehearsed, "the rehearsal")
    if rehearsal[-1].tree != range_[-1].tree:
        raise CheckError(
            "the last rehearsed tree is not the tree of the folded commit: "
            "the rehearsal lost or added a change"
        )
    if regroup.gated_by is not None:
        _require_the_trees_of(regroup, rehearsal)
    seen = {commit.tree for commit in range_}
    return [(commit, KEPT if commit.tree in seen else NEW) for commit in rehearsal]


def _require_the_trees_of(regroup: Regroup, rewritten: list[RangeCommit]) -> None:
    """Raise CheckError unless each rewritten commit holds the tree of the gated rehearsal's commit at its place."""
    if head_commit() != regroup.rehearsed:
        raise CheckError("--rehearsed is not the commit checked out")
    if regroup.gated_by in (None, regroup.rehearsed):
        raise CheckError("--gated-by names the rewrite itself, not its rehearsal")
    gated = _line_of_groups(regroup, regroup.gated_by, "the gated rehearsal")
    if not all(is_rehearsed(then.commit) for then in gated):
        raise CheckError("--gated-by names a commit the rehearsal did not build")
    for number, (now, then) in enumerate(zip(rewritten, gated, strict=True), start=1):
        if now.tree != then.tree:
            raise CheckError(
                f"group {number} holds another tree than the rehearsal built: "
                "the picks differ from the plan, or a commit hook changed a file"
            )
    before = requirement_ids(range_messages(regroup.base, regroup.folded))
    lost = sorted(
        before - requirement_ids(range_messages(regroup.base, regroup.rehearsed))
    )
    if lost:
        raise CheckError(
            f"the rewritten messages name no {lost[0]}, which the range named"
        )
    if has_uncommitted_changes():
        raise CheckError("a file or the index differs from the rewritten commit")


def requirement_ids(text: str) -> set[str]:
    """Return the requirement ids a text names, in upper case."""
    return {found.upper() for found in _REQUIREMENT_ID.findall(text)}


def report(groups: list[tuple[RangeCommit, str]]) -> int:
    """Print each group's commit and tree as kept or new, and return how many are new."""
    for number, (commit, state) in enumerate(groups, start=1):
        print(f"group {number} {commit.commit} tree {commit.tree} {state}")
    return sum(state == NEW for _, state in groups)


def plan_text(path: str) -> str:
    """Return the text of a plan file; raise CheckError when it is no small regular file of text."""
    file = Path(path)
    try:
        plain = file.is_file() and not file.is_symlink()
        if not plain or file.stat().st_size > MAX_PLAN_BYTES:
            raise CheckError("the plan is no regular file, or is larger than a plan")
        return file.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as failure:
        raise CheckError("the plan file could not be read as text") from failure


def _regroup(arguments: argparse.Namespace) -> Regroup:
    """Return the regroup the arguments name; raise CheckError on a value that is no full commit id."""
    named = [arguments.base, arguments.folded, arguments.rehearsed, arguments.gated_by]
    if any(
        commit is not None and not FULL_COMMIT_ID.fullmatch(commit) for commit in named
    ):
        raise CheckError("every commit option takes a full commit id")
    return Regroup(
        arguments.base,
        arguments.folded,
        arguments.rehearsed,
        plan_groups(plan_text(arguments.plan)),
        arguments.gated_by,
    )


def main(argv: list[str] | None = None) -> int:
    """Check one rehearsal and print each group's tree as kept or new."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    for flag, text in (
        ("--base", "the commit the range and the rehearsal start after"),
        ("--folded", "the last commit of the range"),
        ("--rehearsed", "the last commit of the rehearsal"),
        ("--plan", "the file naming each group's commits, one line a group"),
    ):
        parser.add_argument(flag, required=True, help=text)
    parser.add_argument(
        "--gated-by", help="the last commit of a rehearsal whose trees were gated"
    )
    arguments = parser.parse_args(argv)
    try:
        groups = new_trees(_regroup(arguments))
    except CheckError as refusal:
        print(f"{NAME}: {refusal}", file=sys.stderr)
        return 1
    except (GitError, OSError):
        print(f"{NAME}: a git command failed; no check was made", file=sys.stderr)
        return 1
    new_count = report(groups)
    if arguments.gated_by is not None:
        print(f"{NAME}: the {len(groups)} rewritten commit(s) hold the rehearsed trees")
        return 0
    print(
        f"{NAME}: the rehearsal reproduces the range in {len(groups)} group(s); "
        f"{new_count} tree(s) are new and take a gate run"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
