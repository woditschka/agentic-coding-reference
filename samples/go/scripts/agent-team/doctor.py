#!/usr/bin/env python3
"""Validate a project's briefs and runtime wiring against the doctor expectations manifest.

The blocking layer of the harness-project API: existence, required sections,
data slots, naming conventions, and channel invariants. Judgment checks live in
the audit-docs skill.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "doctor.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import argparse
import fnmatch
import importlib
import json
import os
import re
import shlex
import tomllib
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any, Final, Literal, NamedTuple, TypeAlias, TypeGuard

# Bytecode beside the engines is an entry the plugin's checksum list does not
# name, and a stale file can load in place of its source.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True

# The layout checks reuse the engine's own validators, so the doctor and the
# engine cannot disagree on what is accepted. The package is absent when a
# maintainer script loads this module by path, and those checks skip there.
try:
    from grading.config import (
        REVIEWERS,
        load_stack_defaults,
        merged_table,
        shadowed_keys,
        validate_module_rules,
        validate_review,
    )

    GRADING_AVAILABLE = True
except ImportError:
    GRADING_AVAILABLE = False

# The command line alone needs the project rule and the git gateway. A
# maintainer script that loads this module by path has no engine directory on
# its import path and never runs the command line; the command line stops on
# the import error.
try:
    import gitcall
    from project import (
        NO_PROJECT_EXIT,
        SKILLS_FOLDERS,
        NoProjectError,
        copy_state,
        find_project_root,
        printable,
        skills_folders,
    )
except ImportError:
    if __name__ == "__main__":
        raise

if TYPE_CHECKING:
    from grading.config import ReviewConfig

Status: TypeAlias = Literal["PASS", "FAIL", "SKIP", "WARN"]
Table: TypeAlias = Mapping[str, object]
# The parse boundary: what tomllib returns for the harness-owned manifest.
Raw: TypeAlias = dict[str, Any]

PASS: Final[Status] = "PASS"
FAIL: Final[Status] = "FAIL"
SKIP: Final[Status] = "SKIP"
# Advisory: rendered and emitted like the others, never counted toward the exit code.
WARN: Final[Status] = "WARN"

DEFAULT_MANIFEST = Path(__file__).resolve().parent / "doctor-expectations.toml"
_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_BULLET_RE = re.compile(r"^\s*[-*+]\s")
_NON_GOAL_ROW_RE = re.compile(r"^ {0,3}\|\s*NG-[0-9]+\s*\|")
# A gate command splits into words at whitespace and the shell's separators.
_COMMAND_WORD_BREAK = re.compile(r"[\s;&|()]+")
# The directory whose scripts Claude Code's settings register. Claude Code
# protects it from a write by a sandboxed command.
CLAUDE_HOOK_DIRS = (".claude/hooks",)
# A hook command names the project's own hook directory when the path stands
# alone, behind "./", or behind the tool's project variable. A path behind "~",
# "$HOME" or another directory (~/.claude/hooks/x.py, tools/.claude/hooks/x.py)
# is a hook of somebody else and is neither counted nor checked.
_AT_PROJECT_ROOT = (
    r"(?:(?<=\$\{CLAUDE_PROJECT_DIR\}/)|(?<=\$CLAUDE_PROJECT_DIR/)"
    r'|(?<=\$\{CLAUDE_PROJECT_DIR\}"/)|(?<=\$CLAUDE_PROJECT_DIR"/)'
    r'|(?<=\$\{CLAUDE_PROJECT_DIR\}\\"/)|(?<=\$CLAUDE_PROJECT_DIR\\"/)'
    r"|(?<![\w~/.}$\\-])(?:\./)?)"
)
_HOOK_MATCHER_RE = re.compile(_AT_PROJECT_ROOT + r"(\.claude/hooks/[\w./-]+)")
# Any REQ-shaped token, so a near-miss id fails here rather than at the first
# ledger append the record schemas reject.
_REQ_TOKEN_RE = re.compile(r"\bREQ-[A-Z]+-[0-9]+\b")
# A field or parameter table mirrors a source schema and rots with the code.
_FIELD_TABLE_HEADER = re.compile(
    r"\s*\|\s*(fields?|parameters?|params?|arguments?|args?)\s*\|",
    re.IGNORECASE,
)
# Shape only: the value is machine-written from VERSION-DATE, so calendar
# validity is not checked here.
STAMP_LINE = re.compile(r"^<!--\s*harness:")
STAMP_WELL_FORMED = re.compile(r"^<!--\s*harness:\s*(\d{4}-\d{2}-\d{2})\b.*-->\s*$")

# Harness-managed chapters of the project-owned AGENTS.md, matched by exact
# heading; materialize refreshes each in place from the managed-chapter source.
REQUIRED_CHAPTERS = (
    "## Agent Usage (Mandatory)",
    "## Memory",
    "## Writing Standards",
    "## Scratch Directory",
    "## Documentation Updates",
)

# The plugin's list of the engine files its install step copies, with the
# checksum of each; the report names the first few that differ.
ENGINE_CHECKSUMS = "engine.sha256"
SHOWN_ENGINE_COPIES = 5
# The folder the engines import from, and the folder the handoff command
# reads its record types from: in each, every entry the list does not name
# differs too.
ENGINE_DIR = "scripts/agent-team"
SCHEMA_DIR = "schemas/scratch"
# The comparison module beside the hooks: the plugin's copy, in its hooks
# folder, compares; no settings file registers it as a hook.
COMPARISON_MODULE = "engine_copies"
HOOK_HELPER_MODULE = f"{COMPARISON_MODULE}.py"
PLUGIN_HOOK_FOLDER = "hooks"

# The runtime the marketplace plugin supplies; a second copy in the project
# tree loads every skill and agent twice.
MARKETPLACE_PLUGIN_PATHS = (
    ".agents/skills",
    ".claude/skills",
    ".claude/agents",
    ".claude/hooks",
    ".github/agents",
    ".opencode/agents",
    ".vibe/agents",
    ".vibe/hooks",
    ".codex/agents",
    ".codex/hooks",
)
# How many paths a channel failure names; the count carries the rest.
NAMED_PATHS = 5

# The two commands a row names as its action. A copy or manifest project
# carries neither skill: both run from a clone of the reference, with the
# project's path. A plugin carries its own. A row adds what the command does.
RUN_MATERIALIZE = (
    "Run /materialize from a clone of the reference, or "
    "/agent-team:materialize on a plugin install"
)
RUN_INIT = (
    "Run /init from a clone of the reference, or /agent-team:init on a plugin install"
)

# Mistral Vibe reads the skills from .agents/skills itself, and asks before a
# shell command outside its allow-list. The project-owned config file
# pre-approves the handoff engine. An older install's file also names the
# Claude folder in skill_paths, which is no longer needed.
VIBE_TOOL = "vibe"
# The one tool a marketplace plugin serves.
PLUGIN_TOOL = "claude"
VIBE_CONFIG = ".vibe/config.toml"
VIBE_ENGINE_COMMAND = "python3 scripts/agent-team/handoff.py"
# The project-owned hook file is never overwritten, so a project that chose
# Vibe before a later hook shipped lacks its entry.
VIBE_HOOKS = ".vibe/hooks.toml"
# Vibe refuses an agent file whose `active_model` the session does not define.
# Vibe 3.2.5 builds in this one alias (DEFAULT_MODELS) and merges a project's
# entries with it; any other alias needs a [[models]] entry, which the
# project-owned config carries from /init and an older project lacks.
VIBE_BUILT_IN_ALIASES = ("mistral-large-4-0",)
# The longest alias a row quotes; a longer one is cut.
VIBE_ALIAS_SHOWN = 80
# The guards a Vibe project registers beyond the stop guard, each a `pre_tool`
# entry. Vibe's hooks fail open, so an entry denies only when it is `strict`.
VIBE_GUARD_EVENT = "pre_tool"


@dataclass(frozen=True)
class VibeGuard:
    """One guard entry: the tool it is registered on, its script, and what a session can do without it."""

    # The tool's short name. Vibe skips a hook whose `match` names no tool
    # and says nothing, so an entry that misses the tool is no guard.
    match: str
    # Relative to the project root, as the hook command names it.
    script: str
    exposure: str


VIBE_GUARDS = (
    VibeGuard(
        match="agents_send_message",
        script=".claude/hooks/sendmessage-continue-only.py",
        exposure="hand new work to an existing subagent by message",
    ),
    VibeGuard(
        match="agents_spawn",
        script=".vibe/hooks/vibe_spawn_guard.py",
        exposure="start a harness agent without its definition",
    ),
)

# Codex CLI runs a project hook from .codex/hooks.json, holds a default cap
# on open agents, and reads AGENTS.override.md in place of AGENTS.md. Two
# project-owned files answer the first two: the hook file, and a config file
# that raises the agent cap. Where its skills sit is the skills-tree check's.
CODEX_TOOL = "codex"
CODEX_CONFIG = ".codex/config.toml"
CODEX_HOOKS = ".codex/hooks.json"
CODEX_RULES_OVERRIDE = "AGENTS.override.md"
# Codex CLI 0.177.3: the bytes of project rules files one session reads
# (project_doc_max_bytes), and the agents one session holds open by default.
CODEX_RULES_FILE_BYTES = 32 * 1024
CODEX_DEFAULT_OPEN_AGENTS = 6
CODEX_AGENT_CAP_KEYS = (
    "agents.max_concurrent_threads_per_session",
    "agents.max_threads",
)
# The spawn tool as a hook payload names it: under the second tool
# generation, under the first, and bare. The scaffolded matcher joins these
# three names, and a suite holds the two to each other.
CODEX_SPAWN_TOOLS = (
    "collaborationspawn_agent",
    "multi_agent_v1spawn_agent",
    "spawn_agent",
)
CODEX_AGENT_GUARD = ".codex/hooks/codex_agent_guard.py"
CODEX_LOG_GUARD = ".claude/hooks/handoff-log-guard.py"
CODEX_STOP_GUARD = ".claude/hooks/intake-stop-guard.py"
# A matcher is project-supplied text: one longer than this is not read.
CODEX_MATCHER_CHARS = 512
# The agent guard answers in the mode its one argument names, and reads an
# absent or unknown argument as the spawn mode. An entry that names the
# script without its mode therefore runs the spawn guard: on the patch tool
# it denies every patch, and at session start it prints a denial as context.
CODEX_SPAWN_MODE = "spawn"
CODEX_GUARD_MODES = (CODEX_SPAWN_MODE, "patch", "session")
# A hook command is read as the shell splits it, and never run. A run of the
# guard is a simple command that names the script, or a variable assigned its
# path, after an interpreter or as its first word. The mode is the word after.
_CODEX_PUNCTUATION = frozenset("();<>|&")
_CODEX_COMMAND_BREAKS = frozenset({"{", "}", "then", "else", "do"})
_CODEX_LEADING_WORDS = frozenset({"if", "elif", "while", "!", "exec", "env", "command"})
_CODEX_INTERPRETER = re.compile(r"(?:.*/)?python[0-9.]*")
_CODEX_ASSIGNMENT = re.compile(r"([A-Za-z_]\w*)=(.*)", re.DOTALL)
_CODEX_VARIABLE = re.compile(r"\$(?:(\w+)|\{(\w+)\})")


@dataclass(frozen=True)
class CodexGuard:
    """One guard entry: its event, the tools its matcher must select, its script, and what a session can do without it."""

    event: str
    # Empty for an event that selects no tool: any entry of the event counts.
    tools: tuple[str, ...]
    # Relative to the project root, as the hook command names it.
    script: str
    exposure: str
    # The argument the command passes the script; empty for a script that
    # takes none.
    mode: str = ""


CODEX_GUARDS = (
    CodexGuard(
        event="PreToolUse",
        tools=CODEX_SPAWN_TOOLS,
        script=CODEX_AGENT_GUARD,
        exposure="start a harness agent without its definition",
        mode=CODEX_SPAWN_MODE,
    ),
    CodexGuard(
        event="PreToolUse",
        tools=("apply_patch",),
        script=CODEX_AGENT_GUARD,
        exposure="let an agent that changes no file use the patch tool",
        mode="patch",
    ),
    CodexGuard(
        event="PreToolUse",
        tools=("apply_patch", "Bash"),
        script=CODEX_LOG_GUARD,
        exposure="write the handoff log without the engine",
    ),
    CodexGuard(
        event="Stop",
        tools=(),
        script=CODEX_STOP_GUARD,
        exposure="end a turn while the router names a dispatch",
    ),
    CodexGuard(
        event="SessionStart",
        tools=(),
        script=CODEX_AGENT_GUARD,
        exposure="start without the rule and the roster for starting agents",
        mode="session",
    ),
)

# Harness runtime content: never tracked by git on the manifest and
# marketplace channels, never ignored by it on the copy channel. The consumer
# .gitignore block is rendered from this list.
RUNTIME_PATHS = [
    ".agents/skills",
    ".claude/skills",
    ".claude/agents",
    ".claude/hooks",
    ".claude/templates",
    ".github/agents",
    ".opencode/agents",
    ".vibe/agents",
    ".vibe/hooks",
    ".codex/agents",
    ".codex/hooks",
    "schemas/scratch",
    "scripts/agent-team",
]

# Every roster reviewer states the dispatch-event contract; without
# dispatch-start it never appends its start record, and truncation detection
# is blind to it.
_REQUIRED_REVIEWER_TOKENS = ("dispatch-start", "review-workflow")

# The retired working-memory file a reviewer body must never instruct reading;
# a project-owned reviewer written against an older harness may still name it.
# The bare slug matches with or without the .md suffix. design-block is not
# forbidden: every reviewer reads the ledger that holds it.
_FORBIDDEN_REVIEWER_REFS = ("implementation-plan",)


class Result(NamedTuple):
    """One check row: its status, the check name or checked path, and the detail."""

    status: Status
    check: str
    detail: str


def passed(check: str, detail: str) -> Result:
    """Build a passing row."""
    return Result(PASS, check, detail)


def failed(check: str, detail: str) -> Result:
    """Build a failing row."""
    return Result(FAIL, check, detail)


def skipped(check: str, detail: str) -> Result:
    """Build a skipped row."""
    return Result(SKIP, check, detail)


def warned(check: str, detail: str) -> Result:
    """Build an advisory row."""
    return Result(WARN, check, detail)


class Slot(NamedTuple):
    """A data slot: a section whose body must match a pattern."""

    section: str
    must_match: re.Pattern[str]


class Budget(NamedTuple):
    """A word ceiling and the layout key that may raise it."""

    max_words: int
    override_key: str | None


@dataclass(frozen=True, slots=True)
class FileSpec:
    """One roster entry: a brief, or the decision-log directory when `directory` is set."""

    path: str
    template: str
    directory: bool
    entry_pattern: re.Pattern[str] | None
    required_sections: tuple[str, ...]
    slots: tuple[Slot, ...]
    budget: Budget | None


class AgentSurface(NamedTuple):
    """Where one tool keeps an agent body: the path around the agent's name."""

    prefix: str
    suffix: str

    @property
    def directory(self) -> str:
        """Return the agent directory, relative to the project root."""
        return self.prefix.rstrip("/")

    def body_path(self, name: str) -> str:
        """Return the body path for one agent name."""
        return f"{self.prefix}{name}{self.suffix}"

    def agent_name(self, filename: str) -> str | None:
        """Return the agent name a body file carries, or None when the file is not a body."""
        if not filename.endswith(self.suffix):
            return None
        return filename[: -len(self.suffix)] if self.suffix else filename


