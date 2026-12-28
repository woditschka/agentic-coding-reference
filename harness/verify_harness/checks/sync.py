"""Hold the rendered trees to their sources and the cross-file content invariants."""

import datetime
import html
import json
import math
import re
import statistics
import subprocess
import sys
import tomllib
from collections import Counter
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import changelog
import registry
import retired_paths
import skills_tree
import upgrade_floor
from registry import STACKS, TOOLS

from verify_harness.battery import Battery, RenderCheck, check_render_faithful
from verify_harness.text import (
    BUILT_MARKETPLACE,
    FENCE,
    FENCE_PAIR,
    HERE,
    LOCAL_SKILL_LINK,
    ROOT,
    SCRATCH,
    SIBLING_SKILL_LINK,
    TOP_KEY,
    fence_state,
    frontmatter_lines,
    frontmatter_scalar,
    frontmatter_top_keys,
    h2_headings,
    heading_anchors,
    is_binary,
    norm_links,
    read_text,
    rel,
    section_rows,
    severity_headings,
    strip_frontmatter,
    tag_findings,
    walk_files,
)

# The template tokens are built by concatenation so this package never
# matches itself.
PH_TOKENS = tuple("{{" + t + "}}" for t in ("PROJECT_NAME", "PROJECT_DESCRIPTION"))
PH_ALLOW = re.compile(
    r"^(\.claude/skills/init/SKILL\.md$"
    r"|harness/init/"
    r"|harness/core/\.claude/skills/doctor/"
    r"|harness/core/scripts/agent-team/tests/test_doctor\.py$"
    r"|samples/[a-z-]+/(?:[a-z-]+/)?\.(?:claude|agents)/skills/doctor/"
    r"|samples/[a-z-]+/(?:[a-z-]+/)?scripts/agent-team/tests/test_doctor\.py$"
    r"|samples/[a-z-]+/(?:[a-z-]+/)?AGENTS\.md$"
    r"|samples/[a-z-]+/(?:[a-z-]+/)?docs/(prd|system-design)\.md$"
    r"|samples/go/Makefile$"
    # The eval runner fills the init skeletons' tokens per arm; it and its
    # tests name them literally.
    r"|evals/run_eval\.py$"
    r"|evals/tests/test_run_setup\.py$)"
)

TREND_PAGE = "evals/results/TREND.md"
RUNS_DIR = "evals/results/runs"
DECK_SLIDES = "docs/deck/slides.html"
DEMO_CAST = "docs/deck/casts/bugfix.cast"
WALKTHROUGH = "docs/feature-walkthrough.md"
ROOT_README = "README.md"
PUBLISHED_DOCUMENTS = (DECK_SLIDES, ROOT_README, WALKTHROUGH)
DECK_STAMP = re.compile(r'<p class="source">Harness (v\d+(?:\.\d+)+):')
COST_HEADLINE = re.compile(r"[Aa]bout \$(\d+) a feature")
# An identifier a failure line may print: ASCII word characters, dots, and
# dashes, starting with a word character.
SLUG = re.compile(r"\w[\w.-]*", re.ASCII)
# Each path segment is a slug, so the header can name neither a parent
# directory nor an absolute path.
CAST_SOURCE = re.compile(rf"Ledger replay: ({RUNS_DIR}/\w[\w.-]*/\w[\w.-]*)", re.ASCII)
TASK_HEADING = re.compile(r"#### (\w[\w.-]*)", re.ASCII)
TABLE_RULE = re.compile(r"\|[-:| ]+\|")
RESULT_COLUMNS = frozenset({"Version", "Bar", "Cost/pass", "Wall"})
REFUSAL_COLUMN = "Outcome"
# The trend tables' cell shapes: `~` marks a provisional figure, `>=` a lower
# bound, `?` an unrecorded wall, and a dash a cell without a clearing rep.
COST_CELL = re.compile(r"~?(?:>=)?\$(\d+\.\d\d)")
WALL_CELL = re.compile(r"(~?(?:\d+|\?))m")
BAR_CELL = re.compile(r"(~?\d+)/(\d+)")
NO_COST = "—"
SECONDS_PER_MINUTE = 60
ROUND_HALF_UP = 0.5
SHOWN_VALUE_CHARS = 80


@dataclass(frozen=True, slots=True)
class DemoRun:
    """The recorded run the demo replays: identifiers are slugs, numbers finite."""

    folder: str
    task: str
    label: str
    rep: int
    wall_seconds: float
    cost: float
    records: int
    req_id: str


TEMPLATES_REL = Path(".claude/skills/doctor/templates")
# The briefs that carry principles. The others hold a project's own content.
PRINCIPLE_BRIEFS = (
    "architecture-principles.md",
    "security-principles.md",
    "testing-principles.md",
)
BRIEF_STAMP = "<!-- harness: "
# The workspace states the boundaries between its members in place of the stack's table.
OWN_REALIZATIONS = (
    Path("samples/product-workspace/bookstore/docs/security-principles.md"),
)
ENFORCER_SKILLS = ("code-quality-review", "design-validation")
CHECKLIST_LINE = re.compile(r"^\s*- \[ \] ")
# The vocabulary of the brief's open catalog plus any framework annotation:
# a checklist line naming one is a tactic unless it cites the brief, states
# a closed-kernel property, or wires the framework.
TACTIC_VOCABULARY = re.compile(
    r"(?-i:@[A-Z]\w+)|\b(?:mappers?|anti-corruption|repositor(?:y|ies)|aggregates?"
    r"|value objects?|domain services?|application services?|transactions?"
    r"|serializ\w*|persist\w*|annotations?|stereotypes?)\b",
    re.IGNORECASE,
)
BRIEF_CITATION = re.compile(
    r"\bbriefs?\b|architecture-principles|Language Realization", re.IGNORECASE
)
REALIZATION_SUFFIX = ".realization.md"
REALIZATION_HEADING = "## Language Realization"
# A sample outside samples/<stack>/ that carries a stack's fragment in its
# brief: the bookstore umbrella is a generic-stack consumer whose members are
# Spring, so its brief realizes the Java default and is pinned to it.
FRAGMENT_CARRIERS = (("java-spring-boot", Path("samples/product-workspace/bookstore")),)
CORE_STACK_TOKENS = re.compile(
    r"\bgo\.mod\b|gradlew|build\.gradle|pom\.xml|\.go\b|\.java\b"
    r"|golangci|spotless|JUnit|com/example"
)
SHOWN_STACK_TOKEN_HITS = 10

DESIGN_BLOCK_VERDICTS = {
    "covered",
    "minor",
    "new",
    "refactor-first",
    "foundational",
    "conflicting",
}
REVIEW_FEEDBACK_VERDICTS = {"approved", "changes_requested", "blocked"}
GATE_VERBS_KEY = "gate.verbs"

CLAUDE_AGENTS = TOOLS["claude"]["agents_dir"]
COPILOT_AGENTS = TOOLS["copilot"]["agents_dir"]
OPENCODE_AGENTS = TOOLS["opencode"]["agents_dir"]
VIBE_AGENTS = TOOLS["vibe"]["agents_dir"]
CODEX_AGENTS = TOOLS["codex"]["agents_dir"]
# A mirror surface with this suffix holds TOML: a head of top-level keys and
# the body as one string, where the others hold frontmatter. The registry row
# names the key the body sits under; the key of the model pin is each tool's.
TOML_MIRROR_SUFFIX = ".toml"
TOML_BODY_KEYS = registry.mirror_body_keys()
TOML_MODEL_KEYS = {VIBE_AGENTS: "active_model", CODEX_AGENTS: "model"}
# The checker parses the mirror surfaces on its own so one parsing bug
# cannot pass both it and the renderer.
MIRROR_SURFACES = registry.mirror_surfaces()
AGENT_SURFACES = ((CLAUDE_AGENTS, TOOLS["claude"]["suffix"]), *MIRROR_SURFACES)
LAYERS = (HERE / "core", *(HERE / "stacks" / stack for stack in STACKS))

# Claude Code's bundled skill and command names. Bare-name skill resolution
# walks enterprise > personal > project > bundled, so a preloaded frontmatter
# name on this list loads the bundled skill instead of the harness one, and
# does so silently. update-research refreshes this pin.
CLAUDE_CODE_BUNDLED_SKILLS = frozenset(
    {
        "batch",
        "claude-api",
        "code-review",
        "dataviz",
        "debug",
        "design-sync",
        "doctor",
        "fewer-permission-prompts",
        "find-skills",
        "init",
        "keybindings-help",
        "loop",
        "run",
        "schedule",
        "security-review",
        "simplify",
        "update-config",
        "verify",
    }
)

# Per-surface frontmatter vocabularies, pinned from each tool's agent
# documentation and restated in docs/cross-tool-strategy.md. toolCallBudget is
# the harness's own key, valid on the surfaces whose tool passes over a key it
# does not know; variant-of is its render key on the .claude surface only.
# OpenCode and Vibe take neither: each reports a key outside its schema.
# Codex CLI drops a file that carries one.
HARNESS_FRONTMATTER_KEYS = frozenset({"toolCallBudget"})
FRONTMATTER_VOCABULARY: dict[str, frozenset[str]] = {
    CLAUDE_AGENTS: frozenset(
        {
            "name",
            "description",
            "tools",
            "disallowedTools",
            "model",
            "effort",
            "maxTurns",
            "hooks",
            "skills",
            "isolation",
            "background",
            "variant-of",
        }
    ),
    COPILOT_AGENTS: frozenset(
        {"name", "description", "tools", "model", "hooks", "mcp-servers", "handoffs"}
    ),
    # OpenCode 2.6.7, the native agent keys. A file that carries `permissions`
    # is read as native, and a 1.x key in it is ignored with a log warning.
    OPENCODE_AGENTS: frozenset(
        {
            "name",
            "description",
            "mode",
            "model",
            "system",
            "steps",
            "permissions",
            "hidden",
            "color",
            "disabled",
            "request",
        }
    ),
    # Vibe 3.1.5, vibe/core/agents/models.py: the keys AgentProfile.from_toml
    # reads, then the settings an agent file may carry (_AGENT_KEYS).
    VIBE_AGENTS: frozenset(
        {
            "description",
            "display_name",
            "instructions",
            "agent_type",
            "safety",
            "active_model",
            "models",
            "providers",
            "allowed_models",
            "compaction_model",
            "vision_model",
            "auto_compact_threshold",
            "enabled_tools",
            "disabled_tools",
            "enabled_skills",
            "disabled_skills",
            "skill_paths",
            "system_prompt_id",
            "system_prompt_behavior",
            "tools",
        }
    ),
    # Codex CLI 0.177.3 refuses an agent file with a key it does not know and
    # drops the file. The pin is the five keys the harness writes, not the
    # tool's whole schema: a sixth key is a reviewed change to this pin.
    CODEX_AGENTS: frozenset(
        {
            "name",
            "description",
            "model",
            "model_reasoning_effort",
            "developer_instructions",
        }
    ),
}
# The actions OpenCode's built-in tools check: the permissions page at 2.4.5,
# and artifact_publish from the 2.6.7 source.
OPENCODE_PERMISSION_ACTIONS = frozenset(
    {
        "read",
        "edit",
        "glob",
        "grep",
        "shell",
        "subagent",
        "skill",
        "question",
        "webfetch",
        "websearch",
        "generate_image",
        "artifact_publish",
        "browser",
        "external_directory",
        "execute",
        "opencode_list_mcp_resources",
        "opencode_read_mcp_resource",
    }
)
OPENCODE_PERMISSION_EFFECTS = frozenset({"allow", "ask", "deny"})
# Denials every shipped OpenCode agent states: a dispatched agent never
# converses, and a subagent does not inherit the parent session's denials.
OPENCODE_REQUIRED_DENIALS = frozenset({"question"})
# One rule per line, as a flow mapping indented by spaces, the resource
# quoted: a bare `*` is a YAML alias, and OpenCode skips a file it cannot parse.
OPENCODE_RULE = re.compile(
    r"""^ +- *\{ *action: *(?P<action>"[^"]*"|'[^']*'|[A-Za-z0-9_-]+), *"""
    r"""resource: *(?P<resource>"[^"]*"|'[^']*'), *"""
    r"""effect: *(?P<effect>"[^"]*"|'[^']*'|[A-Za-z]+) *\} *$"""
)
# The built-in tools a Vibe profile's `enabled_tools` narrows
# (vibe/app_server/_unified_permissions.py RUST_BUILTIN_TOOL_SOURCES). Search
# runs through `bash`; a retired name such as `grep` matches no tool.
VIBE_TOOL_NAMES = frozenset({"read_file", "write_file", "edit", "bash", "skill"})
VIBE_AGENT_TYPE = "subagent"
# Vibe runs one model: every head pins this alias, the tier variants included,
# and the scaffolded .vibe/config.toml defines it. A model change is one
# replace over the agent files and that entry.
VIBE_MODEL_PIN = "mistral-5-flash"
# Vibe rejects a subagent whose instructions run longer
# (mistralai_vibe_local_harness/vibe/_subagents/_models.py
# MAX_DECLARED_INSTRUCTION_CHARS).
VIBE_INSTRUCTION_CHARS = 64 * 1024
# Codex CLI runs two models, by the tier of the .claude base: the first where
# the base pins one of the named higher-tier families, the second elsewhere.
# Every head pins one effort level.
CODEX_HIGHER_TIER_PIN = "gpt-6.3-astra"
CODEX_ROUTINE_TIER_PIN = "gpt-6.2-sol"
CODEX_HIGHER_TIER_FAMILIES = ("opus", "fable")
CODEX_EFFORT_PIN = "medium"

ADOPTION_SKILLS = ("init", "materialize")
ADOPTION_CHAPTER = "## Adopt in a Project"
VERBATIM_OWNED_FILES = frozenset(
    {
        "scripts/backlog.sh",
        "scripts/stack.sh",
        "scripts/layout.toml",
        ".vibe/config.toml",
        ".vibe/hooks.toml",
        ".codex/config.toml",
        ".codex/hooks.json",
    }
)
# The workspace umbrella is a generic-stack consumer. It declares its members
# in the layout and binds its own checks, so those two files are its own.
UMBRELLA = Path("samples/product-workspace/bookstore")
UMBRELLA_OWN_FILES = frozenset({"scripts/layout.toml", "scripts/stack.sh"})

# The hand-owned parallel file pairs, gated on rosters and vocabulary, never
# prose.
IDE_SKILL_PAIRS = (
    (
        "stacks/go/.claude/skills/goland/SKILL.md",
        "stacks/java-spring-boot/.claude/skills/intellij-idea/SKILL.md",
    ),
    (
        "stacks/go/.claude/skills/goland/goland-mcp-integration.md",
        "stacks/java-spring-boot/.claude/skills/intellij-idea/intellij-mcp-integration.md",
    ),
    (
        "stacks/go/.claude/skills/goland-doctor/SKILL.md",
        "stacks/java-spring-boot/.claude/skills/intellij-idea-doctor/SKILL.md",
    ),
)
# Product-prose H2 pairs pinned as expected divergence, scoped per pair; a
# pin never licenses the same divergence in another file.
IDE_HEADING_DELTA = {
    IDE_SKILL_PAIRS[0]: {
        ("The Go toolchain stays canonical", "Gradle Stays Canonical")
    },
}
STACK_PARALLEL_FLOOR = 10


