#!/usr/bin/env python3
"""Turn a built harness plugin into the agent-generalist trial's, and stop on an entry the plugin does not hold.

Usage: evals/generalist_trial.py <marketplace-dir>
"""

import datetime
import hashlib
import json
import re
import shutil
import sys
import tomllib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from generalist_review import check_run
from trial import Trial

NAME = "agent-generalist"
# The version its ADR compares it on, and the one it is built on when none is named.
BASELINE_TAG = "v0.8.1"
# What the trial adds to the tag, as repository paths.
SOURCES = ("evals/generalist_trial.py", "evals/trials/agent-generalist")
# The engine that answers in the team router's place.
ROUTE = "review_route.py"
TRIAL = Path(__file__).resolve().parent / "trials" / "agent-generalist"
USAGE = "usage: generalist_trial.py <marketplace-dir>"
ARG_COUNT = 2
USAGE_EXIT = 2

CHAPTER_HEADING = "## Agent Usage (Mandatory)"
CHAPTERS = "rules-file/managed-chapters.md"
ENGINE_ROOT = "_engine"
ENGINE_CHECKSUMS = "engine.sha256"
# The packager's own side file, which its checksum list leaves out.
GITIGNORE_BLOCK = ".gitignore-block"
PLUGIN_MANIFEST = ".claude-plugin/plugin.json"
DIGEST_CHARS = 12
SCHEMAS = "_engine/schemas/scratch"
_HEADING = re.compile(r"^(#{1,6}) ")
_FENCE = "```"


class OverlayError(Exception):
    """An entry of the overlay that the plugin does not hold as written."""


def _heading_level(line: str) -> int:
    match = _HEADING.match(line)
    return len(match.group(1)) if match else 0


def _levels(lines: Sequence[str]) -> list[int]:
    """Return each line's heading level, 0 for text and for every line of a code fence."""
    levels, fenced = [], False
    for line in lines:
        if line.lstrip().startswith(_FENCE):
            fenced = not fenced
            levels.append(0)
        else:
            levels.append(0 if fenced else _heading_level(line))
    return levels


def _section(text: str, heading: str) -> tuple[list[str], int, int]:
    """Return the text's lines and the span of the one section under the heading."""
    lines = text.splitlines(keepends=True)
    levels = _levels(lines)
    found = [
        i
        for i, line in enumerate(lines)
        if levels[i] and line.rstrip("\r\n") == heading
    ]
    if len(found) != 1:
        raise OverlayError(f"heading {heading!r} occurs {len(found)} times, not once")
    start = found[0]
    end = next(
        (i for i in range(start + 1, len(lines)) if 0 < levels[i] <= levels[start]),
        len(lines),
    )
    return lines, start, end


def without_section(text: str, heading: str) -> str:
    """Return the text without the heading and everything under it."""
    lines, start, end = _section(text, heading)
    return "".join(lines[:start] + lines[end:])


def with_section(text: str, heading: str, section: str) -> str:
    """Return the text with the section under the heading replaced."""
    lines, start, end = _section(text, heading)
    return "".join([*lines[:start], section.rstrip("\n") + "\n\n", *lines[end:]])


def without_line(text: str, opening: str) -> str:
    """Return the text without the one line that starts with the opening."""
    lines = text.splitlines(keepends=True)
    found = [i for i, line in enumerate(lines) if line.startswith(opening)]
    if len(found) != 1:
        raise OverlayError(f"{len(found)} lines start with {opening!r}, not one")
    del lines[found[0]]
    return "".join(lines)


def swapped(text: str, old: str, new: str) -> str:
    """Return the text with its one occurrence of old replaced."""
    count = text.count(old)
    if count != 1:
        raise OverlayError(
            f"the text to replace occurs {count} times, not once: {old!r}"
        )
    return text.replace(old, new)


def with_example_authors(text: str, authors: Mapping[str, str]) -> str:
    """Return a skill's text with the author names of its record examples and field tables renamed."""
    for old, new in authors.items():
        text = text.replace(f'"author":"{old}"', f'"author":"{new}"')
        text = text.replace(f'| `author` | `"{old}"` |', f'| `author` | `"{new}"` |')
    return text


class PluginTree:
    """The plugin's folder, with every miss naming the file it was met in."""

    def __init__(self, root: Path) -> None:
        """Hold the plugin's root."""
        self.root = root

    def path(self, rel: str) -> Path:
        """Return the path of a file or folder the plugin must hold."""
        path = self.root / rel
        if not path.exists():
            raise OverlayError(f"{rel}: the plugin does not hold it")
        return path

    def read(self, rel: str) -> str:
        """Return a file's text."""
        return self.path(rel).read_text(encoding="utf-8")

    def write(self, rel: str, text: str) -> None:
        """Replace a file's text."""
        (self.root / rel).write_text(text, encoding="utf-8")


def _cut(plugin: PluginTree, overlay: Mapping[str, Any]) -> None:
    for skill in overlay["drop_skills"]:
        shutil.rmtree(plugin.path(f"skills/{skill}"))
    for rel in overlay["drop_files"]:
        plugin.path(rel).unlink()
    for table, cut in (("cut_headings", without_section), ("cut_lines", without_line)):
        for rel, entries in overlay[table].items():
            text = plugin.read(rel)
            for entry in entries:
                try:
                    text = cut(text, entry)
                except OverlayError as exc:
                    raise OverlayError(f"{rel}: {exc}") from exc
            plugin.write(rel, text)