@dataclass(frozen=True, slots=True)
class ReviewerSpec:
    """The reviewer floor, the name shape, and each tool's agent surface."""

    floor: tuple[str, ...]
    name_pattern: re.Pattern[str]
    surfaces: Mapping[str, AgentSurface]


@dataclass(frozen=True, slots=True)
class Manifest:
    """The expectations manifest, parsed once."""

    spec_version: str
    project_data_path: str
    required_keys: tuple[str, ...]
    channel_values: tuple[str, ...]
    reviewers: ReviewerSpec | None
    req_id_pattern: re.Pattern[str]
    design_doc: str
    prd: str
    handbook_denylist: tuple[str, ...]
    required_gate_verbs: tuple[str, ...]
    full_rebuild_tokens: tuple[str, ...]
    files: tuple[FileSpec, ...]


class LayoutFault(NamedTuple):
    """Why the project's layout could not be read."""

    kind: Literal["missing", "unparseable"]
    detail: str


@dataclass(frozen=True, slots=True)
class Project:
    """The project under check, with its layout read once and its declarations resolved."""

    root: Path
    layout_file: Path
    layout: Table
    layout_fault: LayoutFault | None
    channel: str | None
    extensions: tuple[str, ...]


def read_manifest(path: Path) -> Manifest:
    """Parse the expectations manifest into its record."""
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    project_data = raw["project_data"]
    cross_doc = raw["cross_doc"]
    reviewers = raw.get("reviewers")
    return Manifest(
        spec_version=raw["spec_version"],
        project_data_path=project_data["path"],
        required_keys=tuple(project_data["required_keys"]),
        channel_values=tuple(project_data["channel_values"]),
        reviewers=None if reviewers is None else _reviewer_spec(reviewers),
        req_id_pattern=re.compile(cross_doc["req_id_pattern"]),
        design_doc=cross_doc["source"],
        prd=cross_doc["defined_in"],
        handbook_denylist=tuple(raw["handbook"]["denylist"]),
        required_gate_verbs=_required_gate_verbs(raw.get("gate")),
        full_rebuild_tokens=_full_rebuild_tokens(raw.get("gate")),
        files=tuple(_file_spec(entry) for entry in raw["file"]),
    )


def _reviewer_spec(raw: Raw) -> ReviewerSpec:
    tool_dirs = raw["tool_dirs"]
    if not isinstance(tool_dirs, dict):
        raise TypeError(
            "[reviewers] tool_dirs is not a table, so the reviewer checks cannot run"
        )
    surfaces = {
        tool: AgentSurface(*template.split("{name}"))
        for tool, template in tool_dirs.items()
    }
    return ReviewerSpec(
        floor=tuple(raw["floor"]),
        name_pattern=re.compile(raw["name_pattern"]),
        surfaces=surfaces,
    )


def _required_gate_verbs(gate: object) -> tuple[str, ...]:
    """Return the manifest's required gate verbs; absent means none, a wrong shape is a manifest defect."""
    if gate is None:
        return ()
    if not isinstance(gate, dict):
        raise TypeError(f"[gate] is {gate!r}, where a table is expected")
    verbs = gate.get("required_verbs", [])
    if not isinstance(verbs, list) or not all(
        isinstance(verb, str) and verb for verb in verbs
    ):
        raise TypeError(
            f"[gate] required_verbs is {verbs!r}, where a list of non-empty strings is expected"
        )
    return tuple(verbs)


def _full_rebuild_tokens(gate: object) -> tuple[str, ...]:
    """Return the manifest's full-rebuild command tokens; absent means none."""
    tokens = gate.get("full_rebuild_tokens", []) if isinstance(gate, dict) else []
    if not (isinstance(tokens, list) and all(isinstance(t, str) for t in tokens)):
        raise TypeError(
            f"[gate] full_rebuild_tokens is {tokens!r}, where a list of strings is expected"
        )
    return tuple(tokens)


def _file_spec(entry: Raw) -> FileSpec:
    entry_pattern = entry.get("entry_pattern")
    if entry.get("directory") and entry_pattern is None:
        raise TypeError(
            f"[[file]] {entry['path']} is a directory entry and has no entry_pattern"
        )
    max_words = entry.get("max_words")
    if max_words is not None and not isinstance(max_words, int):
        raise TypeError(
            f"[[file]] max_words is {max_words!r}, where a whole number is expected"
        )
    override_key = entry.get("budget_override_key")
    return FileSpec(
        path=entry["path"],
        template=entry["template"],
        directory=bool(entry.get("directory")),
        entry_pattern=None if entry_pattern is None else re.compile(entry_pattern),
        required_sections=tuple(entry.get("required_sections", ())),
        slots=tuple(
            Slot(slot["section"], re.compile(slot["must_match"]))
            for slot in entry.get("slots", ())
        ),
        budget=None if max_words is None else Budget(max_words, override_key),
    )


def read_project(manifest: Manifest, root: Path) -> Project:
    """Read the project's layout once and resolve the declarations later checks key on."""
    layout_file = root / manifest.project_data_path
    layout, fault = _read_layout(layout_file)
    return Project(
        root=root,
        layout_file=layout_file,
        layout=layout,
        layout_fault=fault,
        channel=declared_channel(manifest, layout),
        extensions=declared_extensions(layout),
    )


class NotUtf8Error(Exception):
    """A project file a check reads as text is not UTF-8."""

    def __init__(self, path: Path) -> None:
        """Record the file."""
        self.path = path
        super().__init__(f"{path} is not UTF-8 text")


def _text(path: Path) -> str:
    """Return the file's text; raise NotUtf8Error naming it when it is not UTF-8."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise NotUtf8Error(path) from exc


def _names_document(name: str, text: str) -> bool:
    """Return whether the text names the document, apart from a longer file name that ends in it."""
    return re.search(rf"(?<![\w.-]){re.escape(name)}(?![\w-]|\.\w)", text) is not None


def _read_layout(path: Path) -> tuple[Table, LayoutFault | None]:
    if not path.is_file():
        return {}, LayoutFault("missing", "")
    try:
        return tomllib.loads(path.read_text(encoding="utf-8")), None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        return {}, LayoutFault("unparseable", str(exc))


def declared_channel(manifest: Manifest, layout: Table) -> str | None:
    """Return the declared channel when it is one the manifest allows."""
    channel = lookup(layout, "harness.channel")
    if isinstance(channel, str) and channel in manifest.channel_values:
        return channel
    return None


def declared_extensions(layout: Table) -> tuple[str, ...]:
    """Return the declared extension paths when the declaration is well-formed."""
    extensions = lookup(layout, "harness.extensions")
    return tuple(extensions) if _is_string_list(extensions) else ()


def _is_string_list(value: object) -> TypeGuard[list[str]]:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def lookup(table: Table, dotted: str) -> object:
    """Return the value at a dotted key path, or None when any step is absent."""
    node: object = table
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def parse_sections(text: str) -> dict[str, str]:
    """Map each `## ` heading to its body text."""
    sections: dict[str, str] = {}
    current: str | None = None
    lines: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(lines)
            current = line[3:].strip()
            lines = []
        elif current is not None:
            lines.append(line)
    if current is not None:
        sections[current] = "\n".join(lines)
    return sections


def unfenced_lines(lines: Sequence[str]) -> Iterator[tuple[int, str]]:
    """Yield each line outside a fenced code block with its index; a fence line is never yielded."""
    in_fence = False
    for index, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            yield index, line


def count_words(text: str) -> int:
    """Count words as `wc -w` does, after stripping HTML comments."""
    stripped = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    return len(stripped.split())


def check_project_data(manifest: Manifest, project: Project) -> list[Result]:
    """Check the layout's [harness] declarations against the manifest."""
    rel = manifest.project_data_path
    fault = project.layout_fault
    if fault is not None:
        if fault.kind == "missing":
            return [
                failed(
                    "project-data",
                    f"{rel} does not exist, so the project's harness "
                    f"declarations were not checked. {RUN_INIT}, which "
                    "scaffolds the file.",
                )
            ]
        return [
            failed(
                "project-data",
                f"{rel} is not valid TOML ({fault.detail}), so the project's "
                "harness declarations were not checked. Correct the file at "
                "the place the parser names.",
            )
        ]
    layout = project.layout
    results = [_required_key_result(rel, layout, key) for key in manifest.required_keys]
    declarations = (
        _channel_result(manifest, layout),
        _spec_version_result(manifest, layout),
        _extensions_result(layout),
        _auto_grade_result(layout),
    )
    results.extend(result for result in declarations if result is not None)
    return results


def _required_key_result(rel: str, layout: Table, dotted: str) -> Result:
    value = lookup(layout, dotted)
    if value is None:
        return failed(
            "project-data", f"{rel} has no key {dotted}. Add the key to that file."
        )
    return passed("project-data", f"{dotted} = {value}")


def _channel_result(manifest: Manifest, layout: Table) -> Result | None:
    channel = lookup(layout, "harness.channel")
    if channel is None or declared_channel(manifest, layout) is not None:
        return None
    return failed(
        "project-data",
        f"harness.channel is {channel!r} in {manifest.project_data_path}, "
        f"which is not one of {', '.join(manifest.channel_values)}. Set the "
        "key to the channel the project installs from.",
    )


def _spec_version_result(manifest: Manifest, layout: Table) -> Result | None:
    declared = lookup(layout, "harness.spec_version")
    if declared is None or declared == manifest.spec_version:
        return None
    return failed(
        "project-data",
        f"harness.spec_version is {declared} in {manifest.project_data_path}, "
        f"and the installed harness is at {manifest.spec_version}. "
        f"{RUN_MATERIALIZE}, then set the key to {manifest.spec_version} if "
        "it still differs.",
    )


def _extensions_result(layout: Table) -> Result | None:
    extensions = lookup(layout, "harness.extensions")
    if extensions is None or _is_string_list(extensions):
        return None
    return failed(
        "project-data",
        "harness.extensions is not a list of paths. Write it as a list of "
        "quoted paths, each relative to the project's top folder.",
    )


def _auto_grade_result(layout: Table) -> Result | None:
    # The router fails open on a non-boolean, so a quoted "false" would keep
    # grading on; this is where the typo is fixable.
    auto_grade = lookup(layout, "harness.auto_grade")
    if auto_grade is None or isinstance(auto_grade, bool):
        return None
    return failed(
        "project-data",
        f"harness.auto_grade is {auto_grade!r}, where true or false is "
        "expected, so grading stays on. Write the value without quotes.",
    )


def check_file_entry(spec: FileSpec, root: Path) -> list[Result]:
    """Check one roster entry: presence, required sections, and filled slots."""
    if spec.directory:
        return check_directory_entry(spec, root)
    rel = spec.path
    path = root / rel
    if not path.is_file():
        return [failed(rel, _absent_roster_entry("this file", spec))]
    sections = parse_sections(_text(path))
    results = [passed(rel, "exists")]
    results.extend(
        _section_result(rel, sections, name) for name in spec.required_sections
    )
    results.extend(
        result
        for slot in spec.slots
        if (result := _slot_result(rel, sections, slot)) is not None
    )
    return results


def _absent_roster_entry(what: str, spec: FileSpec) -> str:
    return (
        f"{what} does not exist. Create it from the doctor skill's template "
        f"{spec.template}, as that skill's Remedies section describes."
    )


def _section_result(rel: str, sections: Mapping[str, str], name: str) -> Result:
    if name in sections:
        return passed(rel, f"section '{name}' present")
    return failed(
        rel,
        f"the section '## {name}' is not in this file. Add the heading with "
        "its content; the file's template shows the form.",
    )


def _slot_result(rel: str, sections: Mapping[str, str], slot: Slot) -> Result | None:
    body = sections.get(slot.section)
    if body is None:
        return None
    if slot.must_match.search(body):
        return passed(rel, f"slot in '{slot.section}' filled")
    return failed(
        rel,
        f"the section '{slot.section}' does not hold the data the harness "
        f"reads from it, a match of the pattern {slot.must_match.pattern}. "
        "Fill it in as that section of the doctor skill's template shows.",
    )


def check_directory_entry(spec: FileSpec, root: Path) -> list[Result]:
    """Check a directory entry: present, with a README and conforming entry names."""
    rel = spec.path
    path = root / rel
    if not path.is_dir():
        return [failed(rel, _absent_roster_entry("this folder", spec))]
    results = [passed(rel, "exists")]
    if (path / "README.md").is_file():
        results.append(passed(rel, "README.md present"))
    else:
        results.append(failed(rel, _absent_roster_entry("its README.md", spec)))
    entries = (
        child
        for child in sorted(path.iterdir())
        if child.name != "README.md" and child.name.endswith(".md")
    )
    results.extend(_entry_name_result(rel, spec, child.name) for child in entries)
    return results


def _entry_name_result(rel: str, spec: FileSpec, name: str) -> Result:
    if spec.entry_pattern is not None and spec.entry_pattern.match(name):
        return passed(rel, f"{name} conforms")
    return failed(
        rel,
        f"{name} does not follow this folder's naming. Rename it to the "
        "form YYYY-MM-DD-words-with-hyphens.md.",
    )