def _stack_parallel_files() -> tuple[str, ...]:
    """Derive the roster of .claude markdown files every stack carries."""
    per_stack = [
        {
            path.relative_to(HERE / "stacks" / stack).as_posix()
            for path in (HERE / "stacks" / stack / ".claude").rglob("*.md")
        }
        for stack in STACKS
    ]
    common = set.intersection(*per_stack)
    if len(common) < STACK_PARALLEL_FLOOR:
        raise RuntimeError(
            f"derived stack-parallel roster holds {len(common)} three-way "
            f"files — below the {STACK_PARALLEL_FLOOR}-file floor; stacks tree broken?"
        )
    return tuple(sorted(common))


# Any .claude/**/*.md present in all three stacks is stack-parallel by
# construction; a new three-way file joins the gate without registration.
# The contract-bearing level is the H2 roster; prose below the headings
# diverges per stack freely. A heading only some stacks carry is pinned with
# its exact carrier set, so a carrier dropping it still fails.
STACK_PARALLEL_FILES = _stack_parallel_files()
STACK_PARALLEL_PINNED: dict[str, dict[str, tuple[str, ...]]] = {
    # The agents README names its stack's IDE oracle in the MCP heading;
    # generic binds no oracle and carries no MCP section.
    ".claude/agents/README.md": {
        "MCP Tools (GoLand oracle)": ("go",),
        "MCP Tools (IntelliJ oracle)": ("java-spring-boot",),
    },
    # go/java bind an IDE oracle; only java binds a config surface; generic
    # binds neither.
    ".claude/skills/code-quality-gate/SKILL.md": {
        "IDE Static Analysis (optional)": ("go", "java-spring-boot"),
        "Configuration Sync": ("java-spring-boot",),
    },
    # Each stack names its own checks slot.
    ".claude/skills/security-checks/SKILL.md": {
        "Go-Specific Security Checks": ("go",),
        "Java-Specific Security Checks": ("java-spring-boot",),
        "Stack-Specific Security Checks": ("generic",),
        "IDE-Assisted Checks (optional)": ("go", "java-spring-boot"),
    },
    ".claude/skills/code-quality-review/SKILL.md": {
        "IDE-Assisted Review (optional)": ("go", "java-spring-boot"),
    },
}

_VARIANT_OF = re.compile(r"^variant-of:[ \t]*([A-Za-z0-9_-]+)[ \t]*$")
_FOLDED_SCALAR_MARKERS = (">", ">-", "|", "|-")


def _frontmatter_description(text: str) -> str | None:
    """Return the frontmatter description, folded when block-style, or None when absent."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    collected: list[str] | None = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if collected is not None:
            if not line.strip() or line.startswith((" ", "\t")):
                collected.append(line.strip())
                continue
            break
        if line.startswith("description:"):
            value = line[len("description:") :].strip()
            if value in _FOLDED_SCALAR_MARKERS:
                collected = []
            else:
                return value
    return " ".join(collected) if collected is not None else None


def _frontmatter_variant_of(text: str) -> str | None:
    """Return the `variant-of:` target inside the frontmatter block, or None."""
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        return None
    for line in lines[1:]:
        if line.rstrip() == "---":
            return None
        match = _VARIANT_OF.match(line)
        if match:
            return match.group(1)
    return None


def _frontmatter_skills(text: str) -> list[str]:
    """Return the block-list values of the frontmatter `skills:` key, or [] when absent."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    names: list[str] | None = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if names is not None:
            item = line.strip()
            if item.startswith("- "):
                names.append(item[2:].strip().strip("'\""))
                continue
            break
        if line.rstrip() == "skills:":
            names = []
    return names or []


@dataclass(frozen=True, slots=True)
class _AgentFile:
    """One agent surface file with its text read once."""

    path: Path
    text: str

    @classmethod
    def load(cls, path: Path) -> "_AgentFile":
        """Read the agent file at path."""
        return cls(path, read_text(path))

    @property
    def body(self) -> list[str]:
        """Return the lines below the frontmatter."""
        return strip_frontmatter(self.text)

    def scalar(self, key: str) -> str:
        """Return the frontmatter scalar under key, or an empty string."""
        return frontmatter_scalar(self.text, key)


def _surface_files(layer: Path, agents_dir: str, suffix: str) -> list[Path]:
    """List the agent files of one surface in one layer, docs excluded."""
    directory = layer / agents_dir
    if not directory.is_dir():
        return []
    return [
        path
        for path in sorted(directory.glob(f"*{suffix}"))
        if path.stem not in registry.AGENT_DOC_STEMS
    ]


def _agent_files() -> Iterator[Path]:
    """Yield every agent file on every surface of every layer."""
    for layer in LAYERS:
        for agents_dir, suffix in AGENT_SURFACES:
            yield from _surface_files(layer, agents_dir, suffix)


def check_bundled_skill_collision(b: Battery) -> None:
    """Refuse a `skills:` preload that names a Claude Code bundled skill."""
    b.note("bundled-skill-name collision (frontmatter preloads)")
    scanned = 0
    collisions: list[str] = []
    for path in _agent_files():
        names = _frontmatter_skills(read_text(path))
        if not names:
            continue
        scanned += 1
        collisions.extend(
            f"{rel(path)}: skills entry {name!r} collides with a "
            "Claude Code bundled skill — the bundled copy wins the bare name "
            "on the plugin channel"
            for name in names
            if name in CLAUDE_CODE_BUNDLED_SKILLS
        )
    if scanned == 0:
        b.fail("bundled-skill collision check scanned zero skills lists")
        return
    b.report(collisions, f"{scanned} skills lists carry no bundled-skill name")


def _variant_drift(
    variant: _AgentFile, target: _AgentFile, layer_pins: Collection[str]
) -> str | None:
    """Return the first rule a tier variant breaks against its target, or None.

    layer_pins holds the model pins the layer's plain agents carry: the variant
    pins one of them, never its base's, so it is the other tier by construction.
    """
    target_name = target.path.stem
    model = variant.scalar("model")
    rules = (
        (
            _frontmatter_variant_of(target.text) is not None,
            f"{rel(variant.path)} chains variant-of onto variant {target_name}",
        ),
        (
            variant.path.stem != f"{target_name}-routine",
            f"{rel(variant.path)} carries variant-of {target_name} but is not "
            f"named {target_name}-routine — the only sanctioned variant shape",
        ),
        (
            variant.body != target.body,
            f"variant body drift: {rel(variant.path)} != {rel(target.path)} "
            "— run render-agent-mirrors, never hand-edit a variant",
        ),
        # A variant on its base's model is a no-op every other gate would pass.
        (
            not model or model == target.scalar("model"),
            f"variant model pin drift: {rel(variant.path)} pins "
            f"{model or 'nothing'}, its base's model — a tier variant pins "
            "the other tier",
        ),
        # The other tier is one the layer already runs, so a pin the mapping
        # tables never saw cannot enter through the variant.
        (
            model not in layer_pins,
            f"variant model pin drift: {rel(variant.path)} pins {model}, which "
            "no plain agent in the layer carries — a tier variant pins a tier "
            "the layer already runs",
        ),
        # A variant without its own effort pin inherits the session's, so
        # the tier it runs is not the one the frontmatter states.
        (
            not variant.scalar("effort"),
            f"variant effort pin missing in {rel(variant.path)} "
            "— a tier variant pins its own effort",
        ),
    )
    return next((message for broken, message in rules if broken), None)


def _variant_problems(layer: Path, base: _AgentFile) -> list[str]:
    """Gate a base carrying `variant-of:` against the target it names."""
    target_name = _frontmatter_variant_of(base.text)
    if target_name is None:
        return []
    target_path = layer / CLAUDE_AGENTS / f"{target_name}.md"
    if not target_path.is_file():
        return [
            f"{rel(base.path)} names variant-of {target_name}, "
            "which has no base in this layer"
        ]
    plain = _plain_agents(layer)
    drift = _variant_drift(
        base, _AgentFile.load(target_path), {agent.scalar("model") for agent in plain}
    )
    if drift:
        return [drift]
    return _variant_mirror_problems(layer, base, plain)


def _plain_agents(layer: Path) -> list[_AgentFile]:
    """Load the layer's .claude agents that carry no `variant-of:` key."""
    agents = [
        _AgentFile.load(path)
        for path in _surface_files(layer, CLAUDE_AGENTS, TOOLS["claude"]["suffix"])
    ]
    return [agent for agent in agents if _frontmatter_variant_of(agent.text) is None]


def _variant_mirror_problems(
    layer: Path, variant: _AgentFile, plain: list[_AgentFile]
) -> list[str]:
    """Hold each mirror of a variant to the pin its tier's plain agents carry there."""
    # The mirror frontmatter is hand-owned, so the saving the model pin
    # carries to Copilot and OpenCode rests on this comparison alone. Vibe is
    # the fourth mirror surface and saves nothing: a surface whose plain
    # agents all pin one value runs one model, the tier's pin is that value,
    # and the variant runs what its base runs there.
    tier = [
        agent for agent in plain if agent.scalar("model") == variant.scalar("model")
    ]
    problems = []
    for mirror_dir, suffix in MIRROR_SURFACES:
        mirror_path = layer / mirror_dir / f"{variant.path.stem}{suffix}"
        if not mirror_path.is_file():
            continue  # the mirror check reports the missing copy
        surface_pins = _surface_pins(layer, mirror_dir, suffix, plain)
        tier_pins = _surface_pins(layer, mirror_dir, suffix, tier)
        pin = _mirror_model_pin(mirror_path)
        if len(surface_pins) == 1 and pin not in surface_pins:
            problems.append(
                f"variant mirror pin drift: {rel(mirror_path)} pins {pin or 'nothing'}; "
                f"this surface runs one model, {next(iter(surface_pins)) or 'nothing'}, "
                "and every agent pins it"
            )
        elif len(surface_pins) != 1 and pin not in tier_pins:
            problems.append(
                f"variant mirror pin drift: {rel(mirror_path)} pins {pin or 'nothing'}; "
                f"the layer's {variant.scalar('model')} agents pin "
                f"{', '.join(sorted(tier_pins)) or 'nothing'} on this surface"
            )
    return problems


def _tier_pin_problems(layer: Path) -> list[str]:
    """Hold each surface that runs more than one model to one mirror pin per base model."""
    # The mirror frontmatter is hand-owned, so a plain agent's mirror on the
    # other tier's pin differs from its base in nothing another check reads.
    plain = _plain_agents(layer)
    tiers: dict[str | None, list[_AgentFile]] = {}
    for agent in plain:
        tiers.setdefault(agent.scalar("model"), []).append(agent)
    problems: list[str] = []
    for mirror_dir, suffix in MIRROR_SURFACES:
        # A surface whose plain agents all pin one value runs one model.
        if len(_surface_pins(layer, mirror_dir, suffix, plain)) == 1:
            continue
        pins = {
            model: _surface_pins(layer, mirror_dir, suffix, agents)
            for model, agents in tiers.items()
        }
        problems.extend(
            f"mirror pin drift in {rel(layer / mirror_dir)}: the layer's "
            f"{model or 'unpinned'} agents pin {', '.join(sorted(found))} — "
            "one base model maps to one pin on a surface"
            for model, found in pins.items()
            if len(found) > 1
        )
    return problems


def _surface_pins(
    layer: Path, mirror_dir: str, suffix: str, agents: list[_AgentFile]
) -> set[str]:
    """Return the model pins the given agents' mirrors carry on one surface."""
    paths = (layer / mirror_dir / f"{agent.path.stem}{suffix}" for agent in agents)
    return {_mirror_model_pin(path) for path in paths if path.is_file()}


def _toml_mirror(path: Path) -> dict[str, Any] | None:
    """Parse a TOML mirror, or return None when it does not parse."""
    try:
        return tomllib.loads(read_text(path))
    except tomllib.TOMLDecodeError:
        return None


def _mirror_surface(path: Path) -> str:
    """Return the agents directory a mirror file sits in, as the registry names it."""
    return f"{path.parent.parent.name}/{path.parent.name}"


def _mirror_model_pin(path: Path) -> str:
    """Return the model a mirror pins: its surface's model key in a TOML head, `model` in frontmatter."""
    if not path.name.endswith(TOML_MIRROR_SUFFIX):
        return _AgentFile.load(path).scalar("model")
    pin = (_toml_mirror(path) or {}).get(TOML_MODEL_KEYS[_mirror_surface(path)])
    return pin if isinstance(pin, str) else ""


def _description_drift(
    base: _AgentFile, mirror_path: Path, mirror_description: str | None
) -> list[str]:
    """Compare the whitespace-folded descriptions of a base and a mirror."""
    base_description = _frontmatter_description(base.text)
    if base_description is None:
        return [f"no frontmatter description parsed in {rel(base.path)}"]
    if mirror_description is None:
        return [f"no frontmatter description parsed in {rel(mirror_path)}"]
    if " ".join(base_description.split()) != " ".join(mirror_description.split()):
        return [
            f"agent description drift: {rel(mirror_path)} != {rel(base.path)} "
            "— mirror descriptions restate the base verbatim"
        ]
    return []


def _toml_mirror_problems(base: _AgentFile, mirror_path: Path) -> list[str]:
    """Compare one TOML mirror's body string and `description` against its base."""
    data = _toml_mirror(mirror_path)
    if data is None:
        return [f"{rel(mirror_path)} does not parse as TOML"]
    body_key = TOML_BODY_KEYS[_mirror_surface(mirror_path)]
    instructions = data.get(body_key)
    if not isinstance(instructions, str):
        return [f"no `{body_key}` string in {rel(mirror_path)}"]
    problems = []
    if LOCAL_SKILL_LINK in instructions.replace(SIBLING_SKILL_LINK, ""):
        problems.append(
            f"un-rewritten skill link ({LOCAL_SKILL_LINK}) in {rel(mirror_path)} "
            "— broken from this directory"
        )
    # TOML drops the newline right after the opening delimiter, so the value
    # is the rendered body and the newline before the closing delimiter.
    expected = "\n".join(base.body) + "\n"
    if instructions.replace(SIBLING_SKILL_LINK, LOCAL_SKILL_LINK) != expected:
        problems.append(
            f"agent body drift (head aside): {rel(mirror_path)} != {rel(base.path)}"
        )
    description = data.get("description")
    problems.extend(
        _description_drift(
            base, mirror_path, description if isinstance(description, str) else None
        )
    )
    return problems