def _swap(plugin: PluginTree, overlay: Mapping[str, Any]) -> None:
    for entry in overlay["replace"]:
        rel = entry["file"]
        try:
            text = swapped(plugin.read(rel), entry["old"], entry["new"])
        except OverlayError as exc:
            raise OverlayError(f"{rel}: {exc}") from exc
        plugin.write(rel, text)


def _rename_authors(plugin: PluginTree, authors: Mapping[str, str]) -> None:
    for path in sorted(plugin.path(SCHEMAS).glob("*.json")):
        text = path.read_text(encoding="utf-8")
        for old, new in authors.items():
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
    for path in sorted(plugin.path("skills").rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        renamed = with_example_authors(text, authors)
        if renamed != text:
            path.write_text(renamed, encoding="utf-8")


def _add_the_generalist(plugin: PluginTree) -> None:
    chapter = (TRIAL / "agent-usage.md").read_text(encoding="utf-8")
    plugin.write(
        CHAPTERS, with_section(plugin.read(CHAPTERS), CHAPTER_HEADING, chapter)
    )
    agents = plugin.path("agents")
    shutil.rmtree(agents)
    agents.mkdir()
    shutil.copyfile(TRIAL / "generalist-reviewer.md", agents / "generalist-reviewer.md")
    shutil.copyfile(
        TRIAL / ROUTE,
        plugin.path("_engine/scripts/agent-team") / ROUTE,
    )


def engine_checksums(engine: Path) -> str:
    """Return the checksum list of an engine folder, in the packager's form."""
    return "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  "
        f"{path.relative_to(engine).as_posix()}\n"
        for path in sorted(p for p in engine.rglob("*") if p.is_file())
        if path.name != GITIGNORE_BLOCK
    )


def _give_own_version(plugin: PluginTree) -> None:
    """Name the plugin's content in its version, so a run states which draft of the trial it measured."""
    digest = hashlib.sha256()
    for path in sorted(p for p in plugin.root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(plugin.root).as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    manifest = json.loads(plugin.read(PLUGIN_MANIFEST))
    manifest["version"] += f"-generalist.{digest.hexdigest()[:DIGEST_CHARS]}"
    plugin.write(PLUGIN_MANIFEST, json.dumps(manifest, indent=2) + "\n")


def apply_overlay(marketplace: Path) -> Path:
    """Change the trial's plugin in place and return its folder."""
    overlay = tomllib.loads(
        (TRIAL / "harness-changes.toml").read_text(encoding="utf-8")
    )
    root = marketplace / "plugins" / str(overlay["plugin"])
    if not root.is_dir():
        raise OverlayError(f"no plugin {overlay['plugin']} under {marketplace}")
    plugin = PluginTree(root)
    # Checked before the first change: a list in another form than this one
    # would read as every engine changed.
    engine = plugin.path(ENGINE_ROOT)
    if plugin.read(ENGINE_CHECKSUMS) != engine_checksums(engine):
        raise OverlayError(f"{ENGINE_CHECKSUMS}: the list does not match the engines")
    _cut(plugin, overlay)
    _swap(plugin, overlay)
    _rename_authors(plugin, overlay["authors"])
    _add_the_generalist(plugin)
    plugin.write(ENGINE_CHECKSUMS, engine_checksums(engine))
    _give_own_version(plugin)
    return root


THE_TRIAL = Trial(
    name=NAME,
    word="generalist",
    baseline=BASELINE_TAG,
    ends=datetime.date(2027, 3, 31),
    sources=SOURCES,
    engine=ROUTE,
    apply=apply_overlay,
    check=check_run,
    misses={
        "prompt_as_printed": "the reviewer's prompt was not the one the route printed",
        "design_record_unread": "the reviewer read the generalist's design record",
        "reviewer_started": "no reviewer recorded a start before the last review",
    },
    intro=(
        "Each version below is shown in up to two shapes: the team of specialist"
        " agents, and one generalist with one reviewer. Both get the same task texts,"
        " the same fixture and the same held-out tests. The page records and gives no"
        " verdict. The trial's question and its end date are in its"
        " [ADR](../../docs/adr/2026-12-30-a-trial-measures-one-generalist-against-the-team.md).",
        "Time and cost cover the whole run. The team's include its change grader, a"
        " step the generalist does not have. The table on the money states both"
        " without it, as [`TREND.md`](TREND.md) does.",
    ),
    money_note="**Main session:** on the team it coordinates. The generalist is the"
    " main session, so its requirements, design and build are in that row.",
)


def main(argv: list[str]) -> int:
    """Apply the overlay to the marketplace the command line names."""
    if len(argv) != ARG_COUNT:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    try:
        root = apply_overlay(Path(argv[1]))
    except OverlayError as exc:
        print(f"generalist_trial: {exc}", file=sys.stderr)
        return 1
    print(f"agent-generalist overlay applied to {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