def check_cross_doc(manifest: Manifest, root: Path) -> list[Result]:
    """Check that every requirement id the design doc cites is defined in the PRD, and well-formed."""
    source = root / manifest.design_doc
    target = root / manifest.prd
    if not source.is_file() or not target.is_file():
        return [skipped("cross-doc", "source or target missing (reported above)")]
    pattern = manifest.req_id_pattern
    source_text = _text(source)
    target_text = _text(target)
    cited = set(pattern.findall(source_text))
    defined = set(pattern.findall(target_text))
    results: list[Result] = []
    malformed = sorted(
        {
            token
            for text in (source_text, target_text)
            for token in _REQ_TOKEN_RE.findall(text)
            if not pattern.fullmatch(token)
        }
    )
    if malformed:
        results.append(
            failed(
                "cross-doc",
                f"{len(malformed)} requirement id(s) are not of the form "
                "REQ-<LETTERS>-<3 digits>, which the handoff records "
                f"require: {', '.join(malformed)}. Correct each in "
                f"{manifest.design_doc} and {manifest.prd}.",
            )
        )
    unknown = sorted(cited - defined)
    if unknown:
        results.append(
            failed(
                "cross-doc",
                f"{manifest.design_doc} cites {len(unknown)} requirement "
                f"id(s) that {manifest.prd} does not define: "
                f"{', '.join(unknown)}. Define each in {manifest.prd}, or "
                "correct the citation.",
            )
        )
    if not results:
        results.append(
            passed("cross-doc", f"{len(cited)} REQ-ID citation(s), all defined")
        )
    return results


def check_handbook_refs(manifest: Manifest, root: Path) -> list[Result]:
    """Fail each roster file that references a harness-owned handbook document."""
    names = manifest.handbook_denylist
    results = [
        failed(
            "handbook-refs",
            f"{file.relative_to(root)} names handbook document(s) of the "
            f"harness, which the project does not hold: {', '.join(hits)}. Remove "
            "each reference, and write the rule it needs into the file itself.",
        )
        for file in _roster_files(manifest, root)
        if (
            hits := sorted(
                {name for name in names if _names_document(name, _text(file))}
            )
        )
    ]
    if not results:
        return [passed("handbook-refs", "no roster file references handbook documents")]
    return results


def _roster_files(manifest: Manifest, root: Path) -> Iterator[Path]:
    for spec in manifest.files:
        path = root / spec.path
        if spec.directory:
            yield from sorted(path.glob("*.md")) if path.is_dir() else ()
        elif path.is_file():
            yield path


def check_handbook_docs_absent(manifest: Manifest, root: Path) -> list[Result]:
    """Fail when docs/ carries a harness-owned handbook document of its own."""
    docs = root / "docs"
    stale = sorted(
        name for name in manifest.handbook_denylist if (docs / name).is_file()
    )
    if stale:
        return [
            failed(
                "handbook-docs",
                f"docs/ holds {len(stale)} handbook document(s) of the "
                f"harness: {', '.join(stale)}. Remove them from docs/; the "
                "harness or its reference repository holds the current copy.",
            )
        ]
    return [passed("handbook-docs", "no harness-owned handbook docs in docs/")]


def check_channel_invariants(project: Project) -> list[Result]:
    """Check the channel's runtime invariants: committed in full, nothing beside the plugin, nothing tracked out-of-band."""
    channel = project.channel
    if channel is None:
        return [skipped("channel", "channel undeclared (reported above)")]
    extensions = [path.rstrip("/") for path in project.extensions]
    if channel == "copy":
        return [_committed_runtime(project, extensions)]
    if channel == "marketplace":
        present = _runtime_on_disk(project.root, extensions)
        if present:
            return [
                failed(
                    "channel",
                    f"the project holds {len(present)} harness runtime "
                    "file(s) that the plugin also supplies, so each loads "
                    f"twice: {', '.join(present[:NAMED_PATHS])}. Delete them, "
                    "or list the project's own in [harness] extensions.",
                )
            ]
    tracked = _tracked_runtime(project.root)
    if tracked is None:
        return [skipped("channel", "git unavailable; untracked invariant not verified")]
    tracked = [path for path in tracked if not _under_extension(path, extensions)]
    if tracked:
        return [
            failed(
                "channel",
                f"git tracks {len(tracked)} harness runtime file(s), and the "
                f"{channel} channel keeps the runtime out of git: "
                f"{', '.join(tracked[:NAMED_PATHS])}. Remove each from git's "
                "index and keep the file, or list the project's own in "
                "[harness] extensions.",
            )
        ]
    detail = f"{channel} channel: no harness runtime files tracked"
    if extensions:
        detail += f"; {len(extensions)} declared extension(s) kept tracked"
    return [passed("channel", detail)]


def _committed_runtime(project: Project, extensions: Sequence[str]) -> Result:
    ignored = _ignored_runtime(project.root)
    if ignored is None:
        return skipped("channel", "git unavailable; ignored runtime not verified")
    suites_ignored = lookup(project.layout, "harness.suites") == "ignored"
    ignored = [
        path
        for path in ignored
        if not _under_extension(path, extensions)
        and not _ignored_by_design(path, suites_ignored=suites_ignored)
    ]
    if ignored:
        return failed(
            "channel",
            f"git ignores {len(ignored)} harness runtime file(s), so a commit "
            f"leaves them out of the copy channel: {_with_origins(project.root, ignored[:NAMED_PATHS])}. "
            "Remove those ignore lines (/materialize proposes it), "
            "then commit the runtime. Move a file that is the project's own "
            "out of the harness's folders.",
        )
    return passed("channel", "copy channel: git ignores no harness runtime file")


# The names an editor, a merge or the interpreter gives a file beside the
# one it works on. The harness ships no file by such a name.
EDITOR_LEFTOVER_SUFFIXES = (".pyc", "~", ".orig", ".rej", ".bak", ".swp", "Thumbs.db")


def _ignored_by_design(path: str, *, suites_ignored: bool) -> bool:
    # Bytecode, a hidden file and an editor's leftover are never runtime, and
    # a project ignores them by name wherever they appear.
    parts = Path(path).parts
    if path.endswith(EDITOR_LEFTOVER_SUFFIXES) or any(
        part == "__pycache__" or part.startswith(".") for part in parts[1:]
    ):
        return True
    return suites_ignored and _is_suite_file(path)


def _is_suite_file(path: str) -> bool:
    return any(
        path.startswith(spec + "/") or fnmatch.fnmatchcase(path, spec)
        for spec in SUITE_PATHSPECS
    )


def _under_extension(path: str, extensions: Sequence[str]) -> bool:
    return any(path == ext or path.startswith(ext + "/") for ext in extensions)


def _runtime_on_disk(root: Path, extensions: Sequence[str]) -> list[str]:
    # Presence on disk, not git status: an untracked copy loads twice as well.
    return [
        rel
        for base in MARKETPLACE_PLUGIN_PATHS
        for rel in _files_under(root, base)
        if not _under_extension(rel, extensions)
        and not _ignored_by_design(rel, suites_ignored=False)
    ]


def _files_under(root: Path, base: str) -> Iterator[str]:
    # A link is named and never followed: a linked runtime folder may lead
    # anywhere, the file system root included.
    top = root / base
    if top.is_symlink():
        yield base
        return
    found: list[str] = []
    for parent, dirs, files in os.walk(top, followlinks=False):
        here = Path(parent)
        linked = [name for name in dirs if (here / name).is_symlink()]
        found.extend((here / name).relative_to(root).as_posix() for name in files)
        found.extend((here / name).relative_to(root).as_posix() for name in linked)
    yield from sorted(found)


def _tracked_runtime(root: Path) -> list[str] | None:
    return _git_listed(gitcall.tracked_files, root, RUNTIME_PATHS)


def _with_origins(root: Path, paths: Sequence[str]) -> str:
    # Each path with the ignore file and line that hides it, as git reports
    # them; a path git gives no rule for stands alone.
    origins = _ignore_origins(root, paths)
    return ", ".join(
        f"{path} ({origins[path]})" if path in origins else path for path in paths
    )


def _ignore_origins(root: Path, paths: Sequence[str]) -> dict[str, str]:
    # One record per path: source, line, pattern, path, each NUL-terminated.
    try:
        rules = gitcall.reported_ignore_rules(paths, root)
    except OSError:
        return {}
    return {rule.path: f"{rule.source}:{rule.line}" for rule in rules if rule.source}


def _ignored_runtime(root: Path) -> list[str] | None:
    # Git's own evaluation: an ignore file at any level and a re-include
    # line both decide, and a tracked file is never listed. The roster names
    # the folders the harness owns, so a listed path is a runtime file whatever
    # rule ignores it; the caller sets aside a stray name.
    return _git_listed(gitcall.ignored_untracked_files, root, RUNTIME_PATHS)


def _git_listed(
    listing: Callable[[Sequence[str], Path], list[str] | None],
    root: Path,
    pathspecs: Sequence[str],
) -> list[str] | None:
    # The files one listing names under the pathspecs; None outside a git
    # work tree or without git. Git spells each name as stored, not quoted.
    try:
        return listing(pathspecs, root)
    except OSError:
        return None


# What a copy-channel project does with the installed test suites, and where
# they sit. The pathspecs match the ignore lines an install writes.
SUITE_MODES = ("ignored", "committed")
SUITE_PATHSPECS = (
    "scripts/agent-team/tests",
    ".claude/hooks/test_*.py",
    ".vibe/hooks/test_*.py",
    ".codex/hooks/test_*.py",
)


def check_suites(project: Project) -> list[Result]:
    """Hold a copy-channel project to what it declared about the installed test suites."""
    mode = lookup(project.layout, "harness.suites")
    if project.channel != "copy" or mode is None:
        return []
    if mode not in SUITE_MODES:
        return [
            failed(
                "suites",
                f"harness.suites is {mode!r}, which is not one of "
                f"{', '.join(SUITE_MODES)}. Set the key to one of them.",
            )
        ]
    return [
        _committed_suites(project) if mode == "committed" else _ignored_suites(project)
    ]


def _committed_suites(project: Project) -> Result:
    # Ignore lines an earlier "ignored" wrote keep the suites out of git.
    ignored = _git_listed(
        gitcall.ignored_untracked_files, project.root, SUITE_PATHSPECS
    )
    if ignored:
        return warned(
            "suites",
            f"git ignores {len(ignored)} suite file(s), and harness.suites "
            'is "committed". Remove the suite lines from .gitignore, then '
            "add the files with git add.",
        )
    return passed("suites", "committed with the runtime")


def _ignored_suites(project: Project) -> Result:
    tracked = _git_listed(gitcall.tracked_files, project.root, SUITE_PATHSPECS)
    if tracked is None:
        return skipped("suites", "not a git work tree — tracked suites not checked")
    if tracked:
        return warned(
            "suites",
            f"git tracks {len(tracked)} suite file(s), and harness.suites "
            'is "ignored". Untrack them with git rm -r --cached '
            "--ignore-unmatch -- " + " ".join(f"'{spec}'" for spec in SUITE_PATHSPECS),
        )
    return passed("suites", "ignored, none tracked")


def check_reviewer_roster(manifest: Manifest, project: Project) -> list[Result]:
    """Check the reviewer roster: the floor's bodies, each declared extra, and undeclared bodies."""
    spec = manifest.reviewers
    if spec is None:
        return [skipped("reviewer-roster", "manifest declares no [reviewers] floor")]
    fault = project.layout_fault
    if fault is not None:
        rel = manifest.project_data_path
        return [skipped("reviewer-roster", f"{rel} {fault.kind} (reported above)")]
    extras_value = lookup(project.layout, "harness.extra_reviewers")
    names: object = [] if extras_value is None else extras_value
    if not _is_string_list(names):
        return [
            failed(
                "reviewer-roster",
                "harness.extra_reviewers is not a list of reviewer names. "
                "Write it as a list of quoted names.",
            )
        ]
    extras, results = _declared_extras(spec, names)
    tools, tool_results = _declared_tools(spec, project)
    results.extend(tool_results)
    if not tools:
        # With no surface the body loops run zero times, and a declared,
        # bodyless extra would pass silently.
        results.append(
            failed(
                "reviewer-roster",
                "harness.tools names no tool the harness knows, so no "
                "reviewer definition was checked. Correct the [harness] "
                f"tools list in {manifest.project_data_path}.",
            )
        )
        return results
    floor_results = _floor_body_results(spec, project, tools)
    if floor_results is None:
        results.append(
            skipped(
                "reviewer-roster",
                "no agent directories present — runtime not materialized in tree",
            )
        )
        return results
    results.extend(floor_results)
    results.extend(_extra_body_results(spec, project, extras, tools))
    results.extend(_undeclared_body_results(spec, project.root, {*spec.floor, *extras}))
    return results


def _declared_extras(
    spec: ReviewerSpec, names: Sequence[str]
) -> tuple[list[str], list[Result]]:
    results = [
        failed(
            "reviewer-roster",
            f"the extra reviewer's name {name!r} does not end in -reviewer. "
            "Rename it in harness.extra_reviewers and in its definition file.",
        )
        for name in names
        if not spec.name_pattern.match(name)
    ]
    shaped = [name for name in names if spec.name_pattern.match(name)]
    results.extend(
        failed(
            "reviewer-roster",
            f"{name!r} is one of the reviewers every project has, and "
            "harness.extra_reviewers lists it. Remove it from that list.",
        )
        for name in shaped
        if name in spec.floor
    )
    return [name for name in shaped if name not in spec.floor], results


def _declared_tools(
    spec: ReviewerSpec, project: Project
) -> tuple[list[str], list[Result]]:
    # An unknown name is a typo, and filtering it silently would let
    # materialize skip that tool while this check passes.
    value = lookup(project.layout, "harness.tools")
    if value is not None and not _is_string_list(value):
        # A malformed list is the project's typo, not an absent key: reading
        # it as the surfaces on disk would pass a roster materialize refuses.
        malformed = failed(
            "reviewer-roster",
            f"harness.tools is {value!r}, where a list of tool names is "
            "expected. Write it as a list of quoted names from "
            f"{', '.join(sorted(spec.surfaces))}.",
        )
        return _installed_tools(spec, project.root), [malformed]
    tools = value if _is_string_list(value) else _installed_tools(spec, project.root)
    results = [
        failed(
            "reviewer-roster",
            f"harness.tools names {tool!r}, which is not one of "
            f"{', '.join(sorted(spec.surfaces))}. Correct the name or remove it.",
        )
        for tool in tools
        if tool not in spec.surfaces
    ]
    return [tool for tool in tools if tool in spec.surfaces], results


