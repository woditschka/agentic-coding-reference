#!/usr/bin/env python3
"""Hold the rosters of stacks, tools, and channels, and the helpers every producer script shares.

Producer-side only, imported and never run: every script that loops over
stacks or tools reads these tuples, and the bash orchestrators shell out for
them. Adding a stack or a tool starts here; harness/README.md lists the
other surfaces each addition touches.
"""

import importlib.util
import os
import sys
import tomllib
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import TypedDict

HERE = Path(__file__).resolve().parent

# The exit codes every producer script shares: a usage error and a failure.
USAGE_EXIT = 2
FAILURE_EXIT = 1

# --- rosters --------------------------------------------------------------
STACKS = ("go", "java-spring-boot", "generic")


# A TypedDict rather than a record: TOOLS is a static table every producer
# script reads by subscript, never a value routed through a match.
class ToolSpec(TypedDict):
    """One AI tool: its agent directory and file suffix, the surfaces it alone installs, and its labels."""

    agents_dir: str
    suffix: str
    surfaces: tuple[str, ...]
    plugin: bool
    label: str
    compat: str
    # The key a TOML mirror holds its body under; empty for a markdown mirror.
    body_key: str


# Everything the harness owns under a project's scripts/ sits in one directory;
# the files beside it are the project's. A tool's hook scripts sit in that
# tool's directory, beside its agents. Claude Code protects .claude/hooks/
# from a write by a sandboxed command; Vibe runs two of the scripts there and
# the one in .vibe/hooks/, which it alone runs. Codex CLI likewise runs two of
# them and the one in .codex/hooks/.
ENGINE_DIR = "scripts/agent-team"
HOOK_DIRS = {
    "claude": ".claude/hooks/",
    "vibe": ".vibe/hooks/",
    "codex": ".codex/hooks/",
}
# The one module in .claude/hooks/ that is no hook: the comparison of a
# project's engines with a plugin's checksum list, which the hooks load in a
# plugin. No settings file registers it; the doctor names it too.
HOOK_HELPER_MODULE = "engine_copies.py"

TOOLS: dict[str, ToolSpec] = {
    "claude": {
        "agents_dir": ".claude/agents",
        "suffix": ".md",
        "surfaces": (".claude/agents/", HOOK_DIRS["claude"]),
        "plugin": True,
        "label": "Claude Code",
        "compat": "claude-code",
        "body_key": "",
    },
    "copilot": {
        "agents_dir": ".github/agents",
        "suffix": ".agent.md",
        "surfaces": (".github/agents/",),
        "plugin": False,
        "label": "Copilot CLI",
        "compat": "github-copilot",
        "body_key": "",
    },
    "opencode": {
        "agents_dir": ".opencode/agents",
        "suffix": ".md",
        "surfaces": (".opencode/agents/",),
        "plugin": False,
        "label": "OpenCode",
        "compat": "opencode",
        "body_key": "",
    },
    # The .toml suffix selects the TOML mirror format in the renderer and the
    # battery, and body_key names the string the body sits under. The
    # project's .vibe/config.toml and .vibe/hooks.toml are project-owned,
    # never a surface.
    "vibe": {
        "agents_dir": ".vibe/agents",
        "suffix": ".toml",
        "surfaces": (".vibe/agents/", HOOK_DIRS["vibe"]),
        "plugin": False,
        "label": "Mistral Vibe",
        "compat": "mistral-vibe",
        "body_key": "instructions",
    },
    # Codex CLI drops an agent file that carries a key it does not know, so
    # the head holds four keys and the body. The project's .codex/config.toml
    # and .codex/hooks.json are project-owned, never a surface.
    "codex": {
        "agents_dir": ".codex/agents",
        "suffix": ".toml",
        "surfaces": (".codex/agents/", HOOK_DIRS["codex"]),
        "plugin": False,
        "label": "Codex CLI",
        "compat": "openai-codex",
        "body_key": "developer_instructions",
    },
}

ALL_TOOLS = tuple(TOOLS)
# The `compatibility:` frontmatter names a skill may declare — one per tool.
COMPATIBILITY_NAMES = frozenset(row["compat"] for row in TOOLS.values())
PLUGIN_TOOLS = tuple(t for t, row in TOOLS.items() if row["plugin"])

# The skill namespace every plugin shares: plugin.json `name`, which the tool
# uses as the user-typed prefix (/agent-team:doctor). Distinct from the
# marketplace ENTRY name (`agent-team-<stack>` for Claude, the primary target;
# `agent-team-<stack>-<tool>` for the others — unique per manifest) that keys
# installs and enabledPlugins. A consumer enables one plugin per project, so
# the shared prefix never collides. See ADR 2026-08-01, now in 2026-06-14-distribution-channels.
PLUGIN_NAMESPACE = "agent-team"

