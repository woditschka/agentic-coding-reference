#!/usr/bin/env python3
"""Scaffold the project-owned files a harness consumer commits, and never overwrite one.

    harness/init.py <stack> <target-dir> <project-name> <project-description> [harness-version] [tools-csv] [channel]

The producer-side scaffold over harness/init/ (core overlaid with the stack)
and the doctor's brief templates: the rules file, the settings, the layout
with its channel declaration, the brief roster, and the .gitignore block. An
omitted tools-csv means claude alone; a named list is taken as written, with
or without claude. A skeleton one tool alone reads lands only when the
project carries that tool. A
stack's <brief>.realization.md fragment fills the brief's Language Realization
section. The runtime itself is materialize.py's. Stdlib only.

A file the project already holds is kept, with four stated changes:
a layout without the harness table gains it, missing sections of the
.gitignore block are appended, a project new to the harness gains the
release date and the managed chapters in its rules file, and a settings file
that holds a plugin install's entries alone gains the skeleton's keys. A
chapter the project wrote under a managed heading before the harness came is
kept directly after the harness chapter, as `## <title> (project)`.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "init.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import json
import re
import shlex
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import write_guard  # noqa: E402
from registry import (  # noqa: E402
    ALL_TOOLS,
    CHANNELS,
    ENGINE_DIR,
    FAILURE_EXIT,
    LEGACY_RULES_FILES,
    RULES_FILE,
    STACKS,
    SUITES_GITIGNORE_BLOCK,
    TOOLS,
    USAGE_EXIT,
    LayoutError,
    load_module,
    logical_abspath,
    not_served,
    read_harness_layout,
    read_stamp,
    served_channels,
    shown,
    shown_line,
    shown_path,
    text_and_newline,
)

# Where the engines sit beside this file: a clone of the reference, a plugin.
ENGINE_HOMES = ("core", "_engine")
GIT_MODULE = "gitcall.py"
USAGE = (
    "usage: init.py <stack> <target> <project-name> <project-description> "
    "[harness-version] [tools-csv] [channel]"
)
REQUIRED_ARGS = 5
# The most tracked files one message names.
NAMED_PATHS = 5
MAX_ARGS = 8
DEFAULT_CHANNEL = "copy"
DEFAULT_TOOLS_CSV = "claude"
DEFAULT_SPEC_VERSION = "0.2.0"
GITIGNORE_BLOCK = "gitignore-runtime.txt"
# Ignore blocks the installers read; neither is a file of the project.
GITIGNORE_BLOCKS = (GITIGNORE_BLOCK, SUITES_GITIGNORE_BLOCK)
# The token init and refresh-gitignore share, so whichever runs first, the
# other recognizes the block and never appends it twice.
GITIGNORE_SENTINEL = "harness runtime"
# The comment that opens the block's runtime section. The sections above it,
# the ledger and the local files, are every channel's; refresh-gitignore
# splits the block at the same line.
RUNTIME_SECTION = "# Harness runtime"
# Skeletons one tool alone reads, keyed by target path. Each lands only in a
# project whose tools include its reader, outside the marketplace channel,
# where no plugin serves that tool.
TOOL_SKELETONS = {
    ".vibe/config.toml": "vibe",
    ".vibe/hooks.toml": "vibe",
    ".codex/config.toml": "codex",
    ".codex/hooks.json": "codex",
}

INIT_SRC = HERE / "init"
TEMPLATES_REL = Path(".claude") / "skills" / "doctor" / "templates"
REALIZATION_SUFFIX = ".realization.md"
REALIZATION_HEADING = "## Language Realization"

SETTINGS = ".claude/settings.json"
# The refresh names the chapters it kept in a report line of this prefix.
KEPT_PREFIX = "kept: "
# What `claude plugin install --scope project` writes. A file that holds
# nothing else carries no decision of the project about the other keys.
PLUGIN_INSTALL_KEYS = {"enabledPlugins", "extraKnownMarketplaces"}

BRIEFS = (
    ("prd.md", "docs/prd.md"),
    ("system-design.md", "docs/system-design.md"),
    ("ubiquitous-language.md", "docs/ubiquitous-language.md"),
    ("testing-principles.md", "docs/testing-principles.md"),
    ("architecture-principles.md", "docs/architecture-principles.md"),
    ("security-principles.md", "docs/security-principles.md"),
    ("adr-README.md", "docs/adr/README.md"),
)


class InitError(Exception):
    """A failure init reports on stderr and exits on with its code."""

    def __init__(self, code: int, message: str, *, verbatim: bool = False) -> None:
        """Carry the exit code and the message; verbatim writes the message as is."""
        super().__init__(message)
        self.code = code
        self.message = message
        self.verbatim = verbatim


def report(message: str) -> None:
    """Write a message to stderr, each of its lines as plain text."""
    print("\n".join(shown_line(line) for line in message.split("\n")), file=sys.stderr)


@dataclass(frozen=True, slots=True)
class Request:
    """The scaffold as asked on the command line."""

    stack: str
    target_arg: str
    project_name: str
    project_description: str
    harness_version: str
    tools_csv: str
    channel_arg: str


@dataclass(frozen=True, slots=True)
class Plan:
    """The scaffold resolved against the target: its channel, sources, and replacement map."""

    request: Request
    target: Path
    channel: str
    templates: Path
    stack_templates: Path
    toml_array: str
    tools: tuple[str, ...]
    replacements: dict[str, str]
    layout: Path
    layout_preexisting: bool


@dataclass(slots=True)
class Tally:
    """What one scaffold run wrote, kept, and left unfilled."""

    created: int = 0
    skipped: int = 0
    appended: int = 0
    harness_injected: int = 0
    leaks: list[tuple[str, str]] = field(default_factory=list)


def norm_tools(tools_csv: str) -> list[str]:
    """Return the normalized tool names of a tools-csv: blanks trimmed, empties dropped."""
    # The one normalization shared by the validation and the TOML render, so
    # what is validated is exactly what is written.
    return [n for n in (t.strip().replace(" ", "") for t in tools_csv.split(",")) if n]


def tools_toml(tools_csv: str) -> str:
    """Render the TOML array literal for the tool list; an empty list is Claude Code alone."""
    tools = norm_tools(tools_csv) or [DEFAULT_TOOLS_CSV]
    return "[" + ", ".join(f'"{t}"' for t in tools) + "]"


def fill(path: Path, replacements: dict[str, str]) -> list[str]:
    """Fill the placeholders of a file in place and return the tokens still present, {{FILL}} aside."""
    # {{FILL}} is the one marker a consumer completes by hand; any other
    # survivor is a skeleton token the replacement map does not cover.
    content = path.read_text(encoding="utf-8")
    for token, value in replacements.items():
        content = content.replace("{{" + token + "}}", value)
    write_guard.write_text(path, content.rstrip("\n") + "\n", encoding="utf-8")
    return [t for t in re.findall(r"\{\{([A-Za-z0-9_-]+)\}\}", content) if t != "FILL"]


def replace_first_line(path: Path, prefix: str, replacement: str) -> None:
    """Replace the first line starting with prefix; a file with no such line stays untouched."""
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if line.startswith(prefix):
            lines[index] = replacement
            write_guard.write_text(path, "\n".join(lines) + "\n", encoding="utf-8")
            return


def parse_request(argv: list[str]) -> Request:
    """Read the command line into a request, rejecting an unknown stack, tool, or channel."""
    if len(argv) < REQUIRED_ARGS or len(argv) > MAX_ARGS:
        raise InitError(USAGE_EXIT, USAGE)
    stack, target_arg, project_name, project_description = argv[1:REQUIRED_ARGS]
    # An unknown slug would scaffold the core layer alone and report success,
    # the silent-success trap materialize guards the same way.
    if stack not in STACKS:
        raise InitError(
            USAGE_EXIT,
            f"init: unknown stack {stack!r}, so nothing was written. "
            f"Pass one of: {', '.join(sorted(STACKS))}.",
        )
    optional = [*argv[REQUIRED_ARGS:], "", "", ""]
    harness_version, tools_arg, channel_arg = optional[:3]
    # The request keeps the argument as given: an omitted list scaffolds
    # claude alone, and only a named list can conflict with a declared one.
    tools_csv = tools_arg
    # A typo'd tool name written into layout.toml would make every later
    # materialize silently drop that tool's surfaces.
    unknown = sorted(set(norm_tools(tools_csv)) - set(ALL_TOOLS))
    if unknown:
        raise InitError(
            USAGE_EXIT,
            f"init: unknown tool(s) {', '.join(unknown)} in tools-csv, so "
            f"nothing was written. Name only these tools: {', '.join(ALL_TOOLS)}.",
        )
    channel = channel_arg or DEFAULT_CHANNEL
    if channel not in CHANNELS:
        raise InitError(
            FAILURE_EXIT,
            f"init: unknown channel {channel!r}, so nothing was written. "
            "Pass copy, manifest or marketplace.",
        )
    if channel not in served_channels():
        raise InitError(
            FAILURE_EXIT,
            f"init: this installer does not serve the {channel} channel, so "
            f"nothing was written. {not_served(channel)}",
        )
    return Request(
        stack,
        target_arg,
        project_name,
        project_description,
        harness_version,
        tools_csv,
        channel_arg,
    )


def resolve_plan(request: Request) -> Plan:
    """Resolve the request against the target: its directory, the sources, and the channel in force."""
    target = logical_abspath(request.target_arg)
    if not target.is_dir():
        raise InitError(
            FAILURE_EXIT,
            f"init: the target directory {shown_path(request.target_arg)} does not exist, so "
            "nothing was written. Create it, or pass the path of an existing project.",
        )
    harness_version = request.harness_version or read_stamp(
        HERE / "VERSION", "init (or pass [harness-version])"
    )
    # The brief provenance line and the AGENTS.md stamp carry the release
    # date, the same neutral, orderable token, not the version.
    harness_date = read_stamp(HERE / "VERSION-DATE", "init")
    layout = target / "scripts" / "layout.toml"
    layout_preexisting = layout.exists()
    tools = _tools_in_force(request, target, layout, preexisting=layout_preexisting)
    return Plan(
        request=request,
        target=target,
        channel=_channel_in_force(
            request, target, layout, preexisting=layout_preexisting
        ),
        templates=_templates(),
        stack_templates=HERE / "stacks" / request.stack / TEMPLATES_REL,
        toml_array=tools_toml(",".join(tools)),
        tools=tools,
        replacements={
            "PROJECT_NAME": request.project_name,
            "PROJECT_DESCRIPTION": request.project_description,
            "HARNESS_VERSION": harness_version,
            "HARNESS_DATE": harness_date,
        },
        layout=layout,
        layout_preexisting=layout_preexisting,
    )


def _templates() -> Path:
    # Two layouts share this file: the harness tree keeps the templates under
    # core/.claude/skills, the plugin cache under skills/ with the stack's
    # fragments merged in beside them.
    templates = HERE / "core" / TEMPLATES_REL
    if templates.is_dir():
        return templates
    return HERE / "skills" / "doctor" / "templates"


def realize(text: str, body: str) -> str | None:
    """Return the text with its Language Realization body replaced, or None without the section."""
    lines = text.splitlines()
    if REALIZATION_HEADING not in lines:
        return None
    start = lines.index(REALIZATION_HEADING) + 1
    end = _section_end(lines, start)
    realized = [*lines[:start], "", body.strip("\n"), "", *lines[end:]]
    return "\n".join(realized) + "\n"


def _section_end(lines: list[str], start: int) -> int:
    # The next H2 closes the section; one inside a fenced block is content.
    # A block closes only on its own opening marker.
    fence: str | None = None
    for index in range(start, len(lines)):
        stripped = lines[index].lstrip()
        if fence is None and lines[index].startswith("## "):
            return index
        if fence is None:
            fence = stripped[:3] if stripped.startswith(("```", "~~~")) else None
        elif stripped.startswith(fence):
            fence = None
    return len(lines)


def _channel_in_force(
    request: Request, target: Path, layout: Path, *, preexisting: bool
) -> str:
    # A pre-existing declaration is authoritative: init never flips it, and a
    # conflicting explicit argument fails before any file is written.
    channel = request.channel_arg or DEFAULT_CHANNEL
    if not preexisting:
        return channel
    try:
        declared = read_harness_layout(target)
    except LayoutError as exc:
        raise InitError(
            FAILURE_EXIT,
            f"init: {exc.cause}, so nothing was scaffolded. {exc.action}",
        ) from exc
    if not declared.channel_declared:
        return channel
    if request.channel_arg and request.channel_arg != declared.channel:
        raise InitError(
            FAILURE_EXIT,
            f"init: {shown_path(layout)} already declares channel = "
            f"'{declared.channel}', and init keeps a declared channel, so nothing "
            "was written. Run init without the channel argument, or edit the "
            "declaration as the adoption guide's Distribution channels section "
            "describes.",
        )
    return declared.channel


def _tools_in_force(
    request: Request, target: Path, layout: Path, *, preexisting: bool
) -> tuple[str, ...]:
    # A declared list is authoritative. A kept [harness] table without one
    # means the surfaces on disk, as materialize reads it, so a re-run never
    # scaffolds for a tool the project does not carry. Everywhere else the
    # request is what lands in the layout.
    named = norm_tools(request.tools_csv)
    # The list is taken as named: a project may carry no Claude Code.
    requested = tuple(dict.fromkeys(named or [DEFAULT_TOOLS_CSV]))
    if not preexisting:
        return requested
    try:
        declared = read_harness_layout(target).tools
    except LayoutError as exc:
        raise InitError(
            FAILURE_EXIT,
            f"init: {exc.cause}, so nothing was scaffolded. {exc.action}",
        ) from exc
    if declared:
        in_force, source = tuple(declared), "already declares"
    elif not has_harness_table(layout):
        return requested
    else:
        in_force = tuple(
            tool
            for tool, row in TOOLS.items()
            if tool == "claude" or (target / row["agents_dir"]).is_dir()
        )
        source = (
            "has a [harness] table without a tools list, so the surfaces on disk are"
        )
    # A named list that the kept layout overrides fails before any file is
    # written, as a conflicting channel argument does.
    if named and set(requested) != set(in_force):
        raise InitError(
            FAILURE_EXIT,
            f"init: {shown_path(layout)} {source} tools = [{', '.join(in_force)}], and the "
            f"request names [{', '.join(requested)}], so nothing was written. "
            "Run init without the tools argument, or edit [harness] tools in "
            "that file.",
        )
    return in_force


def has_harness_table(layout: Path) -> bool:
    """Report whether the layout declares a harness table, in any TOML spelling."""
    # Parsed, not matched by text: an indented header, an inline table and
    # dotted keys all declare the table, and a second header would break it.
    try:
        data = tomllib.loads(layout.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise InitError(
            FAILURE_EXIT,
            f"init: {shown_path(layout)} could not be read as TOML ({shown(exc)}), so nothing was "
            "written. Correct the file, then run init again.",
        ) from None
    return "harness" in data


def _tool_skeleton_applies(plan: Plan, rel: str) -> bool:
    tool = TOOL_SKELETONS.get(rel)
    return tool is None or (tool in plan.tools and plan.channel != "marketplace")


def scaffold(plan: Plan) -> Tally:
    """Write every project-owned file the target lacks and return the tally."""
    tally = Tally()
    # A layout file means the harness was here before this run.
    upgrading = plan.layout.is_file() and (plan.target / RULES_FILE).is_file()
    with write_guard.write_scope(plan.target):
        _overlay_skeletons(plan, tally)
        # On an upgrade the first line of the rules file says which release the
        # project holds. The installer reads it before it refreshes the file.
        if not upgrading:
            kept = _refresh_chapters(plan.target)
            if kept:
                # Said here, not with the summary: a later step that stops
                # the run must not leave the kept chapters unnamed.
                print(
                    f"{RULES_FILE} existed: each harness-managed heading now "
                    "holds the harness text, and the chapter the project wrote "
                    f"under it is kept as {kept}. Merge or delete each kept "
                    "chapter.",
                    flush=True,
                )
        _inject_harness_table(plan, tally)
        _normalize_fresh_layout(plan)
        _scaffold_briefs(plan, tally)
        _append_gitignore(plan, tally)
    return tally


def _overlay_skeletons(plan: Plan, tally: Tally) -> None:
    for layer in ("core", f"stacks/{plan.request.stack}"):
        src = INIT_SRC / layer
        if not src.is_dir():
            continue
        for path in sorted(p for p in src.rglob("*") if p.is_file()):
            rel = path.relative_to(src).as_posix()
            if rel in GITIGNORE_BLOCKS or not _tool_skeleton_applies(plan, rel):
                continue
            dest = plan.target / rel
            if rel == SETTINGS and _complete_plugin_settings(plan, path, dest):
                tally.created += 1
                continue
            if dest.exists() or _legacy_rules_file_stands_in(plan.target, rel):
                tally.skipped += 1
                continue
            write_guard.mkdir(dest.parent, parents=True, exist_ok=True)
            write_guard.copy(path, dest)
            if plan.channel == "marketplace" and rel == SETTINGS:
                _drop_hook_matchers(dest)
            tally.leaks += [(rel, t) for t in fill(dest, plan.replacements)]
            tally.created += 1


def _imports_rules_file(path: Path) -> bool:
    # The migration script owns the import test and ships beside this file in
    # the harness tree and in a plugin alike.
    script = HERE / "rules-file" / "migrate-rules-file.py"
    module = _load_by_path(
        "migrate_rules_file",
        script,
        "so init stopped; files written before it stay.",
    )
    return bool(module.imports_rules_file(path))


def _legacy_rules_file_stands_in(target: Path, rel: str) -> bool:
    # A project that still carries an authored CLAUDE.md has its rules file:
    # scaffolding AGENTS.md beside it would leave two, and materialize renames
    # the one. A CLAUDE.md that only imports AGENTS.md is no rules file, so
    # the skeleton still lands beside it.
    if rel != RULES_FILE:
        return False
    for name in LEGACY_RULES_FILES:
        legacy = target / name
        if legacy.is_symlink():
            return True
        if legacy.is_file() and not (
            name == LEGACY_RULES_FILES[0] and _imports_rules_file(legacy)
        ):
            return True
    return False


def _complete_plugin_settings(plan: Plan, skeleton: Path, dest: Path) -> bool:
    # A plugin installed at project scope writes the file before init runs.
    # Returns whether the skeleton's keys joined it; any other file is kept.
    if not dest.is_file() or dest.resolve() != plan.target.resolve() / SETTINGS:
        return False
    try:
        held = json.loads(dest.read_text(encoding="utf-8"))
    except (ValueError, RecursionError):
        return False
    if not isinstance(held, dict) or not held or not held.keys() <= PLUGIN_INSTALL_KEYS:
        return False
    settings = json.loads(skeleton.read_text(encoding="utf-8"))
    write_guard.write_text(dest, json.dumps(settings | held, indent=2) + "\n")
    if plan.channel == "marketplace":
        _drop_hook_matchers(dest)
    return True


def _drop_hook_matchers(settings_path: Path) -> None:
    # On the marketplace channel the plugin registers its hooks through its
    # own hooks.json; a project-side matcher would invoke a script that never
    # exists on disk there.
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    settings.pop("hooks", None)
    write_guard.write_text(settings_path, json.dumps(settings, indent=2) + "\n")


def _refresh_chapters(target: Path) -> str:
    """Fill the managed chapters of the rules file and return the headings of the chapters it kept."""
    # The skeleton ships each managed heading with an empty body; the single
    # source fills them, and materialize refreshes them on every upgrade.
    if not (target / RULES_FILE).is_file():
        return ""
    refresh = subprocess.run(
        [
            sys.executable,
            str(HERE / "rules-file" / "refresh-chapters.py"),
            str(target / RULES_FILE),
            str(HERE),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if refresh.returncode != 0:
        # The child's diagnostic is the only thing a broken tree leaves to debug with.
        raise InitError(refresh.returncode, refresh.stderr, verbatim=True)
    kept = [
        line.removeprefix(KEPT_PREFIX)
        for line in refresh.stdout.splitlines()
        if line.startswith(KEPT_PREFIX)
    ]
    return kept[0] if kept else ""


def _inject_harness_table(plan: Plan, tally: Tally) -> None:
    # A kept layout may predate the channel declaration. Appending the table
    # is one of the three changes the module docstring names: a key the
    # doctor requires, added without touching the project's own rules.
    if not plan.layout.is_file():
        return
    if has_harness_table(plan.layout):
        return
    layout_text, newline = text_and_newline(plan.layout)
    table = (
        "\n# Harness identity (added by init): distribution channel + "
        "harness-project API revision.\n"
        f'[harness]\nchannel = "{plan.channel}"\nspec_version = "{_skeleton_spec_version(plan)}"\n'
        f"tools = {plan.toml_array}\nextensions = []\n"
    )
    write_guard.write_text(
        plan.layout, layout_text + table.replace("\n", newline), encoding="utf-8"
    )
    tally.harness_injected = 1


def _skeleton_spec_version(plan: Plan) -> str:
    skeleton = INIT_SRC / "stacks" / plan.request.stack / "scripts" / "layout.toml"
    if not skeleton.is_file():
        return DEFAULT_SPEC_VERSION
    match = re.search(
        r'^spec_version = "(.*)"', skeleton.read_text(encoding="utf-8"), re.MULTILINE
    )
    return match.group(1) if match else DEFAULT_SPEC_VERSION


def _normalize_fresh_layout(plan: Plan) -> None:
    # The skeleton ships channel="copy" and every tool; the request wins on a
    # fresh file, while a pre-existing project owns these lines.
    if plan.layout_preexisting or not plan.layout.is_file():
        return
    replace_first_line(plan.layout, "channel = ", f'channel = "{plan.channel}"')
    replace_first_line(plan.layout, "tools = ", f"tools = {plan.toml_array}")


def _scaffold_briefs(plan: Plan, tally: Tally) -> None:
    for template, rel in BRIEFS:
        src = plan.templates / template
        if not src.is_file():
            raise InitError(
                FAILURE_EXIT,
                f"init: the brief template {src} is missing, so init stopped; "
                "files written before it stay. Restore the file by reinstalling "
                "the plugin or updating the clone of the reference, then run "
                "init again.",
            )
        dest = plan.target / rel
        if dest.exists():
            tally.skipped += 1
            continue
        write_guard.mkdir(dest.parent, parents=True, exist_ok=True)
        write_guard.copy(src, dest)
        _fill_realization(plan, template, dest)
        tally.leaks += [(rel, t) for t in fill(dest, plan.replacements)]
        tally.created += 1


def _fill_realization(plan: Plan, template: str, dest: Path) -> None:
    # The fragment sits under the stack tree in the harness layout and beside
    # the core templates in the plugin cache; a template without one keeps
    # its slot for the owner.
    name = template.removesuffix(".md") + REALIZATION_SUFFIX
    fragment = next(
        (
            b / name
            for b in (plan.stack_templates, plan.templates)
            if (b / name).is_file()
        ),
        None,
    )
    if fragment is None:
        return
    realized = realize(
        dest.read_text(encoding="utf-8"), fragment.read_text(encoding="utf-8")
    )
    if realized is None:
        raise InitError(
            FAILURE_EXIT,
            f"init: the brief template {template} has no "
            f"'{REALIZATION_HEADING}' section to take {name}, so init stopped; "
            "files written before it stay. Restore the template by reinstalling "
            "the plugin or updating the clone of the reference, then run init "
            "again.",
        )
    write_guard.write_text(dest, realized, encoding="utf-8")


def _append_gitignore(plan: Plan, tally: Tally) -> None:
    # Manifest and marketplace deliver the runtime out-of-band, so it is never
    # committed; copy commits it, so only the sections above it are ignored.
    gitignore = plan.target / ".gitignore"
    text, newline = text_and_newline(gitignore) if gitignore.is_file() else ("", "\n")
    addition = _gitignore_addition(plan.channel, text)
    if addition is None:
        return
    write_guard.write_text(
        gitignore, text + addition.replace("\n", newline), encoding="utf-8"
    )
    tally.appended = 1


def _gitignore_addition(channel: str, text: str) -> str | None:
    if channel != DEFAULT_CHANNEL:
        if GITIGNORE_SENTINEL in text.lower():
            return None
        return "\n" + _block_text()
    return _missing_sections(_block_text().split(f"\n{RUNTIME_SECTION}", 1)[0], text)


def _block_text() -> str:
    return (INIT_SRC / "core" / GITIGNORE_BLOCK).read_text(encoding="utf-8")


def _missing_sections(sections: str, text: str) -> str | None:
    # Each section keeps its comment and the lines the project lacks; a
    # section the project already carries in full is left out.
    present = set(text.splitlines())
    kept = []
    for section in sections.strip("\n").split("\n\n"):
        lines = section.splitlines()
        missing = [ln for ln in lines if not ln.startswith("#") and ln not in present]
        if missing:
            kept.append([ln for ln in lines if ln.startswith("#")] + missing)
    if not kept:
        return None
    return "".join("\n" + "".join(f"{ln}\n" for ln in lines) for lines in kept)


def tracked_runtime_note(plan: Plan) -> str:
    """Name the tracked files of the runtime folders, with the ways out, and return the summary's note."""
    # A new .gitignore does not untrack what is already committed. Git is
    # never run against the user's repository beyond the read; the report
    # carries the exact command.
    if plan.channel == DEFAULT_CHANNEL:
        return ""
    runtime_paths = _runtime_paths(INIT_SRC / "core" / GITIGNORE_BLOCK)
    if not runtime_paths:
        return ""
    excludes = _extension_excludes(plan.target)
    # None outside a git work tree: there is nothing to untrack.
    tracked = _gitcall().tracked_files([*runtime_paths, *excludes], plan.target)
    if not tracked:
        return ""
    note = f", {len(tracked)} tracked-runtime-file(s)-need-untracking"
    named = ", ".join(shown(path) for path in tracked[:NAMED_PATHS])
    unnamed = len(tracked) - NAMED_PATHS
    more = f", and {unnamed} more" if unnamed > 0 else ""
    report(
        f"init: git tracks {len(tracked)} file(s) in the folders of the harness "
        f"runtime, which the {plan.channel} channel keeps out of git; init "
        f"left them tracked: {named}{more}. "
        "Remove each file of the harness from git's index and keep the file, "
        "or list the project's own in [harness] extensions of "
        "scripts/layout.toml."
    )
    # Only a tracked engine shows that git holds the harness's files. Without
    # one every tracked file may be the project's own, and a command over the
    # folders would stage its deletion.
    if not any(path.startswith(f"{ENGINE_DIR}/") for path in tracked):
        return note
    report("Where every one of them is the harness's, this command removes them:")
    # --ignore-unmatch: a partial-tool project lacks some runtime paths, and
    # git rm fails atomically on the first non-matching pathspec.
    # The line is pasted into a shell, and a folder name or a declared
    # extension may hold shell syntax: every argument is quoted.
    hint = "".join(f" {shlex.quote(p)}" for p in runtime_paths + excludes)
    command = f"rm -r --cached --ignore-unmatch{hint}"
    if shown_path(plan.target) == str(plan.target):
        report(f"  git -C {shlex.quote(str(plan.target))} {command}")
    else:
        # A message prints the folder's name shortened or without some of its
        # characters, and a command built from that would name another folder.
        report(f"  git {command}")
        report("Run it from inside the project folder.")
    return note