def _installed_tools(spec: ReviewerSpec, root: Path) -> list[str]:
    # An absent or malformed list means the surfaces on disk, as materialize
    # reads it: an upgrade never adds a surface, so a tool the harness learned
    # since the install is not expected here. With no directory at all the
    # full roster stands, and the roster check skips.
    present = [
        tool
        for tool, surface in spec.surfaces.items()
        if (root / surface.directory).is_dir()
    ]
    return present or list(spec.surfaces)


def _floor_body_results(
    spec: ReviewerSpec, project: Project, tools: Sequence[str]
) -> list[Result] | None:
    if project.channel == "marketplace":
        return [
            skipped(
                "reviewer-floor",
                f"marketplace channel: {len(spec.floor)} floor reviewer "
                "bodies ship in the plugin, not the tree",
            )
        ]
    directories = {project.root / spec.surfaces[tool].directory for tool in tools}
    if not any(directory.is_dir() for directory in directories):
        return None
    return [
        _floor_body_result(project.root, spec.surfaces[tool].body_path(name))
        for name in spec.floor
        for tool in tools
    ]


def _floor_body_result(root: Path, expected: str) -> Result:
    if (root / expected).is_file():
        return passed("reviewer-floor", f"{expected} present")
    return failed(
        "reviewer-floor",
        f"{expected} does not exist, and every project carries this "
        f"reviewer. {RUN_MATERIALIZE}, which installs the file.",
    )


def _extra_body_results(
    spec: ReviewerSpec, project: Project, extras: Sequence[str], tools: Sequence[str]
) -> list[Result]:
    return [
        _extra_body_result(project, spec.surfaces[tool].body_path(name))
        for name in extras
        for tool in tools
    ]


def _extra_body_result(project: Project, expected: str) -> Result:
    if not (project.root / expected).is_file():
        hint = (
            " A plugin ships no extra reviewer, so the file is the project's to commit."
            if project.channel == "marketplace"
            else ""
        )
        return failed(
            "reviewer-roster",
            f"the extra reviewer's definition {expected} does not exist. Add "
            f"the file, or remove the reviewer from harness.extra_reviewers.{hint}",
        )
    if expected not in project.extensions:
        return failed(
            "reviewer-roster",
            f"the extra reviewer's definition {expected} is not listed in "
            "[harness] extensions, so an install does not know it as the "
            "project's own. Add the path to that list.",
        )
    return _extra_body_contract(project.root, expected)


def _extra_body_contract(root: Path, expected: str) -> Result:
    try:
        text = (root / expected).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return failed(
            "reviewer-roster",
            f"{expected} could not be read ({exc}), so the reviewer was not "
            "checked. Make the file readable as UTF-8 text.",
        )
    missing = [token for token in _REQUIRED_REVIEWER_TOKENS if token not in text]
    if missing:
        return failed(
            "reviewer-roster",
            f"the extra reviewer's definition {expected} does not mention "
            f"{', '.join(missing)}, so the pipeline cannot tell when this "
            "reviewer starts or how it reports. Add the dispatch-start First "
            "Tool Call stanza and the review-workflow output protocol, as "
            "the shipped reviewers carry them.",
        )
    return passed(
        "reviewer-roster",
        f"{expected} present, kept, and carries the dispatch-event contract",
    )


def _undeclared_body_results(
    spec: ReviewerSpec, root: Path, roster: set[str]
) -> list[Result]:
    # Every known surface is scanned, declared or not: a body in an undeclared
    # surface is exactly the forgotten wiring.
    discovered = {name for name, _path in reviewer_bodies(root, spec.surfaces)}
    return [
        failed(
            "reviewer-roster",
            f"a reviewer definition for {name!r} exists, and [harness] "
            "extra_reviewers does not list it, so it never reviews. Add the "
            "name to that list, or remove the file.",
        )
        for name in sorted(discovered - roster)
    ]


def reviewer_bodies(
    root: Path, surfaces: Mapping[str, AgentSurface]
) -> Iterator[tuple[str, Path]]:
    """Yield every reviewer body in the tree across all known surfaces, with its agent name."""
    for surface in surfaces.values():
        directory = root / surface.directory
        if not directory.is_dir():
            continue
        for child in sorted(directory.iterdir()):
            name = surface.agent_name(child.name) if child.is_file() else None
            if name is not None and name.endswith("-reviewer"):
                yield name, child


def check_reviewer_fresh_eyes(manifest: Manifest, root: Path) -> list[Result]:
    """Fail each reviewer body that instructs reading the retired implementer plan file."""
    # An in-tree body is project-owned on every channel: on marketplace the
    # floor ships in the plugin, so only extras appear in the tree.
    spec = manifest.reviewers
    if spec is None:
        return [
            skipped("reviewer-fresh-eyes", "manifest declares no [reviewers] floor")
        ]
    results = [
        _fresh_eyes_result(root, body)
        for _name, body in reviewer_bodies(root, spec.surfaces)
    ]
    if not results:
        return [
            skipped(
                "reviewer-fresh-eyes",
                "no reviewer bodies in the tree — runtime not materialized, "
                "or a marketplace project with no extras",
            )
        ]
    return results


def _fresh_eyes_result(root: Path, body: Path) -> Result:
    rel = body.relative_to(root).as_posix()
    text = _text(body)
    hits = [token for token in _FORBIDDEN_REVIEWER_REFS if token in text]
    if hits:
        return failed(
            "reviewer-fresh-eyes",
            f"{rel!r} refers to the implementer's working notes "
            f"({', '.join(hits)}), and a reviewer reads the change alone. "
            "Remove each reference from the file.",
        )
    return passed("reviewer-fresh-eyes", f"{rel!r} reads no working memory")


def check_hook_registration(project: Project) -> list[Result]:
    """Check that hook scripts and settings matchers agree in both directions."""
    root, channel = project.root, project.channel
    scripts = _hook_scripts(root)
    # On the marketplace channel the plugin supplies the harness's hooks, so a
    # script is the project's own only where the layout declares it.
    declared = [path.rstrip("/") for path in project.extensions]

    def is_own(rel: str) -> bool:
        return channel != "marketplace" or _under_extension(rel, declared)

    registrations = _settings_text(root)
    if scripts and not registrations:
        return [
            failed(
                "hook-registration",
                f"{len(scripts)} hook script(s) are in .claude/hooks/ and "
                "no .claude/settings.json registers them, so none runs. "
                + (
                    "Remove a hook of the harness: on the marketplace channel "
                    "the plugin supplies it. Register the project's own in "
                    ".claude/settings.json."
                    if channel == "marketplace"
                    else f"{RUN_MATERIALIZE}, which registers the harness's own hooks."
                ),
            )
        ]
    rows = [(rel, _registration_result(rel, registrations, channel)) for rel in scripts]
    # A registered script that is not the project's own draws a failing
    # matcher row below: a pass row beside it would contradict it.
    results = [row for rel, row in rows if is_own(rel) or row.status != PASS]
    registered = sorted(set(_HOOK_MATCHER_RE.findall(registrations)))
    results.extend(
        _matcher_failure(name, plugin_supplies=not is_own(name))
        for name in registered
        # The file system answers, not the script list: a hook may be any
        # file, in a folder below, and a registration may name its data.
        if not (is_own(name) and (root / name).is_file())
    )
    if results:
        return results
    return [skipped("hook-registration", "no hook scripts in .claude/hooks/")]


def _hook_scripts(root: Path) -> list[str]:
    # The harness's hooks are Python; a project's own may be shell. A test_
    # sibling is a suite, not a hook, and the comparison module, named
    # exactly, is loaded by the hooks and never registered.
    return sorted(
        f"{directory}/{path.name}"
        for directory in CLAUDE_HOOK_DIRS
        for pattern in ("*.py", "*.sh")
        for path in (root / directory).glob(pattern)
        if path.is_file()
        and not path.name.startswith("test_")
        and path.name != HOOK_HELPER_MODULE
    )


def _settings_text(root: Path) -> str:
    text = ""
    for name in ("settings.json", "settings.local.json"):
        path = root / ".claude" / name
        if not path.is_file():
            continue
        try:
            text += _text(path) + "\n"
        except OSError:
            continue
    return text


def _registration_result(rel: str, registrations: str, channel: str | None) -> Result:
    # The whole path, so allow.py is not masked by handoff-allow.py.
    name = rel.rsplit("/", 1)[-1]
    if re.search(rf"{_AT_PROJECT_ROOT}{re.escape(rel)}(?![\w.-])", registrations):
        return passed("hook-registration", f"{name} registered")
    harness_hook = (
        "Remove a hook of the harness: on the marketplace channel the plugin "
        "supplies it."
        if channel == "marketplace"
        else f"For a hook of the harness, {_lower_first(RUN_MATERIALIZE)}, "
        "which registers it."
    )
    return failed(
        "hook-registration",
        f"{rel} exists and .claude/settings.json does not register it, so "
        f"the hook never runs. {harness_hook} Register any other as "
        f"${{CLAUDE_PROJECT_DIR}}/{rel}, ./{rel} or {rel}, or remove it.",
    )


def _matcher_failure(name: str, *, plugin_supplies: bool) -> Result:
    if plugin_supplies:
        return failed(
            "hook-registration",
            f"the project's settings register {name}, and on the "
            "marketplace channel the plugin supplies the hooks, so "
            "the entry is left from another channel. Remove the "
            "entry from the settings file, or list a hook of the "
            "project's own in [harness] extensions.",
        )
    return failed(
        "hook-registration",
        f"the project's settings register {name}, and that "
        "script does not exist, so every matching tool call "
        "starts a command that fails. For a script of the "
        f"harness, {_lower_first(RUN_MATERIALIZE)}, which "
        "restores it. For any other, remove the entry.",
    )


class Headings(NamedTuple):
    """The live `## ` headings of an AGENTS.md: every position, and each title's first position and count."""

    positions: frozenset[int]
    first_at: Mapping[str, int]
    occurrences: Mapping[str, int]


def check_required_chapters(root: Path) -> list[Result]:
    """Check that AGENTS.md carries each harness-managed chapter once, filled."""
    rules_file = root / "AGENTS.md"
    if not rules_file.is_file():
        return [failed("required-chapter", _absent_rules_file("its chapters were"))]
    try:
        lines = rules_file.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        return [
            failed("required-chapter", _unread_rules_file("its chapters were", exc))
        ]
    headings = _live_headings(lines)
    return [_chapter_result(title, headings, lines) for title in REQUIRED_CHAPTERS]


def _lower_first(sentence: str) -> str:
    return sentence[:1].lower() + sentence[1:]


def _absent_rules_file(unchecked: str) -> str:
    return (
        "AGENTS.md does not exist in the project's top folder, so "
        f"{unchecked} not checked. {RUN_INIT}, which scaffolds the file."
    )


def _unread_rules_file(unchecked: str, exc: Exception) -> str:
    return (
        f"AGENTS.md could not be read ({exc}), so {unchecked} not checked. "
        "Make the file readable as UTF-8 text."
    )


def _live_headings(lines: Sequence[str]) -> Headings:
    first_at: dict[str, int] = {}
    occurrences: dict[str, int] = {}
    positions: set[int] = set()
    for index, line in unfenced_lines(lines):
        if line.startswith("## "):
            positions.add(index)
            first_at.setdefault(line, index)
            occurrences[line] = occurrences.get(line, 0) + 1
    return Headings(frozenset(positions), first_at, occurrences)


def _chapter_result(title: str, headings: Headings, lines: Sequence[str]) -> Result:
    start = headings.first_at.get(title)
    if start is None:
        return failed(
            "required-chapter",
            f"AGENTS.md has no '{title}' chapter. {RUN_MATERIALIZE}, which "
            "writes the chapter.",
        )
    if headings.occurrences[title] > 1:
        return failed(
            "required-chapter",
            f"AGENTS.md has {headings.occurrences[title]} '{title}' chapters, "
            f"where one is expected. Remove all but one. Then "
            f"{_lower_first(RUN_MATERIALIZE)}, which refreshes the one kept.",
        )
    end = min(
        (index for index in headings.positions if index > start), default=len(lines)
    )
    if not any(line.strip() for line in lines[start + 1 : end]):
        return failed(
            "required-chapter",
            f"the '{title}' chapter of AGENTS.md is empty. {RUN_MATERIALIZE}, "
            "which fills it.",
        )
    return passed("required-chapter", f"'{title}' present and filled")


def check_harness_stamp(root: Path) -> list[Result]:
    """Check that AGENTS.md carries one well-formed harness date stamp."""
    rules_file = root / "AGENTS.md"
    if not rules_file.is_file():
        return [failed("harness-stamp", _absent_rules_file("its harness stamp was"))]
    try:
        stamps = _stamp_lines(rules_file.read_bytes().decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError) as exc:
        return [
            failed("harness-stamp", _unread_rules_file("its harness stamp was", exc))
        ]
    if not stamps:
        return [_absent_stamp_result()]
    if len(stamps) > 1:
        return [
            failed(
                "harness-stamp",
                f"AGENTS.md has {len(stamps)} harness stamps, where one is "
                "expected. Remove all but one. Then "
                f"{_lower_first(RUN_MATERIALIZE)}, which sets its date.",
            )
        ]
    match = STAMP_WELL_FORMED.match(stamps[0].strip())
    if not match:
        return [
            failed(
                "harness-stamp",
                "the harness stamp in AGENTS.md is not of the form "
                f"'<!-- harness: <YYYY-MM-DD> -->'. {RUN_MATERIALIZE}, which "
                "writes it.",
            )
        ]
    return [passed("harness-stamp", f"harness stamp present: {match.group(1)}")]


def _stamp_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if STAMP_LINE.match(line.lstrip())]


def _absent_stamp_result() -> Result:
    return failed(
        "harness-stamp",
        "AGENTS.md has no harness stamp, the line "
        f"'<!-- harness: <YYYY-MM-DD> -->'. {RUN_MATERIALIZE}, which writes it.",
    )