# Documentation files sanctioned inside .claude/agents/ — and only there.
# The producer tooling (mirror renderer, parity/vocabulary/roster gates)
# skips exactly these in that directory; any other file there —
# README-prefixed included — is checked as an agent, because Claude Code
# and OpenCode load every matching file in their agent dirs and an unlisted
# doc would otherwise ship as a live, ungated agent. In a tool mirror dir
# even these stems are strays: the reverse parity sweep fails them, since
# the renderer's prune never deletes a doc. The packager independently
# drops the README* prefix (never ships a doc into a plugin's agent
# discovery).
AGENT_DOC_STEMS = frozenset({"README"})


# The rules file every tool reads natively, and the names a project may still
# carry it under. Claude Code reads a legacy name in place of AGENTS.md
# whenever one sits in the working directory or above it. The migration
# script, the doctor, and the rules-file guard hook ship to consumers and keep
# their own copies of the names and the import test; test_migrate_rules_file
# gates the three against each other.
RULES_FILE = "AGENTS.md"
LEGACY_RULES_FILES = ("CLAUDE.md", ".claude/CLAUDE.md")

# The distribution channels a project may declare in scripts/layout.toml
# [harness].channel. The consumer-side copy lives in the doctor manifest
# (core/scripts/agent-team/doctor-expectations.toml channel_values); test_sync_checks
# gates the pair.
CHANNELS = ("copy", "manifest", "marketplace")
# A tree that serves fewer channels says which in this file, one per line. The
# branch `agent-team` carries it; the reference and the plugins do not.
SERVED_CHANNELS_FILE = "CHANNELS"
# What a copy-channel project does with the harness test suites an install
# lays down: keep them out of git, or commit them beside the engines it owns.
SUITES_IGNORED = "ignored"
SUITES_COMMITTED = "committed"
SUITE_MODES = (SUITES_IGNORED, SUITES_COMMITTED)
# The ignore lines for the suites, beside the runtime block.
SUITES_GITIGNORE_BLOCK = "gitignore-suites.txt"

# The engine sliver — the runtime subtrees that are NOT tool-discovered
# surfaces. Under the marketplace channel materialize.py installs exactly this
# sliver project-side, and package-marketplace.py bundles the same subtrees
# into each plugin's _engine/ payload; one definition keeps the two channels
# from drifting.
ENGINE_SLIVER = (ENGINE_DIR, "schemas/scratch", ".claude/templates")


def mirror_surfaces() -> tuple[tuple[str, str], ...]:
    """Return the (agents_dir, suffix) pair of every tool but Claude: the mirror surfaces."""
    # Shared data only: the checker and the renderer keep their own parsing,
    # so one parsing bug cannot pass both.
    return tuple(
        (row["agents_dir"], row["suffix"])
        for tool, row in TOOLS.items()
        if tool != "claude"
    )


def mirror_body_keys() -> dict[str, str]:
    """Return the body key of every TOML mirror surface, by its agents directory."""
    return {
        row["agents_dir"]: row["body_key"] for row in TOOLS.values() if row["body_key"]
    }


def marketplace_excludes() -> tuple[str, ...]:
    """Return the tool-discovered surface prefixes the marketplace plugin delivers instead of an install."""
    return (
        ".claude/skills/",
        *HOOK_DIRS.values(),
        *(row["agents_dir"] + "/" for row in TOOLS.values()),
    )


# --- helpers ---------------------------------------------------------------
# Build-marker detection table, in priority order (go.mod wins on a target
# carrying more than one marker). Adding a stack is one row.
STACK_MARKERS = (
    ("go", ("go.mod",)),
    ("java-spring-boot", ("build.gradle", "build.gradle.kts", "pom.xml")),
)


def detect_stack(target: str | Path) -> str:
    """Return the stack a target's build marker selects, generic when none is recognized."""
    target = Path(target)
    return next(
        (
            stack
            for stack, markers in STACK_MARKERS
            if any((target / m).is_file() for m in markers)
        ),
        "generic",
    )


# Files an operating system's file browser leaves in a folder it showed.
MACHINE_FILES = frozenset({".DS_Store", "Thumbs.db", "desktop.ini"})


def text_and_newline(path: Path) -> tuple[str, str]:
    """Return a file's text without newline translation, and the line ending it uses."""
    text = path.read_bytes().decode("utf-8")
    return text, "\r\n" if "\r\n" in text else "\n"


