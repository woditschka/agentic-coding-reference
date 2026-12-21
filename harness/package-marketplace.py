#!/usr/bin/env python3
"""Render the harness runtime into a plugin marketplace: one plugin per stack and plugin tool.

    harness/package-marketplace.py [output-dir]   # default: .scratch/marketplace, which git ignores

The producer-side renderer, unlike materialize's byte-identical copy: it
reshapes the merged core and stack runtime into the plugin layout, bundles the
engine sliver the materialize skill copies into a project, and rebuilds the whole
generation on every run, so an unchanged source renders an identical tree.
Stdlib only.
"""

import hashlib
import json
import re
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
BUILT_MARKETPLACE = HERE.parent / ".scratch" / "marketplace"
sys.path.insert(0, str(HERE))
import scan_baseline  # noqa: E402
import write_guard  # noqa: E402
from registry import (  # noqa: E402
    ENGINE_SLIVER,
    FAILURE_EXIT,
    HOOK_DIRS,
    HOOK_HELPER_MODULE,
    PLUGIN_NAMESPACE,
    PLUGIN_TOOLS,
    STACKS,
    TOOLS,
    USAGE_EXIT,
    logical_abspath,
    read_stamp,
    runtime_files,
)

USAGE = "usage: package-marketplace.py [output-dir]"
MAX_ARGS = 2

STACK_LABELS = {
    "go": "Go",
    "java-spring-boot": "Java Spring Boot",
    "generic": "Generic",
}

# The marketplace entry name keys installs (`agent-team-spring-boot@agent-team`);
# "spring-boot" stays precise about the stack without the redundant "java".
PLUGIN_STACK_TOKENS = {"java-spring-boot": "spring-boot"}

MARKETPLACE_DESCRIPTION = (
    "Production agent configurations from the Agentic Coding Reference, as "
    "installable plugins for Claude Code."
)
AUTHOR = {"name": "Agentic Coding Reference"}
# The SPDX id of the repository's LICENSE file, which every plugin also carries:
# a plugin directory reads only the plugin's own folder, never the repo root.
LICENSE_ID = "MIT"
LICENSE_FILE = HERE.parent / "LICENSE"
HOOKS_README_LINE = "- **Hooks:** guards over the handoff ledger, the rules file, and agent messaging, a session-start notice when the project's engines are older or differ, and an approval given only while they match.\n"

# Every hook command must be exactly the project shape naming a shipped
# non-test script; validating before the prefix rewrite also rejects a
# skeleton already written in the plugin-root form, which would render a fine
# plugin while every copy-channel consumer's settings resolved nowhere.
HOOK_COMMAND_SHAPE = re.compile(
    r'^python3 "\$\{CLAUDE_PROJECT_DIR\}/\.claude/hooks/([^"/]+)"$'
)
PROJECT_HOOK_PREFIX = "${CLAUDE_PROJECT_DIR}/.claude/hooks/"
PLUGIN_HOOK_PREFIX = "${CLAUDE_PLUGIN_ROOT}/hooks/"
# A plugin hook runs isolated: no PYTHON* variable, no user site folder and no
# script folder on the import path, and no bytecode written into the cache.
PLUGIN_HOOK_INTERPRETER = "python3 -I -B"
PLUGIN_HOOK_SOURCE = HERE / "core" / HOOK_DIRS["claude"]
# The approval hook's timeout, in seconds. A hook Claude Code stops at its
# timeout prints nothing, so no approval follows; in a plugin the hook answers
# "ask" at its own deadline of 5 seconds (handoff-allow.py), so the person reads why.
PLUGIN_HOOK_TIMEOUTS = {"handoff-allow.py": 10}


class PluginHook(NamedTuple):
    """A hook a plugin alone carries: no project settings file registers it."""

    path: Path
    event: str


# Every other hook is the project install's own file under its own name: in a
# plugin, each one finds the plugin by where it sits.
PLUGIN_ONLY_HOOKS: tuple[PluginHook, ...] = (
    PluginHook(HERE / "marketplace/engines-notice.py", "SessionStart"),
)
# An agent body names an on-demand skill read by its backticked project path.
# In a plugin the skills sit in the tool's cache: Claude Code substitutes the
# variable when it loads the body.
SKILL_PATH_REWRITES: dict[str, tuple[tuple[str, str], ...]] = {
    "claude": (("`.agents/skills/", "`${CLAUDE_PLUGIN_ROOT}/skills/"),),
}
# The checksums of a plugin's engine files, read through hooks/engine_copies.py.
ENGINE_CHECKSUMS = "engine.sha256"
# The reasons for a security scanner's findings; each plugin gets the entries it holds.
SCAN_BASELINE = HERE / "marketplace/skillspector-baseline.toml"
BUNDLED_PRODUCER_MODULES = (
    "init.py",
    "registry.py",
    "upgrade_floor.py",
    "write_guard.py",
)