# The rules file every tool reads, and the names Claude Code reads in place
# of it when one sits in the working directory; above it only CLAUDE.md.
RULES_FILE = "AGENTS.md"
SHADOWING_RULES_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
ROOT_LEGACY_RULES_FILE = "CLAUDE.md"
LEGACY_RULES_FILES = ("CLAUDE.md", ".claude/CLAUDE.md")
LAYOUT_READ_LIMIT = 1 << 20
LOCAL_RULES_FILE = "CLAUDE.local.md"
# A line that makes Claude Code load the rules file through a root-level
# CLAUDE.md. An import resolves beside the importing file, so the same line
# under .claude/ or in a parent directory imports another file.
RULES_FILE_IMPORTS = ("@AGENTS.md", "@./AGENTS.md")
# A project file is untrusted input, and a stub's import line sits at its top.
RULES_FILE_READ_LIMIT = 65536


def check_rules_file_shadow(
    root: Path, *, home: Path | None = None, ceiling: Path | None = None
) -> list[Result]:
    """Check that no CLAUDE.md variant in the project or above it displaces AGENTS.md."""
    # home and ceiling are the test seams: the walk otherwise reads every
    # real directory above the project.
    project = root.resolve()
    user_level = (home or Path.home()).resolve() / ".claude" / "CLAUDE.md"
    results = [
        result
        for name in SHADOWING_RULES_FILES
        if project / name != user_level
        for result in _in_project_shadow(project, name)
    ]
    results += _disabled_reader(project)
    results += _member_rules_files(project)
    # A root CLAUDE.md that imports AGENTS.md loads the rules whatever sits
    # above, so the row is for a project without one.
    if not _imports_rules_file(project / "CLAUDE.md"):
        results += [
            warned(
                "rules-file-shadow",
                f"{_shown_path(path)} is in a folder above the project, and "
                "a Claude Code session started in the project reads it in "
                "place of AGENTS.md. Add a CLAUDE.md in the project's top "
                "folder holding the one line @AGENTS.md, or move that file "
                "out of the folders above.",
            )
            for path in _shadowing_ancestors(project, user_level, ceiling)
        ]
    return results or [
        passed("rules-file-shadow", "no CLAUDE.md variant displaces AGENTS.md")
    ]


# The plugin Claude Code carries to read AGENTS.md, under its current id and
# the one it had before v2.1.285, and the project settings layers that can
# switch it off for every session in the project.
RULES_FILE_PLUGINS = ("cc-plugin-agents-md@builtin", "agents-md@builtin")
PROJECT_SETTINGS_FILES = (".claude/settings.local.json", ".claude/settings.json")
SETTINGS_READ_LIMIT = 1 << 20