def runtime_files(root: Path) -> Iterator[str]:
    """Yield the relative path of every regular runtime file under root, caches, machine files and symlinks excluded."""
    cache_dirs = {"__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache"}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file() or path.suffix == ".pyc":
            continue
        # A file the operating system drops into a folder is no part of it.
        if path.name in MACHINE_FILES:
            continue
        relpath = path.relative_to(root)
        if cache_dirs.intersection(relpath.parts):
            continue
        yield relpath.as_posix()


def read_stamp(path: str | Path, caller: str) -> str:
    """Read a VERSION or VERSION-DATE stamp, whitespace-stripped, and exit loud on absence."""
    path = Path(path)
    if not path.is_file():
        raise SystemExit(f"{caller}: missing {path}")
    value = "".join(path.read_text(encoding="utf-8").split())
    if not value:
        raise SystemExit(f"{caller}: {path} is empty")
    return value


# The one reader of the [harness] table for every producer script. The
# consumer-shipped doctor keeps its own, since it cannot import this module.
# A value of a project file and a folder's name are text the project chose:
# a message carries each without line breaks, control characters and direction
# marks, to these bounds, and names so many entries of a list.
SHOWN_LIMIT = 200
PATH_SHOWN_LIMIT = 1024
NAMES_SHOWN = 8


def load_module(name: str, script: Path) -> ModuleType | None:
    """Load a file of this tree under a name of its own, or return None where it is missing."""
    # For a script whose file name holds a hyphen, or that sits outside the
    # import path. The caller words the refusal: it knows what was left undone.
    spec = importlib.util.spec_from_file_location(name, script)
    if spec is None or spec.loader is None or not script.is_file():
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def plain_char(ch: str) -> bool:
    """Tell whether a character prints on one line and changes no terminal state."""
    # str.isprintable() also refuses every space but the ASCII one; a folder
    # or file name may hold another, such as the no-break or ideographic space.
    return ch.isprintable() or unicodedata.category(ch) == "Zs"


def shown(value: object, limit: int = SHOWN_LIMIT) -> str:
    """Return a value as a message prints it: plain text on one line, cut at the bound."""
    plain = "".join(ch for ch in str(value) if plain_char(ch))
    return plain if len(plain) <= limit else plain[:limit] + "…"


def shown_line(line: str) -> str:
    """Return one line of a message as plain text, its tabs kept and its length as it is."""
    return "\t".join(
        "".join(ch for ch in part if plain_char(ch)) for part in line.split("\t")
    )


def shown_path(path: str | Path) -> str:
    """Return a path as a message prints it."""
    return shown(path, PATH_SHOWN_LIMIT)


def _shown_names(names: list[str]) -> str:
    listed = ", ".join(shown(name) for name in names[:NAMES_SHOWN])
    more = len(names) - NAMES_SHOWN
    return f"{listed} and {more} more" if more > 0 else listed


class LayoutError(Exception):
    """A scripts/layout.toml [harness] table that fails to parse or validate; the message carries no caller prefix.

    The cause and the action are kept apart: a caller's line states the
    cause, then what it left undone, then the action as its own sentence.
    """

    def __init__(self, cause: str, action: str) -> None:
        """Keep the cause, without a closing period, and the action sentence."""
        super().__init__(f"{cause}. {action}")
        self.cause = cause
        self.action = action


@dataclass(frozen=True)
class HarnessLayout:
    """The parsed [harness] table: the channel in force, whether it was declared, the tools, the extensions."""

    # tools is None when absent, so the caller auto-detects.

    channel: str
    channel_declared: bool
    tools: list[str] | None
    extensions: tuple[str, ...]
    # None when the project has not said; the installer then changes nothing.
    suites: str | None = None


def unsafe_extension_path(ext_path: str) -> bool:
    """Report whether an extension path cannot land verbatim in the layout array, a .gitignore line, or a terminal."""
    # tomllib decodes escapes into real bytes, so a control character is a
    # terminal-injection vector; the reader and the recorder share one predicate.
    return (
        not ext_path
        or ext_path == "."
        or any(ch in ext_path for ch in '"[],\\')
        or ext_path != ext_path.strip()
        or not all(plain_char(ch) for ch in ext_path)
        or ".." in Path(ext_path).parts
        or Path(ext_path).is_absolute()
    )


def served_channels(tree: Path = HERE) -> tuple[str, ...]:
    """Return the channels the installer in this tree serves."""
    named = tree / SERVED_CHANNELS_FILE
    if not named.is_file():
        return CHANNELS
    return tuple(named.read_text(encoding="utf-8").split())


