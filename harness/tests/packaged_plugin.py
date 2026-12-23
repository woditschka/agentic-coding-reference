"""The hooks as the packager renders them into a plugin, for the suites that start one the way Claude Code does."""

import hashlib
import json
import shlex
import sys
from pathlib import Path

from _loader import load

packager = load("package_marketplace", "package-marketplace.py")

CHECKSUM_LIST = "engine.sha256"


def a_plugin_with_its_hooks(top: Path) -> Path:
    """Render the shipped hooks into a new plugin folder under top."""
    plugin = top / "plugin"
    plugin.mkdir()
    with packager.write_guard.write_scope(plugin):
        packager._render_hooks(plugin)
    return plugin


def checksum_line(text: str, name: str) -> str:
    """Return the line a plugin's checksum list holds for one engine file."""
    return f"{hashlib.sha256(text.encode()).hexdigest()}  {name}\n"


def registered_commands(plugin: Path, event: str, matcher: str | None = None) -> list:
    """List the commands a plugin registers for one hook event, as the arguments they start with."""
    hooks = json.loads((plugin / "hooks/hooks.json").read_text("utf-8"))["hooks"]
    return [
        _arguments(hook["command"], plugin)
        for entry in hooks[event]
        if matcher is None or entry.get("matcher") == matcher
        for hook in entry["hooks"]
    ]


def _arguments(command: str, plugin: Path) -> list[str]:
    argv = shlex.split(command.replace("${CLAUDE_PLUGIN_ROOT}", str(plugin)))
    return [sys.executable if argv[0] == "python3" else argv[0], *argv[1:]]
