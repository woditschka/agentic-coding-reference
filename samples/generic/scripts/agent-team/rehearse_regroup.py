#!/usr/bin/env python3
"""Build the commits a regroup would make, without moving anything, and name the trees no gate has seen.

  python3 scripts/agent-team/rehearse_regroup.py --base <commit> --folded <commit>
      --plan <file> --messages <folder>

The plan file holds one line a group: the full ids of the range commits the
group picks, in pick order, separated by spaces. The messages folder holds
`group-<n>.msg` for each line, counted from 1. The command builds one commit
a group on top of --base, from git objects alone: no branch, index or
working file changes, no ref names the commits it builds, and no program
but git starts. The message files are read here and checked for text; git
is not given them.

It then checks the result as check_regroup.py does and prints one line a
group, `kept` or `new`, and the id of the last rehearsed commit. A `new`
tree is one the project's gate has not run on.

Exit 0 when the rehearsal reproduces the range. Exit 1 when the plan does not
fit the range, a pick does not apply cleanly in the planned order, a group
leaves no change, the repository configures a merge driver, git is older than
2.45, or a git command fails. Exit 2 on a usage error. The
composition root over the git module and the regroup check; stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "rehearse_regroup.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import argparse
from pathlib import Path

# Bytecode beside the engines is an entry the plugin's checksum list does not
# name, and a stale file can load in place of its source. The assignment sits
# in a block, which keeps the imports below it lint-clean.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True

# The modules resolve through this script's own directory, which python puts
# on sys.path only when the script runs as a script; a loader by path from
# another working directory needs the entry added.
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

from check_regroup import (
    FULL_COMMIT_ID,
    CheckError,
    Regroup,
    new_trees,
    plan_groups,
    plan_text,
    planned_range,
    report,
)
from gitcall import GitError, RegroupRefusedError, rehearsed_commits

NAME = "rehearse_regroup.py"
MAX_MESSAGE_BYTES = 64 * 1024


def _require_messages(folder: Path, groups: int) -> None:
    """Raise CheckError unless each group has a message file of its own with text in it."""
    for number in range(1, groups + 1):
        file = folder / f"group-{number}.msg"
        try:
            plain = file.is_file() and not file.is_symlink()
            if not plain or file.stat().st_size > MAX_MESSAGE_BYTES:
                raise CheckError(
                    f"group-{number}.msg is no regular file of message size"
                )
            if not file.read_text(encoding="utf-8").strip():
                raise CheckError(f"group-{number}.msg holds no text")
        except (OSError, UnicodeError) as failure:
            raise CheckError(
                f"group-{number}.msg could not be read as text"
            ) from failure


def rehearsal(arguments: argparse.Namespace) -> tuple[Regroup, int]:
    """Build the planned commits and return the regroup they make with its count of new trees; raise CheckError or RegroupRefusedError where it fails."""
    if not all(
        FULL_COMMIT_ID.fullmatch(commit)
        for commit in (arguments.base, arguments.folded)
    ):
        raise CheckError("--base and --folded each take a full commit id")
    groups = plan_groups(plan_text(arguments.plan))
    planned_range(Regroup(arguments.base, arguments.folded, "", groups))
    _require_messages(Path(arguments.messages), len(groups))
    built = rehearsed_commits(arguments.base, groups)
    regroup = Regroup(arguments.base, arguments.folded, built[-1], groups)
    return regroup, report(new_trees(regroup))


def main(argv: list[str] | None = None) -> int:
    """Rehearse one plan and print each group's tree as kept or new."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    for flag, text in (
        ("--base", "the commit the range starts after"),
        ("--folded", "the last commit of the range"),
        ("--plan", "the file naming each group's commits, one line a group"),
        ("--messages", "the folder holding group-<n>.msg for each group"),
    ):
        parser.add_argument(flag, required=True, help=text)
    try:
        regroup, new_count = rehearsal(parser.parse_args(argv))
    except (CheckError, RegroupRefusedError) as refusal:
        print(f"{NAME}: {refusal}; nothing moved", file=sys.stderr)
        return 1
    except (GitError, OSError):
        print(f"{NAME}: a git command failed; nothing moved", file=sys.stderr)
        return 1
    print(
        f"{NAME}: rehearsed {len(regroup.groups)} group(s) up to "
        f"{regroup.rehearsed}; {new_count} tree(s) are new and take a gate run"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
