#!/usr/bin/env python3
"""Emit the change set under review: the one diff every reviewer and the grader read.

  python3 scripts/agent-team/changeset.py                    the unified diff
  python3 scripts/agent-team/changeset.py --name-only        changed paths only
  python3 scripts/agent-team/changeset.py --base <ref>       post-hoc: diff against a committed ref
  python3 scripts/agent-team/changeset.py --base-tree <sha>  fix-delta: diff against a plan's tree_sha
  python3 scripts/agent-team/changeset.py --feature <req_id> name the slice whose start is the base

By default the change set is the working tree against the commit the slice
started from, narrowed by the layout's exclude globs; a slice with no usable
recorded start diffs against the merge base with the default branch, and
stderr says so. A ledger with more than one open requirement needs --feature.
--head diffs a committed range instead. The command works on the project of
the working directory. The composition root over the changeset package; stdlib only.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "changeset.py: needs Python 3.11 or later, found "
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

# The package resolves through this script's own directory, which python
# puts on sys.path only when the script runs as a script; a loader by path
# from another working directory needs the entry added.
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

from changeset.config import ChangeSetError, load_exclude_globs
from changeset.emit import LEDGER_PATH, cmd_changeset, report
from changeset.git_facts import WORKTREE
from changeset.workspace import WorkspaceError, load_members
from project import NO_PROJECT_EXIT, NoProjectError, enter_project


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments, load the exclude filter, and emit the change set."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument(
        "--base",
        default=None,
        help="base ref to diff against (default: the slice's recorded start for the live worktree; "
        "required when --head names a committed range)",
    )
    parser.add_argument(
        "--head",
        default=WORKTREE,
        help="head to diff: the default WORKTREE snapshot, or a commit ref for "
        "a post-hoc committed range",
    )
    parser.add_argument(
        "--base-tree",
        action="append",
        default=None,
        dest="base_tree",
        help="diff against a raw tree object (a review-plan's tree_sha) instead "
        "of a commit ref — the fix-delta scope a re-review reads; repeat with "
        "<member>=<sha> for each present workspace member",
    )
    parser.add_argument(
        "--feature",
        default=None,
        help="req_id of the slice whose recorded start is the default base "
        "(default: the ledger's one open requirement; required when it holds several)",
    )
    parser.add_argument(
        "--name-only",
        action="store_true",
        dest="name_only",
        help="print changed paths only (the review's scope), not the unified diff",
    )
    args = parser.parse_args(argv)
    try:
        root = enter_project()
    except NoProjectError as exc:
        report(str(exc))
        return NO_PROJECT_EXIT
    scripts_dir = root / "scripts"
    try:
        exclude_globs = load_exclude_globs(scripts_dir)
        members = load_members(scripts_dir)
    except (ChangeSetError, WorkspaceError) as exc:
        report(str(exc))
        return 1
    return cmd_changeset(args, exclude_globs, members, root / LEDGER_PATH)


if __name__ == "__main__":
    raise SystemExit(main())
