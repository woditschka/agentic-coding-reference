#!/usr/bin/env python3
"""Make the checkout a gate runs in, at a rehearsed commit, and remove it again.

  python3 scripts/agent-team/gate_checkout.py add --commit <commit> --at <folder>
  python3 scripts/agent-team/gate_checkout.py remove --at <folder>

`add` checks a rehearsed commit out into a new folder, detached. It refuses a
commit a ref or HEAD reaches, an existing folder, and a folder whose parent is
missing. No branch and no ref of the repository changes, and no hook runs.

`remove` removes such a folder with whatever the gate left in it. It refuses
any folder git does not list as a detached worktree at a commit no ref
reaches, so a worktree on a branch is never removed.

Exit 0 when done, 1 when a check refused or git failed, with nothing written
or removed, 2 on a usage error. The composition root over the git module's
gate checkout; stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "gate_checkout.py: needs Python 3.11 or later, found "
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

# The module resolves through this script's own directory, which python puts
# on sys.path only when the script runs as a script; a loader by path from
# another working directory needs the entry added.
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

from gitcall import (
    CheckoutRefusedError,
    GitError,
    add_gate_checkout,
    remove_gate_checkout,
)
from project import printable

NAME = "gate_checkout.py"


def main(argv: list[str] | None = None) -> int:
    """Add or remove one gate checkout and say which."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    verbs = parser.add_subparsers(dest="verb", required=True)
    add = verbs.add_parser("add", help="check a rehearsed commit out into a new folder")
    add.add_argument(
        "--commit", required=True, help="the full id of a rehearsed commit"
    )
    add.add_argument("--at", required=True, help="the folder to make")
    remove = verbs.add_parser("remove", help="remove a folder `add` made")
    remove.add_argument("--at", required=True, help="the folder to remove")
    arguments = parser.parse_args(argv)
    try:
        if arguments.verb == "add":
            add_gate_checkout(arguments.commit, Path(arguments.at))
            print(f"{NAME}: checked {arguments.commit} out for the gate")
        else:
            remove_gate_checkout(Path(arguments.at))
            print(f"{NAME}: removed the gate checkout")
    except CheckoutRefusedError as refusal:
        print(f"{NAME}: {refusal}", file=sys.stderr)
        return 1
    except (GitError, OSError) as failure:
        # Git's own words name the way on, such as a folder record to prune.
        said = printable(" ".join(str(failure).split()))
        print(f"{NAME}: a git command failed: {said}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