def _rules_file_plugin_entries(settings_file: Path) -> dict[str, bool]:
    """Return the rules-file plugin ids a settings file sets, each with its value."""
    # A project file is untrusted input: only a regular file is read, and
    # only to the bound.
    try:
        if not settings_file.is_file():
            return {}
        with settings_file.open("rb") as handle:
            raw = handle.read(SETTINGS_READ_LIMIT + 1)
        if len(raw) > SETTINGS_READ_LIMIT:
            return {}
        settings = json.loads(raw.decode("utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        return {}
    enabled = settings.get("enabledPlugins") if isinstance(settings, dict) else None
    if not isinstance(enabled, dict):
        return {}
    return {
        plugin: enabled[plugin]
        for plugin in RULES_FILE_PLUGINS
        if isinstance(enabled.get(plugin), bool)
    }


def _switched_off_reader(project: Path) -> tuple[str, str] | None:
    # Each id is settled by the first layer that sets it, local before
    # project. The current id decides when any layer sets it; the older one
    # decides otherwise.
    settled: dict[str, tuple[str, bool]] = {}
    for name in PROJECT_SETTINGS_FILES:
        for plugin, value in _rules_file_plugin_entries(project / name).items():
            settled.setdefault(plugin, (name, value))
    for plugin in RULES_FILE_PLUGINS:
        if plugin in settled:
            name, value = settled[plugin]
            return None if value else (name, plugin)
    return None


def _disabled_reader(project: Path) -> list[Result]:
    # A root CLAUDE.md that imports AGENTS.md loads the rules without the
    # plugin, so the import stub is the remedy and the exemption alike.
    if not _is_regular(project / RULES_FILE):
        return []
    root_file = project / ROOT_LEGACY_RULES_FILE
    if _is_regular(root_file) and _imports_rules_file(root_file):
        return []
    switched_off = _switched_off_reader(project)
    if switched_off is None:
        return []
    name, plugin = switched_off
    return [
        failed(
            "rules-file-shadow",
            f"{name} switches off {plugin}, the plugin Claude Code reads "
            "AGENTS.md with, so a session starts without the project's "
            "rules. Remove that entry, or add a CLAUDE.md in the project's "
            "top folder holding the one line @AGENTS.md.",
        )
    ]


def _members_to_rename(project: Path) -> list[tuple[str, str, str]]:
    """Return (key, relative path, legacy file) for each declared workspace member that still carries its rules under a legacy name."""
    # A member is another repository beside the umbrella: nothing here writes
    # to it, so its legacy file is named for the owner to rename. The layout
    # is a project file: only a regular file is read, and only to the bound.
    layout_file = project / "scripts" / "layout.toml"
    try:
        if not layout_file.is_file():
            return []
        with layout_file.open("rb") as handle:
            raw = handle.read(LAYOUT_READ_LIMIT + 1)
        if len(raw) > LAYOUT_READ_LIMIT:
            return []
        layout = tomllib.loads(raw.decode("utf-8"))
    except (OSError, ValueError, RecursionError):
        return []
    workspace = layout.get("workspace")
    members = workspace.get("members") if isinstance(workspace, dict) else None
    if not isinstance(members, dict):
        return []
    found = []
    for key, entry in sorted(members.items()):
        rel = entry.get("path") if isinstance(entry, dict) else None
        if not isinstance(rel, str):
            continue
        member = project / rel
        # ValueError is a path the filesystem cannot name, such as one
        # holding a NUL.
        try:
            if member.resolve() == project.resolve():
                continue
            legacy = next(
                (n for n in LEGACY_RULES_FILES if (member / n).is_file()), None
            )
            migrated = (member / RULES_FILE).is_file()
        except (OSError, RuntimeError, ValueError):
            continue
        if legacy is not None and not migrated:
            found.append((str(key), rel, legacy))
    return found


def _member_rules_files(project: Path) -> list[Result]:
    return [
        warned(
            "rules-file-shadow",
            f"the workspace member {_shown_path(Path(key))} ({_shown_path(Path(rel))}) "
            f"holds its rules in {legacy} and has no AGENTS.md. Rename the "
            "file in that repository; an upgrade changes the umbrella alone.",
        )
        for key, rel, legacy in _members_to_rename(project)
    ]


def _shown_path(path: Path) -> str:
    # The row is read by an agent as well as a terminal, so every
    # non-printable character of a directory name is replaced.
    return "".join(ch if ch.isprintable() else "?" for ch in str(path))


def _rules_file_lines(path: Path) -> list[str] | None:
    """Return the non-blank lines of a rules file outside code fences, or None when it cannot be read."""
    try:
        if not path.is_file():
            return None
        with path.open("rb") as handle:
            raw = handle.read(RULES_FILE_READ_LIMIT)
    except OSError:
        return None
    lines: list[str] = []
    fenced = False
    for line in raw.decode("utf-8-sig", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
        elif stripped and not fenced:
            lines.append(stripped)
    return lines


def _imports_rules_file(path: Path) -> bool:
    lines = _rules_file_lines(path)
    return lines is not None and any(line in RULES_FILE_IMPORTS for line in lines)


def _is_import_stub(path: Path) -> bool:
    lines = _rules_file_lines(path)
    return bool(lines) and all(line in RULES_FILE_IMPORTS for line in lines or [])


def _resolves_to(link: Path, other: Path) -> bool:
    # RuntimeError is the symlink-loop signal before Python 3.13.
    try:
        return link.resolve() == other.resolve()
    except (OSError, RuntimeError):
        return False


def _in_project_shadow(project: Path, name: str) -> list[Result]:
    path = project / name
    rules = project / RULES_FILE
    if not (path.is_symlink() or _is_regular(path)):
        return []
    detail = _unconditional_shadow(name, path, rules)
    if detail is not None:
        return [failed("rules-file-shadow", detail)]
    return _authored_shadow(name, path)


def _unconditional_shadow(name: str, path: Path, rules: Path) -> str | None:
    """Return the failure for a layout no import can excuse, or None for an authored file beside AGENTS.md."""
    # The upgrade never touches the local file, so its rows never name it.
    if name == LOCAL_RULES_FILE:
        return _local_shadow(path, rules)
    if path.is_symlink() and not _is_regular(path):
        return f"{name} is a symlink that leads to no file. Delete it."
    if rules.is_symlink() and not path.is_symlink() and _resolves_to(rules, path):
        return _linked_rules_file(name, path)
    if not _is_regular(rules):
        return _without_rules_file(name, path)
    if path.is_symlink() and _resolves_to(path, rules):
        return (
            f"{name} is a symlink to AGENTS.md, so Copilot CLI reads the "
            f"rules twice. {RUN_MATERIALIZE}, which removes the link or names "
            "what blocks it."
        )
    return None


def _local_shadow(path: Path, rules: Path) -> str:
    name = LOCAL_RULES_FILE
    if rules.is_symlink() and not path.is_symlink() and _resolves_to(rules, path):
        return (
            f"AGENTS.md is a symlink to {name}. Remove the link, then rename "
            f"{name} to AGENTS.md."
        )
    if path.is_symlink():
        return (
            f"{name} is a symlink, and Claude Code reads it as a rules file. Delete it."
        )
    return (
        f"{name} exists, and Claude Code reads it as a rules file. Move its "
        "content into AGENTS.md or ~/.claude/CLAUDE.md, then delete it."
    )


def _linked_rules_file(name: str, path: Path) -> str:
    if _imports_rules_file(path):
        return (
            f"AGENTS.md is a symlink to {name}, which imports it. Replace "
            "the link with a regular AGENTS.md that holds the rules."
        )
    return (
        f"AGENTS.md is a symlink to {name}. {RUN_MATERIALIZE}, which removes "
        "the link and renames the file, or names what blocks it."
    )


def _without_rules_file(name: str, path: Path) -> str:
    missing = "AGENTS.md is missing or is not a regular file"
    if path.is_symlink():
        return (
            f"{name} is a symlink, and {missing}. Replace the link with a "
            "regular AGENTS.md that holds the rules."
        )
    if _is_import_stub(path):
        return (
            f"{name} holds only an import of AGENTS.md, and {missing}. "
            f"Restore AGENTS.md, or delete {name}."
        )
    if _imports_rules_file(path):
        return (
            f"{name} imports AGENTS.md, and {missing}. Restore AGENTS.md, or "
            "remove the import line so that the next upgrade renames the file."
        )
    return (
        f"{name} holds the rules, and {missing}. {RUN_MATERIALIZE}, which "
        "renames it or names what blocks the rename."
    )


def _authored_shadow(name: str, path: Path) -> list[Result]:
    # The import exemption is measured for the root CLAUDE.md only.
    if name == ROOT_LEGACY_RULES_FILE and _imports_rules_file(path):
        if _is_import_stub(path):
            return []
        return [
            warned(
                "rules-file-shadow",
                f"{name} imports AGENTS.md and holds more content, so "
                "Copilot CLI reads both files. Move that content into "
                "AGENTS.md.",
            )
        ]
    return [
        failed(
            "rules-file-shadow",
            f"{name} exists beside AGENTS.md, and Claude Code reads it as "
            "the rules file. Merge its content into AGENTS.md, then delete it.",
        )
    ]


def _is_regular(path: Path) -> bool:
    # is_file re-raises a permission error before Python 3.14.
    try:
        return path.is_file()
    except OSError:
        return False


def _shadowing_ancestors(
    project: Path, user_level: Path, ceiling: Path | None
) -> list[Path]:
    # Only CLAUDE.md is measured above a project. An import stub is no
    # exemption there: its import resolves beside the stub.
    found: list[Path] = []
    stop = ceiling.resolve() if ceiling is not None else None
    for parent in project.parents:
        candidate = parent / ROOT_LEGACY_RULES_FILE
        if candidate != user_level and _is_regular(candidate):
            found.append(candidate)
        if parent == stop:
            break
    return found


def check_layout_module_rules(project: Project) -> list[Result]:
    """Fail when the layout's [[module]] rules would not survive engine load."""
    if not project.layout:
        return [skipped("layout-modules", "no parseable scripts/layout.toml")]
    if not GRADING_AVAILABLE:
        return [skipped("layout-modules", "grading package not importable")]
    try:
        validate_module_rules(project.layout.get("module", []))
    except ValueError as exc:
        return [failed("layout-modules", str(exc))]
    return [passed("layout-modules", "[[module]] rules validate")]


def check_layout_review(project: Project) -> list[Result]:
    """Fail when the layout's merged [review] table would not survive engine load."""
    layout = project.layout
    if not layout:
        return [skipped("layout-review", "no parseable scripts/layout.toml")]
    if not GRADING_AVAILABLE:
        return [skipped("layout-review", "grading package not importable")]
    try:
        defaults = load_stack_defaults(project.layout_file.parent)
    except (ValueError, tomllib.TOMLDecodeError):
        # layout-defaults owns that failure; one FAIL, not two.
        return [
            skipped(
                "layout-review", "stack defaults failed to load; see layout-defaults"
            )
        ]
    try:
        merged = merged_table("review", layout, defaults)
        review = validate_review(merged, _review_roster(layout))
    except ValueError as exc:
        return [failed("layout-review", str(exc))]
    probe = _probe_source(review, layout)
    return [passed("layout-review", f"[review] table validates; probe: {probe}")]


def _review_roster(layout: Table) -> list[str]:
    harness_table = layout.get("harness")
    extras = (
        harness_table.get("extra_reviewers")
        if isinstance(harness_table, dict)
        else None
    )
    declared = extras if isinstance(extras, list) else []
    return [
        *REVIEWERS,
        *(name for name in declared if isinstance(name, str) and name not in REVIEWERS),
    ]


def _probe_source(review: "ReviewConfig", layout: Table) -> str:
    # The engine's merged view, which the project file alone does not show.
    probe = review.security_surface
    table = layout.get("review")
    if not probe:
        return "empty; the security reviewer runs on every high and gray plan"
    if isinstance(table, dict) and "security_surface" in table:
        return f"project override, {len(probe)} patterns"
    return f"stack default, {len(probe)} patterns"


def check_layout_defaults(project: Project) -> list[Result]:
    """Fail when the stack defaults would not load; warn when the layout restates one."""
    if not project.layout:
        return [skipped("layout-defaults", "no parseable scripts/layout.toml")]
    if not GRADING_AVAILABLE:
        return [skipped("layout-defaults", "grading package not importable")]
    scripts_dir = project.layout_file.parent
    if not (scripts_dir / "agent-team" / "layout-defaults.toml").is_file():
        return [
            skipped(
                "layout-defaults",
                "no scripts/agent-team/layout-defaults.toml (older install)",
            )
        ]
    try:
        defaults = load_stack_defaults(scripts_dir)
    except (ValueError, tomllib.TOMLDecodeError) as exc:
        return [failed("layout-defaults", str(exc))]
    shadowed = shadowed_keys(project.layout, defaults)
    if shadowed:
        return [
            warned(
                "layout-defaults",
                "scripts/layout.toml restates the stack's default for "
                f"{', '.join(shadowed)}, so a default an upgrade changes does "
                "not reach the project. Delete each key to follow the "
                "default, or keep it on purpose.",
            )
        ]
    return [passed("layout-defaults", "stack defaults load; no key shadowed")]


def check_backlog_connector(root: Path) -> list[Result]:
    """Warn when the project-owned backlog connector is absent."""
    if (root / "scripts" / "backlog.sh").is_file():
        return [passed("backlog-connector", "scripts/backlog.sh present")]
    return [
        warned(
            "backlog-connector",
            "scripts/backlog.sh does not exist, so /next ranks from git "
            f"alone. {RUN_INIT}, which scaffolds the connector.",
        )
    ]


def check_build_bindings(root: Path) -> list[Result]:
    """Fail when the project-owned file that binds the build verbs is absent."""
    if (root / "scripts" / "stack.sh").is_file():
        return [passed("build-bindings", "scripts/stack.sh present")]
    return [
        failed(
            "build-bindings",
            "scripts/stack.sh does not exist, so every check of "
            f"scripts/agent-team/build-tool.sh fails. {RUN_INIT}, which "
            "scaffolds it, and bind each step of the project's own gate there.",
        )
    ]


def check_layout_gate(project: Project) -> list[Result]:
    """Fail when a present [gate] table has the wrong shape."""
    if not project.layout:
        return [skipped("layout-gate", "no parseable scripts/layout.toml")]
    gate = project.layout.get("gate")
    if gate is None:
        return [skipped("layout-gate", "no [gate] table (optional)")]
    if not isinstance(gate, dict):
        return [
            failed(
                "layout-gate",
                f"[gate] is {gate!r} in scripts/layout.toml, where a table is "
                "expected. Write it as a [gate] table with command and verbs.",
            )
        ]
    problems: list[str] = []
    command = gate.get("command")
    if not (isinstance(command, str) and command.strip()):
        problems.append(
            f"[gate] command is {_shown_value(command)}, where a non-empty "
            "string is expected. Set it to the command that runs the "
            "project's checks."
        )
    verbs = gate.get("verbs")
    if not (
        isinstance(verbs, list)
        and verbs
        and all(isinstance(verb, str) and verb for verb in verbs)
    ):
        problems.append(
            f"[gate] verbs is {_shown_value(verbs)}, where a non-empty list of strings "
            "is expected. List the checks the gate command runs."
        )
    if problems:
        return [failed("layout-gate", problem) for problem in problems]
    return [passed("layout-gate", "[gate] command and verbs validate")]


def check_layout_gate_command(manifest: Manifest, project: Project) -> list[Result]:
    """Warn when the gate command carries a token that forces a full rebuild."""
    # Advisory only: the gate runs in full on every build, and the build tool
    # skips work whose inputs are unchanged unless the command forbids it.
    gate = project.layout.get("gate") if project.layout else None
    if not isinstance(gate, dict):
        return [skipped("layout-gate-command", "no [gate] table (optional)")]
    command = gate.get("command")
    if not isinstance(command, str):
        return [
            skipped("layout-gate-command", "[gate] command malformed; see layout-gate")
        ]
    words = set(_COMMAND_WORD_BREAK.split(command))
    found = [token for token in manifest.full_rebuild_tokens if token in words]
    if not found:
        return [passed("layout-gate-command", "[gate] command forces no full rebuild")]
    return [
        warned(
            "layout-gate-command",
            f"the [gate] command carries `{token}`, so every round rebuilds "
            "everything; the gate still passes. Remove the flag to let the "
            "build tool skip unchanged work, or keep it on purpose.",
        )
        for token in found
    ]


def check_layout_gate_verbs(manifest: Manifest, project: Project) -> list[Result]:
    """Fail when a present [gate] vocabulary lacks a verb the gate skill requires."""
    # The build-pass schema enumerates its verbs from this list, so a required
    # check the project never declared cannot be recorded: the implementer
    # drops the verb to get the record accepted, and the check is gone from
    # the ledger with nothing failing. This is the one place the gap shows.
    if not manifest.required_gate_verbs:
        return [skipped("layout-gate-verbs", "manifest requires no gate verbs")]
    if not project.layout:
        return [skipped("layout-gate-verbs", "no parseable scripts/layout.toml")]
    gate = project.layout.get("gate")
    if not isinstance(gate, dict):
        return [skipped("layout-gate-verbs", "no [gate] table (optional)")]
    verbs = gate.get("verbs")
    if not isinstance(verbs, list):
        return [skipped("layout-gate-verbs", "[gate] verbs malformed; see layout-gate")]
    declared = {verb for verb in verbs if isinstance(verb, str)}
    missing = [verb for verb in manifest.required_gate_verbs if verb not in declared]
    if missing:
        return [
            failed(
                "layout-gate-verbs",
                f"[gate] verbs in scripts/layout.toml lacks {', '.join(missing)}, "
                "so the handoff log cannot record those checks, though the "
                "gate runs them. Add them to [gate] verbs in that file.",
            )
        ]
    return [
        passed(
            "layout-gate-verbs",
            f"[gate] verbs carries every required verb ({len(manifest.required_gate_verbs)})",
        )
    ]


def check_doc_budgets(manifest: Manifest, project: Project) -> list[Result]:
    """Fail each budgeted doc that exceeds its word ceiling."""
    return [
        _budget_result(spec, spec.budget, project)
        for spec in manifest.files
        if spec.budget is not None and (project.root / spec.path).is_file()
    ]


def _budget_result(spec: FileSpec, budget: Budget, project: Project) -> Result:
    ceiling, source = _budget_ceiling(budget, project.layout)
    words = count_words(_text(project.root / spec.path))
    if words <= ceiling:
        return passed("doc-budget", f"{spec.path} {words}/{ceiling} words ({source})")
    remedy = (
        "Compact source-owned detail and superseded entries, as the doc-sync "
        "skill's Compaction section describes"
    )
    if budget.override_key is not None:
        remedy += f", or raise {budget.override_key} in scripts/layout.toml on purpose"
    return failed(
        "doc-budget",
        f"{spec.path} holds {words} words, over its limit of {ceiling} "
        f"({source}). {remedy}.",
    )


def _budget_ceiling(budget: Budget, layout: Table) -> tuple[int, str]:
    key = budget.override_key
    override = None if key is None else lookup(layout, key)
    if isinstance(override, int) and not isinstance(override, bool) and override > 0:
        return override, f"override {key}={override}"
    return budget.max_words, "default"


def check_field_tables(manifest: Manifest, root: Path) -> list[Result]:
    """Fail when the design doc carries a field or parameter table outside a code fence."""
    rel = manifest.design_doc
    path = root / rel
    if not path.is_file():
        return [skipped("field-tables", f"{rel} missing (reported above)")]
    lines = _text(path).splitlines()
    hits = [
        index + 1
        for index, line in unfenced_lines(lines)
        if _FIELD_TABLE_HEADER.match(line)
    ]
    if hits:
        shown = ", ".join(str(number) for number in hits[:5])
        return [
            failed(
                "field-tables",
                f"{rel} holds {len(hits)} field or parameter table(s), at "
                f"line(s) {shown}, and the source code is the authority for "
                "such lists. Replace each with one line on its purpose and a "
                "pointer to the source, as the document-writing skill's "
                "Prohibited Patterns section asks.",
            )
        ]
    return [passed("field-tables", f"{rel}: no field/parameter tables")]


def check_req_acceptance(manifest: Manifest, root: Path) -> list[Result]:
    """Fail each PRD requirement id that never appears in a list item."""
    rel = manifest.prd
    path = root / rel
    if not path.is_file():
        return [skipped("req-acceptance", f"{rel} missing (reported above)")]
    in_bullet: set[str] = set()
    anywhere: set[str] = set()
    for _index, line in unfenced_lines(_text(path).splitlines()):
        if _NON_GOAL_ROW_RE.match(line):
            # A declined requirement has no contract to state.
            continue
        ids = manifest.req_id_pattern.findall(line)
        anywhere.update(ids)
        if _BULLET_RE.match(line):
            in_bullet.update(ids)
    orphans = sorted(anywhere - in_bullet)
    if orphans:
        return [
            failed(
                "req-acceptance",
                f"{rel} mentions {len(orphans)} requirement(s) in prose "
                f'alone, with no "Done when" list item: '
                f"{', '.join(orphans[:5])}. Give each a tagged list item that "
                "states its bounded, testable contract.",
            )
        ]
    return [
        passed(
            "req-acceptance",
            f"{rel}: all {len(anywhere)} requirement(s) carry an acceptance bullet",
        )
    ]


def check_marketplace_tools(project: Project) -> list[Result]:
    """Warn when a marketplace project declares a tool no plugin serves."""
    declared = lookup(project.layout, "harness.tools")
    if project.channel != "marketplace" or not _is_string_list(declared):
        return []
    unserved = sorted(tool for tool in declared if tool != PLUGIN_TOOL)
    if not unserved:
        return []
    return [
        warned(
            "marketplace-tools",
            f"harness.tools names {', '.join(unserved)}, and the plugins "
            "serve Claude Code alone, so no agents are installed for them. "
            "Remove those names, or move the project to the copy or the "
            "manifest channel.",
        )
    ]


def _tools_in_force(spec: ReviewerSpec, project: Project) -> list[str]:
    """Return the tools that decide where the skills sit: the declared list, else Claude Code and the surfaces on disk."""
    declared = lookup(project.layout, "harness.tools")
    if _is_string_list(declared):
        return [tool for tool in declared if tool in spec.surfaces]
    present = [
        tool
        for tool, surface in spec.surfaces.items()
        if (project.root / surface.directory).is_dir()
    ]
    return list(dict.fromkeys([PLUGIN_TOOL, *present]))


def check_skills_tree(manifest: Manifest, project: Project) -> list[Result]:
    """Hold the skills folders to the tools: the home where they say, its copy equal to it, no link and no other folder."""
    spec = manifest.reviewers
    if spec is None or project.layout_fault is not None:
        return []
    if project.channel == "marketplace":
        return [
            skipped(
                "skills-tree",
                "marketplace channel: the plugin supplies the skills, so the "
                "project holds no skills folder",
            )
        ]
    root = project.root
    linked = [folder for folder in SKILLS_FOLDERS if (root / folder).is_symlink()]
    if linked:
        return [
            failed(
                "skills-tree",
                f"{folder} is a symbolic link, and the harness keeps skills "
                "in real files, so the skills were not checked. Replace the "
                "link with the folder it names, or remove it, then "
                f"{_lower_first(RUN_MATERIALIZE)}.",
            )
            for folder in linked
        ]
    inner = sorted(
        path.relative_to(root).as_posix()
        for folder in SKILLS_FOLDERS
        for path in (root / folder).rglob("*")
        if path.is_symlink()
    )
    if inner:
        return [
            failed(
                "skills-tree",
                f"{', '.join(inner[:NAMED_PATHS])}: a symbolic link below a "
                f"skills folder, {len(inner)} in all. The harness keeps "
                "skills in real files, so the skills were not checked. Replace "
                "each link with the file it names, or remove it, then "
                f"{_lower_first(RUN_MATERIALIZE)}.",
            )
        ]
    if not any((root / folder).is_dir() for folder in SKILLS_FOLDERS):
        return [
            skipped(
                "skills-tree",
                "no skills folder present — runtime not materialized in tree",
            )
        ]
    folders = skills_folders(_tools_in_force(spec, project))
    return _skills_folder_results(root, folders.home, folders.mirror)


def _skills_folder_results(root: Path, home: str, mirror: str | None) -> list[Result]:
    if not (root / home).is_dir():
        # An install from before the home moved: its skills sit in the Claude
        # folder alone.
        return [
            failed(
                "skills-tree",
                f"{home} does not exist, and the project's skills sit in "
                f"{', '.join(f for f in SKILLS_FOLDERS if (root / f).is_dir())}, "
                "where Copilot CLI, OpenCode, Mistral Vibe and Codex CLI do "
                f"not all read them. {RUN_MATERIALIZE}, which moves the "
                f"skills to {home}.",
            )
        ]
    stray = [
        folder
        for folder in SKILLS_FOLDERS
        if folder not in (home, mirror) and (root / folder).exists()
    ]
    if stray:
        return [
            failed(
                "skills-tree",
                f"{folder} exists, and the project's tools include no Claude "
                f"Code, the one tool that reads it. {RUN_MATERIALIZE}, which "
                f"removes {folder}; it stops on a file written there, to be "
                f"moved to {home} or deleted first.",
            )
            for folder in stray
        ]
    if mirror is None:
        return [passed("skills-tree", f"the skills sit in {home}")]
    return [_skills_mirror_result(root, home, mirror)]


def _skills_mirror_result(root: Path, home: str, mirror: str) -> Result:
    """Hold Claude Code's copy to the home: the same files with the same bytes."""
    rewrite = f"{RUN_MATERIALIZE}, which rewrites {mirror} from {home}"
    if not (root / mirror).is_dir():
        return failed(
            "skills-tree",
            f"{mirror} does not exist, so Claude Code finds no skill. {rewrite}.",
        )
    state = copy_state(root / home, root / mirror)
    if state.edited:
        return failed(
            "skills-tree",
            f"{mirror} was edited: {_skills_named(state.edited)}. Claude "
            "Code reads other skill text there than the other tools, and the "
            f"install stops on it. Move the edit to {home} first, or delete "
            f"the file in {mirror}. {rewrite}.",
        )
    if state.stale:
        return failed(
            "skills-tree",
            f"{mirror} is stale: {home} changed in "
            f"{_skills_named(state.stale)}, so Claude Code reads older skill "
            f"text than the other tools. {rewrite}.",
        )
    return passed(
        "skills-tree",
        f"the skills sit in {home}, and {mirror} is Claude Code's copy of "
        f"it. Skills are edited in {home}: the install stops on a file "
        f"written in {mirror} and names it",
    )


def _skills_named(paths: Sequence[str]) -> str:
    """Return the skills these paths belong to, the first three by name and the rest as a count."""
    names = list(dict.fromkeys(printable(rel.split("/", 1)[0]) for rel in paths))
    shown = ", ".join(names[:3])
    more = len(names) - 3
    return f"the skill(s) {shown}" + (f" and {more} more" if more > 0 else "")


def check_vibe_config(manifest: Manifest, project: Project) -> list[Result]:
    """Check the project config Mistral Vibe needs to reach the skills and the handoff engine."""
    spec = manifest.reviewers
    if spec is None:
        return []
    # A project that never chose Vibe carries no row: the tool counts only
    # when the layout declares it or its agent directory is on disk.
    declared = lookup(project.layout, "harness.tools")
    chosen = _is_string_list(declared) and VIBE_TOOL in declared
    if not chosen and not (project.root / spec.surfaces[VIBE_TOOL].directory).is_dir():
        return []
    if project.channel == "marketplace":
        return [
            skipped(
                "vibe-config",
                "marketplace channel: no plugin serves Mistral Vibe, so the "
                "project holds no skills folder for it",
            )
        ]
    path = project.root / VIBE_CONFIG
    if not path.is_file():
        return [
            failed(
                "vibe-config",
                f"{VIBE_CONFIG} does not exist, so Mistral Vibe asks before "
                f"each handoff engine command. {RUN_INIT}, which scaffolds "
                "the file.",
            )
        ]
    try:
        config = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        return [
            failed(
                "vibe-config",
                f"{VIBE_CONFIG} could not be read ({exc}), so the Vibe "
                "settings were not checked. Make the file readable and "
                "valid TOML.",
            )
        ]
    agents = project.root / spec.surfaces[VIBE_TOOL].directory
    return [
        *_vibe_skill_paths_results(config),
        *_vibe_model_results(agents, config),
        _vibe_allowlist_result(config),
        *_vibe_hook_results(project.root),
    ]


def _vibe_skill_paths_results(config: Table) -> list[Result]:
    """Advise when skill_paths still names a skills folder: Vibe reads the home itself."""
    paths = lookup(config, "skill_paths")
    named = sorted(
        {
            name.removeprefix("./").rstrip("/")
            for name in (paths if _is_string_list(paths) else [])
        }.intersection(SKILLS_FOLDERS)
    )
    return [
        warned(
            "vibe-config",
            f"skill_paths in {VIBE_CONFIG} names {folder}, and Mistral Vibe "
            f"reads the skills from {SKILLS_FOLDERS[0]} without an entry. "
            f"Delete the entry {folder!r} from skill_paths in that file.",
        )
        for folder in named
    ]


def _vibe_model_results(agents: Path, config: Table) -> list[Result]:
    """Advise when an agent file pins a model alias the project config does not define."""
    missing = sorted(
        _vibe_pinned_aliases(agents)
        - _vibe_defined_aliases(lookup(config, "models"))
        - set(VIBE_BUILT_IN_ALIASES)
    )
    return [
        warned(
            "vibe-config",
            f"the Vibe agent files pin the model alias "
            f"{alias[:VIBE_ALIAS_SHOWN]!r}, and {VIBE_CONFIG} has no "
            "[[models]] entry with that alias. Mistral Vibe refuses an agent "
            "file whose alias the session does not define, so no agent "
            f"starts. Copy the [[models]] entry of the harness's own "
            f"{VIBE_CONFIG} skeleton into that file, with its thinking key: "
            "an entry without one runs the model with thinking off. The "
            "materialize skill proposes the entry.",
        )
        for alias in missing
    ]


def _vibe_defined_aliases(models: object) -> set[str]:
    # Vibe reads a [[models]] list or a table keyed by alias, and an entry
    # without an alias goes by its name.
    if isinstance(models, dict):
        return set(models)
    names = (
        entry.get("alias", entry.get("name"))
        for entry in (models if isinstance(models, list) else [])
        if isinstance(entry, dict)
    )
    return {name for name in names if isinstance(name, str)}


def _vibe_pinned_aliases(agents: Path) -> set[str]:
    # A project file is untrusted input: only a regular file is read, and
    # only to the bound. A file that cannot be read pins nothing here; the
    # reviewer roster check reports a broken file.
    pins: set[str] = set()
    for path in sorted(agents.glob("*.toml")) if agents.is_dir() else []:
        try:
            raw = b""
            if path.is_file():
                with path.open("rb") as handle:
                    raw = handle.read(SETTINGS_READ_LIMIT + 1)
            text = raw.decode("utf-8") if len(raw) <= SETTINGS_READ_LIMIT else ""
            head = tomllib.loads(text)
        except (OSError, ValueError, RecursionError):
            continue
        alias = head.get("active_model")
        if isinstance(alias, str) and alias:
            pins.add(alias)
    return pins


def _vibe_hook_results(root: Path) -> list[Result]:
    """Advise once per guard the hooks file does not register strict; a registered one draws no row."""
    # A project file is untrusted input: only a regular file is read, and
    # only to the bound.
    path = root / VIBE_HOOKS
    try:
        raw = b""
        if path.is_file():
            with path.open("rb") as handle:
                raw = handle.read(SETTINGS_READ_LIMIT + 1)
        text = raw.decode("utf-8") if len(raw) <= SETTINGS_READ_LIMIT else ""
        hooks = tomllib.loads(text).get("hooks")
    except (OSError, ValueError, RecursionError):
        hooks = None
    entries = hooks if isinstance(hooks, list) else []
    return [
        warned(
            "vibe-config",
            f"{VIBE_HOOKS} registers no strict {VIBE_GUARD_EVENT} hook on "
            f"{guard.match} that runs {guard.script}, so a Mistral "
            f"Vibe session can {guard.exposure}. Add "
            f'a [[hooks]] entry with type = "{VIBE_GUARD_EVENT}", '
            f'match = "{guard.match}", strict = true and '
            f'command = "python3 {guard.script}".',
        )
        for guard in VIBE_GUARDS
        if not any(_registers_vibe_guard(entry, guard) for entry in entries)
    ]


def _registers_vibe_guard(entry: object, guard: VibeGuard) -> bool:
    return (
        isinstance(entry, dict)
        and entry.get("type") == VIBE_GUARD_EVENT
        and _vibe_match_names(entry.get("match"), guard.match)
        and entry.get("strict") is True
        and any(
            word.strip("'\";") == guard.script
            or word.strip("'\";").endswith("/" + guard.script)
            for word in str(entry.get("command", "")).split()
        )
    )


def _vibe_match_names(match: object, tool: str) -> bool:
    """Tell whether a hook's `match` selects the tool, by Vibe's matcher rules."""
    # Vibe takes the short or the qualified name, as a case-insensitive glob,
    # or as a regular expression that matches in full after `re:`.
    if not isinstance(match, str):
        return False
    names = (tool, tool.replace("_", ".", 1))
    if match.startswith("re:"):
        try:
            pattern = re.compile(match.removeprefix("re:"))
        except re.error:
            return False
        return any(pattern.fullmatch(name) for name in names)
    return any(fnmatch.fnmatchcase(name, match.lower()) for name in names)


def _vibe_allowlist_result(config: Table) -> Result:
    # Vibe allows a command equal to an entry or starting with the entry and a space.
    allowlist = lookup(config, "tools.bash.allowlist")
    entries = allowlist if _is_string_list(allowlist) else []
    if any(
        entry == VIBE_ENGINE_COMMAND or VIBE_ENGINE_COMMAND.startswith(entry + " ")
        for entry in entries
    ):
        return passed("vibe-config", f"bash allowlist covers {VIBE_ENGINE_COMMAND}")
    return failed(
        "vibe-config",
        f"the [tools.bash] allowlist in {VIBE_CONFIG} lacks "
        f"{VIBE_ENGINE_COMMAND!r}, so every engine command asks for approval "
        "and a headless run denies it. Add that entry to the allowlist.",
    )


def check_codex_config(manifest: Manifest, project: Project) -> list[Result]:
    """Check the project files Codex CLI needs to reach the guards and the rules file."""
    spec = manifest.reviewers
    if spec is None:
        return []
    # A project that never chose Codex carries no row: the tool counts only
    # when the layout declares it or its agent directory is on disk.
    declared = lookup(project.layout, "harness.tools")
    chosen = _is_string_list(declared) and CODEX_TOOL in declared
    if not chosen and not (project.root / spec.surfaces[CODEX_TOOL].directory).is_dir():
        return []
    if project.channel == "marketplace":
        return [
            skipped(
                "codex-config",
                "marketplace channel: no plugin serves Codex CLI, so the "
                "project holds no hook file for it",
            )
        ]
    root = project.root
    return [
        *_codex_rules_file_results(root),
        *_codex_agent_cap_results(root),
        *_codex_hook_results(root),
    ]


def _codex_rules_file_results(root: Path) -> list[Result]:
    results = []
    override = root / CODEX_RULES_OVERRIDE
    if override.is_symlink() or override.exists():
        results.append(
            failed(
                "codex-config",
                f"{CODEX_RULES_OVERRIDE} exists, and Codex CLI reads it in place "
                f"of {RULES_FILE}, so a Codex session misses the project's "
                f"rules. Move its content into {RULES_FILE}, then delete it.",
            )
        )
    try:
        size = (root / RULES_FILE).stat().st_size
    except OSError:
        return results
    if size > CODEX_RULES_FILE_BYTES:
        results.append(
            warned(
                "codex-config",
                f"{RULES_FILE} holds {size} bytes, and Codex CLI reads "
                f"{CODEX_RULES_FILE_BYTES} bytes of project rules files, so a "
                f"Codex session gets the file cut short. Shorten {RULES_FILE}, "
                f"or set project_doc_max_bytes in {CODEX_CONFIG}.",
            )
        )
    return results


def _codex_agent_cap_results(root: Path) -> list[Result]:
    """Advise when the project config leaves the cap on open agents at Codex's default."""
    config = _bounded_table(root / CODEX_CONFIG, tomllib.loads)
    caps = [lookup(config, key) for key in CODEX_AGENT_CAP_KEYS]
    if any(
        isinstance(cap, int)
        and not isinstance(cap, bool)
        and cap > CODEX_DEFAULT_OPEN_AGENTS
        for cap in caps
    ):
        return []
    return [
        warned(
            "codex-config",
            f"{CODEX_CONFIG} sets no {CODEX_AGENT_CAP_KEYS[0]} above "
            f"{CODEX_DEFAULT_OPEN_AGENTS}, so a Codex session holds at most "
            f"{CODEX_DEFAULT_OPEN_AGENTS} agents open, finished ones "
            f"included, and one slice starts more. {RUN_INIT}, which "
            "scaffolds a missing file, or add the key under [agents] in an "
            "existing one.",
        )
    ]


def _bounded_table(path: Path, parse: Callable[[str], object]) -> Table:
    """Return a project file parsed as a table; empty when it is absent, too long or unreadable."""
    # A project file is untrusted input: only a regular file is read, and
    # only to the bound.
    try:
        if not path.is_file():
            return {}
        with path.open("rb") as handle:
            raw = handle.read(SETTINGS_READ_LIMIT + 1)
        if len(raw) > SETTINGS_READ_LIMIT:
            return {}
        parsed = parse(raw.decode("utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _codex_hook_results(root: Path) -> list[Result]:
    """Advise once per guard the hook file does not register, and state what the doctor cannot see."""
    events = _bounded_table(root / CODEX_HOOKS, json.loads).get("hooks")
    results = [
        warned(
            "codex-config",
            f"{CODEX_HOOKS} registers no {guard.event} hook"
            f"{' on ' + ' and '.join(guard.tools) if guard.tools else ''} that "
            f"runs {guard.script}{' ' + guard.mode if guard.mode else ''}, so "
            f"a Codex session can {guard.exposure}. "
            f"Copy the entry from harness/init/core/{CODEX_HOOKS} in the "
            "reference.",
        )
        for guard in CODEX_GUARDS
        if not _registers_codex_guard(events, guard)
    ]
    if not results:
        # Observed on Codex CLI 0.177.3: a project hook did not run until it
        # was trusted. That trust sits outside the project.
        results.append(
            passed(
                "codex-config",
                f"{CODEX_HOOKS} registers the {len(CODEX_GUARDS)} harness "
                "entries. Codex CLI skips a project hook until it is "
                "trusted, and the doctor cannot see that trust: this row "
                "passes with every guard skipped",
            )
        )
    if not (root / ".git").exists():
        results.append(
            warned(
                "codex-config",
                f"the hook commands in {CODEX_HOOKS} find their scripts from "
                "the top folder of the git repository, and this project is "
                "not one, so no guard script is found and every spawn is "
                "denied. Make the project a repository of its own, or write "
                "each script's own path into the commands.",
            )
        )
    return results


def _registers_codex_guard(events: object, guard: CodexGuard) -> bool:
    groups = events.get(guard.event) if isinstance(events, dict) else None
    running = [
        group
        for group in (groups if isinstance(groups, list) else [])
        if isinstance(group, dict) and _codex_group_runs(group.get("hooks"), guard)
    ]
    if not guard.tools:
        return bool(running)
    return all(
        any(_codex_matcher_selects(group.get("matcher"), tool) for group in running)
        for tool in guard.tools
    )


def _codex_matcher_selects(matcher: object, tool: str) -> bool:
    """Tell whether a hook group's matcher selects the tool: absent or a star selects all, else one of its alternatives names it."""
    if matcher is None or matcher in ("", "*", ".*"):
        return True
    if not isinstance(matcher, str) or len(matcher) > CODEX_MATCHER_CHARS:
        return False
    # The matcher is the project's text and is never run as a pattern: its
    # alternatives are compared as plain names.
    return tool in matcher.split("|")


def _codex_group_runs(hooks: object, guard: CodexGuard) -> bool:
    return any(
        isinstance(hook, dict)
        and isinstance(hook.get("command"), str)
        and re.search(
            rf"(?<![\w.-]){re.escape(guard.script)}(?![\w.-])", hook["command"]
        )
        and _codex_command_runs_mode(hook["command"], guard)
        for hook in (hooks if isinstance(hooks, list) else [])
    )


def _codex_command_runs_mode(command: str, guard: CodexGuard) -> bool:
    """Tell whether every run of the guard's script in a hook command is in the guard's mode."""
    if not guard.mode:
        return True
    modes = {
        _codex_mode_of(argument)
        for argument in _codex_script_arguments(command, guard.script)
    }
    return modes == {guard.mode}


def _codex_mode_of(argument: str | None) -> str:
    """Return the mode the guard runs in for an argument; empty when the argument is known at run time alone."""
    if argument is None:
        return CODEX_SPAWN_MODE
    if "$" in argument or "`" in argument:
        return ""
    # The guard reads an argument that names no mode as the spawn mode.
    return argument if argument in CODEX_GUARD_MODES else CODEX_SPAWN_MODE


def _codex_script_arguments(command: str, script: str) -> list[str | None]:
    """Return the first argument of each run of the script in a hook command; None for a run without one."""
    arguments: list[str | None] = []
    holders: set[str] = set()
    for words in _codex_simple_commands(command):
        rest = list(words)
        while rest and (assigned := _CODEX_ASSIGNMENT.fullmatch(rest[0])):
            rest.pop(0)
            if _codex_names_script(assigned.group(2), script, holders):
                holders.add(assigned.group(1))
        while rest and rest[0] in _CODEX_LEADING_WORDS:
            rest.pop(0)
        if rest and _CODEX_INTERPRETER.fullmatch(rest[0]):
            rest.pop(0)
            while rest and rest[0].startswith("-"):
                rest.pop(0)
        if rest and _codex_names_script(rest[0], script, holders):
            arguments.append(rest[1] if len(rest) > 1 else None)
    return arguments


def _codex_names_script(word: str, script: str, holders: set[str]) -> bool:
    variable = _CODEX_VARIABLE.fullmatch(word)
    if variable is not None:
        return (variable.group(1) or variable.group(2)) in holders
    return word == script or word.endswith("/" + script)


def _codex_simple_commands(command: str) -> Iterator[list[str]]:
    """Yield the words of each simple command, as a POSIX shell splits the text; none when it cannot be split."""
    lexer = shlex.shlex(
        command.replace("\\\n", " ").replace("\n", " ; "),
        posix=True,
        punctuation_chars=True,
    )
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return
    words: list[str] = []
    for token in tokens:
        if set(token) <= _CODEX_PUNCTUATION or token in _CODEX_COMMAND_BREAKS:
            # A redirection ends the arguments as a separator does.
            if words:
                yield words
            words = []
        else:
            words.append(token)
    if words:
        yield words


def check_version_skew(root: Path, version_date_file: Path) -> list[Result]:
    """Warn when the AGENTS.md stamp and the plugin's VERSION-DATE disagree."""
    try:
        plugin_date = _plugin_date(version_date_file)
        stamp_date = _stamp_date(root)
    except ValueError as exc:
        return [skipped("version-skew", str(exc))]
    if stamp_date == plugin_date:
        return [
            passed("version-skew", f"project engines and plugin agree: {plugin_date}")
        ]
    return [
        warned(
            "version-skew",
            f"AGENTS.md records a harness of {stamp_date}, and the plugin is "
            f"from {plugin_date}. " + _skew_hint(stamp_date, plugin_date),
        )
    ]


def _plugin_date(version_date_file: Path) -> str:
    try:
        first_line = version_date_file.read_text(encoding="utf-8").splitlines()[0]
    except (OSError, IndexError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read {version_date_file}: {exc}") from exc
    plugin_date = first_line.strip()
    if not _ISO_DATE_RE.fullmatch(plugin_date):
        raise ValueError(f"{version_date_file} carries no YYYY-MM-DD first line")
    return plugin_date


def _stamp_date(root: Path) -> str:
    try:
        # A byte-order mark may stand above the stamp.
        stamps = _stamp_lines((root / "AGENTS.md").read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(
            "no readable AGENTS.md stamp to compare (harness-stamp reports it)"
        ) from exc
    match = STAMP_WELL_FORMED.match(stamps[0].strip()) if len(stamps) == 1 else None
    if match is None:
        raise ValueError(
            "no well-formed AGENTS.md stamp to compare (harness-stamp reports it)"
        )
    return match.group(1)


def _skew_hint(stamp_date: str, plugin_date: str) -> str:
    # ISO dates order lexically, so the hint gives the stale side's action.
    if stamp_date < plugin_date:
        return (
            "Run /agent-team:materialize, which brings the project's "
            "engines and AGENTS.md chapters up to the plugin."
        )
    return "Update the plugin from the marketplace, then run /agent-team:materialize."


def run(
    project_root: Path,
    manifest_path: Path,
    plugin_version_date: Path | None = None,
) -> list[Result]:
    """Run every check over a project and return the rows in report order."""
    manifest = read_manifest(manifest_path)
    project = read_project(manifest, project_root)
    root = project.root
    results = check_project_data(manifest, project)
    for spec in manifest.files:
        results.extend(check_file_entry(spec, root))
    results.extend(check_layout_module_rules(project))
    results.extend(check_layout_review(project))
    results.extend(check_layout_defaults(project))
    results.extend(check_layout_gate(project))
    results.extend(check_layout_gate_verbs(manifest, project))
    results.extend(check_layout_gate_command(manifest, project))
    results.extend(check_backlog_connector(root))
    results.extend(check_build_bindings(root))
    results.extend(check_doc_budgets(manifest, project))
    results.extend(check_field_tables(manifest, root))
    results.extend(check_req_acceptance(manifest, root))
    results.extend(check_cross_doc(manifest, root))
    results.extend(check_handbook_refs(manifest, root))
    results.extend(check_handbook_docs_absent(manifest, root))
    results.extend(check_channel_invariants(project))
    results.extend(check_reviewer_roster(manifest, project))
    results.extend(check_reviewer_fresh_eyes(manifest, root))
    results.extend(check_hook_registration(project))
    results.extend(check_marketplace_tools(project))
    results.extend(check_suites(project))
    results.extend(check_skills_tree(manifest, project))
    results.extend(check_vibe_config(manifest, project))
    results.extend(check_codex_config(manifest, project))
    results.extend(check_required_chapters(root))
    results.extend(check_harness_stamp(root))
    results.extend(check_rules_file_shadow(root))
    results.extend(_version_skew_results(project, plugin_version_date))
    results.extend(check_engine_copies(project, plugin_version_date))
    return results


def _version_skew_results(project: Project, explicit: Path | None) -> list[Result]:
    version_date_file = explicit or _plugin_version_date_from_environment()
    if version_date_file is not None:
        return check_version_skew(project.root, version_date_file)
    if project.channel == "marketplace":
        return [
            skipped(
                "version-skew",
                "not checked: pass --plugin-version-date (the plugin doctor "
                "skill does) to compare engine and plugin dates",
            )
        ]
    return []


def _plugin_root(version_date_file: Path | None) -> Path | None:
    # A plugin skill that forgot the flag still has the plugin root in its
    # environment; a marketplace run then reports a visible row.
    if version_date_file is not None:
        return version_date_file.parent
    declared = os.environ.get("CLAUDE_PLUGIN_ROOT", "")
    return Path(declared) if declared else None


def _plugin_version_date_from_environment() -> Path | None:
    plugin_root = _plugin_root(None)
    if plugin_root is None:
        return None
    candidate = plugin_root / "VERSION-DATE"
    return candidate if candidate.is_file() else None


def check_engine_copies(
    project: Project, version_date_file: Path | None
) -> list[Result]:
    """Fail a marketplace project whose engine copies differ from the plugin's checksum list."""
    if project.channel != "marketplace":
        return []
    plugin_root = _plugin_root(version_date_file)
    if plugin_root is None:
        return [
            skipped(
                "engine-copies",
                "engine files not compared: the plugin's location is unknown. "
                "Run /agent-team:doctor, which passes it with --plugin-version-date.",
            )
        ]
    listing = plugin_root / ENGINE_CHECKSUMS
    module = plugin_root / PLUGIN_HOOK_FOLDER / HOOK_HELPER_MODULE
    try:
        # The plugin's own copy, never the project's .claude/hooks/ one: the
        # check compares the project with the plugin, by the plugin's rules.
        comparison = _comparison(plugin_root)
    except (OSError, ImportError, SyntaxError):
        return [
            failed(
                "engine-copies",
                f"the plugin's comparison {module} cannot be loaded, so the "
                "engine files were not compared. Reinstall the plugin.",
            )
        ]
    try:
        entries = comparison.read_manifest(listing)
    except (OSError, comparison.ManifestError):
        return [
            failed(
                "engine-copies",
                f"the plugin's engine list {listing} cannot be read, so the "
                "engine files were not compared. Reinstall the plugin.",
            )
        ]
    try:
        extra = [printable(rel) for rel in comparison.unlisted(entries, project.root)]
    except OSError:
        extra = [f"{ENGINE_DIR}/ or {SCHEMA_DIR}/ (not readable)"]
    try:
        differ = [printable(rel) for rel in comparison.changed(entries, project.root)]
    except OSError as exc:
        return [
            failed(
                "engine-copies",
                f"the engine file {exc.filename} cannot be read "
                f"({exc.strerror or exc}), so the engine files were not "
                "compared. Make it readable, or run /agent-team:materialize "
                "to replace it.",
            )
        ]
    rows = []
    if differ:
        rows.append(
            failed(
                "engine-copies",
                f"{len(differ)} engine file(s) differ from the plugin's (edited, "
                f"removed, or left from an older install): {_shown(differ)}. "
                "Run /agent-team:materialize to restore the plugin's copies.",
            )
        )
    if extra:
        rows.append(
            failed(
                "engine-copies",
                f"{len(extra)} file(s) or folder(s) in {ENGINE_DIR}/ or "
                f"{SCHEMA_DIR}/ are not the plugin's: {_shown(extra)}. Until each is gone, the handoff "
                "command asks before it runs. Move or remove each one; "
                "/agent-team:materialize removes the bytecode folders.",
            )
        )
    return rows or [
        passed("engine-copies", f"{len(entries)} engine file(s) match the plugin")
    ]


def _shown(names: Sequence[str]) -> str:
    shown = ", ".join(names[:SHOWN_ENGINE_COPIES])
    if len(names) > SHOWN_ENGINE_COPIES:
        shown += f" and {len(names) - SHOWN_ENGINE_COPIES} more"
    return shown


def _comparison(plugin: Path) -> ModuleType:
    """Import the plugin's comparison module from its hooks folder, ahead of every other place on the import path."""
    # The import system spells a module's file from an absolute path entry.
    folder = (plugin / PLUGIN_HOOK_FOLDER).resolve()
    # A module of the same name imported earlier, or found further down the
    # path, is not the plugin's: the one imported must come from its folder.
    sys.modules.pop(COMPARISON_MODULE, None)
    sys.path.insert(0, str(folder))
    try:
        module = importlib.import_module(COMPARISON_MODULE)
    finally:
        sys.path.remove(str(folder))
    if Path(module.__file__ or "") != folder / f"{COMPARISON_MODULE}.py":
        raise ImportError(f"{COMPARISON_MODULE} did not load from {folder}")
    return module


def render_report(results: Sequence[Result], *, as_json: bool) -> str:
    """Render the rows for the terminal, or as JSON."""
    if as_json:
        return json.dumps([result._asdict() for result in results], indent=2)
    # A detail may quote a key or a file name from the project tree; every
    # character that is not printable is dropped before the terminal render.
    lines = "".join(
        f"{result.status:4} {result.check}: {printable(result.detail)}\n"
        for result in results
    )
    failures = sum(1 for result in results if result.status == FAIL)
    return f"{lines}\n{failures} failure(s), {len(results)} check(s)"


def _manifest_defect(exc: Exception) -> str:
    # A missing key arrives as the bare key; every other defect as a sentence.
    return f"it has no key {exc}" if isinstance(exc, KeyError) else str(exc)


def _shown_value(value: object) -> str:
    # An absent key reads as "not set", never as Python's None.
    return "not set" if value is None else repr(value)


def main(argv: list[str] | None = None) -> int:
    """Run the doctor from the command line and return its exit code."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("command", choices=["check"])
    parser.add_argument(
        "--project-root",
        type=Path,
        default=None,
        help="the project to check (default: the project of the working directory)",
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--plugin-version-date",
        type=Path,
        default=None,
        help="on a plugin install, the plugin's VERSION-DATE file: its date "
        "is compared with the AGENTS.md stamp (a WARN when they differ), and "
        "the engine list beside it with the project's engine files",
    )
    args = parser.parse_args(argv)
    try:
        root = (
            find_project_root(Path.cwd())
            if args.project_root is None
            else args.project_root.resolve()
        )
    except NoProjectError as exc:
        sys.stderr.write(f"doctor: {exc}\n")
        return NO_PROJECT_EXIT
    try:
        read_manifest(args.manifest)
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError, re.error) as exc:
        sys.stderr.write(
            f"doctor: the expectations file {printable(str(args.manifest))} "
            f"could not be used ({printable(_manifest_defect(exc))}), so no "
            f"check ran. {RUN_MATERIALIZE}, which restores the file.\n"
        )
        return 2
    try:
        results = run(root, args.manifest, args.plugin_version_date)
    except NotUtf8Error as exc:
        results = [
            failed(
                "encoding",
                f"{exc.path} is not UTF-8 text, so the checks stopped at it "
                "and no other row was made. Save the file as UTF-8, then run "
                "the doctor again.",
            )
        ]
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError, re.error) as exc:
        sys.stderr.write(
            "doctor: the checks stopped on an error and printed no result "
            f"({printable(str(exc))}). Resolve what the error names, then "
            "run the doctor again.\n"
        )
        return 2
    print(render_report(results, as_json=args.json))
    return 1 if any(result.status == FAIL for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