def _runtime_paths(block: Path) -> list[str]:
    # Only the runtime section names harness files; the ledger and the local
    # files above it are no runtime to untrack.
    text = block.read_text(encoding="utf-8")
    _, _, runtime = text.partition(f"\n{RUNTIME_SECTION}")
    return [
        line.removesuffix("/*")
        for line in runtime.splitlines()[1:]
        if line and not line.startswith("#")
    ]


def _extension_excludes(target: Path) -> list[str]:
    # Declared extensions are project-owned and stay tracked. The layout is
    # valid by now; a best-effort read keeps a malformed edit from crashing a
    # migration hint.
    try:
        return [f":!{e}" for e in read_harness_layout(target).extensions]
    except LayoutError:
        return []


def _gitcall() -> ModuleType:
    # The engines' git module owns every git argument list and its
    # environment. It ships with the engines: under core/ in a clone of the
    # reference, under _engine/ in a plugin.
    homes = [HERE / home / ENGINE_DIR / GIT_MODULE for home in ENGINE_HOMES]
    script = next((home for home in homes if home.is_file()), homes[0])
    return _load_by_path(
        "harness_gitcall",
        script,
        "so git was not asked which harness runtime files it tracks; the "
        "scaffolded files stay.",
    )


def _load_by_path(name: str, script: Path, undone: str) -> ModuleType:
    module = load_module(name, script)
    if module is None:
        raise InitError(
            FAILURE_EXIT,
            f"init: {script} could not be loaded, {undone} Restore the file "
            "by reinstalling the plugin or updating the clone of the "
            "reference, then run init again.",
        )
    return module


