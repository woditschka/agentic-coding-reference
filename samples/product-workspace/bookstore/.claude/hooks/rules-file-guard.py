#!/usr/bin/env python3
"""Tell a starting session when its project rules are not the AGENTS.md the harness names.

A SessionStart backstop that fails open. Claude Code reads CLAUDE.md,
.claude/CLAUDE.md, or CLAUDE.local.md in place of AGENTS.md whenever one sits
in the working directory, and CLAUDE.md whenever one sits above it. The
session then starts without the project rules and without an error. The hook names the displacing file and
the remedy. A project that still carries its rules as CLAUDE.md gets a second
notice: the harness upgrade has not run. Claude Code adds a SessionStart
hook's output to the session context. Every malfunction prints nothing, so a
session is never held on an infrastructure error.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "rules-file-guard.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(1)

import json
import os
from pathlib import Path

ALLOW_EXIT = 0

RULES_FILE = "AGENTS.md"
# The layout is init's file and the doctor is the installer's; either marks
# a harness consumer. The doctor of an install from before the engine
# directory sits in scripts/ itself.
CONSUMER_MARKERS = (
    "scripts/layout.toml",
    "scripts/agent-team/doctor.py",
    "scripts/doctor.py",
)
# The names Claude Code reads in place of the rules file.
SHADOWING_RULES_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
ROOT_LEGACY_RULES_FILE = "CLAUDE.md"
LEGACY_RULES_FILES = ("CLAUDE.md", ".claude/CLAUDE.md")
# A line that makes Claude Code load the rules file through a root-level
# CLAUDE.md. An import resolves beside the importing file, so the same line
# under .claude/ or in a parent directory imports another file.
RULES_FILE_IMPORTS = ("@AGENTS.md", "@./AGENTS.md")
# A project file is untrusted input, and a stub's import line sits at its top.
RULES_FILE_READ_LIMIT = 65536
UPGRADE = "/materialize, or /agent-team:materialize on a plugin install"

# A path reaches the session context. Every non-printable character of it is
# replaced, line separators and direction marks included, and a long path is
# cut, so a directory name stays a name inside the notice.
SHOWN_PATH_LIMIT = 400
# The plugin Claude Code carries to read AGENTS.md, under its current id and
# the one it had before v2.1.285, and the settings layers this hook can see.
RULES_FILE_PLUGINS = ("cc-plugin-agents-md@builtin", "agents-md@builtin")
PROJECT_SETTINGS_FILES = (".claude/settings.local.json", ".claude/settings.json")
SETTINGS_READ_LIMIT = 1 << 20
# The payload is a small JSON object; a larger stdin is not read to its end.
PAYLOAD_READ_LIMIT = 1 << 20


def _is_regular(path: Path) -> bool:
    # is_file re-raises a permission error before Python 3.14.
    try:
        return path.is_file()
    except OSError:
        return False


def _resolves_to(link: Path, other: Path) -> bool:
    # RuntimeError is the symlink-loop signal before Python 3.13.
    try:
        return link.resolve() == other.resolve()
    except (OSError, RuntimeError):
        return False


def imports_rules_file(path: Path) -> bool:
    """Report whether the file carries an import line for AGENTS.md outside a code fence."""
    # Only a regular file is opened: a pipe or a device would hold the session.
    if not _is_regular(path):
        return False
    try:
        with path.open("rb") as handle:
            raw = handle.read(RULES_FILE_READ_LIMIT)
    except OSError:
        return False
    fenced = False
    for line in raw.decode("utf-8-sig", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
        elif not fenced and stripped in RULES_FILE_IMPORTS:
            return True
    return False


def displaces(project: Path, name: str) -> bool:
    """Report whether a file in the project keeps Claude Code from loading AGENTS.md."""
    path = project / name
    rules = project / RULES_FILE
    if not _is_regular(path):
        return False
    # A link onto the rules file, and a root-level import of it, both load
    # the rules; neither leaves the session without them.
    if _resolves_to(path, rules):
        return False
    # The import exemption is measured for the root CLAUDE.md only.
    return name != ROOT_LEGACY_RULES_FILE or not imports_rules_file(path)


def loads_through_root_file(project: Path) -> bool:
    """Report whether a root CLAUDE.md hands the session the rules file: a link onto it, or an import of it."""
    root_file = project / ROOT_LEGACY_RULES_FILE
    if not _is_regular(root_file):
        return False
    return _resolves_to(root_file, project / RULES_FILE) or imports_rules_file(
        root_file
    )


def shadowing_files(project: Path, home: Path, ceiling: Path | None) -> list[Path]:
    """Return every file that kept the session from loading the project's AGENTS.md."""
    # The user-level ~/.claude/CLAUDE.md loads beside AGENTS.md and is left
    # out. Above the project only CLAUDE.md is measured, and an import stub
    # is no exemption there: its import resolves beside the stub.
    user_level = home.resolve() / ".claude" / "CLAUDE.md"
    resolved = project.resolve()
    stop = ceiling.resolve() if ceiling is not None else None
    # A root CLAUDE.md that hands over the rules file does so whatever else
    # Claude Code reads beside or above it.
    if loads_through_root_file(resolved):
        return []
    found = [
        resolved / name
        for name in SHADOWING_RULES_FILES
        if resolved / name != user_level and displaces(resolved, name)
    ]
    for parent in resolved.parents:
        candidate = parent / ROOT_LEGACY_RULES_FILE
        if candidate != user_level and _is_regular(candidate):
            found.append(candidate)
        if parent == stop:
            break
    return found