class PackageError(Exception):
    """A failure the packager reports on stderr and exits on."""


class Release(NamedTuple):
    """The harness version and its release date, as stamped in the tree."""

    version: str
    date: str


class Plugin(NamedTuple):
    """One rendered plugin's marketplace entry."""

    name: str
    description: str


def report(message: str) -> None:
    """Write one line to stderr."""
    print(message, file=sys.stderr)


def is_suite_path(rel: str) -> bool:
    """Say whether a runtime path belongs to a test suite: a file in a tests package, or a test_*.py module."""
    path = PurePosixPath(rel)
    return "tests" in path.parts[:-1] or (
        path.name.startswith("test_") and path.suffix == ".py"
    )


def copy_merged(
    stack: str,
    rel_src: str,
    dest: Path,
    leave_out: Callable[[str], bool] | None = None,
) -> None:
    """Copy a merged core-then-stack subtree into dest, the stack winning on overlap; leave_out names runtime paths to omit."""
    for layer in ("core", f"stacks/{stack}"):
        src = HERE / layer / rel_src
        if not src.is_dir():
            continue
        for rel in runtime_files(src):
            if leave_out is not None and leave_out(f"{rel_src}/{rel}"):
                continue
            target = dest / rel
            write_guard.mkdir(target.parent, parents=True, exist_ok=True)
            write_guard.copy(src / rel, target)


def copy_agents(stack: str, tool: str, dest: Path) -> None:
    """Copy a tool's agent files flat into dest, dropping any README-prefixed file."""
    src_rel, suffix = TOOLS[tool]["agents_dir"], TOOLS[tool]["suffix"]
    rewrites = SKILL_PATH_REWRITES.get(tool, ())
    # The drop is broader than the sanctioned doc stems on purpose: an
    # unlisted README fails the battery, but must never ship into a plugin's
    # agent discovery while the tree is red.
    write_guard.mkdir(dest, parents=True, exist_ok=True)
    for layer in ("core", f"stacks/{stack}"):
        src = HERE / layer / src_rel
        if not src.is_dir():
            continue
        for f in sorted(src.iterdir()):
            if (
                f.is_file()
                and f.name.endswith(suffix)
                and not f.name.startswith("README")
            ):
                if not rewrites:
                    write_guard.copy(f, dest / f.name)
                    continue
                # newline="" keeps the copy byte-faithful outside the rewrite.
                with f.open(encoding="utf-8", newline="") as src_file:
                    body = src_file.read()
                for old, new in rewrites:
                    body = body.replace(old, new)
                write_guard.write_text(dest / f.name, body, encoding="utf-8")


def plugin_name(stack: str, tool: str) -> str:
    """Return the marketplace entry name: the shared namespace, the stack token, and the tool unless Claude."""
    name = f"{PLUGIN_NAMESPACE}-{PLUGIN_STACK_TOKENS.get(stack, stack)}"
    return name if tool == "claude" else f"{name}-{tool}"