def maven_note(plan: Plan) -> str:
    """Say that a Maven project got the Gradle bindings; empty for any other build."""
    target = plan.target
    if not (target / "pom.xml").is_file() or any(
        (target / name).is_file() for name in ("build.gradle", "build.gradle.kts")
    ):
        return ""
    return (
        "\nnote: scripts/stack.sh names Gradle commands and this project "
        "builds with Maven. Every check fails until the functions in that "
        "file run the project's own commands."
    )


def main(argv: list[str]) -> int:
    """Scaffold the target from the command line and return the exit code."""
    try:
        plan = resolve_plan(parse_request(argv))
        tally = scaffold(plan)
    except InitError as exc:
        if exc.verbatim:
            sys.stderr.write(exc.message)
        else:
            report(exc.message)
        return exc.code
    except write_guard.WriteOutsideScopeError as exc:
        # A link in the project leads a skeleton's path out of it.
        report(
            f"init: stopped, because a path of the scaffold leads out of the "
            f"project through a link ({shown(exc)}). Files scaffolded before "
            "it stay, and a second run keeps each as it is. Replace the link "
            "with a real folder or file, then run init again."
        )
        return FAILURE_EXIT
    except OSError as exc:
        # A refused write, as a sandbox gives for a protected settings file,
        # or any other file error of the scaffold.
        where = f" at {shown_path(exc.filename)}" if exc.filename else ""
        report(
            f"init: stopped{where}: {exc.strerror or exc}. Files scaffolded "
            "before it stay, and a second run keeps each as it is. Make the "
            "path writable, then run init again."
        )
        return FAILURE_EXIT
    try:
        tracked_note = tracked_runtime_note(plan)
    except InitError as exc:
        report(exc.message)
        return exc.code
    # A token init was asked to fill must not survive into a consumer's docs.
    if tally.leaks:
        for rel, token in tally.leaks:
            report(
                f"init: {rel} still holds the placeholder {{{{{token}}}}}, which "
                "init has no value for; the file stays as written. Replace the "
                "placeholder in that file by hand."
            )
        return FAILURE_EXIT
    print(
        f"init stack={plan.request.stack} channel={plan.channel} tools={plan.toml_array}: "
        f"{tally.created} created, {tally.skipped} pre-existing kept, "
        f"gitignore-block-appended={tally.appended}, "
        f"harness-table-injected={tally.harness_injected}{tracked_note} → {shown_path(plan.target)}"
        f"{maven_note(plan) if plan.request.stack == 'java-spring-boot' else ''}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
