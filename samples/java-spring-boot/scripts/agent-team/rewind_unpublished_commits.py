#!/usr/bin/env python3
"""Move the current branch back to an earlier commit, after checking that nothing is lost.

  python3 scripts/agent-team/rewind_unpublished_commits.py --to <full commit id>
      [--starts-regroup]

The command works on the repository of the working directory. It refuses,
with nothing moved, unless every check of gitcall.rewind_unpublished_commits
holds. On success it prints the commit the branch left, the commit it names
now, and the command that undoes the move. With --starts-regroup it also
records the branch, so abandon_rewrite.py can give that regroup up. Exit 0 when the branch moved, 1
when a check refused or git did not make the move, 2 on a usage error. No settings file and
no hook approves this command: every run takes the tool's permission check.
The composition root over the git module; stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "rewind_unpublished_commits.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import argparse
import re
import shlex
from pathlib import Path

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
    REWIND_BACKUP_REF,
    GitError,
    Rewind,
    RewindFailedError,
    RewindRefusedError,
    rewind_unpublished_commits,
)

NAME = "rewind_unpublished_commits.py"
# A message quotes git and file names: none of them may drive the terminal
# that reads it. The class is the handoff engine's: control, zero-width and
# direction characters.
_UNPRINTABLE = re.compile(
    r"[\x00-\x1f\x7f-\x9f\u061c\u200b\u200e\u200f\u2028-\u202e\u2066-\u2069\ufeff]"
)


def printable(text: str) -> str:
    """Return the text as one line without the characters that drive a terminal."""
    return _UNPRINTABLE.sub("", " ".join(text.split()))


def report(message: str) -> None:
    """Write one message to stderr under the command's name."""
    print(f"{NAME}: {printable(message)}", file=sys.stderr)


def undo_command(done: Rewind, script: str) -> str | None:
    """Return the command that moves the branch forward again: this script, or git's own.

    Git's own where the rewind removed the script, or where no backup names
    the commit and the script would refuse it. None when the command holds
    a character the report would drop: a line that differs from what it
    shows must not be run.
    """
    if done.backed_up and Path(script).is_file():
        command = shlex.join(["python3", script, "--to", done.old])
    else:
        command = shlex.join(
            ["git", "checkout", "--no-overwrite-ignore", "-B", done.branch, done.old]
        )
    return command if printable(command) == command else None


def main(argv: list[str] | None = None) -> int:
    """Parse the target, rewind to it, and print the two commits and the undo."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument(
        "--to",
        required=True,
        dest="target",
        metavar="<commit>",
        help="the full 40-character id of the commit to rewind to",
    )
    parser.add_argument(
        "--starts-regroup",
        action="store_true",
        help="mark the branch as under a regroup, which abandon_rewrite.py asks for",
    )
    arguments = parser.parse_args(argv)
    target = arguments.target
    try:
        done = rewind_unpublished_commits(
            target, starts_regroup=arguments.starts_regroup
        )
    except RewindRefusedError as refusal:
        report(str(refusal))
        return 1
    except RewindFailedError as failure:
        where = (
            "HEAD still names the starting commit"
            if failure.head == failure.old
            else f"HEAD names {failure.head or 'no commit'}, and the starting "
            f"commit is {failure.old}"
        )
        report(
            f"git did not make the move. {where}. Files may have changed: "
            "read git status before the command runs again. git said: "
            f"{failure.stderr or 'nothing'}"
        )
        return 1
    except (GitError, OSError) as failure:
        report(f"a git command failed: {failure}")
        return 1
    moved = f"the branch {done.branch} moved from {done.old} to {target}."
    print(f"{NAME}: {printable(moved)}")
    if not done.marked:
        print(
            f"{NAME}: the regroup ref of the branch could not be set as asked: "
            "abandon_rewrite.py is not to be run after this rewind."
        )
    undo = undo_command(done, sys.argv[0])
    print(
        (
            f"{REWIND_BACKUP_REF} names {done.old}. "
            if done.backed_up
            else f"{REWIND_BACKUP_REF} could not be written and does not name "
            f"{done.old}: keep this line. "
        )
        + (
            f"To undo: {undo}"
            if undo
            else "No undo line is printed, because the branch name or the "
            "command's path holds a character this report drops."
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