def render_plugin(stack: str, tool: str, out: Path, release: Release) -> Plugin:
    """Render one (stack, tool) plugin under out/plugins and return its marketplace entry."""
    if tool not in TOOLS or not TOOLS[tool]["plugin"]:
        raise PackageError(
            f"package-marketplace: tool '{tool}' is not a plugin "
            "target — add a registry.TOOLS row with plugin=True (or set it on the existing row)"
        )
    name = plugin_name(stack, tool)
    pdir = out / "plugins" / name
    write_guard.mkdir(pdir / ".claude-plugin", parents=True)
    copy_merged(stack, ".claude/skills", pdir / "skills")
    copy_agents(stack, tool, pdir / "agents")
    hooknote = _render_hooks(pdir) if tool == "claude" else ""
    _render_engine(stack, pdir)
    _render_setup_bundle(stack, pdir, release)
    _render_skill(pdir / "skills/init", "init-skill.md", {"{{STACK}}": stack})
    _render_skill(
        pdir / "skills/materialize", "materialize-skill.md", {"{{STACK}}": stack}
    )
    # One procedure on every channel: the plugin skill binds the same file
    # the root skill binds.
    write_guard.copy(
        HERE / "materialize-procedure.md", pdir / "skills/materialize/procedure.md"
    )
    _render_listing(stack, tool, pdir)
    _render_scan_baseline(pdir)
    description = (
        # A hard KeyError, never a fallback to the raw id as the marketplace label.
        f"{STACK_LABELS[stack]} agent harness for "
        f"{TOOLS[tool]['label']} — pipeline agents, "
        f"skills{hooknote}, plus the materialize skill that installs the engines."
    )
    # plugin.json `name` is the component namespace (the /agent-team: prefix),
    # distinct from the entry name that keys enabledPlugins; a consumer
    # enables one plugin per project, so the shared prefix never collides.
    plugin_json = {
        "name": PLUGIN_NAMESPACE,
        "description": description,
        "version": release.version,
        "author": AUTHOR,
        "license": LICENSE_ID,
    }
    _write_json(pdir / ".claude-plugin/plugin.json", plugin_json)
    return Plugin(name, description)


def _render_hooks(plugin_dir: Path) -> str:
    # The hooks are Claude-specific. Their test_* siblings stay in the source:
    # a plugin carries no test suite. An empty glob is a renamed or gutted
    # hooks dir: fail loud, never a plugin whose hooks.json points at nothing.
    hook_files = sorted(
        f for f in PLUGIN_HOOK_SOURCE.glob("*.py") if not is_suite_path(f.name)
    )
    if not hook_files:
        raise PackageError(
            "package-marketplace: no hooks under "
            f"{PLUGIN_HOOK_SOURCE} — dir renamed or gutted"
        )
    plugin_only = [hook.path for hook in PLUGIN_ONLY_HOOKS]
    for path in plugin_only:
        if not path.is_file():
            raise PackageError(
                f"package-marketplace: no plugin hook at {path} — "
                "file renamed or removed"
            )
        # Both land in one directory: a shared name would let the later copy
        # replace a core hook without a word.
        if path.name in {f.name for f in hook_files}:
            raise PackageError(
                f"package-marketplace: plugin hook {path.name} shares "
                f"its name with a hook under {PLUGIN_HOOK_SOURCE} — rename one"
            )
    hooks = plugin_dir / "hooks"
    write_guard.mkdir(hooks)
    for f in [*hook_files, *plugin_only]:
        write_guard.copy(f, hooks / f.name)
    # One hook roster, two delivery forms: the project settings.json and the
    # plugin hooks.json differ in the command form, the approval hook's
    # timeout, and the plugin's own hooks.
    skeleton = json.loads(
        (HERE / "init/core/.claude/settings.json").read_text(encoding="utf-8")
    )
    # The plugin's own hooks join the roster in the project form, after the
    # skeleton's entries, so one check and one rewrite cover their commands too.
    for hook in PLUGIN_ONLY_HOOKS:
        command = f'python3 "{PROJECT_HOOK_PREFIX}{hook.path.name}"'
        entry = {"hooks": [{"type": "command", "command": command}]}
        skeleton["hooks"].setdefault(hook.event, []).append(entry)
    # The comparison module ships beside the hooks and is never registered.
    runnable = {f.name for f in hook_files if f.name != HOOK_HELPER_MODULE}
    runnable |= {path.name for path in plugin_only}
    _check_hook_commands(skeleton["hooks"], runnable)
    _set_timeouts(skeleton["hooks"])
    _to_plugin_commands(skeleton["hooks"])
    rendered = json.dumps({"hooks": skeleton["hooks"]}, indent=2) + "\n"
    write_guard.write_text(hooks / "hooks.json", rendered, encoding="utf-8")
    return ", hooks"


def _set_timeouts(
    hooks: dict[str, list[dict[str, list[dict[str, object]]]]],
) -> None:
    """Give each hook named in PLUGIN_HOOK_TIMEOUTS its timeout; refuse one that no entry registers."""
    found = set()
    for entries in hooks.values():
        for entry in entries:
            for hook in entry["hooks"]:
                match = HOOK_COMMAND_SHAPE.match(str(hook["command"]))
                if match is not None and match.group(1) in PLUGIN_HOOK_TIMEOUTS:
                    hook["timeout"] = PLUGIN_HOOK_TIMEOUTS[match.group(1)]
                    found.add(match.group(1))
    missing = sorted(set(PLUGIN_HOOK_TIMEOUTS) - found)
    if missing:
        raise PackageError(
            f"package-marketplace: no registration of {', '.join(missing)} to "
            "give a timeout in harness/init/core/.claude/settings.json — update "
            "PLUGIN_HOOK_TIMEOUTS"
        )