def not_served(channel: str) -> str:
    """Return what to run instead for a project whose channel this tree does not serve."""
    if channel == "marketplace":
        return (
            "The project gets its agents from the Claude Code plugin: update "
            "the plugin and run /agent-team:materialize in the project."
        )
    return "Install it from a clone of the reference's main branch."


def read_harness_layout(target: str | Path) -> HarnessLayout:
    """Parse and validate the [harness] table of the target's layout; a missing file is the greenfield default."""
    # A file the parser or a field check rejects raises rather than defaulting,
    # which would install plugin-delivered surfaces into a marketplace project
    # whose declaration just went unreadable.
    lt = Path(target) / "scripts" / "layout.toml"
    if not lt.is_file():
        return HarnessLayout("copy", False, None, ())
    named = shown_path(lt)
    try:
        raw = lt.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise LayoutError(
            f"{named} could not be read ({shown(exc)})",
            "Make the file readable as UTF-8 text.",
        ) from None
    try:
        data = tomllib.loads(raw)
    except tomllib.TOMLDecodeError as exc:
        raise LayoutError(
            f"{named} is not valid TOML ({shown(exc)})",
            "Correct the file where the parser's message points.",
        ) from None
    harness = data.get("harness", {})
    if not isinstance(harness, dict):
        raise LayoutError(
            f"[harness] in {named} is not a table",
            "Write it as the heading [harness] with its keys below.",
        )

    raw_channel = harness.get("channel")
    channel_declared = isinstance(raw_channel, str) and bool(raw_channel)
    channel = raw_channel if channel_declared else "copy"
    if channel not in CHANNELS:
        raise LayoutError(
            f"{named} [harness] channel {shown(repr(channel))} is not one of "
            f"{', '.join(CHANNELS)}",
            "Set the key to one of them.",
        )
    if channel not in served_channels():
        raise LayoutError(
            f"{named} declares the {channel} channel, which this installer "
            "does not serve",
            not_served(channel),
        )

    tools = _declared_tools(named, harness.get("tools"))
    extensions = _declared_extensions(named, harness.get("extensions", []))
    suites = harness.get("suites")
    if suites is not None and suites not in SUITE_MODES:
        raise LayoutError(
            f"{named} [harness] suites {shown(repr(suites))} is not one of "
            f"{', '.join(SUITE_MODES)}",
            "Set the key to one of them, or remove it.",
        )
    return HarnessLayout(channel, channel_declared, tools, extensions, suites)


def _declared_tools(layout: str, raw_tools: object) -> list[str] | None:
    if raw_tools is None:
        return None
    if not (
        isinstance(raw_tools, list)
        and raw_tools
        and all(isinstance(t, str) for t in raw_tools)
    ):
        raise LayoutError(
            f"{layout} [harness] tools is not a non-empty list of strings",
            "Write it as a list of quoted tool names, or remove the key.",
        )
    unknown = sorted(set(raw_tools) - set(ALL_TOOLS))
    if unknown:
        raise LayoutError(
            f"{layout} [harness] tools names unknown tool(s) "
            f"{_shown_names(unknown)}; the tools are {', '.join(ALL_TOOLS)}",
            "Correct each name, or remove it.",
        )
    return raw_tools


def _declared_extensions(layout: str, raw_exts: object) -> tuple[str, ...]:
    if not (isinstance(raw_exts, list) and all(isinstance(e, str) for e in raw_exts)):
        raise LayoutError(
            f"{layout} [harness] extensions is not a list of strings",
            "Write it as a list of quoted paths.",
        )
    bad = [e for e in raw_exts if unsafe_extension_path(e)]
    if bad:
        raise LayoutError(
            f"{layout} [harness] extensions entry {shown(repr(bad[0]))} is empty, "
            "absolute, leads upwards, or carries unsafe characters",
            "Write each entry as a plain path relative to the project's top folder.",
        )
    return tuple(raw_exts)


def _lexically_normalized(path: Path) -> Path:
    """Collapse `.` and `..` segments without touching the filesystem."""
    parts: list[str] = []
    for part in path.parts:
        if part == ".":
            continue
        if part == ".." and parts and parts[-1] != "..":
            parts.pop()
            continue
        parts.append(part)
    return Path(*parts)


def logical_abspath(arg: str | Path) -> Path:
    """Return the absolute path with the shell's logical cwd, so a report prints the path as typed."""
    # $PWD keeps symlinks as entered, where the physical cwd would print
    # /private/tmp on macOS for a /tmp argument.
    path = Path(arg)
    if path.is_absolute():
        return path
    pwd = os.environ.get("PWD")
    try:
        if pwd and Path(pwd).samefile(Path.cwd()):
            return _lexically_normalized(Path(pwd) / arg)
    except OSError:
        pass
    return path.absolute()
