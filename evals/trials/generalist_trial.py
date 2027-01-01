#!/usr/bin/env python3
"""Turn an installed or packaged harness into the agent-generalist trial's, and stop on an entry it does not hold.

Usage, from evals/: python3 -m trials.generalist_trial <marketplace-dir>
                    python3 -m trials.generalist_trial --project <project-dir>
"""

import datetime
import hashlib
import json
import re
import shutil
import sys
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from trials.generalist_review import check_run
from trials.trial import Trial

NAME = "agent-generalist"
# The version its ADR compares it on, and the one it is built on when none is named.
BASELINE_TAG = "v0.8.2"
# What the trial adds to the tag and how its runs are read, as repository paths.
SOURCES = (
    "evals/trials/generalist_review.py",
    "evals/trials/generalist_trial.py",
    "evals/trials/agent-generalist",
)
# The engine that answers in the team router's place.
ROUTE = "review_route.py"
TRIAL_DIR = Path(__file__).resolve().parent / "agent-generalist"
USAGE = "usage: generalist_trial.py <marketplace-dir> | --project <project-dir>"
PROJECT_FLAG = "--project"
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

# Where a project that holds the harness as files keeps what the plugin has
# under each of these folders.
PROJECT_PLACES = {
    "skills": ".agents/skills",
    "_engine": "",
    "hooks": ".claude/hooks",
}
RULES_FILE = "AGENTS.md"
LAYOUT = "scripts/layout.toml"
CLAUDE = "claude"
CLAUDE_SKILLS = ".claude/skills"
COPY_RECORD = ".copy-of-agents-skills"
REVIEWER_FILE = "generalist-reviewer.md"
PLUGIN_SKILLS = "${CLAUDE_PLUGIN_ROOT}/skills/"
TOML_QUOTES = "'''"
_HEADING = re.compile(r"^(#{1,6}) ")
_FENCE = "```"


class HarnessChangeError(Exception):
    """An entry of the harness changes that the harness does not hold as written."""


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
        raise HarnessChangeError(
            f"heading {heading!r} occurs {len(found)} times, not once"
        )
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
        raise HarnessChangeError(f"{len(found)} lines start with {opening!r}, not one")
    del lines[found[0]]
    return "".join(lines)


def swapped(text: str, old: str, new: str) -> str:
    """Return the text with its one occurrence of old replaced."""
    count = text.count(old)
    if count != 1:
        raise HarnessChangeError(
            f"the text to replace occurs {count} times, not once: {old!r}"
        )
    return text.replace(old, new)


def with_example_authors(text: str, authors: Mapping[str, str]) -> str:
    """Return a skill's text with the author names of its record examples and field tables renamed."""
    for old, new in authors.items():
        text = text.replace(f'"author":"{old}"', f'"author":"{new}"')
        text = text.replace(f'| `author` | `"{old}"` |', f'| `author` | `"{new}"` |')
    return text


class HarnessTree:
    """A folder that holds the harness, with every miss naming the file it was met in."""

    def __init__(self, root: Path, places: Mapping[str, str] | None = None) -> None:
        """Hold the root, and where it keeps the plugin's folders when not as the plugin does."""
        self.root = root
        self._places = places or {}

    def path(self, rel: str) -> Path:
        """Return where a file or folder the harness must hold lies, named as in the plugin."""
        folder, _, rest = rel.partition("/")
        path = self.root / self._places.get(folder, folder) / rest
        if not path.exists():
            raise HarnessChangeError(f"{rel}: not in {self.root.name}")
        return path

    def read(self, rel: str) -> str:
        """Return a file's text."""
        return self.path(rel).read_text(encoding="utf-8")

    def write(self, rel: str, text: str) -> None:
        """Replace a file's text."""
        self.path(rel).write_text(text, encoding="utf-8")


def _cut(plugin: HarnessTree, changes: Mapping[str, Any]) -> None:
    for skill in changes["drop_skills"]:
        shutil.rmtree(plugin.path(f"skills/{skill}"))
    for rel in changes["drop_files"]:
        plugin.path(rel).unlink()
    for table, cut in (("cut_headings", without_section), ("cut_lines", without_line)):
        for rel, entries in changes[table].items():
            text = plugin.read(rel)
            for entry in entries:
                try:
                    text = cut(text, entry)
                except HarnessChangeError as exc:
                    raise HarnessChangeError(f"{rel}: {exc}") from exc
            plugin.write(rel, text)


def _swap(plugin: HarnessTree, changes: Mapping[str, Any]) -> None:
    for entry in changes["replace"]:
        rel = entry["file"]
        try:
            text = swapped(plugin.read(rel), entry["old"], entry["new"])
        except HarnessChangeError as exc:
            raise HarnessChangeError(f"{rel}: {exc}") from exc
        plugin.write(rel, text)