def _to_plugin_commands(
    hooks: dict[str, list[dict[str, list[dict[str, object]]]]],
) -> None:
    """Rewrite every checked hook command in place into its plugin form."""
    for entries in hooks.values():
        for entry in entries:
            for hook in entry["hooks"]:
                hook["command"] = _plugin_command(str(hook["command"]))


def _plugin_command(command: str) -> str:
    """Return the plugin form of a checked project hook command: the plugin root, run isolated."""
    match = HOOK_COMMAND_SHAPE.match(command)
    if match is None:
        raise PackageError(f"package-marketplace: unchecked hook command {command!r}")
    return f'{PLUGIN_HOOK_INTERPRETER} "{PLUGIN_HOOK_PREFIX}{match.group(1)}"'


def _check_hook_commands(
    hooks: dict[str, list[dict[str, object]]], runnable: set[str]
) -> None:
    for entries in hooks.values():
        for entry in entries:
            hook_list = entry.get("hooks", [])
            if not isinstance(hook_list, list):
                raise PackageError(
                    f"package-marketplace: hook entry carries a non-list hooks value {hook_list!r} — "
                    "fix harness/init/core/.claude/settings.json"
                )
            for hook in hook_list:
                command = str(hook.get("command", ""))
                match = HOOK_COMMAND_SHAPE.match(command)
                if not match or match.group(1) not in runnable:
                    raise PackageError(
                        "package-marketplace: hook command is not "
                        'python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/'
                        f'<shipped non-test script>": {command!r} — fix '
                        "harness/init/core/.claude/settings.json"
                    )


def _sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _not_in_the_sliver(rel: str) -> bool:
    # The hook scripts run from the plugin root, never from the project.
    return rel.startswith(tuple(HOOK_DIRS.values())) or is_suite_path(rel)


def _render_engine(stack: str, plugin_dir: Path) -> None:
    # The plugin cache is read-only and the skills call engines by
    # project-relative path, so a consumer installs the sliver into the
    # project once through the materialize skill.
    engine = plugin_dir / "_engine"
    # A plugin carries no test suite: the suites stay in the source, where
    # the battery runs them. The install checks the copy by checksum instead.
    for sliver in ENGINE_SLIVER:
        copy_merged(stack, sliver, engine / sliver, _not_in_the_sliver)
    lines = [
        f"{_sha256(path)}  {path.relative_to(engine).as_posix()}\n"
        for path in sorted(p for p in engine.rglob("*") if p.is_file())
    ]
    write_guard.write_text(
        plugin_dir / ENGINE_CHECKSUMS, "".join(lines), encoding="utf-8"
    )
    write_guard.copy(
        HERE / "init/core/gitignore-runtime.txt", engine / ".gitignore-block"
    )


def _render_setup_bundle(stack: str, plugin_dir: Path, release: Release) -> None:
    # Everything setup.sh and a plugin upgrade need beside it, cache-side: the
    # managed chapters and their writer, the gitignore refresh, the retired
    # paths and their pruner, the release date, the upgrade floor and its
    # check, and the scaffolder with this stack's skeletons. Nothing here is
    # copied wholesale into the project.
    write_guard.copy(HERE / "marketplace/setup.sh", plugin_dir / "setup.sh")
    rules_file = plugin_dir / "rules-file"
    write_guard.mkdir(rules_file)
    write_guard.copy(
        HERE / "rules-file/managed-chapters.md", rules_file / "managed-chapters.md"
    )
    write_guard.copy(
        HERE / "rules-file/refresh-chapters.py", rules_file / "refresh-chapters.py"
    )
    write_guard.copy(
        HERE / "rules-file/migrate-rules-file.py",
        rules_file / "migrate-rules-file.py",
    )
    write_guard.copy(HERE / "refresh-gitignore.py", plugin_dir / "refresh-gitignore.py")
    write_guard.copy(HERE / "retired-paths.txt", plugin_dir / "retired-paths.txt")
    write_guard.copy(HERE / "UPGRADE-FLOOR", plugin_dir / "UPGRADE-FLOOR")
    write_guard.copy(
        HERE / "marketplace/prune-retired.py", plugin_dir / "prune-retired.py"
    )
    write_guard.copy(
        HERE / "marketplace/verify-install.py", plugin_dir / "verify-install.py"
    )
    write_guard.write_text(
        plugin_dir / "VERSION-DATE", release.date + "\n", encoding="utf-8"
    )
    for mod in BUNDLED_PRODUCER_MODULES:
        write_guard.copy(HERE / mod, plugin_dir / mod)
    for layer in ("core", f"stacks/{stack}"):
        src = HERE / "init" / layer
        for rel in runtime_files(src):
            target = plugin_dir / "init" / layer / rel
            write_guard.mkdir(target.parent, parents=True, exist_ok=True)
            write_guard.copy(src / rel, target)
    write_guard.write_text(
        plugin_dir / "VERSION", release.version + "\n", encoding="utf-8"
    )


