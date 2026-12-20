#!/usr/bin/env python3
"""Give up a regroup that stopped after the rewind, and return the branch to where it was.

  python3 scripts/agent-team/abandon_rewrite.py

The command ends a cherry-pick in progress, discards what the stopped picks
staged or left in conflict, and moves the branch back to the commit the last
rewind left, the one refs/prepare-ship/backup names. It refuses, with nothing
changed, unless the last rewind started a regroup of the branch checked out
and that regroup is unfinished, and where a file lies at a path the discard
would write. Before it discards, it records the working version of every
tracked file as a commit under refs/prepare-ship/discarded and prints its id.
The dropped commits and each earlier kept commit stay reachable from it. No
untracked file is written, removed or kept. A regroup finished by hand with
another last tree reads as unfinished, and the command runs there.

Exit 0 when the branch is back, 1 when a check refused or git did not make the
move, 2 on a usage error. The composition root over the git module's
abandon_rewrite; stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "abandon_rewrite.py: needs Python 3.11 or later, found "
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

from gitcall import GitError, RewindError, abandon_rewrite

NAME = "abandon_rewrite.py"


def main(argv: list[str] | None = None) -> int:
    """Abandon the rewrite under way and say where the branch is."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.parse_args(argv)
    try:
        done = abandon_rewrite()
    except RewindError as refusal:
        print(f"{NAME}: {' '.join(str(refusal).split())}", file=sys.stderr)
        return 1
    except (GitError, OSError):
        print(f"{NAME}: a git command failed; run git status", file=sys.stderr)
        return 1
    print(
        f"{NAME}: the branch {done.branch} is back at the commit the rewind left; "
        f"it left {done.old}. The commit {done.kept} keeps what was discarded."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