def _rename_authors(plugin: HarnessTree, authors: Mapping[str, str]) -> None:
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


def _changes() -> dict[str, Any]:
    return tomllib.loads(
        (TRIAL_DIR / "harness-changes.toml").read_text(encoding="utf-8")
    )


def _change_the_shared_parts(
    tree: HarnessTree, changes: Mapping[str, Any], rules: str
) -> None:
    """Change what a plugin and a project hold alike: the skills, the engines, the hooks and the rules file's chapter."""
    _cut(tree, changes)
    _swap(tree, changes)
    _rename_authors(tree, changes["authors"])
    chapter = (TRIAL_DIR / "agent-usage.md").read_text(encoding="utf-8")
    tree.write(rules, with_section(tree.read(rules), CHAPTER_HEADING, chapter))
    shutil.copyfile(TRIAL_DIR / ROUTE, tree.path("_engine/scripts/agent-team") / ROUTE)


def _drop_agents(folder: Path, names: Sequence[str], suffix: str) -> None:
    for name in names:
        path = folder / f"{name}{suffix}"
        if not path.is_file():
            raise HarnessChangeError(f"{path.name}: no such agent in {folder}")
        path.unlink()


def engine_checksums(engine: Path) -> str:
    """Return the checksum list of an engine folder, in the packager's form."""
    return "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  "
        f"{path.relative_to(engine).as_posix()}\n"
        for path in sorted(p for p in engine.rglob("*") if p.is_file())
        if path.name != GITIGNORE_BLOCK
    )