def _scan_baseline_rules() -> list[scan_baseline.Rule]:
    try:
        return scan_baseline.read_rules(SCAN_BASELINE)
    except scan_baseline.BaselineError as error:
        raise PackageError(f"package-marketplace: {error}") from error


def _plugin_rules(plugin_dir: Path) -> list[scan_baseline.Rule]:
    """Return the entries whose file and text one plugin holds."""
    files = {
        path.relative_to(plugin_dir).as_posix(): path
        for path in plugin_dir.rglob("*")
        if path.is_file()
    }
    return [
        rule for rule in _scan_baseline_rules() if scan_baseline.files_of(rule, files)
    ]


def _render_scan_baseline(plugin_dir: Path) -> None:
    """Write the reasons for the scanner findings this plugin holds, in the scanner's form."""
    header = (
        "Reasons for the findings a SkillSpector scan of this plugin reports.",
        "Applied only on request: skillspector scan <this directory> --use-shipped-baseline",
        "SECURITY.md explains each group.",
        "",
        "An entry names a rule, a file or folder, and a pattern for the text the",
        'scanner matched. In a pattern, "*" stands for any run of characters and',
        '"?" for one. The hook file has one entry for all its hooks.',
    )
    write_guard.write_text(
        plugin_dir / scan_baseline.FILE_NAME,
        scan_baseline.render(header, _plugin_rules(plugin_dir)),
        encoding="utf-8",
    )


def _render_branch_scan_baseline(out: Path, plugin_dirs: Sequence[Path]) -> None:
    """Write the reasons of every plugin for a scan of the whole marketplace branch."""
    # The scanner reads the baseline at the root of what it scans, so a scan
    # of the branch finds none of the plugins' own files. Each entry here is
    # a plugin's entry with the plugin's folder before its path.
    header = (
        "Reasons for the findings a SkillSpector scan of this branch reports.",
        "Applied only on request: skillspector scan <this directory> --use-shipped-baseline",
        "Each plugin's SECURITY.md explains each group, and each plugin carries",
        "the same entries for a scan of its own folder.",
        "",
        "An entry names a rule, a file or folder, and a pattern for the text the",
        'scanner matched. In a pattern, "*" stands for any run of characters and',
        '"?" for one. A hook file has one entry for all its hooks.',
    )
    rules = [
        {**rule, "path": f"plugins/{plugin_dir.name}/{rule['path']}"}
        for plugin_dir in plugin_dirs
        for rule in _plugin_rules(plugin_dir)
    ]
    write_guard.write_text(
        out / scan_baseline.FILE_NAME,
        scan_baseline.render(header, rules),
        encoding="utf-8",
    )


def _check_scan_baseline_in_use(plugin_dirs: Sequence[Path]) -> None:
    """Refuse an entry no plugin holds: its file moved, or its text was edited."""
    held = [_plugin_rules(plugin_dir) for plugin_dir in plugin_dirs]
    for rule in _scan_baseline_rules():
        if not any(rule in rules for rules in held):
            raise PackageError(
                f"package-marketplace: {SCAN_BASELINE.name}: no plugin holds the text of "
                f"the {rule['id']} entry for {rule['path']} ({rule['message']}); "
                "update or remove the entry, with the table in plugin-security.md"
            )