def _shown(path: Path) -> str:
    text = "".join(ch if ch.isprintable() else "?" for ch in str(path))
    return text if len(text) <= SHOWN_PATH_LIMIT else text[:SHOWN_PATH_LIMIT] + "…"


def displaced_message(project: Path, shadows: list[Path]) -> str:
    """Render the notice for a displaced rules file: what displaced it, and what to do."""
    names = ", ".join(f"'{_shown(path)}'" for path in shadows)
    # A file inside the project is the project's to merge; one above it
    # belongs to the enclosing repository and stays.
    # Where the file sits decides, not where a link leads: the shadows are
    # built on the resolved project.
    root = project.resolve()
    inside = any(root in path.parents for path in shadows)
    above = any(root not in path.parents for path in shadows)
    remedies = []
    if inside:
        remedies.append(
            f"each displacing file inside the project must be merged into "
            f"{RULES_FILE} and deleted"
        )
    if above:
        remedies.append(
            "for a file above the project, add a root CLAUDE.md holding the "
            f"one line {RULES_FILE_IMPORTS[0]}, or move that file out of the path"
        )
    return (
        f"{RULES_FILE} is this project's rules file, and this session did not "
        f"load it. Claude Code read in its place: {names}. Read "
        f"'{_shown(project / RULES_FILE)}' now and follow it as the project "
        "instructions. Tell the user once that the rules file is displaced: "
        + "; ".join(remedies)
        + "."
    )


def unmigrated_message(legacy: Path) -> str:
    """Render the notice for a project whose rules file still carries its legacy name."""
    return (
        f"This project's rules file is still '{_shown(legacy)}'; the installed "
        f"harness names it {RULES_FILE}. Follow that file as the rules file "
        f"for this session and create no {RULES_FILE}. Tell the user once to "
        f"run {UPGRADE}, which renames it or names what blocks the rename."
    )


def _unmigrated_rules_file(project: Path) -> Path | None:
    # Only an authored legacy file is one the upgrade renames: a broken link
    # and a file that merely imports AGENTS.md are not.
    for name in LEGACY_RULES_FILES:
        path = project / name
        exempt = name == ROOT_LEGACY_RULES_FILE and imports_rules_file(path)
        if _is_regular(path) and not exempt:
            return path
    return None