def _content_digest(root: Path, files: Iterable[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()[:DIGEST_CHARS]


def _give_own_version(plugin: HarnessTree) -> None:
    """Name the plugin's content in its version, so a run states which draft of the trial it measured."""
    content = _content_digest(
        plugin.root, (p for p in plugin.root.rglob("*") if p.is_file())
    )
    manifest = json.loads(plugin.read(PLUGIN_MANIFEST))
    manifest["version"] += f"-generalist.{content}"
    plugin.write(PLUGIN_MANIFEST, json.dumps(manifest, indent=2) + "\n")


def apply_harness_changes(marketplace: Path) -> Path:
    """Change the trial's plugin in place and return its folder."""
    changes = _changes()
    root = marketplace / "plugins" / str(changes["plugin"])
    if not root.is_dir():
        raise HarnessChangeError(f"no plugin {changes['plugin']} under {marketplace}")
    plugin = HarnessTree(root)
    # Checked before the first change: a list in another form than this one
    # would read as every engine changed.
    engine = plugin.path(ENGINE_ROOT)
    if plugin.read(ENGINE_CHECKSUMS) != engine_checksums(engine):
        raise HarnessChangeError(
            f"{ENGINE_CHECKSUMS}: the list does not match the engines"
        )
    _change_the_shared_parts(plugin, changes, CHAPTERS)
    agents = plugin.path("agents")
    _drop_agents(agents, changes["drop_agents"], ".md")
    shutil.copyfile(TRIAL_DIR / REVIEWER_FILE, agents / REVIEWER_FILE)
    plugin.write(ENGINE_CHECKSUMS, engine_checksums(engine))
    _give_own_version(plugin)
    return root


@dataclass(frozen=True, slots=True)
class TomlAgents:
    """How a tool that defines its agents in TOML holds the reviewer."""

    folder: str
    head: str
    model_key: str
    body_key: str


TOML_AGENTS = {
    "vibe": TomlAgents(".vibe/agents", "vibe.toml", "active_model", "instructions"),
    "codex": TomlAgents(
        ".codex/agents", "codex.toml", "model", "developer_instructions"
    ),
}


def _reviewer_parts() -> tuple[list[str], str]:
    """Return the skills the reviewer's definition preloads, and its body with project paths."""
    text = (TRIAL_DIR / REVIEWER_FILE).read_text(encoding="utf-8")
    _, head, body = text.split("---\n", 2)
    skills = re.findall(
        r"^  - ([a-z][a-z-]*)$", head.split("\nskills:\n")[1], re.MULTILINE
    )
    return skills, body.replace(PLUGIN_SKILLS, ".agents/skills/")


def toml_reviewer(tool: TomlAgents, model: str | None = None) -> str:
    """Return the reviewer's definition for a tool, on the head's model or the one named."""
    skills, body = _reviewer_parts()
    named = ", ".join(f"`{skill}`" for skill in skills)
    # These tools preload no skill, so the body names what to read.
    body += (
        "\n## Skills\n\nRead `.agents/skills/<name>/SKILL.md` for each of these before"
        f" its first use: {named}.\n"
    )
    if TOML_QUOTES in body:
        raise HarnessChangeError(f"{REVIEWER_FILE}: holds the TOML string's own end")
    head = (TRIAL_DIR / tool.head).read_text(encoding="utf-8")
    if model is not None:
        pinned = re.compile(rf"^{tool.model_key} = .*$", re.MULTILINE)
        head = pinned.sub(lambda _: f"{tool.model_key} = {json.dumps(model)}", head)
    text = f"{head}{tool.body_key} = {TOML_QUOTES}\n{body}{TOML_QUOTES}\n"
    tomllib.loads(text)
    return text


def _declared_tools(project: Path) -> list[str]:
    """Return the tools the project's layout names, each one the trial has a reviewer for."""
    layout = project / LAYOUT
    if not layout.is_file():
        raise HarnessChangeError(f"no {LAYOUT} in {project}: install the harness first")
    harness = tomllib.loads(layout.read_text(encoding="utf-8")).get("harness", {})
    if harness.get("channel") != "copy":
        raise HarnessChangeError(f"{LAYOUT}: the harness is not installed as files")
    tools = list(harness.get("tools", []))
    unknown = sorted(set(tools) - {CLAUDE, *TOML_AGENTS})
    if unknown or not tools:
        raise HarnessChangeError(
            f"{LAYOUT}: the trial has no reviewer for {', '.join(unknown) or 'no tool'}"
        )
    return tools


def _copy_skills_for_claude(project: Path) -> None:
    """Rewrite Claude Code's copy of the skills, with the record that marks it as one."""
    home, copy = project / PROJECT_PLACES["skills"], project / CLAUDE_SKILLS
    record = (copy / COPY_RECORD).read_text(encoding="utf-8").splitlines(keepends=True)
    head = "".join(line for line in record if line.startswith("#"))
    shutil.rmtree(copy)
    shutil.copytree(home, copy)
    (copy / COPY_RECORD).write_text(head + engine_checksums(home), encoding="utf-8")


def apply_to_project(project: Path, model: str | None = None) -> str:
    """Change a project that holds the harness as files in place, and return a name for the content."""
    changes, tools = _changes(), _declared_tools(project)
    tree = HarnessTree(project, PROJECT_PLACES)
    if (tree.path("_engine/scripts/agent-team") / ROUTE).exists():
        raise HarnessChangeError(f"{ROUTE}: the project already holds the trial")
    _change_the_shared_parts(tree, changes, RULES_FILE)
    # The Claude Code definitions are the base every install carries.
    claude_agents = project / ".claude" / "agents"
    if CLAUDE in tools:
        _drop_agents(claude_agents, changes["drop_agents"], ".md")
        (claude_agents / "README.md").unlink(missing_ok=True)
        text = (TRIAL_DIR / REVIEWER_FILE).read_text(encoding="utf-8")
        (claude_agents / REVIEWER_FILE).write_text(
            text.replace(PLUGIN_SKILLS, ".claude/skills/"), encoding="utf-8"
        )
        _copy_skills_for_claude(project)
    for name, tool in TOML_AGENTS.items():
        if name in tools:
            _drop_agents(project / tool.folder, changes["drop_agents"], ".toml")
            (project / tool.folder / "generalist-reviewer.toml").write_text(
                toml_reviewer(tool, model), encoding="utf-8"
            )
    listed = [project / RULES_FILE]
    for folder in (
        *(PROJECT_PLACES["skills"], "scripts/agent-team", "schemas/scratch"),
        *(".claude/hooks", ".claude/agents", ".vibe/agents", ".codex/agents"),
    ):
        listed += [
            path
            for path in (project / folder).rglob("*")
            if path.is_file() and "__pycache__" not in path.parts
        ]
    return f"generalist.{_content_digest(project, listed)}"


THE_TRIAL = Trial(
    name=NAME,
    word="generalist",
    baseline=BASELINE_TAG,
    ends=datetime.date(2027, 3, 31),
    sources=SOURCES,
    engine=ROUTE,
    apply=apply_harness_changes,
    apply_to_project=apply_to_project,
    check=check_run,
    owner_halts=frozenset(
        {
            "build-prerequisite-missing",
            "review-incomplete",
            "review-rounds-spent",
            "reviewer-escalation",
        }
    ),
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
        " step the generalist does not have. Each version's report states both"
        " without it, as [`TREND.md`](TREND.md) does.",
    ),
    money_note="**Main session:** on the team it coordinates. The generalist is the"
    " main session, so its requirements, design and build are in that row.",
)


def main(argv: list[str]) -> int:
    """Apply the harness changes to the marketplace or the project the command line names."""
    try:
        match argv[1:]:
            case [flag, project] if flag == PROJECT_FLAG:
                root = Path(project)
                apply_to_project(root)
            case [market] if not market.startswith("-"):
                root = apply_harness_changes(Path(market))
            case _:
                print(USAGE, file=sys.stderr)
                return USAGE_EXIT
    except HarnessChangeError as exc:
        print(f"generalist_trial: {exc}", file=sys.stderr)
        return 1
    print(f"agent-generalist changes applied to {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