def _render_skill(skill_dir: Path, template: str, replacements: dict[str, str]) -> None:
    # The plugin-only skills are the one place the namespace is baked in:
    # they are the user-typed entry points. Skill and agent bodies stay
    # channel-neutral.
    text = (HERE / "marketplace" / template).read_text(encoding="utf-8")
    text = text.replace("{{PLUGIN_NAMESPACE}}", PLUGIN_NAMESPACE)
    for token, value in replacements.items():
        text = text.replace(token, value)
    write_guard.mkdir(skill_dir, parents=True, exist_ok=True)
    write_guard.write_text(skill_dir / "SKILL.md", text, encoding="utf-8")


def _render_listing(stack: str, tool: str, plugin_dir: Path) -> None:
    # What a reader of the plugin folder alone needs: what it is, how to set it
    # up, what setup writes, and the license. A plugin directory lists a plugin
    # from its folder, so neither may live only at the repository root.
    text = (HERE / "marketplace/plugin-readme.md").read_text(encoding="utf-8")
    replacements = {
        "{{PLUGIN_NAMESPACE}}": PLUGIN_NAMESPACE,
        "{{PLUGIN_ENTRY}}": plugin_name(stack, tool),
        "{{STACK_LABEL}}": STACK_LABELS[stack],
        "{{TOOL_LABEL}}": TOOLS[tool]["label"],
        "{{HOOKS_LINE}}": HOOKS_README_LINE if tool == "claude" else "",
    }
    for token, value in replacements.items():
        text = text.replace(token, value)
    write_guard.write_text(plugin_dir / "README.md", text, encoding="utf-8")
    # What a scanner reports on the plugin and why, beside the README.
    write_guard.copy(
        HERE / "marketplace/plugin-security.md", plugin_dir / "SECURITY.md"
    )
    write_guard.copy(LICENSE_FILE, plugin_dir / "LICENSE")


def _write_json(path: Path, payload: Mapping[str, object]) -> None:
    write_guard.write_text(
        path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def package(out: Path) -> int:
    """Rebuild the marketplace under out and return the exit code."""
    release = Release(
        read_stamp(HERE / "VERSION", "package-marketplace"),
        read_stamp(HERE / "VERSION-DATE", "package-marketplace"),
    )
    with write_guard.write_scope(
        out / "plugins", out / ".claude-plugin", out / scan_baseline.FILE_NAME
    ):
        # The prior generation goes first, scoped paths only.
        write_guard.remove_tree(out / "plugins")
        write_guard.unlink(out / ".claude-plugin/marketplace.json", missing_ok=True)
        write_guard.mkdir(out / "plugins", parents=True)
        write_guard.mkdir(out / ".claude-plugin", exist_ok=True)
        plugins = [
            render_plugin(stack, tool, out, release)
            for stack in STACKS
            for tool in PLUGIN_TOOLS
        ]
        plugin_dirs = [out / "plugins" / plugin.name for plugin in plugins]
        _check_scan_baseline_in_use(plugin_dirs)
        _render_branch_scan_baseline(out, plugin_dirs)
        manifest = {
            # One name across the marketplace, its entries, and the skill prefix.
            "name": PLUGIN_NAMESPACE,
            "description": MARKETPLACE_DESCRIPTION,
            "owner": AUTHOR,
            "metadata": {"version": release.version},
            "plugins": [
                {
                    "name": plugin.name,
                    "source": f"./plugins/{plugin.name}",
                    "description": plugin.description,
                }
                for plugin in plugins
            ],
        }
        _write_json(out / ".claude-plugin/marketplace.json", manifest)
    print(
        f"packaged marketplace '{PLUGIN_NAMESPACE}' v{release.version}: {len(plugins)} plugin(s) "
        f"→ {out}/.claude-plugin/marketplace.json + {out}/plugins/"
    )
    return 0


def main(argv: list[str]) -> int:
    """Package the marketplace from the command line and return the exit code."""
    if len(argv) > MAX_ARGS:
        report(USAGE)
        return USAGE_EXIT
    if len(argv) == MAX_ARGS:
        out = logical_abspath(argv[1])
    else:
        out = BUILT_MARKETPLACE
        if out.is_symlink() or out.parent.is_symlink():
            # The build replaces what it finds, so it never follows a link.
            report(f"package-marketplace: {out} or its folder is a link; remove it")
            return FAILURE_EXIT
        with write_guard.write_scope(out):
            write_guard.mkdir(out, parents=True, exist_ok=True)
    if not out.is_dir():
        report(f"package-marketplace: no such output directory {argv[1]}")
        return FAILURE_EXIT
    try:
        return package(out)
    except PackageError as exc:
        report(str(exc))
        return FAILURE_EXIT


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