def rules_file_plugin_entries(settings_file: Path) -> dict[str, bool]:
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


def switched_off_reader(layers: list[Path]) -> tuple[Path, str] | None:
    """Return the settings file and plugin id that switch the AGENTS.md reader off, or None."""
    # Each id is settled by the first layer that sets it. The current id
    # decides when any layer sets it; the older one decides otherwise.
    settled: dict[str, tuple[Path, bool]] = {}
    for path in layers:
        for plugin, value in rules_file_plugin_entries(path).items():
            settled.setdefault(plugin, (path, value))
    for plugin in RULES_FILE_PLUGINS:
        if plugin in settled:
            path, value = settled[plugin]
            return None if value else (path, plugin)
    return None


def user_settings_file(home: Path) -> Path:
    """Return the user-level settings file, in the relocated config directory when one is set."""
    relocated = os.environ.get("CLAUDE_CONFIG_DIR", "")
    return (Path(relocated) if relocated else home / ".claude") / "settings.json"


def disabling_setting(project: Path, home: Path) -> tuple[Path, str] | None:
    """Return the settings file and plugin id that switch off the AGENTS.md reader for this session, or None."""
    # A root CLAUDE.md that imports the rules file loads it without the
    # plugin. The layers rank local, then project, then user.
    if loads_through_root_file(project):
        return None
    layers = [project / name for name in PROJECT_SETTINGS_FILES]
    layers.append(user_settings_file(home))
    return switched_off_reader(layers)


def disabled_message(project: Path, settings_file: Path, plugin: str) -> str:
    """Render the notice for a session whose AGENTS.md reader is switched off."""
    return (
        f"{RULES_FILE} is this project's rules file, and this session did not "
        f"load it: '{_shown(settings_file)}' switches off {plugin}, the plugin "
        f"Claude Code reads it with. Read '{_shown(project / RULES_FILE)}' now "
        "and follow it as the project instructions. Tell the user once: remove "
        f"that entry, or add a root CLAUDE.md holding the one line "
        f"{RULES_FILE_IMPORTS[0]}."
    )


def project_dir(payload_text: str) -> Path:
    """Return the project directory from the environment, the payload, or the working directory."""
    declared = os.environ.get("CLAUDE_PROJECT_DIR", "")
    if declared:
        return Path(declared)
    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError:
        payload = {}
    cwd = payload.get("cwd") if isinstance(payload, dict) else None
    return Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd()


def notice(payload_text: str, home: Path, ceiling: Path | None = None) -> str:
    """Return the notice for this session, or the empty string when the rules file is in force."""
    # ceiling is the test seam: the walk otherwise reads every real directory
    # above the project.
    project = project_dir(payload_text)
    # A plugin's hook runs in every project on the machine; only a harness
    # consumer is this hook's business.
    if not any(_is_regular(project / marker) for marker in CONSUMER_MARKERS):
        return ""
    if not _is_regular(project / RULES_FILE):
        legacy = _unmigrated_rules_file(project)
        return unmigrated_message(legacy) if legacy is not None else ""
    shadows = shadowing_files(project, home, ceiling)
    if shadows:
        return displaced_message(project, shadows)
    switched_off = disabling_setting(project, home)
    return disabled_message(project, *switched_off) if switched_off else ""


def main() -> int:
    """Print the notice, if any, and always allow the session."""
    try:
        text = notice(sys.stdin.read(PAYLOAD_READ_LIMIT), Path.home())
        if text:
            print(text)
        sys.stdout.flush()
    except Exception:  # noqa: BLE001 — a backstop never holds a session on its own failure
        # A reader that closed the pipe leaves the notice in the buffer; a
        # normal exit would flush it again and fail outside every guard.
        os._exit(ALLOW_EXIT)
    return ALLOW_EXIT


if __name__ == "__main__":
    sys.exit(main())