def _mirror_problems(base: _AgentFile, mirror_path: Path) -> list[str]:
    """Compare one rendered mirror against its base body and description."""
    if not mirror_path.is_file():
        return [f"missing per-tool agent copy {rel(mirror_path)}"]
    if mirror_path.name.endswith(TOML_MIRROR_SUFFIX):
        return _toml_mirror_problems(base, mirror_path)
    mirror = _AgentFile.load(mirror_path)
    problems = []
    # Each link form is asserted, not just normalized: a sibling whose link
    # was never rewritten is byte-equal to the base and would otherwise pass
    # while shipping a link broken from its directory.
    if any(
        LOCAL_SKILL_LINK in line.replace(SIBLING_SKILL_LINK, "") for line in mirror.body
    ):
        problems.append(
            f"un-rewritten skill link ({LOCAL_SKILL_LINK}) in {rel(mirror_path)} "
            "— broken from this directory"
        )
    if norm_links(mirror.body) != base.body:
        problems.append(
            f"agent body drift (frontmatter aside): {rel(mirror_path)} != {rel(base.path)}"
        )
    problems.extend(
        _description_drift(base, mirror_path, _frontmatter_description(mirror.text))
    )
    return problems


def _agent_base_problems(layer: Path, base: _AgentFile) -> list[str]:
    """Gate one .claude base: its body, its variant target, and its mirrors."""
    problems = []
    if not any(line.strip() for line in base.body):
        problems.append(
            f"empty body (or missing frontmatter fence) in {rel(base.path)}"
        )
    problems.extend(_variant_problems(layer, base))
    if any(SIBLING_SKILL_LINK in line for line in base.body):
        problems.append(
            f"sibling link form ({SIBLING_SKILL_LINK}) in {rel(base.path)} "
            f"— the claude copy uses {LOCAL_SKILL_LINK}"
        )
    for mirror_dir, suffix in MIRROR_SURFACES:
        mirror_path = layer / mirror_dir / f"{base.path.stem}{suffix}"
        problems.extend(_mirror_problems(base, mirror_path))
    return problems


def _stray_mirror_problem(
    layer: Path, mirror_dir: str, suffix: str, file: Path
) -> str | None:
    """Name why a file in a mirror directory has no base, or None when it has one."""
    if file.stem in registry.AGENT_DOC_STEMS:
        # The tool loads every matching file as an agent and the renderer's
        # prune never deletes a doc, so a stray doc would ship live.
        return (
            f"{rel(file)} — doc file in a tool agents dir; docs "
            f"live in {CLAUDE_AGENTS}/ only"
        )
    if not file.name.endswith(suffix) or file.name == suffix:
        kind = (
            "copilot agents must be <name>.agent.md"
            if mirror_dir == COPILOT_AGENTS
            else f"unexpected non-{suffix} file in a tool agents dir"
        )
        return f"{rel(file)} — {kind}"
    name = file.name[: -len(suffix)]
    if not (layer / CLAUDE_AGENTS / f"{name}.md").is_file():
        return (
            f"{rel(file)} has no {CLAUDE_AGENTS}/{name}.md base "
            "— sibling-only agent, never parity-checked"
        )
    return None


def _stray_mirror_problems(layer: Path) -> list[str]:
    """Sweep the mirror directories for files no base would ever compare."""
    problems = []
    for mirror_dir, suffix in MIRROR_SURFACES:
        directory = layer / mirror_dir
        if not directory.is_dir():
            continue
        for file in sorted(path for path in directory.iterdir() if path.is_file()):
            if file.name in registry.MACHINE_FILES:
                continue
            problem = _stray_mirror_problem(layer, mirror_dir, suffix, file)
            if problem:
                problems.append(problem)
    return problems


def check_agent_body_parity(b: Battery) -> None:
    """Hold every agent's per-tool copies to the body and description of its .claude base."""
    b.note("agent body parity (per-tool copies)")
    problems: list[str] = []
    for layer in LAYERS:
        bases = _surface_files(layer, CLAUDE_AGENTS, ".md")
        if not bases:
            problems.append(
                f"no agent bases under {rel(layer)}/{CLAUDE_AGENTS}/ "
                "— roster empty or path renamed"
            )
        for path in bases:
            problems.extend(_agent_base_problems(layer, _AgentFile.load(path)))
        problems.extend(_tier_pin_problems(layer))
        problems.extend(_stray_mirror_problems(layer))
    b.report(problems, "all per-tool bodies and descriptions identical")


# A value that opens a YAML flow sequence or mapping is a collection, whatever it holds.
_YAML_FLOW_OPENERS = ("[", "{")


def _compatibility_problems(layer: Path) -> list[str]:
    """Check every skill's `compatibility:` value: one string of registry tool names, comma-separated.

    The Agent Skills frontmatter defines the field as a string, and Mistral
    Vibe refuses to load a skill that carries a list there.
    """
    problems: list[str] = []
    known = ", ".join(sorted(registry.COMPATIBILITY_NAMES))
    for skill in sorted((layer / ".claude/skills").glob("*/SKILL.md")):
        found = re.search(r"^compatibility:(.*)$", read_text(skill), re.MULTILINE)
        if not found:
            continue
        value = found.group(1).strip()
        if not value or value.startswith(_YAML_FLOW_OPENERS):
            problems.append(
                f"`compatibility:` in {rel(skill)} is not one string — write the "
                "tool names on its line, comma-separated; a list stops Mistral "
                "Vibe loading the skill"
            )
            continue
        problems.extend(
            f"unknown compatibility name `{name.strip()}` in {rel(skill)} — "
            f"the registry knows {known}"
            for name in value.split(",")
            if name.strip() not in registry.COMPATIBILITY_NAMES
        )
    return problems


def _opencode_rules(content: str) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Return the (action, resource, effect) rules under `permissions`, and the lines that are none."""
    rules: list[tuple[str, str, str]] = []
    unread: list[str] = []
    in_list = False
    for line in frontmatter_lines(content):
        if TOP_KEY.match(line):
            in_list = line.split(":", 1)[0] == "permissions"
            continue
        if not in_list or not line.strip():
            continue
        found = OPENCODE_RULE.match(line)
        if not found:
            unread.append(line.strip())
            continue
        action, resource, effect = (
            found.group(name).strip("\"'") for name in ("action", "resource", "effect")
        )
        rules.append((action, resource, effect))
    return rules, unread


def _opencode_match(pattern: str, value: str) -> bool:
    """Match as OpenCode does: `*` is any run of characters, `?` is one, the rest is literal."""
    parts = (
        ".*" if ch == "*" else "." if ch == "?" else re.escape(ch) for ch in pattern
    )
    return re.fullmatch("".join(parts), value, re.DOTALL) is not None


def _opencode_effect(rules: list[tuple[str, str, str]], action: str) -> str:
    """Return the effect of the last rule that matches one action on the resource `*`, or ""."""
    effect = ""
    for pattern, resource, rule_effect in rules:
        if _opencode_match(pattern, action) and _opencode_match(resource, "*"):
            effect = rule_effect
    return effect


def _opencode_permission_problems(file: Path, content: str) -> list[str]:
    """Check an OpenCode agent's `permissions` list and its required denials."""
    problems = []
    if frontmatter_scalar(content, "permissions"):
        problems.append(
            f"inline `permissions` in {rel(file)} — the gate reads one rule per line under the key"
        )
    rules, unread = _opencode_rules(content)
    problems.extend(
        f"unread `permissions` line `{line}` in {rel(file)} — write each rule as "
        '`- { action: <name>, resource: "<pattern>", effect: <effect> }`'
        for line in unread
    )
    for action, _resource, effect in rules:
        if action not in OPENCODE_PERMISSION_ACTIONS and "*" not in action:
            problems.append(
                f"unknown OpenCode permission action `{action}` in {rel(file)} — "
                "documented actions or a wildcard pattern only"
            )
        if effect not in OPENCODE_PERMISSION_EFFECTS:
            problems.append(
                f"OpenCode permission effect `{effect}` on `{action}` in {rel(file)} — "
                "effect must be allow/ask/deny"
            )
    problems.extend(
        f"`{action}` not denied in {rel(file)} — a dispatched agent never "
        f"converses; the last rule covering `{action}` must deny it, subagents inherit none"
        for action in sorted(OPENCODE_REQUIRED_DENIALS)
        if _opencode_effect(rules, action) != "deny"
    )
    # Every agent starts from a policy that allows each action, and an agent
    # file's rules apply last: an allow rule adds nothing there and overrides
    # a project's own denial.
    problems.extend(
        f"`{action}` allowed in {rel(file)} — a shipped agent states its "
        "denials alone; an allow rule overrides the project's own rules"
        for action, _resource, effect in rules
        if effect == "allow"
    )
    return problems


def _vibe_head_problems(file: Path, data: dict[str, Any]) -> list[str]:
    """Check the values of a Vibe head the pipeline depends on."""
    problems = []
    if data.get("agent_type") != VIBE_AGENT_TYPE:
        problems.append(
            f'`agent_type` is not "{VIBE_AGENT_TYPE}" in {rel(file)} — any other '
            "type is a user-selected agent the root session cannot dispatch"
        )
    if data.get("active_model") != VIBE_MODEL_PIN:
        problems.append(
            f'`active_model` is not "{VIBE_MODEL_PIN}" in {rel(file)} — this '
            "surface runs one model, and every head pins it"
        )
    tools = data.get("enabled_tools")
    if not (isinstance(tools, list) and tools):
        problems.append(
            f"no `enabled_tools` list in {rel(file)} — without one the agent "
            "keeps every tool of the session"
        )
    else:
        problems.extend(
            f"unknown Vibe tool `{name}` in {rel(file)} `enabled_tools` — it "
            f"matches no tool; the pin holds {', '.join(sorted(VIBE_TOOL_NAMES))}"
            for name in tools
            if name not in VIBE_TOOL_NAMES
        )
    instructions = data.get("instructions")
    if isinstance(instructions, str) and len(instructions) > VIBE_INSTRUCTION_CHARS:
        problems.append(
            f"`instructions` in {rel(file)} is {len(instructions)} characters — "
            f"Vibe rejects a subagent above {VIBE_INSTRUCTION_CHARS}"
        )
    return problems


def _codex_pin_for(base_model: str) -> str:
    """Return the Codex model a base's tier maps to."""
    higher = any(family in base_model for family in CODEX_HIGHER_TIER_FAMILIES)
    return CODEX_HIGHER_TIER_PIN if higher else CODEX_ROUTINE_TIER_PIN


def _codex_head_problems(file: Path, data: dict[str, Any]) -> list[str]:
    """Check the values of a Codex head the pipeline depends on."""
    problems = []
    stem = file.name.removesuffix(TOML_MIRROR_SUFFIX)
    if data.get("name") != stem:
        problems.append(
            f"`name` is not the file stem `{stem}` in {rel(file)} — the root "
            "starts an agent by this name, and the router names the stem"
        )
    base = file.parent.parent.parent / CLAUDE_AGENTS / f"{stem}.md"
    if base.is_file():
        pin = _codex_pin_for(_AgentFile.load(base).scalar("model"))
        if data.get("model") != pin:
            problems.append(
                f'`model` is not "{pin}" in {rel(file)} — the pin follows the '
                f"tier of {rel(base)}"
            )
    if data.get("model_reasoning_effort") != CODEX_EFFORT_PIN:
        problems.append(
            f'`model_reasoning_effort` is not "{CODEX_EFFORT_PIN}" in '
            f"{rel(file)} — every head pins this level"
        )
    return problems


def _toml_head_problems(file: Path, agents_dir: str) -> list[str]:
    """Check one TOML agent file's top-level keys against its surface's pin."""
    data = _toml_mirror(file)
    if data is None:
        return [f"{rel(file)} does not parse as TOML"]
    if not data:
        return [f"no head keys parsed in {rel(file)}"]
    vocabulary = FRONTMATTER_VOCABULARY[agents_dir]
    problems = [
        f"out-of-vocabulary head key `{key}` in {rel(file)} — not in "
        f"the {agents_dir} pin (docs/cross-tool-strategy.md § Agents / Subagents)"
        for key in data
        if key not in vocabulary
    ]
    if agents_dir == VIBE_AGENTS:
        problems.extend(_vibe_head_problems(file, data))
    if agents_dir == CODEX_AGENTS:
        problems.extend(_codex_head_problems(file, data))
    return problems


def _frontmatter_problems(file: Path, agents_dir: str) -> list[str]:
    """Check one agent file's top-level keys against its surface's pin."""
    if file.name.endswith(TOML_MIRROR_SUFFIX):
        return _toml_head_problems(file, agents_dir)
    content = read_text(file)
    keys = frontmatter_top_keys(content)
    if not keys:
        return [f"no frontmatter keys parsed in {rel(file)}"]
    vocabulary = FRONTMATTER_VOCABULARY[agents_dir]
    if agents_dir != OPENCODE_AGENTS:
        vocabulary |= HARNESS_FRONTMATTER_KEYS
    problems = [
        f"out-of-vocabulary frontmatter key `{key}` in {rel(file)} — not in "
        f"the {agents_dir} pin (docs/cross-tool-strategy.md § Agents / Subagents)"
        for key in keys
        if key not in vocabulary
    ]
    if agents_dir == OPENCODE_AGENTS:
        problems.extend(_opencode_permission_problems(file, content))
    return problems


