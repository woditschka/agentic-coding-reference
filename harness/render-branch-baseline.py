#!/usr/bin/env python3
"""Print the scanner baseline the agent-team branch carries at its root.

Usage: harness/render-branch-baseline.py <branch-folder>

A team that scans the branch before it installs from it gets the reason for
each finding from one file at the branch's root. This prints that file for
the branch files in the folder given, each under its path on the branch. No
file is written: harness/release-branch.sh runs it on the tree it builds for
a release and adds the output to that tree. The reasons come from two
sources beside this script:

  marketplace/skillspector-baseline.toml
      the reasons the plugins carry. A plugin holds a copy of a source file
      under another path, so each entry is written once for each file of the
      branch that ends in the entry's path and holds its text.
  agent-team-branch/skillspector-baseline.toml
      the reasons for what the branch alone carries: the suites, the hooks of
      the other tools, the installer. An entry names a path on the branch,
      and one that no file of the branch holds is an error.

Stdlib only. Tested by tests/test_render_branch_baseline.py.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import scan_baseline  # noqa: E402

PLUGIN_SOURCE = HERE / "marketplace" / "skillspector-baseline.toml"
BRANCH_SOURCE = HERE / "agent-team-branch" / "skillspector-baseline.toml"
# A plugin holds the engines under this folder; the branch holds their source.
PLUGIN_ENGINE_PREFIX = "_engine/"
USAGE = "usage: harness/render-branch-baseline.py <branch-folder>"
FOLDER_ARGV_LENGTH = 2
HEADER = (
    "Reasons for the findings a SkillSpector scan of this branch reports.",
    "Applied only on request: skillspector scan <this directory> --use-shipped-baseline",
    "",
    "An entry names a rule, a file or folder, and a pattern for the text the",
    'scanner matched. In a pattern, "*" stands for any run of characters and',
    '"?" for one.',
)


class RenderError(Exception):
    """A source the baseline cannot be rendered from."""


def branch_files(folder: Path) -> dict[str, Path]:
    """Return each file of the branch by its path there, a baseline at the root left out."""
    return {
        path.relative_to(folder).as_posix(): path
        for path in folder.rglob("*")
        if path.is_file() and path != folder / scan_baseline.FILE_NAME
    }


def _as_written(path: str) -> str:
    """Return a file's path in the form the baseline states it."""
    # The scanner reports the path of a skill file or of a tool's folder as a
    # reference to one, in the baseline as in any file. "?" stands for the
    # dot, so a plain scan reports nothing in the baseline itself.
    return path.replace("/.", "/?").replace("SKILL.md", "SKILL?md")


def _plugin_entries(
    rules: list[scan_baseline.Rule], files: dict[str, Path]
) -> list[scan_baseline.Rule]:
    """Return a plugin entry once for each branch file that ends in its path and holds its text."""
    entries = []
    for rule in rules:
        tail = rule["path"].removeprefix(PLUGIN_ENGINE_PREFIX)
        for pattern in (tail, f"*/{tail}"):
            entries += [
                {**rule, "path": _as_written(held)}
                for held in scan_baseline.files_of({**rule, "path": pattern}, files)
            ]
    return entries


def _branch_entries(
    rules: list[scan_baseline.Rule], files: dict[str, Path], source: Path
) -> list[scan_baseline.Rule]:
    for rule in rules:
        if not scan_baseline.files_of(rule, files):
            raise RenderError(
                f"{source.name}: no file of the branch holds the text of the "
                f"{rule['id']} entry for {rule['path']} ({rule['message']}); "
                "update or remove the entry"
            )
    return rules


def rendered(folder: Path) -> str:
    """Return the baseline of the branch whose files the folder holds."""
    files = branch_files(folder)
    try:
        entries = _plugin_entries(scan_baseline.read_rules(PLUGIN_SOURCE), files)
        entries += _branch_entries(
            scan_baseline.read_rules(BRANCH_SOURCE), files, BRANCH_SOURCE
        )
    except scan_baseline.BaselineError as error:
        raise RenderError(str(error)) from error
    return scan_baseline.render(HEADER, entries)


def main(argv: list[str]) -> int:
    """Print the baseline of the branch in the folder given."""
    if len(argv) != FOLDER_ARGV_LENGTH or argv[1].startswith("-"):
        print(USAGE, file=sys.stderr)
        return 2
    folder = Path(argv[1])
    if not folder.is_dir():
        print(f"render-branch-baseline: {folder} is no folder", file=sys.stderr)
        return 1
    try:
        text = rendered(folder)
    except (RenderError, OSError, ValueError) as error:
        print(f"render-branch-baseline: {error}", file=sys.stderr)
        return 1
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
