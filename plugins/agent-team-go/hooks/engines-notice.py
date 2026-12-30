#!/usr/bin/env python3
"""Tell a starting session when its project's harness engines are missing or differ from the plugin's, or its rules file records an older harness.

A SessionStart notice of the plugin that fails open. A plugin update advances
the skills, agents and hooks in the tool's cache; the engines in the project
stay at their release until the install step runs again. The hook compares
the release date the plugin carries with the one stamped in the project's
rules file and names the step when it is due. A copy that is edited, removed
or replaced since the install also differs from the plugin's checksum list,
and so does a file added to the engine folder.
It speaks only in a project whose layout declares the marketplace channel.
The notice is one line of fixed text, with dates and a count rendered from
parsed values: no project text reaches it. Claude Code adds a SessionStart
hook's output to the session context. The hook writes nothing and starts no
program. It reads one environment variable, the
project directory Claude Code declares. Every malfunction prints nothing, so
a session is never held on an infrastructure error.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "engines-notice.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(1)

import datetime
import importlib
import json
import os
import re
import tomllib
from pathlib import Path
from types import ModuleType

# The plugin cache is read-only: an import never writes its bytecode there.
sys.dont_write_bytecode = True

ALLOW_EXIT = 0

# The plugin's files sit one level above its hooks directory. The location of
# this file decides, never a variable a project or a shell could set.
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
# The comparison module sits beside this hook, in the plugin's hooks folder.
PLUGIN_HOOK_FOLDER = "hooks"
COMPARISON_MODULE = "engine_copies"
PLUGIN_DATE_FILE = "VERSION-DATE"
PLUGIN_DATE_READ_LIMIT = 64
LAYOUT = "scripts/layout.toml"
# A project file is untrusted input: a larger layout is not parsed.
LAYOUT_READ_LIMIT = 1 << 20
MARKETPLACE_CHANNEL = "marketplace"
# The engine every install places; its absence is an install that never ran.
ENGINE_MARKER = "scripts/agent-team/doctor.py"
RULES_FILE = "AGENTS.md"
# The stamp is one whole line of the rules file, within the head the
# installers read.
RULES_FILE_READ_LIMIT = 65536
# The payload is a small JSON object; a larger stdin is not read to its end.
PAYLOAD_READ_LIMIT = 1 << 20

# The form the installers write and read (upgrade_floor.py), held to ASCII digits.
_STAMP_RE = re.compile(
    r"[ \t]*<!--[ \t]*harness:[ \t]*(\d{4}-\d{2}-\d{2})[ \t]*-->[ \t]*", re.ASCII
)
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)

# The namespace is registry.PLUGIN_NAMESPACE; the hook's test holds the two together.
MISSING_NOTICE = (
    "agent-team: this project declares the marketplace channel and has no "
    "harness engines. Run /agent-team:materialize to install them."
)
# The date a rules file records is the stamp committed in it; neither notice
# below claims the engines on this machine were inspected.
OLDER_NOTICE = (
    "agent-team: AGENTS.md in this project records a harness of {project}, "
    "the plugin is from {plugin}. Run /agent-team:materialize to bring the "
    "project up to date."
)
DIFFERS_NOTICE = (
    "agent-team: {count} file(s) in this project's harness engine folders "
    "differ from the plugin's: edited, removed, added, or left from an older "
    "install. Run /agent-team:materialize, which lists them before it "
    "replaces anything."
)
NO_STAMP_NOTICE = (
    "agent-team: AGENTS.md in this project records no harness release date, "
    "the plugin is from {plugin}. Run /agent-team:materialize to bring the "
    "project up to date."
)


def _is_absent(path: Path) -> bool:
    # Only a lookup that reached the missing name says so. A directory that
    # cannot be searched hides whether the file is there.
    try:
        path.stat()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return False


def _is_regular(path: Path) -> bool:
    # is_file re-raises a permission error before Python 3.14.
    try:
        return path.is_file()
    except OSError:
        return False


def _head(path: Path, limit: int) -> bytes | None:
    # Only a regular file is opened: a pipe or a device would hold the session.
    if not _is_regular(path):
        return None
    try:
        with path.open("rb") as handle:
            return handle.read(limit)
    except OSError:
        return None


def _lines(raw: bytes) -> list[str]:
    return raw.decode("utf-8-sig", errors="replace").splitlines()


def _date(text: str) -> datetime.date | None:
    if _DATE_RE.fullmatch(text) is None:
        return None
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def declares_marketplace(project: Path) -> bool:
    """Report whether the project's layout declares the marketplace channel."""
    raw = _head(project / LAYOUT, LAYOUT_READ_LIMIT + 1)
    if raw is None or len(raw) > LAYOUT_READ_LIMIT:
        return False
    try:
        layout = tomllib.loads(raw.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        return False
    harness = layout.get("harness")
    return isinstance(harness, dict) and harness.get("channel") == MARKETPLACE_CHANNEL


def plugin_date(plugin_root: Path) -> datetime.date | None:
    """Return the release date the plugin carries, or None when its file holds no date."""
    raw = _head(plugin_root / PLUGIN_DATE_FILE, PLUGIN_DATE_READ_LIMIT)
    if raw is None:
        return None
    return _date(next(iter(_lines(raw)), ""))


def stamped_date(rules_head: bytes) -> datetime.date | None:
    """Return the release date the first stamp line of a rules file records, or None."""
    for line in _lines(rules_head):
        match = _STAMP_RE.fullmatch(line)
        if match is not None:
            return _date(match.group(1))
    return None


def project_dir(payload_text: str) -> Path:
    """Return the project directory from the environment, the payload, or the working directory."""
    declared = os.environ.get("CLAUDE_PROJECT_DIR", "")
    if declared:
        return Path(declared)
    try:
        payload = json.loads(payload_text)
    except (ValueError, RecursionError):
        payload = {}
    cwd = payload.get("cwd") if isinstance(payload, dict) else None
    return Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd()


def notice(payload_text: str, plugin_root: Path) -> str:
    """Return the notice for this session, or the empty string when no install step is due."""
    project = project_dir(payload_text)
    # A plugin's hook runs in every project on the machine; only a project
    # that declares the channel is this hook's business.
    if not declares_marketplace(project):
        return ""
    released = plugin_date(plugin_root)
    if released is None:
        return ""
    marker = project / ENGINE_MARKER
    if _is_absent(marker):
        return MISSING_NOTICE
    # Engines that cannot be examined are not engines known to be missing.
    if not _is_regular(marker):
        return ""
    # An older release differs from the plugin's list as a whole; the dates
    # say more than the count.
    return _stamp_notice(project, released) or _differs_notice(project, plugin_root)


def _differs_notice(project: Path, plugin_root: Path) -> str:
    # Every listed path counts: the install overwrites each one, so an
    # edited copy differs whatever the layout declares.
    try:
        count = len(_comparison(plugin_root).differing(plugin_root, project))
    except Exception:  # noqa: BLE001 — a comparison that cannot finish says nothing
        return ""
    return DIFFERS_NOTICE.format(count=count) if count else ""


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


def _stamp_notice(project: Path, released: datetime.date) -> str:
    # A rules file that cannot be read is not one known to carry no stamp.
    rules_head = _head(project / RULES_FILE, RULES_FILE_READ_LIMIT)
    if rules_head is None:
        return ""
    installed = stamped_date(rules_head)
    # Every date is rendered from a parsed value, never from the text read.
    if installed is None:
        return NO_STAMP_NOTICE.format(plugin=released.isoformat())
    if installed >= released:
        return ""
    return OLDER_NOTICE.format(
        project=installed.isoformat(), plugin=released.isoformat()
    )


def main() -> int:
    """Print the notice, if any, and always let the session start."""
    try:
        text = notice(sys.stdin.read(PAYLOAD_READ_LIMIT), PLUGIN_ROOT)
        if text:
            print(text)
        sys.stdout.flush()
    except Exception:  # noqa: BLE001 — a notice never holds a session on its own failure
        # A reader that closed the pipe leaves the notice in the buffer; a
        # normal exit would flush it again and fail outside every guard.
        os._exit(ALLOW_EXIT)
    return ALLOW_EXIT


if __name__ == "__main__":
    sys.exit(main())