# Agents hold no Skill tool, so a skill not preloaded is an on-demand read by
# path, never a search. A base
# body states the backticked project form; the packager rewrites it per plugin
# tool, so no plugin may carry the project form and only Claude's may carry
# the plugin-root variable.
ON_DEMAND_RULE = (
    "A skill not preloaded is read on demand, never searched for: its `SKILL.md` "
    "and supporting files sit under `.agents/skills/<name>/`."
)
PROJECT_SKILL_PATH = "`.agents/skills/"
PLUGIN_SKILL_PATH = "`${CLAUDE_PLUGIN_ROOT}/skills/"
SKILLS_SECTION = re.compile(r"^## Skills\n(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)


def check_marketplace_builds(b: Battery) -> None:
    """Build the plugins from /harness, for the steps that read them."""
    b.note("marketplace build")
    built = subprocess.run(
        [sys.executable, "-B", str(HERE / "package-marketplace.py")],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    if built.returncode:
        b.fail(f"harness/package-marketplace.py failed:\n{built.stdout}{built.stderr}")
    else:
        b.record_pass("the plugins build from /harness")


def check_skill_reach(b: Battery) -> None:
    """Hold every agent to reaching a skill by preload or by path, and every plugin to its rewritten form."""
    b.note("agent skill reach (preload or path)")
    problems = skill_reach_problems(
        LAYERS, HERE / "core", BUILT_MARKETPLACE / "plugins"
    )
    b.report(
        problems,
        "every agent reaches skills by preload or by path; plugin paths rewritten",
    )


def skill_reach_problems(
    layers: Collection[Path], core: Path, plugins: Path
) -> list[str]:
    """Return every skill-reach problem across the base agents and the rendered plugin agents."""
    problems: list[str] = []
    core_skills = _skill_names(core)
    bases = 0
    for layer in layers:
        shipped = core_skills | _skill_names(layer)
        for path in _surface_files(layer, CLAUDE_AGENTS, ".md"):
            agent = _AgentFile.load(path)
            problems.extend(_preload_problems(path, agent, shipped))
            # A variant's body is rendered from its target, which is held here.
            if agent.scalar("variant-of"):
                continue
            bases += 1
            problems.extend(_base_reach_problems(path, agent))
    if not bases:
        problems.append("no agent bases scanned — roster empty or path renamed")
    # A plugin directory is named <namespace>-<stack> for Claude and
    # <namespace>-<stack>-<tool> for every other plugin tool (package-marketplace
    # plugin_name); the registry's plugin flag says which tools ship one.
    other_tools = [t for t, row in TOOLS.items() if row["plugin"] and t != "claude"]
    rendered = 0
    for plugin in sorted(plugins.glob(f"{registry.PLUGIN_NAMESPACE}-*")):
        tool = next((t for t in other_tools if plugin.name.endswith(f"-{t}")), "claude")
        for path in sorted((plugin / "agents").glob("*.md")):
            rendered += 1
            problems.extend(_plugin_reach_problems(path, tool, read_text(path)))
    if not rendered:
        problems.append(
            "no plugin agent files scanned — marketplace not rendered or namespace renamed"
        )
    return problems


def _plugin_reach_problems(path: Path, tool: str, content: str) -> list[str]:
    """Return one rendered plugin agent's problems: the project form gone, the tool's own form present."""
    problems: list[str] = []
    if PROJECT_SKILL_PATH in content:
        problems.append(
            f"{rel(path)}: project skill path survives the {tool} plugin render"
        )
    if tool != "claude" and PLUGIN_SKILL_PATH in content:
        problems.append(
            f"{rel(path)}: Claude-only plugin-root variable in a {tool} plugin"
        )
    return problems


def _preload_problems(path: Path, agent: _AgentFile, shipped: set[str]) -> list[str]:
    """Return the skills one agent preloads that no layer ships."""
    return [
        f"{rel(path)}: preloads {name!r}, not a shipped skill"
        for name in _frontmatter_skills(agent.text)
        if name not in shipped
    ]


def _base_reach_problems(path: Path, agent: _AgentFile) -> list[str]:
    """Return one base agent's skill-reach problems: the rule and the link form."""
    problems: list[str] = []
    body = "\n".join(agent.body)
    match = SKILLS_SECTION.search(body)
    section = match.group(1) if match else ""
    if ON_DEMAND_RULE not in section:
        problems.append(
            f"{rel(path)}: Skills section lacks the on-demand rule verbatim"
        )
    if LOCAL_SKILL_LINK in body:
        problems.append(
            f"{rel(path)}: agents-dir-relative skill link ({LOCAL_SKILL_LINK}) "
            f"— use {PROJECT_SKILL_PATH}<name>/`"
        )
    return problems


def _skill_names(layer: Path) -> set[str]:
    """Return the skill directory names one layer ships."""
    skills = layer / ".claude/skills"
    return (
        {p.name for p in skills.iterdir() if p.is_dir()} if skills.is_dir() else set()
    )


def check_frontmatter_vocabulary(b: Battery) -> None:
    """Hold every agent file's frontmatter keys inside its tool's pinned vocabulary."""
    b.note("frontmatter vocabulary (per-tool)")
    problems: list[str] = []
    for layer in LAYERS:
        problems.extend(_compatibility_problems(layer))
    for layer in LAYERS:
        for agents_dir, suffix in AGENT_SURFACES:
            files = _surface_files(layer, agents_dir, suffix)
            if not files:
                problems.append(
                    f"no agent frontmatter scanned under {rel(layer / agents_dir)} — "
                    "renamed directory or suffix"
                )
            for file in files:
                problems.extend(_frontmatter_problems(file, agents_dir))
    b.report(problems, "all agent frontmatter keys inside the per-tool pins")


def check_accounting_sync(b: Battery) -> None:
    """Hold the vendored accounting module byte-identical to its canonical home."""
    b.note("accounting vendored-copy sync")
    canonical = ROOT / "tools/harness-stats/accounting.py"
    vendored = HERE / "core/scripts/agent-team/accounting.py"
    try:
        identical = canonical.read_bytes() == vendored.read_bytes()
    except OSError as exc:
        b.fail(f"could not compare the accounting copies: {exc}")
        return
    if identical:
        b.record_pass("canonical == vendored")
    else:
        b.fail(
            f"{rel(canonical)} != {rel(vendored)} — decide which copy "
            f"holds the intended edit (canonical home: {rel(canonical)}), "
            "then cp it over the other"
        )


def check_spec_version_sync(b: Battery) -> None:
    """Hold the docs' stated spec version equal to the doctor expectations."""
    b.note("spec-version sync (docs vs doctor-expectations)")
    expectations = HERE / "core/scripts/agent-team/doctor-expectations.toml"
    spec_version = tomllib.loads(read_text(expectations))["spec_version"]
    surfaces = {
        ROOT / "docs/harness-project-api.md": f"**Version:** {spec_version} ",
        ROOT / "docs/adoption-guide.md": f"spec {spec_version} ",
    }
    problems = [
        f"{rel(path)} does not state spec {spec_version} — the doc drifted "
        f"from {rel(expectations)} spec_version; update the doc's version statement"
        for path, needle in surfaces.items()
        if needle not in read_text(path)
    ]
    b.report(problems, f"both docs state spec {spec_version}")


def check_published_figures(b: Battery) -> None:
    """Hold the eval figures the deck, README, and walkthrough restate equal to the records."""
    b.note("published-figures sync (deck, README, walkthrough vs eval records)")
    try:
        problems = published_figure_problems(ROOT)
        refresh_note = deck_refresh_note(ROOT)
    except (OSError, ValueError, TypeError) as exc:
        # TypeError: a record of the wrong shape fails the step, never aborts the run.
        b.fail(f"could not derive the published figures: {exc}")
        return
    b.report(problems, f"every restated figure matches its record{refresh_note}")


def published_figure_problems(root: Path) -> list[str]:
    """List each recorded figure a published document fails to state."""
    version = _deck_version(root)
    rows, headline = _results_statements(_trend_tables(root), version)
    statements = [*rows, *_demo_statements(_demo_run(root))]
    documents = {doc: read_text(root / doc) for doc in PUBLISHED_DOCUMENTS}
    missing = [
        f"{doc} does not state `{statement}` — the figure drifted from "
        f"{TREND_PAGE} ({version}) or from the run {DEMO_CAST} replays; "
        "update the document"
        for doc, statement in statements
        if statement not in documents[doc]
    ]
    return [*missing, *_headline_problems(documents, headline, version)]


def deck_refresh_note(root: Path) -> str:
    """Name the newer measured version when the results slide states an older one."""
    tables = _trend_tables(root)
    if not tables:
        raise ValueError(f"{TREND_PAGE} holds no feature-task table")
    latest = _slug(next(iter(tables.values()))[0]["Version"], f"{TREND_PAGE} version")
    stated = _deck_version(root)
    if stated == latest:
        return ""
    return f"; note: the results slide states {stated}, latest measured is {latest}"


def _deck_version(root: Path) -> str:
    """Return the harness version the results slide's source line states."""
    stamp = DECK_STAMP.search(read_text(root / DECK_SLIDES))
    if stamp is None:
        raise ValueError(
            f'{DECK_SLIDES} carries no `<p class="source">Harness v<version>:` line'
        )
    return stamp.group(1)


def _trend_tables(root: Path) -> dict[str, list[dict[str, str]]]:
    """Return each feature task's trend-table rows by column name, newest version first."""
    tables: dict[str, list[dict[str, str]]] = {}
    task: str | None = None
    columns: list[str] = []
    for line in read_text(root / TREND_PAGE).splitlines():
        if line.startswith("#"):
            heading = TASK_HEADING.fullmatch(line)
            task = heading.group(1) if heading else None
            columns = []
        elif task is None or not line.startswith("|") or TABLE_RULE.fullmatch(line):
            continue
        elif not columns:
            columns = _cells(line)
        elif set(columns) >= RESULT_COLUMNS and REFUSAL_COLUMN not in columns:
            tables.setdefault(task, []).append(_row(line, columns, task))
    return tables


def _row(line: str, columns: list[str], task: str) -> dict[str, str]:
    """Key one table row's cells by column, refusing a row of another width."""
    cells = _cells(line)
    if len(cells) != len(columns):
        raise ValueError(
            f"{TREND_PAGE} {task} table holds a row of {len(cells)} cells under "
            f"{len(columns)} columns"
        )
    return dict(zip(columns, cells, strict=True))


def _cells(line: str) -> list[str]:
    """Split one Markdown table line into its trimmed cells."""
    return [cell.strip() for cell in line.strip()[1:-1].split("|")]


def _results_statements(
    tables: dict[str, list[dict[str, str]]], version: str
) -> tuple[list[tuple[str, str]], str]:
    """Return the results slide's rows for the version and the whole-dollar cost they average to."""
    rows = []
    unit_costs = []
    for task, table in tables.items():
        row = _version_row(table, version, task)
        if row is None:
            continue
        rows.append((DECK_SLIDES, _slide_row(task, row, version)))
        cost = COST_CELL.fullmatch(row["Cost/pass"])
        if cost is not None:
            unit_costs.append(float(cost.group(1)))
    if not unit_costs:
        raise ValueError(f"{TREND_PAGE} prices no feature task at {version}")
    # Half a dollar rounds up, as a reader expects of a headline.
    return rows, str(math.floor(statistics.mean(unit_costs) + ROUND_HALF_UP))


def _version_row(
    table: list[dict[str, str]], version: str, task: str
) -> dict[str, str] | None:
    """Return the task's row for the version, or None when the version left the task unmeasured."""
    for row in table:
        if row["Version"] == version:
            return row
    if any(row["Version"].startswith(f"{version} ") for row in table):
        raise ValueError(
            f"{TREND_PAGE} lists {task} at {version} under more than one model pin; "
            "one slide row cannot restate it"
        )
    return None


def _slide_row(task: str, row: dict[str, str], version: str) -> str:
    """Render one trend row as the results slide states it."""
    cost = row["Cost/pass"]
    wall = WALL_CELL.fullmatch(row["Wall"])
    bar = BAR_CELL.fullmatch(row["Bar"])
    priced = cost == NO_COST or COST_CELL.fullmatch(cost) is not None
    if wall is None or bar is None or not priced:
        raise ValueError(
            f"{TREND_PAGE} {task} row for {version} has an unreadable cell"
        )
    return (
        f"<tr><td>{task}</td><td>{html.escape(cost)}</td><td>{wall.group(1)} min</td>"
        f"<td>{bar.group(1)} of {bar.group(2)}</td></tr>"
    )


def _headline_problems(
    documents: dict[str, str], headline: str, version: str
) -> list[str]:
    """Flag a document whose cost lines are absent or state another whole-dollar figure."""
    problems = []
    for doc in (DECK_SLIDES, ROOT_README):
        stated = COST_HEADLINE.findall(documents[doc])
        if not stated or any(amount != headline for amount in stated):
            found = ", ".join(f"${amount}" for amount in stated) or "none"
            problems.append(
                f"{doc} states the cost of a feature as {found}; {TREND_PAGE} "
                f"({version}) averages to about ${headline} — update every "
                "`about $N a feature` line"
            )
    return problems


def _demo_run(root: Path) -> DemoRun:
    """Read the figures of the run the demo cast replays out of its folder."""
    folder = _demo_run_folder(root)
    result_source = f"{folder}/result.json"
    manifest_source = f"{folder}/manifest.json"
    ledger_source = f"{folder}/handoff.jsonl line 1"
    result = _json_object(root, result_source)
    manifest = _json_object(root, manifest_source)
    intake = _first_record(root, f"{folder}/handoff.jsonl")
    return DemoRun(
        folder=folder,
        task=_slug(_field(manifest, manifest_source, "task", "id"), manifest_source),
        label=_slug(
            _field(manifest, manifest_source, "version", "label"), manifest_source
        ),
        rep=_count(_field(manifest, manifest_source, "rep"), manifest_source),
        wall_seconds=_amount(
            _field(result, result_source, "wall_seconds"), result_source
        ),
        cost=_amount(
            _field(result, result_source, "agent", "total_cost_usd"), result_source
        ),
        records=_count(
            _field(result, result_source, "pipeline", "handoff_entries"), result_source
        ),
        req_id=_slug(_field(intake, ledger_source, "req_id"), ledger_source),
    )


def _demo_statements(run: DemoRun) -> Iterator[tuple[str, str]]:
    """Yield the demo run's figures in the form each document states them."""
    minutes = f"{run.wall_seconds / SECONDS_PER_MINUTE:.0f}"
    cost = f"${run.cost:.2f}"
    yield (
        DECK_SLIDES,
        f"<code>{run.task}</code>, harness {run.label}, rep r{run.rep}: {minutes} "
        f"minutes end to end, {cost} with grading, {run.records} ledger records",
    )
    yield DECK_SLIDES, f'"req_id": "{run.req_id}"'
    yield DECK_SLIDES, f"[{run.req_id}]"
    yield ROOT_README, f" in {minutes} minutes for {cost}"
    yield WALKTHROUGH, f"../{run.folder}/README.md"
    yield WALKTHROUGH, f" and {cost} later"
    yield WALKTHROUGH, f" a {run.records}-record ledger"


def _demo_run_folder(root: Path) -> str:
    """Return the committed run folder the demo cast's header names."""
    title = _field(_first_record(root, DEMO_CAST), DEMO_CAST, "title")
    source = CAST_SOURCE.fullmatch(title) if isinstance(title, str) else None
    if source is None:
        raise ValueError(f"{DEMO_CAST} header names no run folder under {RUNS_DIR}/")
    folder = source.group(1)
    # A committed symbolic link must not steer the reads outside the runs tree.
    if not (root / folder).resolve().is_relative_to((root / RUNS_DIR).resolve()):
        raise ValueError(f"{DEMO_CAST} header names a run folder outside {RUNS_DIR}/")
    return folder


def _json_object(root: Path, relative: str) -> dict[str, Any]:
    """Parse a file under root that must hold one JSON object."""
    return _as_object(read_text(root / relative), relative)


def _first_record(root: Path, relative: str) -> dict[str, Any]:
    """Parse the first line of a file under root, which must be a JSON object."""
    with (root / relative).open(encoding="utf-8") as lines:
        return _as_object(lines.readline(), f"{relative} line 1")


def _as_object(document: str, source: str) -> dict[str, Any]:
    """Parse one JSON object, naming its source when the text is anything else."""
    try:
        loaded = json.loads(document)
    except (ValueError, RecursionError) as exc:
        # RecursionError: deeply nested JSON on an interpreter that recurses to parse it.
        raise ValueError(f"{source} is not JSON: {type(exc).__name__}") from exc
    if not isinstance(loaded, dict):
        raise TypeError(f"{source} is not a JSON object")
    return loaded


def _field(record: object, source: str, *keys: str) -> Any:  # noqa: ANN401
    """Return a nested field of a parsed record, naming the source when it is absent."""
    for key in keys:
        if not isinstance(record, dict) or key not in record:
            raise ValueError(f"{source} lacks `{'.'.join(keys)}`")
        record = record[key]
    return record


def _slug(value: object, source: str) -> str:
    """Return a recorded identifier in the plain shape a failure line may print."""
    if not isinstance(value, str) or not SLUG.fullmatch(value):
        raise ValueError(f"{source} holds a non-identifier: {_shown(value)}")
    return value


def _amount(value: object, source: str) -> float:
    """Return a recorded number, refusing a boolean, a string, NaN, and infinity."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{source} holds a non-number: {_shown(value)}")
    if not math.isfinite(value):
        raise ValueError(f"{source} holds a non-finite number: {_shown(value)}")
    return float(value)


def _count(value: object, source: str) -> int:
    """Return a recorded count, refusing a boolean, a fraction, and a negative."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{source} holds a non-count: {_shown(value)}")
    if value < 0:
        raise ValueError(f"{source} holds a negative count: {value}")
    return value


def _shown(value: object) -> str:
    """Render an unexpected value for an error line, escaped and cut short."""
    return repr(value)[:SHOWN_VALUE_CHARS]


def check_faithfulness(b: Battery) -> None:
    """Re-materialize the samples and flag only what the render changes."""
    b.note("materialization faithfulness")
    if b.quick:
        b.skip("--quick: harness/ and samples/ proven untouched by the guard")
        return

    def on_result(result: subprocess.CompletedProcess[str]) -> None:
        output = result.stdout + result.stderr
        if result.returncode != 0:
            # Abort: the sample checks that follow would read the tree this
            # run left half-written.
            b.fail(f"harness/materialize-samples.sh failed:\n{output}")
            raise SystemExit(1)
        # Committed orphans are invisible to the porcelain diff, so the
        # extras count is their only guard; a missing line means the output
        # format changed and orphan detection is not running.
        extras = re.findall(r"extras: (\d+) file", output)
        for count in extras:
            if count != "0":
                b.fail(
                    f"materialize reported {count} orphan extra(s) — a committed "
                    "file /harness no longer produces. git rm it."
                )
        if not extras:
            b.fail(
                "no 'extras:' line parsed from materialize-samples output — output "
                f"format changed; orphan detection is not running.\n{output}"
            )

    render = RenderCheck(
        paths=("samples/",),
        command=("bash", str(HERE / "materialize-samples.sh")),
        changed_message=(
            "re-materialize changed the samples — a /harness edit was not "
            "materialized, or a sample was hand-edited:"
        ),
        fix_message=(
            "Fix: review the change, then commit the re-materialized samples "
            "with the /harness edit."
        ),
    )
    if check_render_faithful(b, render, on_result):
        b.record_pass("samples == materialize(/harness)")


# Codex CLI reads this file in place of AGENTS.md in the same directory.
CODEX_RULES_OVERRIDE = "AGENTS.override.md"


def _per_tool_skills_folders() -> tuple[str, ...]:
    """Name the skills folder beside each tool's agents, which no project holds."""
    return tuple(
        row["agents_dir"].rsplit("/", 1)[0] + "/skills"
        for tool, row in TOOLS.items()
        if tool != "claude"
    )


def _skills_folder_problems(project: Path, shown: str) -> list[str]:
    """Hold a sample's skills to the rule: the home, Claude Code's equal copy, real files, no link."""
    # A sample enables Claude Code, so it holds both folders.
    home, copy = skills_tree.rule().SKILLS_FOLDERS
    linked = [
        f"{shown}/{folder} is a symbolic link — the skills sit in real files "
        f"in {home}, with a copy in {copy}"
        for folder in (home, copy)
        if (project / folder).is_symlink()
    ]
    if linked:
        return linked
    missing = [
        f"{shown}/{folder} is no directory — a sample holds its skills in "
        f"{home} and Claude Code's copy in {copy}; re-materialize the samples"
        for folder in (home, copy)
        if not (project / folder).is_dir()
    ]
    if missing:
        return missing
    rule = skills_tree.rule()
    state = rule.copy_state(project / home, project / copy)
    differing = sorted((*state.stale, *state.edited))
    if differing:
        return [
            f"{shown}/{copy} differs from {shown}/{home}, first in "
            f"{differing[0]} — edit the skill in /harness and re-materialize "
            "the samples"
        ]
    # The record of what the install wrote: the next install reads it to tell
    # a file the home outdated from a file written in the copy.
    written = {
        rel: rule.file_digest(project / copy / rel)
        for rel in rule.skill_files(project / copy)
    }
    if rule.read_copy_record(project / copy) != written:
        return [
            f"{shown}/{copy}/{rule.COPY_RECORD} does not record the files "
            "beside it — re-materialize the samples"
        ]
    return []


def _surface_presence_problems(stack: str) -> list[str]:
    """Check one sample against the cross-tool layout rules."""
    sample = ROOT / "samples" / stack
    agent_dirs = tuple(row["agents_dir"] for row in TOOLS.values())
    forbidden = (*SECOND_RULES_FILES, *_per_tool_skills_folders())
    required = ("AGENTS.md", *agent_dirs)
    problems = [
        f"samples/{stack}/{path} exists — AGENTS.md is the single rules "
        "file, and skills sit in .agents/skills/ with Claude Code's copy in "
        ".claude/skills/"
        for path in forbidden
        if (sample / path).exists() or (sample / path).is_symlink()
    ]
    problems.extend(_skills_folder_problems(sample, f"samples/{stack}"))
    problems.extend(
        f"samples/{stack}/{path} missing — required by the cross-tool "
        "compatibility rules"
        for path in required
        if not (sample / path).exists()
    )
    return problems


def _tracked_files(path: str) -> str:
    """Return git's listing of the files under path that are tracked, or new and not ignored.

    A folder the working tree has just gained is not in the index yet, and
    the battery runs before the commit that adds it. An ignored file is in
    neither listing.
    """
    return subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", path],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    ).stdout


def _copy_channel_problems(stack: str) -> list[str]:
    """Check one sample's copy-channel declaration, tracking, and gitignore."""
    sample = ROOT / "samples" / stack
    layout = sample / "scripts/layout.toml"
    layout_text = read_text(layout) if layout.is_file() else ""
    gitignore = sample / ".gitignore"
    gitignore_text = read_text(gitignore) if gitignore.is_file() else ""
    rules = (
        (
            not re.search(r'channel *= *"copy"', layout_text),
            f'samples/{stack}/scripts/layout.toml does not declare channel = "copy"',
        ),
        (
            not re.search(r"extensions *= *\[\]", layout_text),
            f"samples/{stack}/scripts/layout.toml extensions is not [] — the "
            "samples declare none; a non-empty list weakens orphan detection",
        ),
        *(
            (
                not _tracked_files(f"samples/{stack}/{folder}").strip(),
                f"samples/{stack}/{folder} is absent or ignored — the copy "
                "channel commits the runtime",
            )
            for folder in skills_tree.rule().SKILLS_FOLDERS
        ),
        (
            not re.search(r"^\.scratch/", gitignore_text, re.MULTILINE),
            f"samples/{stack}/.gitignore does not ignore .scratch/",
        ),
        *(
            (
                folder in gitignore_text,
                f"samples/{stack}/.gitignore ignores {folder} — the copy "
                "channel commits the runtime",
            )
            for folder in skills_tree.rule().SKILLS_FOLDERS
        ),
    )
    return [message for broken, message in rules if broken]


def check_layout_invariants(b: Battery) -> None:
    """Hold every sample to the cross-tool layout rules and the copy channel, and the root .gitignore to its local files."""
    b.note("sample layout invariants (cross-tool rules, copy channel, root ignores)")
    problems: list[str] = []
    for stack in STACKS:
        problems.extend(_surface_presence_problems(stack))
        problems.extend(_copy_channel_problems(stack))
    problems.extend(_displaced_rules_file_problems())
    root_ignore = ROOT / ".gitignore"
    problems.extend(
        root_gitignore_problems(read_text(root_ignore) if root_ignore.is_file() else "")
    )
    b.report(problems, "cross-tool rules and channel invariants hold")


# The local files the root .gitignore keeps out of git: bytecode, Finder
# metadata, and Claude Code's local settings and worktrees.
ROOT_IGNORES = (
    ".DS_Store",
    "__pycache__/",
    "*.pyc",
    ".claude/settings.local.json",
    ".claude/worktrees/",
)


def root_gitignore_problems(text: str) -> list[str]:
    """Name each local-file entry the root .gitignore lacks, under any anchor."""
    present = {
        line.strip().removeprefix("**/").removeprefix("/").rstrip("/")
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith(("#", "!"))
    }
    return [
        f"the root .gitignore does not name {entry}"
        for entry in ROOT_IGNORES
        if entry.rstrip("/") not in present
    ]


# The second rules files no project carries. A CLAUDE.md variant at the
# repository root, or in a directory between it and a sample, displaces the
# rules of every project below it, tracked or not; Codex CLI reads its
# override in place of AGENTS.md the same way.
SECOND_RULES_FILES = (
    "CLAUDE.md",
    ".claude/CLAUDE.md",
    "CLAUDE.local.md",
    ".github/copilot-instructions.md",
    CODEX_RULES_OVERRIDE,
)


def _displaced_rules_file_problems() -> list[str]:
    """Hold the root, the workspace umbrella and members, and the directories above them to the single rules file."""
    samples = ROOT / "samples"
    workspace = samples / "product-workspace"
    # Every directory beside the umbrella is a member or the umbrella itself.
    projects = sorted(
        path
        for path in workspace.iterdir()
        if path.is_dir() and not path.name.startswith(".")
    )
    problems = [
        f"{rel(directory)} carries no AGENTS.md"
        for directory in projects
        if not (directory / "AGENTS.md").is_file()
    ]
    if not (ROOT / "AGENTS.md").is_file():
        problems.append("the repository root carries no AGENTS.md")
    for directory in (ROOT, samples, workspace, *projects):
        where = rel(directory) if directory != ROOT else "the repository root"
        problems.extend(
            f"{where} carries {name} — AGENTS.md is the single rules file"
            for name in SECOND_RULES_FILES
            if (directory / name).exists() or (directory / name).is_symlink()
        )
    problems.extend(
        f"{rel(project)} carries {folder} — skills sit in .agents/skills/, "
        "with Claude Code's copy in .claude/skills/"
        for project in projects
        for folder in _per_tool_skills_folders()
        if (project / folder).exists() or (project / folder).is_symlink()
    )
    return problems


def _hook_registration_problems() -> list[str]:
    """Match the hooks the settings skeleton registers against the hooks core ships."""
    skeleton = read_text(HERE / "init/core/.claude/settings.json")
    registered = set(re.findall(r"\.claude/hooks/[A-Za-z0-9_-]+\.py", skeleton))
    # The comparison module beside the hooks is the one script no settings
    # file registers, named exactly: any other unregistered file still fails.
    shipped = {
        path.relative_to(HERE / "core").as_posix()
        for path in (HERE / "core" / registry.HOOK_DIRS["claude"]).glob("*.py")
        if not path.name.startswith("test_")
        and path.name != registry.HOOK_HELPER_MODULE
    }
    problems = [
        f"init settings skeleton registers {name}, which "
        "core does not ship — a missing hook script blocks its tool"
        for name in sorted(registered - shipped)
    ]
    problems.extend(
        f"core ships {name} but the init settings skeleton "
        "never registers it — a delivered-but-unregistered hook never runs"
        for name in sorted(shipped - registered)
    )
    return problems


def _shipped_skills(stack: str) -> list[str]:
    """List the skill names core and the stack ship, in directory order."""
    roots = (HERE / "core/.claude/skills", HERE / "stacks" / stack / ".claude/skills")
    return [
        path.name
        for root in roots
        if root.is_dir()
        for path in sorted(path for path in root.iterdir() if path.is_dir())
    ]


def _skills_table_problems(
    stack: str, rules_file: str, agents_readme: str
) -> list[str]:
    """Hold the sample's two skills tables equal to the shipped skill roster, both ways."""
    sample = f"samples/{stack}"
    # Presence is judged against the parsed rows, not a whole-file substring,
    # so a row under the wrong heading never satisfies the roster.
    readme_rows = set(section_rows(agents_readme, r"^## Skills"))
    rules_rows = section_rows(rules_file, r"^## (Agent Usage|Stack-specific skills)")
    shipped = _shipped_skills(stack)
    problems = []
    if not readme_rows:
        problems.append(
            f"{sample}/.claude/agents/README.md: no rows parsed under "
            "'## Skills' — roster empty or heading renamed"
        )
    for name in shipped:
        if name not in rules_rows:
            problems.append(
                f"{sample}/AGENTS.md skills table has no row for shipped skill '{name}'"
            )
        if name not in readme_rows:
            problems.append(
                f"{sample}/.claude/agents/README.md Skills table "
                f"has no row for shipped skill '{name}'"
            )
    if not shipped:
        problems.append(
            f"no shipped skills found for stack {stack} — roster empty or path renamed"
        )
    problems.extend(
        f"{sample}/AGENTS.md skills table row '{row}' names no shipped skill — ghost row"
        for row in rules_rows
        if row not in shipped
    )
    problems.extend(
        f"{sample}/.claude/agents/README.md Skills row '{row}' names no "
        "shipped skill — ghost row"
        for row in readme_rows
        if row not in shipped
    )
    return problems


def _agents_readme_problems(stack: str, agents_readme: str) -> list[str]:
    """Hold the sample's agents README roster to the shipped agents."""
    roots = (HERE / "core/.claude/agents", HERE / "stacks" / stack / ".claude/agents")
    return [
        f"samples/{stack}/.claude/agents/README.md has no roster "
        f"row for shipped agent '{path.stem}'"
        for root in roots
        if root.is_dir()
        for path in sorted(root.glob("*.md"))
        if path.stem not in registry.AGENT_DOC_STEMS
        and f"**{path.stem}**" not in agents_readme
    ]


def _as_scaffolded(sample: bytes) -> bytes:
    """Return a sample's owned file with its one declared choice reset to the skeleton's default."""
    # One sample commits its suites so the committed form stays under test;
    # the key's value is the only byte a sample may differ in.
    return sample.replace(b'suites = "committed"', b'suites = "ignored"')


def _owned_file_problems(
    stack: str, project: Path, verbatim: frozenset[str] = VERBATIM_OWNED_FILES
) -> list[str]:
    """Check presence of every project-owned file and byte-identity of the verbatim ones."""
    shown = rel(project)
    owned = [
        ("AGENTS.md", HERE / "init/stacks" / stack / "AGENTS.md"),
        (".claude/settings.json", HERE / "init/core/.claude/settings.json"),
        ("scripts/layout.toml", HERE / "init/stacks" / stack / "scripts/layout.toml"),
        ("scripts/backlog.sh", HERE / "init/core/scripts/backlog.sh"),
        (".vibe/config.toml", HERE / "init/core/.vibe/config.toml"),
        (".vibe/hooks.toml", HERE / "init/core/.vibe/hooks.toml"),
        (".codex/config.toml", HERE / "init/core/.codex/config.toml"),
        (".codex/hooks.json", HERE / "init/core/.codex/hooks.json"),
        (".gitignore", HERE / "init/core/gitignore-runtime.txt"),
    ]
    stack_sh = HERE / "init/stacks" / stack / "scripts/stack.sh"
    if stack_sh.is_file():
        owned.append(("scripts/stack.sh", stack_sh))
    problems = []
    for target, source in owned:
        sample_file = project / target
        if not sample_file.is_file():
            problems.append(f"{shown}/{target} missing (project-owned committed file)")
        elif not source.is_file():
            problems.append(
                f"{rel(source)} missing — no init skeleton source for {target}"
            )
        elif (
            target in verbatim
            and _as_scaffolded(sample_file.read_bytes()) != source.read_bytes()
        ):
            problems.append(
                f"{shown}/{target} differs from its init skeleton "
                f"{rel(source)} — copy the skeleton over it"
            )
    return problems


def _umbrella_owned_problems() -> list[str]:
    """Hold the workspace umbrella's project-owned files to the generic skeletons."""
    return _owned_file_problems(
        "generic", ROOT / UMBRELLA, VERBATIM_OWNED_FILES - UMBRELLA_OWN_FILES
    )


def _brief_path(template_name: str) -> str:
    """Map a doctor template name to the brief it scaffolds."""
    if template_name == "adr-README.md":
        return "docs/adr/README.md"
    return f"docs/{template_name}"


def _brief_problems(stack: str) -> list[str]:
    """Check that every doctor template has its brief in the sample."""
    templates = sorted((HERE / "core" / TEMPLATES_REL).glob("*.md"))
    problems = []
    for template in templates:
        brief = _brief_path(template.name)
        if not (ROOT / "samples" / stack / brief).is_file():
            problems.append(
                f"samples/{stack}/{brief} missing — the doctor template "
                f"{template.name} has no sample brief"
            )
    return problems


def _section_body(text: str, heading: str) -> str | None:
    """Return the body of one H2 section, or None when the heading is absent."""
    lines = text.splitlines()
    if heading not in lines:
        return None
    start = lines.index(heading) + 1
    body = []
    fence = None
    for line in lines[start:]:
        if fence is None and line.startswith("## "):
            break
        fence = fence_state(line, fence)
        body.append(line)
    return "\n".join(body).strip("\n")


def _realization_problems(stack: str) -> list[str]:
    """Pin each sample's Language Realization to the fragment its stack ships."""
    carriers = [
        Path("samples") / stack,
        *(root for carrier_stack, root in FRAGMENT_CARRIERS if carrier_stack == stack),
    ]
    return [
        problem
        for carrier in carriers
        for problem in _carrier_realization_problems(stack, carrier)
    ]


def _carrier_realization_problems(stack: str, carrier: Path) -> list[str]:
    """Compare one sample's realization sections against the stack's fragments."""
    fragments = sorted(
        (HERE / "stacks" / stack / TEMPLATES_REL).glob(f"*{REALIZATION_SUFFIX}")
    )
    problems = []
    for fragment in fragments:
        template = fragment.name.removesuffix(REALIZATION_SUFFIX) + ".md"
        brief = carrier / _brief_path(template)
        if not (ROOT / brief).is_file():
            continue  # _brief_problems reports a stack sample's missing brief
        if brief in OWN_REALIZATIONS:
            continue
        body = _section_body(read_text(ROOT / brief), REALIZATION_HEADING)
        if body is None:
            problems.append(
                f"{brief.as_posix()} has no '{REALIZATION_HEADING}' section "
                f"— the stack ships {fragment.name}"
            )
        elif body != read_text(fragment).strip("\n"):
            problems.append(
                f"{brief.as_posix()} § Language Realization differs from "
                f"{rel(fragment)} — the sample carries the fragment verbatim"
            )
    return problems


def _brief_lines(text: str, *, realized: bool) -> Counter[str]:
    """Count a brief's lines without the date stamp, and without the realization body when a fragment pins it."""
    body = _section_body(text, REALIZATION_HEADING) if realized else None
    pinned = Counter(body.splitlines()) if body else Counter()
    lines = Counter(
        line for line in text.splitlines() if not line.startswith(BRIEF_STAMP)
    )
    kept = lines - pinned
    del kept[""]
    return kept


def _sample_brief_delta() -> Counter[str]:
    """Count the lines by which each sample's principle briefs differ from what an install writes."""
    carriers = [(stack, Path("samples") / stack) for stack in STACKS]
    delta: Counter[str] = Counter()
    for stack, carrier in (*carriers, *FRAGMENT_CARRIERS):
        for name in PRINCIPLE_BRIEFS:
            fragment = name.removesuffix(".md") + REALIZATION_SUFFIX
            brief = carrier / _brief_path(name)
            realized = (
                brief not in OWN_REALIZATIONS
                and (HERE / "stacks" / stack / TEMPLATES_REL / fragment).is_file()
            )
            template = _brief_lines(
                read_text(HERE / "core" / TEMPLATES_REL / name), realized=realized
            )
            sample = _brief_lines(read_text(ROOT / brief), realized=realized)
            for sign, lines in (("-", template - sample), ("+", sample - template)):
                for line, count in lines.items():
                    delta[f"{brief.as_posix()}: {sign}{line}"] += count
    return delta


def _sample_brief_drift_problems() -> list[str]:
    """Compare the samples' brief differences against the pinned, judged set."""
    return _pinned_multiset_problems(
        HERE / "sample-brief-delta.expected",
        _sample_brief_delta(),
        "the samples' principle briefs vs what an install writes",
        "Fix: carry the template's change into the sample brief, or move the "
        "sample's rule into the\ntemplate or the stack's fragment. A line enters "
        "the expected file only when the sample alone needs it.",
    )


def _adr_placement_problems(stack: str) -> list[str]:
    """Check that the sample's decision log holds only its README."""
    adr_dir = ROOT / "samples" / stack / "docs/adr"
    entries = (
        sorted(
            path.name
            for path in adr_dir.iterdir()
            if path.name not in registry.MACHINE_FILES
        )
        if adr_dir.is_dir()
        else []
    )
    if entries == ["README.md"]:
        return []
    return [
        f"samples/{stack}/docs/adr must contain only README.md — no "
        "harness ADR is materialized"
    ]


def _stack_roster_problems(stack: str) -> list[str]:
    """Gate one sample's project-owned rosters against the shipped runtime."""
    rules_file = read_text(ROOT / "samples" / stack / "AGENTS.md")
    agents_readme = read_text(ROOT / "samples" / stack / ".claude/agents/README.md")
    return [
        *_skills_table_problems(stack, rules_file, agents_readme),
        *_agents_readme_problems(stack, agents_readme),
        *_owned_file_problems(stack, ROOT / "samples" / stack),
        *_brief_problems(stack),
        *_realization_problems(stack),
        *_adr_placement_problems(stack),
    ]


def _chapter(text: str, heading: str) -> str:
    """Return the lines of one H2 chapter, heading included."""
    lines = []
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line == heading
        if inside:
            lines.append(line)
    return "\n".join(lines)


def _root_skill_table_problems() -> list[str]:
    """Hold the root AGENTS.md skill table and the adoption chapter to the root skills."""
    root_rows = section_rows(read_text(ROOT / "AGENTS.md"), r"^## Root-Level Skills$")
    adoption = _chapter(read_text(ROOT / "docs/adoption-guide.md"), ADOPTION_CHAPTER)
    root_skills = sorted(
        path.name for path in (ROOT / ".claude/skills").iterdir() if path.is_dir()
    )
    problems = [
        f"root AGENTS.md Root-Level Skills table has no row for skill '{name}'"
        for name in root_skills
        if name not in root_rows
    ]
    # The chapter names the trio as typed commands (`/init`) or bare (`init`).
    problems.extend(
        f"docs/adoption-guide.md Adopt in a Project chapter never mentions '{name}'"
        for name in root_skills
        if name in ADOPTION_SKILLS
        and f"`{name}`" not in adoption
        and f"`/{name}`" not in adoption
    )
    if not root_skills:
        problems.append(
            "no root skills found under .claude/skills/ — roster empty or path renamed"
        )
    problems.extend(
        f"AGENTS.md table row '{row}' names no root skill — ghost row"
        for row in root_rows
        if row not in root_skills
    )
    return problems


def check_roster_sync(b: Battery) -> None:
    """Hold the project-owned rosters and skeleton copies in sync with the shipped runtime."""
    b.note(
        "project-owned roster sync (skills tables incl. root, agents README, "
        "init coverage, realization pin, sample brief delta)"
    )
    problems = _hook_registration_problems()
    for stack in STACKS:
        problems.extend(_stack_roster_problems(stack))
    problems.extend(_umbrella_owned_problems())
    problems.extend(_root_skill_table_problems())
    problems.extend(_sample_brief_drift_problems())
    b.report(problems, "tables, skeleton coverage and sample briefs in sync")


def _outside_placeholder_scan(folder: Path) -> bool:
    """Name the folders the placeholder gate stays out of."""
    # evals/.runs and .claude/worktrees hold whole repo copies and .scratch the
    # built plugins, whose tokens belong to sources the gate already scans.
    return folder in (
        ROOT / ".git",
        SCRATCH,
        ROOT / "evals" / ".runs",
        ROOT / ".claude" / "worktrees",
    ) or (folder.name == "__pycache__")


def _placeholder_leaks() -> list[str]:
    """Find template tokens outside the documented template locations."""
    problems = []
    for path in sorted(walk_files(ROOT, _outside_placeholder_scan)):
        if not path.is_file():
            continue
        relpath = path.relative_to(ROOT).as_posix()
        if is_binary(path):
            continue
        text = read_text(path)
        if any(token in text for token in PH_TOKENS) and not PH_ALLOW.match(relpath):
            problems.append(
                f"template placeholder leaked into {relpath} — outside the "
                "documented template locations"
            )
    return problems


def _placeholder_canary_problems() -> list[str]:
    """Confirm the init skeletons still carry the token the gate scans for."""
    problems = []
    for stack in STACKS:
        skeleton = HERE / "init/stacks" / stack / "AGENTS.md"
        if not skeleton.is_file() or PH_TOKENS[0] not in read_text(skeleton):
            problems.append(
                f"{PH_TOKENS[0]} not found in harness/init/stacks/{stack}/AGENTS.md "
                "— token format changed; the placeholder gate is scanning for nothing"
            )
    return problems


def check_placeholder_gate(b: Battery) -> None:
    """Confine the template tokens to the documented template locations."""
    b.note("placeholder gate (template tokens outside documented locations)")
    problems = [*_placeholder_leaks(), *_placeholder_canary_problems()]
    b.report(problems, "placeholders only in documented template locations")


def _handbook_delta() -> Counter[str]:
    """Count the changed lines between the root handbook and its core copy."""
    core_copy = HERE / "core/.claude/skills/handoff-routing/agentic-harness.md"
    result = subprocess.run(
        ["diff", "-U0", "docs/agentic-harness.md", str(core_copy)],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    return Counter(
        line
        for line in result.stdout.splitlines()
        if line.startswith(("-", "+")) and not line.startswith(("---", "+++"))
    )


def _pinned_multiset_problems(
    expected_file: Path, actual: Counter[str], subject: str, fix: str
) -> list[str]:
    """Compare a live multiset of lines against its pinned, hand-curated file."""
    if not expected_file.is_file():
        return [f"{rel(expected_file)} missing — {subject} has no reference"]
    # The compare is on the multiset of lines, not their order or a diff
    # text: Apple and GNU diff group -U0 hunks differently for the same delta.
    expected = Counter(
        line
        for line in read_text(expected_file).splitlines()
        if line and not line.startswith("#")
    )
    if actual == expected:
        return []
    detail = [
        *(f"    - {line}" for line in sorted((expected - actual).elements())),
        *(f"    + {line}" for line in sorted((actual - expected).elements())),
        fix,
    ]
    return [f"{subject} diverged from {rel(expected_file)}:\n" + "\n".join(detail)]


def _handbook_delta_problems() -> list[str]:
    """Compare the handbook delta against its pinned multiset of changed lines."""
    return _pinned_multiset_problems(
        HERE / "handbook-delta.expected",
        _handbook_delta(),
        "docs/agentic-harness.md vs its core copy",
        "Fix: reconcile the two copies (owner: docs/agentic-harness.md). "
        "Regenerating the\nexpected delta is an explicit decision — a diff "
        "touching it needs the same review as content drift.",
    )


def _self_containment_problems() -> list[str]:
    """Find sample docs that reference another sample or the samples/ tree."""
    # A hyphenated stack name is distinctive enough to match bare; a short
    # one matches only as a path segment, else ordinary prose would match.
    sweeps = [
        (
            re.compile(r"\b" + re.escape(stack) + ("" if "-" in stack else "/")),
            tuple(other for other in STACKS if other != stack),
        )
        for stack in STACKS
    ]
    sweeps.append((re.compile(r"samples/"), tuple(STACKS)))
    hits: set[str] = set()
    for pattern, stacks in sweeps:
        for stack in stacks:
            docs = ROOT / "samples" / stack / "docs"
            if not docs.is_dir():
                continue
            hits.update(
                path.relative_to(ROOT).as_posix()
                for path in sorted(docs.rglob("*"))
                if path.is_file() and pattern.search(read_text(path))
            )
    return [
        f"{hit} references another sample or the samples/ tree — sample "
        "docs must be self-contained"
        for hit in sorted(hits)
    ]


def check_handbook_delta(b: Battery) -> None:
    """Pin the handbook's core-copy delta and keep the sample docs self-contained."""
    b.note("handbook delta (root vs core copy) + sample self-containment")
    problems = [*_handbook_delta_problems(), *_self_containment_problems()]
    b.report(problems, "delta pinned, samples self-contained")


def enforcer_tactic_lines(text: str) -> list[str]:
    """Return the checklist lines naming a building block or annotation without citing the brief."""
    return [
        line.strip()
        for line in text.splitlines()
        if CHECKLIST_LINE.match(line)
        and TACTIC_VOCABULARY.search(line)
        and not BRIEF_CITATION.search(line)
    ]


def _enforcer_tactic_lines() -> Counter[str]:
    """Count the uncited tactic-vocabulary lines across every stack enforcer."""
    found: Counter[str] = Counter()
    for stack in STACKS:
        for skill in ENFORCER_SKILLS:
            path = HERE / "stacks" / stack / ".claude/skills" / skill / "SKILL.md"
            if not path.is_file():
                continue
            for line in enforcer_tactic_lines(read_text(path)):
                found[f"{stack}/{skill}: {line}"] += 1
    return found


def _enforcer_pin_problems() -> list[str]:
    """Hold the uncited tactic-vocabulary lines to their pinned, judged set."""
    return _pinned_multiset_problems(
        HERE / "enforcer-tactics.expected",
        _enforcer_tactic_lines(),
        "stack enforcer checklists",
        "Fix: a checklist line naming a building block or annotation is a "
        "tactic the brief owns unless it is a closed-kernel check or framework "
        "wiring (audit-agents' open-closed check). Cite the brief in the line, "
        "or add it to harness/enforcer-tactics.expected as a judged decision; "
        "remove a pinned line that is gone.",
    )


# The Scoping Pre-Check doctrine has one canonical statement and five role
# restatements. The pin holds all six: a change to any one fails the battery until every restatement has
# been reviewed and the file regenerated, so the copies cannot drift unseen.
PRE_CHECK_SOURCES: tuple[tuple[str, str, str], ...] = (
    (
        "tdd-workflow",
        "core/.claude/skills/tdd-workflow/SKILL.md",
        "## Scoping Pre-Check",
    ),
    (
        "review-workflow",
        "core/.claude/skills/review-workflow/SKILL.md",
        "### Scoping Pre-Check (reviewer)",
    ),
    (
        "product-requirements-expert",
        "core/.claude/agents/product-requirements-expert.md",
        "## Scoping Pre-Check",
    ),
    *(
        (
            f"{stack}/system-design-expert",
            f"stacks/{stack}/.claude/agents/system-design-expert.md",
            "## Scoping Pre-Check",
        )
        for stack in STACKS
    ),
)


def pre_check_section(text: str, heading: str) -> list[str]:
    """Return the non-blank lines under heading, up to the next heading of its level or higher."""
    level = heading.split(" ", 1)[0]
    stop = re.compile(rf"^#{{1,{len(level)}}} ")
    lines: list[str] = []
    inside = fenced = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
        if line.strip() == heading:
            inside = True
            continue
        if inside and stop.match(line) and not fenced:
            break
        if inside and line.strip():
            lines.append(line)
    return lines


def _pre_check_lines() -> Counter[str]:
    """Count the live lines of the pre-check doctrine across its canonical home and restatements."""
    found: Counter[str] = Counter()
    for label, relpath, heading in PRE_CHECK_SOURCES:
        for line in pre_check_section(read_text(HERE / relpath), heading):
            found[f"{label}: {line}"] += 1
    return found


def check_pre_check_pin(b: Battery) -> None:
    """Pin the Scoping Pre-Check doctrine and its role restatements to one reviewed set."""
    b.note(
        "scoping pre-check pin (canonical + restatements vs scoping-pre-check.expected)"
    )
    problems = _pinned_multiset_problems(
        HERE / "scoping-pre-check.expected",
        _pre_check_lines(),
        "the scoping pre-check doctrine",
        "Fix: the canonical text or a restatement changed. Review every source in "
        "PRE_CHECK_SOURCES against the change, then regenerate "
        "harness/scoping-pre-check.expected per its header.",
    )
    b.report(problems, "canonical pre-check and its five restatements match the pin")


def check_enforcer_pin(b: Battery) -> None:
    """Pin the enforcer checklist lines that name a tactic without citing the brief."""
    b.note("enforcer tactic pin (stack skills vs enforcer-tactics.expected)")
    b.report(_enforcer_pin_problems(), "uncited tactic vocabulary matches the pin")


def _schema(name: str) -> Any:  # noqa: ANN401
    """Load one core scratch schema, the parse boundary of the enum gates."""
    return json.loads(read_text(HERE / "core/schemas/scratch" / name))


def _verdict_enum(name: str) -> set[str]:
    """Return the verdict enum of one core scratch schema."""
    return set(_schema(name)["properties"]["verdict"]["enum"])


def _verdict_enum_problems() -> list[str]:
    """Pin the design-block and review-feedback verdict enums to their canonical names."""
    problems = []
    try:
        design_block = _verdict_enum("design-block.schema.json")
        review_feedback = _verdict_enum("review-feedback.schema.json")
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        # TypeError: valid JSON of the wrong shape aggregates, never aborts.
        return [f"could not read verdict enums: {exc}"]
    if design_block != DESIGN_BLOCK_VERDICTS:
        problems.append(f"design-block verdict enum is {sorted(design_block)}")
    if review_feedback != REVIEW_FEEDBACK_VERDICTS:
        problems.append(f"review-feedback verdict enum is {sorted(review_feedback)}")
    return problems


def _build_record_problems() -> list[str]:
    """Check that both core build-record schemas defer to the layout's gate verbs."""
    try:
        failure = _schema("build-failure.schema.json")["properties"]
        passing = _schema("build-pass.schema.json")["properties"]
        failed_source = failure["failed_check"].get("enumFrom")
        ran_source = passing["gate_checks_run"]["items"].get("enumFrom")
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        return [f"could not read core build-record schemas: {exc}"]
    if failed_source == GATE_VERBS_KEY and ran_source == GATE_VERBS_KEY:
        return []
    return [
        "core build-record schemas must both defer to layout "
        f"{GATE_VERBS_KEY} via enumFrom (got {failed_source!r} and {ran_source!r})"
    ]


def required_gate_verbs() -> frozenset[str]:
    """Return the manifest's `[gate] required_verbs`: the engine checks every stack's gate skill runs."""
    manifest = HERE / "core" / "scripts" / "agent-team" / "doctor-expectations.toml"
    verbs = tomllib.loads(read_text(manifest)).get("gate", {}).get("required_verbs", [])
    return frozenset(v for v in verbs if isinstance(v, str))


_GATE_ROW = re.compile(
    r"^\|[^|]*\|\s*`([a-z][a-z0-9-]*)`\s*\|\s*`python3 scripts/[^`]*`"
)


def engine_verbs_in_gate_table(text: str) -> frozenset[str]:
    """Return the verbs of a gate skill's table rows whose command is an engine script."""
    return frozenset(
        m.group(1) for m in (_GATE_ROW.match(line) for line in text.splitlines()) if m
    )


def _gate_skeleton_problems(stack: str) -> list[str]:
    """Check that a stack's layout skeleton declares a command and every required gate verb."""
    skeleton = HERE / "init" / "stacks" / stack / "scripts" / "layout.toml"
    try:
        gate = tomllib.loads(read_text(skeleton)).get("gate", {})
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return [f"{stack}: could not read skeleton layout.toml: {exc}"]
    verbs = gate.get("verbs")
    command = gate.get("command")
    problems = []
    if (
        not isinstance(verbs, list)
        or not verbs
        or not all(isinstance(v, str) for v in verbs)
    ):
        problems.append(
            f"{stack}: skeleton layout.toml [gate] verbs missing or empty — "
            "the build-record vocabulary check would be vacuous"
        )
    else:
        # A fresh consumer must be able to record every required check from
        # day one; the doctor fails an existing one that cannot.
        missing = sorted(required_gate_verbs() - set(verbs))
        if missing:
            problems.append(
                f"{stack}: skeleton layout.toml [gate] verbs lacks required "
                f"{', '.join(missing)} — a fresh consumer could not record the check"
            )
    if not isinstance(command, str) or not command.strip():
        problems.append(f"{stack}: skeleton layout.toml [gate] command missing")
    return problems


def _gate_table_problems(stack: str) -> list[str]:
    """Check that a stack's gate skill names exactly the manifest's required verbs as engine rows."""
    # The manifest is the one home. A verb added to a gate table without
    # joining the manifest is the shape that shipped v0.4.11 unchecked.
    skill = (
        HERE
        / "stacks"
        / stack
        / ".claude"
        / "skills"
        / "code-quality-gate"
        / "SKILL.md"
    )
    try:
        engine = engine_verbs_in_gate_table(read_text(skill))
    except OSError as exc:
        return [f"{stack}: could not read the gate skill: {exc}"]
    required = required_gate_verbs()
    problems = []
    if extra := sorted(engine - required):
        problems.append(
            f"{stack}: gate skill names engine verb(s) {', '.join(extra)} the manifest's "
            "[gate] required_verbs does not — declare them there or drop the row"
        )
    if absent := sorted(required - engine):
        problems.append(
            f"{stack}: gate skill lacks required verb(s) {', '.join(absent)} as engine rows"
        )
    return problems


def check_verdict_enums(b: Battery) -> None:
    """Pin the schema enums the routing contract depends on."""
    b.note("verdict-enum sync (design-block, review-feedback, build stages)")
    problems = [*_verdict_enum_problems(), *_build_record_problems()]
    for stack in STACKS:
        problems.extend(_gate_skeleton_problems(stack))
        problems.extend(_gate_table_problems(stack))
    b.report(
        problems,
        "verdict and gate-stage enums in sync; skeletons and gate tables carry the required verbs",
    )


def check_stack_agnostic_core(b: Battery) -> None:
    """Refuse any stack-specific token under harness/core."""
    b.note("stack-agnostic core (no stack token in harness/core)")
    core = HERE / "core"
    if not core.is_dir():
        b.fail(f"{core} missing — cannot scan for stack tokens")
        return
    try:
        hits = [
            f"{rel(path)}:{number}:{line}"
            for path in sorted(core.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts
            for number, line in enumerate(read_text(path).splitlines(), 1)
            if CORE_STACK_TOKENS.search(line)
        ]
    except OSError as exc:
        # An unreadable directory must not report "no stack token" without
        # having looked.
        b.fail(f"could not scan harness/core/ for stack tokens: {exc}")
        return
    if hits:
        shown = "\n".join(f"    {hit}" for hit in hits[:SHOWN_STACK_TOKEN_HITS])
        b.fail(
            f"stack-specific tokens in harness/core/ — move to stacks/<stack>/:\n{shown}"
        )
    else:
        b.record_pass("core carries no stack token")


_LINK = re.compile(r"\]\(([^)\s]+)\)")
_EXTERNAL_LINK_SCHEMES = ("http://", "https://", "mailto:")


def _link_sources() -> list[Path]:
    """List the root-level markdown files whose links are checked."""
    files = [ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "harness/README.md"]
    for pattern in ("docs/**/*.md", ".claude/skills/**/*.md", "tools/**/*.md"):
        files.extend(ROOT.glob(pattern))
    # Run pages under evals/results/runs/ embed agent-authored findings whose
    # links name another repo's tree; links to the pages remain checked.
    run_pages = ROOT / "evals" / "results" / "runs"
    files.extend(
        path
        for path in walk_files(
            ROOT / "evals",
            lambda folder: folder.name == ".runs" or folder == run_pages,
        )
        if path.suffix == ".md"
    )
    return sorted(set(files))


@cache
def _anchors_of(path: Path) -> set[str]:
    """Return the heading slugs and explicit anchors of one markdown file."""
    return heading_anchors(read_text(path))


@cache
def _listed_names(folder: Path) -> frozenset[str]:
    """Return the names a directory lists."""
    return frozenset(path.name for path in folder.iterdir())


def _spelled_as_listed(path: Path) -> bool:
    """Tell whether a path exists under the names its directories list."""
    # A file system that ignores letter case resolves a link the published
    # page does not, so each part below the root is held to the listed
    # spelling.
    if not path.exists():
        return False
    resolved = path.resolve()
    return all(
        part.name in _listed_names(part.parent)
        for part in (resolved, *resolved.parents)
        if ROOT in part.parents
    )


def _link_problem(source: Path, target: str) -> str | None:
    """Name why a link target does not resolve from source, or None when it does."""
    if target.startswith(_EXTERNAL_LINK_SCHEMES) or "{{" in target or "<" in target:
        return None
    path_part, _, fragment = target.partition("#")
    destination = source.parent / path_part if path_part else source
    if path_part and not _spelled_as_listed(destination):
        return f"-> {target}"
    if (
        fragment
        and destination.is_file()
        and destination.suffix == ".md"
        and fragment not in _anchors_of(destination.resolve())
    ):
        return f"-> {target} (no anchor '{fragment}')"
    return None


def _broken_links(source: Path) -> list[str]:
    """List the unresolved links of one markdown file, fenced blocks skipped."""
    problems = []
    fence = None
    for number, line in enumerate(read_text(source).splitlines(), 1):
        fence = fence_state(line, fence)
        if fence is not None:
            continue
        for target in _LINK.findall(line):
            problem = _link_problem(source, target)
            if problem:
                problems.append(f"{rel(source)}:{number} {problem}")
    return problems


def check_root_links(b: Battery) -> None:
    """Resolve every markdown link and anchor in the root-level files."""
    b.note("root link integrity (markdown links + anchors resolve)")
    broken = [
        problem
        for source in _link_sources()
        if source.is_file()
        for problem in _broken_links(source)
    ]
    if broken:
        shown = "\n".join(f"    {line}" for line in broken)
        b.fail(f"broken markdown links or anchors in root-level files:\n{shown}")
    else:
        b.record_pass("links and anchors resolve")


def _body(path: Path) -> list[str] | None:
    """Return a file's lines below its frontmatter, or None when it is unreadable."""
    # Frontmatter is stripped only when the file opens with a fence, so a
    # frontmatter-less file whose prose carries "---" rules stays whole.
    try:
        text = read_text(path)
    except OSError:
        return None
    lines = text.splitlines()
    if lines and FENCE.match(lines[0]):
        return strip_frontmatter(text)
    return lines


def _ide_pair_problems(pair: tuple[str, str]) -> list[str]:
    """Compare the H2 rosters of one go/java IDE skill pair, pinned pairs aside."""
    go_rel, java_rel = pair
    go_body, java_body = _body(HERE / go_rel), _body(HERE / java_rel)
    if go_body is None or java_body is None:
        missing = go_rel if go_body is None else java_rel
        return [f"parity gates: missing input file — {missing}"]
    go_headings, java_headings = h2_headings(go_body), h2_headings(java_body)
    if not go_headings or not java_headings:
        return [f"parity gates: empty H2 roster in {go_rel} or {java_rel}"]
    pinned = IDE_HEADING_DELTA.get(pair, set())
    drift = [
        f"{go_heading!r} vs {java_heading!r}"
        for go_heading, java_heading in zip(go_headings, java_headings, strict=False)
        if go_heading != java_heading and (go_heading, java_heading) not in pinned
    ]
    if len(go_headings) == len(java_headings) and not drift:
        return []
    detail = "; ".join(drift) or (
        f"{len(go_headings)} vs {len(java_headings)} H2 headings"
    )
    return [f"IDE section-roster drift, {go_rel} vs {java_rel}: {detail}"]


def _pin_problems(
    rel_path: str, pins: dict[str, tuple[str, ...]], headings: dict[str, list[str]]
) -> list[str]:
    """Hold each pinned heading's presence per stack equal to its carrier set."""
    problems = []
    for heading, carriers in pins.items():
        for stack, stack_headings in sorted(headings.items()):
            count = stack_headings.count(heading)
            if (count > 0) != (stack in carriers):
                verb = "lacks" if stack in carriers else "carries"
                problems.append(
                    f"pinned stack-parallel heading '{heading}' ({rel_path}): "
                    f"stacks/{stack} {verb} it, the pin names {sorted(carriers)} "
                    "— sync the file or update the pin"
                )
            elif count > 1:
                # Pinned headings sit outside the ordered roster compare.
                problems.append(
                    f"pinned stack-parallel heading '{heading}' ({rel_path}): "
                    f"stacks/{stack} carries it {count} times — deduplicate"
                )
    return problems


def _stack_parallel_problems(rel_path: str) -> list[str]:
    """Compare one three-way file's H2 rosters across the stacks."""
    pins = STACK_PARALLEL_PINNED.get(rel_path, {})
    problems = []
    headings: dict[str, list[str]] = {}
    rosters: dict[str, list[str]] = {}
    for stack in STACKS:
        lines = _body(HERE / "stacks" / stack / rel_path)
        if lines is None:
            problems.append(
                f"parity gates: missing input file — stacks/{stack}/{rel_path}"
            )
            continue
        headings[stack] = h2_headings(lines)
        roster = [heading for heading in headings[stack] if heading not in pins]
        if not roster:
            problems.append(
                f"parity gates: empty H2 roster in stacks/{stack}/{rel_path}"
            )
            continue
        rosters[stack] = roster
    problems.extend(_pin_problems(rel_path, pins, headings))
    if len(rosters) > 1:
        baseline = next(stack for stack in STACKS if stack in rosters)
        problems.extend(
            f"stack-parallel H2 roster drift, stacks/{stack}/{rel_path}: "
            f"{roster} vs {baseline}'s {rosters[baseline]} — an edit "
            "landed one-sided; sync all three or pin the heading"
            for stack, roster in sorted(rosters.items())
            if roster != rosters[baseline]
        )
    return problems


def _tag_vocabulary_problems() -> list[str]:
    """Hold the feedback tags in the stack skills to review-workflow's canonical set."""
    try:
        review_workflow = read_text(
            HERE / "core/.claude/skills/review-workflow/SKILL.md"
        )
    except OSError:
        review_workflow = ""
    canon = set(section_rows(review_workflow, r"^## Feedback Tags"))
    if not canon:
        return [
            "parity gates: no canonical tags parsed from review-workflow "
            "§ Feedback Tags — the vocabulary gate would be vacuous"
        ]
    problems: list[str] = []
    total_judged = 0
    for path in sorted((HERE / "stacks").glob("*/.claude/skills/**/*.md")):
        judged, findings = tag_findings(read_text(path), canon)
        total_judged += judged
        problems.extend(f"{rel(path)}: {finding}" for finding in findings)
    if total_judged == 0:
        # The stack skills carry tags, so a zero-judged sweep means the glob
        # or the carriers drifted.
        problems.append(
            "parity gates: zero feedback tags reached judgment across "
            "the stack skills — the vocabulary gate scanned nothing"
        )
    return problems


def _severity_problems() -> list[str]:
    """Compare the severity headings across the security-checks copies."""
    problems = []
    rosters: dict[str, list[str]] = {}
    for stack in STACKS:
        security_rel = f"stacks/{stack}/.claude/skills/security-checks/SKILL.md"
        body = _body(HERE / security_rel)
        if body is None:
            problems.append(f"parity gates: missing input file — {security_rel}")
        else:
            rosters[stack] = severity_headings(body)
    if not rosters:
        return problems
    baseline = next(stack for stack in STACKS if stack in rosters)
    if not rosters[baseline]:
        problems.append(
            "parity gates: no H3 headings under '## Severity "
            "Classification' — the severity gate would be vacuous"
        )
    problems.extend(
        f"severity-heading drift, stacks/{stack}/security-checks: "
        f"{roster} vs {baseline}'s {rosters[baseline]}"
        for stack, roster in rosters.items()
        if roster != rosters[baseline]
    )
    return problems


def check_parity_gates(b: Battery) -> None:
    """Gate the hand-owned parallel files on their rosters and vocabulary, never prose."""
    b.note(
        "parity gates (IDE + stack-parallel rosters, tag vocabulary, severity headings)"
    )
    problems: list[str] = []
    for pair in IDE_SKILL_PAIRS:
        problems.extend(_ide_pair_problems(pair))
    for rel_path in STACK_PARALLEL_FILES:
        problems.extend(_stack_parallel_problems(rel_path))
    problems.extend(_tag_vocabulary_problems())
    problems.extend(_severity_problems())
    b.report(problems, "rosters and vocabularies match")


def _check_rendered(b: Battery, script: str, drift: str, passed: str) -> None:
    """Run a renderer's --check mode and report its drift."""
    proc = subprocess.run(
        [sys.executable, str(ROOT / "harness" / script), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode:
        detail = "\n".join(
            f"    {line}" for line in (proc.stdout + proc.stderr).strip().splitlines()
        )
        b.fail(f"{drift}\n{detail}")
    else:
        b.record_pass(passed)


# A decision-record citation carries a date; the schema's `2026-01-01-...md`
# placeholder does not. A requirement id whose letters are XX or YY is the
# documented placeholder form.
DECISION_RECORD_CITATION = re.compile(r"docs/adr/\d{4}-\d{2}-\d{2}-(?!\.\.\.)[^\s)`]+")
REQUIREMENT_CITATION = re.compile(r"\bREQ-(?!XX-|YY-)[A-Z]+-\d{3}\b")
RUNTIME_NUMBER = re.compile(
    r"\b(?:toolCallBudget|maxTurns)\b[^\n\d]{0,20}\d+|\b\d+ tool calls\b"
)
PROSE_SUFFIXES = (".md", ".json")


def _shipped_prose_files() -> list[Path]:
    """List the markdown and schema files every layer ships to a consumer."""
    return [
        path
        for layer in LAYERS
        for root in (layer / ".claude", layer / "schemas")
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.suffix in PROSE_SUFFIXES
    ]


def _prose_lines(path: Path) -> Iterator[tuple[int, str]]:
    """Yield the numbered lines of a file outside its frontmatter block."""
    lines = read_text(path).splitlines()
    fences_left = FENCE_PAIR if lines and FENCE.match(lines[0]) else 0
    for number, line in enumerate(lines, 1):
        if fences_left and FENCE.match(line):
            fences_left -= 1
            continue
        if fences_left:
            continue
        yield number, line


def _citation_problems(files: list[Path]) -> list[str]:
    """Find decision-record and requirement citations in shipped prose."""
    kinds = (
        (DECISION_RECORD_CITATION, "decision record"),
        (REQUIREMENT_CITATION, "requirement id"),
    )
    return [
        f"{rel(path)}:{number}: cites a {kind} ({match.group()}) — shipped "
        "prose stays self-contained"
        for path in files
        for number, line in _prose_lines(path)
        for pattern, kind in kinds
        if (match := pattern.search(line))
    ]


def check_prose_self_containment(b: Battery) -> None:
    """Refuse a decision-record or requirement citation in the shipped prose."""
    b.note(
        "shipped prose self-containment (no decision-record or requirement citation)"
    )
    files = _shipped_prose_files()
    if not files:
        b.fail("no shipped prose found under the layers — roster empty or path renamed")
        return
    b.report(
        _citation_problems(files),
        f"{len(files)} shipped prose files cite no decision record or requirement",
    )


def _runtime_number_problems(files: list[Path]) -> list[str]:
    """Find a numeric budget or turn cap in shipped prose outside frontmatter."""
    return [
        f"{rel(path)}:{number}: names a runtime number ({match.group().strip()}) — "
        "budgets live in agent frontmatter, prose names the key"
        for path in files
        if path.suffix == ".md"
        for number, line in _prose_lines(path)
        if (match := RUNTIME_NUMBER.search(line))
    ]


def check_runtime_number_free_prose(b: Battery) -> None:
    """Refuse a numeric tool-call budget or turn cap in the shipped prose."""
    b.note("runtime-number-free prose (budgets in frontmatter only)")
    files = _shipped_prose_files()
    if not files:
        b.fail("no shipped prose found under the layers — roster empty or path renamed")
        return
    b.report(
        _runtime_number_problems(files),
        f"{len(files)} shipped prose files name no runtime number",
    )


def check_route_rules(b: Battery) -> None:
    """Hold the committed route-rule inventory equal to the routing sources."""
    b.note("route-rule inventory sync (generated from the routing sources)")
    _check_rendered(
        b,
        "render-route-rules.py",
        "route-rules.md drifted from the routing sources",
        "route-rules.md matches the routing sources",
    )


def check_gitignore_block(b: Battery) -> None:
    """Hold the consumer .gitignore runtime block equal to the doctor roster."""
    b.note("gitignore-block sync (generated from the doctor roster)")
    _check_rendered(
        b,
        "render-gitignore-block.py",
        "init/core/gitignore-runtime.txt drifted from doctor.RUNTIME_PATHS",
        "block matches the doctor roster",
    )


def check_adr_index(b: Battery) -> None:
    """Hold the ADR index table equal to the ADR files' status lines."""
    b.note("adr-index sync (generated from the ADR files)")
    _check_rendered(
        b,
        "render-adr-index.py",
        "docs/adr/README.md § Index drifted from the ADR files",
        "index matches the ADR files",
    )


def _latest_release_tag() -> str | None:
    """Return the nearest reachable v* tag, or None when there is none."""
    proc = subprocess.run(
        ["git", "describe", "--tags", "--abbrev=0", "--match", "v*"],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    return proc.stdout.strip() if proc.returncode == 0 else None


def _live_manifest_entries(entries: list[str], produced: set[str]) -> list[str]:
    """List the manifest entries the current source produces again."""
    return sorted(
        entry
        for entry in entries
        if entry in produced
        or (entry.endswith("/") and any(path.startswith(entry) for path in produced))
    )


# The upgrade promise: an install of the promised floor is upgraded until this
# date, and any install for six months after its release.
PROMISED_FLOOR = "v0.2.0"
PROMISED_UNTIL = datetime.date(2027, 6, 30)
SUPPORT_DAYS = 183


def floor_problem(floor: upgrade_floor.Floor, today: datetime.date) -> str | None:
    """Say why the floor may not stand on this day, or return None when it may."""
    if retired_paths.release_key(floor.release) <= retired_paths.release_key(
        PROMISED_FLOOR
    ):
        return None
    if today <= PROMISED_UNTIL:
        return (
            f"an install of {PROMISED_FLOOR} is upgraded until "
            f"{PROMISED_UNTIL.isoformat()}, so the floor may not be {floor.release}"
        )
    if (today - floor.date).days < SUPPORT_DAYS:
        return (
            f"{floor.release} is less than six months old, so a release before "
            "it may still be in support"
        )
    return None


def _git_lines(*argv: str) -> list[str] | None:
    proc = subprocess.run(
        ["git", *argv], capture_output=True, text=True, cwd=ROOT, check=False
    )
    return proc.stdout.split() if proc.returncode == 0 else None


def check_upgrade_floor(b: Battery) -> None:
    """Hold harness/UPGRADE-FLOOR to the promise and to its tag, and the manifest to the floor."""
    try:
        floor = upgrade_floor.read_floor(HERE / "UPGRADE-FLOOR")
    except upgrade_floor.FloorError as exc:
        b.fail(f"harness/UPGRADE-FLOOR: {exc}")
        return
    version = (HERE / "VERSION").read_text(encoding="utf-8").strip()
    problems = [
        f"retired-paths.txt: {problem}"
        for problem in retired_paths.window_problems(
            retired_paths.MANIFEST.read_text(encoding="utf-8"), floor.release
        )
    ]
    unkept = floor_problem(floor, datetime.datetime.now(tz=datetime.UTC).date())
    if unkept:
        problems.append(f"harness/UPGRADE-FLOOR: {unkept}")
    for problem in problems:
        b.fail(problem)
    if problems:
        return
    dated = _git_lines("show", f"{floor.release}:harness/VERSION-DATE")
    if dated is None:
        if b.strict:
            b.fail(
                f"tag {floor.release} not reachable — the upgrade floor's date "
                "cannot be checked (CI: checkout fetch-depth: 0)"
            )
        else:
            b.skip(f"tag {floor.release} not in this clone — floor date not checked")
        return
    if dated != [floor.date.isoformat()]:
        b.fail(
            f"harness/UPGRADE-FLOOR dates {floor.release} {floor.date.isoformat()}, "
            f"but the tag says '{''.join(dated)}'"
        )
        return
    b.record_pass(f"v{version} upgrades an install of {floor.release} or later")


def check_release_list(b: Battery) -> None:
    """Hold the changelog's newest release section to the stamped version and release date."""
    version = (HERE / "VERSION").read_text(encoding="utf-8").strip()
    date = (HERE / "VERSION-DATE").read_text(encoding="utf-8").strip()
    if not changelog.CHANGELOG.is_file():
        b.fail("CHANGELOG.md missing")
        return
    text = changelog.CHANGELOG.read_text(encoding="utf-8")
    found = changelog.problems(text, version, date)
    for problem in found:
        b.fail(f"CHANGELOG.md: {problem}")
    if not found:
        b.record_pass(
            f"changelog: {len(changelog.releases(text))} releases, newest v{version}"
        )


def check_retired_paths(b: Battery) -> None:
    """Hold the retired-paths manifest inside the upgrade window and current in both directions."""
    b.note("retired-paths manifest (upgrade window; deletions covered; no live entry)")
    if not retired_paths.MANIFEST.is_file():
        b.fail("harness/retired-paths.txt missing")
        return
    check_upgrade_floor(b)
    check_release_list(b)
    _check_manifest_coverage(b)


def _check_manifest_coverage(b: Battery) -> None:
    entries, problems = retired_paths.parse_manifest(
        retired_paths.MANIFEST.read_text(encoding="utf-8")
    )
    if problems:
        for problem in problems:
            b.fail(f"retired-paths.txt: {problem}")
        return
    live = _live_manifest_entries(entries, retired_paths.produced_paths(None))
    for entry in live:
        b.fail(
            f"retired-paths.txt entry '{entry}' is produced by the current source — "
            "a reintroduced path must be removed from the manifest (setup.sh "
            "prunes listed paths)"
        )
    tag = _latest_release_tag()
    if tag is None:
        if b.strict:
            b.fail(
                "no v* tag reachable — deletion coverage cannot run. The "
                "push-time gates need tags (CI: checkout fetch-depth: 0)"
            )
        else:
            b.skip("no v* tag reachable — deletion coverage not checked")
        return
    missing = sorted(
        path
        for path in retired_paths.retired_since(tag)
        if not retired_paths.covered(path, entries)
    )
    for path in missing:
        b.fail(
            f"runtime path '{path}' was produced at {tag} but is gone from the "
            "source and missing from harness/retired-paths.txt — record it: "
            f"python3 harness/retired_paths.py update {tag} <label>"
        )
    if not live and not missing:
        b.record_pass(
            f"{len(entries)} entries; deletions since {tag} covered; no entry produced"
        )
