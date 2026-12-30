#!/usr/bin/env python3
"""Ensure the harness-owned keys of a consumer's .claude/settings.json.

    refresh-settings.py <target-settings.json> <template-settings.json> <target-root>

The marker-free analogue of the chapter refresh for settings: ownership is
the shipped template, and the operation is ensure-present only. Every env key
the template declares, every permission rule it declares, and every hook
matcher whose script the install delivered are added when absent; a project
value, a project rule, a project matcher, and the rest of the file are never
rewritten or removed. Stdlib only.
"""

import codecs
import json
import re
import sys
from pathlib import Path
from typing import Any

USAGE = "usage: refresh-settings.py <target-settings.json> <template-settings.json> <target-root>"
ARGS = 4
USAGE_EXIT = 2
FAILURE_EXIT = 1
# .sh is parsed too, so a legacy matcher forms a recognized pair and a re-run
# stays idempotent on it; the stale entry lingers for a human to prune.
# A hook command names the project's own hook directory when the path stands
# alone, behind "./", or behind the tool's project variable. A path behind "~",
# "$HOME" or another directory (~/.claude/hooks/x.py, tools/.claude/hooks/x.py)
# is a hook of somebody else and is neither counted nor checked.
# The doctor carries the same rule (doctor.py, _AT_PROJECT_ROOT).
AT_PROJECT_ROOT = (
    r"(?:(?<=\$\{CLAUDE_PROJECT_DIR\}/)|(?<=\$CLAUDE_PROJECT_DIR/)"
    r'|(?<=\$\{CLAUDE_PROJECT_DIR\}"/)|(?<=\$CLAUDE_PROJECT_DIR"/)'
    r'|(?<=\$\{CLAUDE_PROJECT_DIR\}\\"/)|(?<=\$CLAUDE_PROJECT_DIR\\"/)'
    r"|(?<![\w~/.}$\\-])(?:\./)?)"
)
HOOK_RE = re.compile(AT_PROJECT_ROOT + r"\.claude/hooks/([A-Za-z0-9._-]+\.(?:py|sh))")
HOOK_PATH_RE = re.compile(AT_PROJECT_ROOT + r"(\.claude/hooks/[A-Za-z0-9._-]+\.py)")

Settings = dict[str, Any]


def hook_filename(command: object) -> str | None:
    """Return the hook script a matcher command names, or None."""
    m = HOOK_RE.search(command) if isinstance(command, str) else None
    return m.group(1) if m else None


def hook_path(command: object) -> str | None:
    """Return the project-relative path of the hook script a template command names, or None."""
    m = HOOK_PATH_RE.search(command) if isinstance(command, str) else None
    return m.group(1) if m else None


def registered_hooks(pre_entries: list[Any]) -> set[tuple[str, str]]:
    """Return every (matcher, hook script) pair the entries already register."""
    # Keyed by the pair: one script may guard two matchers, and basename-only
    # keying would silently drop the second entry.
    # An entry whose matcher is no string, or whose hooks are no list, is the
    # project's and registers nothing.
    pairs: set[tuple[str, str]] = set()
    for entry in pre_entries:
        if not isinstance(entry, dict):
            continue
        matcher, hooks = entry.get("matcher", ""), entry.get("hooks")
        if not isinstance(matcher, str) or not isinstance(hooks, list):
            continue
        for hook in hooks:
            if isinstance(hook, dict):
                name = hook_filename(hook.get("command", ""))
                if name:
                    pairs.add((matcher, name))
    return pairs


def _read_target(path: Path) -> Settings | None:
    # The target is the project's: every shape is tolerated, and a skip is a
    # message with a zero exit, never a traceback mid-materialize.
    try:
        target = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}
    except (ValueError, RecursionError):
        # A byte that is not UTF-8 raises a ValueError beside the parse error.
        print("settings: skipped (target settings.json is not valid UTF-8 JSON)")
        return None
    if not isinstance(target, dict):
        print("settings: skipped (target settings.json is not a JSON object)")
        return None
    return target


def _encoding(path: Path) -> str:
    # A byte-order mark an editor wrote stays the file's first bytes.
    try:
        marked = path.read_bytes().startswith(codecs.BOM_UTF8)
    except OSError:
        marked = False
    return "utf-8-sig" if marked else "utf-8"


def _ensure_env(target: Settings, template: Settings) -> list[str]:
    # A project value is never overwritten, and a project's non-object env is
    # left alone.
    env = target.get("env")
    if env is not None and not isinstance(env, dict):
        return []
    env = env if isinstance(env, dict) else {}
    changed: list[str] = []
    for key, value in template.get("env", {}).items():
        if key not in env:
            env[key] = value
            changed.append(f"env.{key}")
    if changed:
        target["env"] = env
    return changed


def _ensure_permissions(target: Settings, template: Settings) -> list[str]:
    # The template's rules ask before an edit of the engine directory. A rule the project already holds under deny is the
    # stricter form and stands for it; one it holds under allow is its stated
    # decision and stays unopposed. A project's non-object permissions, or a
    # non-list under a rule kind, is left alone.
    permissions = target.get("permissions")
    if permissions is not None and not isinstance(permissions, dict):
        return []
    permissions = permissions if isinstance(permissions, dict) else {}
    decided = [
        rule
        for kind in ("deny", "allow")
        if isinstance(permissions.get(kind), list)
        for rule in permissions[kind]
    ]
    changed: list[str] = []
    for kind, rules in template.get("permissions", {}).items():
        held = permissions.get(kind)
        if held is not None and not isinstance(held, list):
            continue
        held = held if isinstance(held, list) else []
        for rule in rules:
            if rule not in held and rule not in decided:
                held.append(rule)
                changed.append(f"permissions.{kind}:{rule}")
        if held:
            permissions[kind] = held
    if changed:
        target["permissions"] = permissions
    return changed


def _ensure_hooks(target: Settings, template: Settings, root: Path) -> list[str]:
    # Per event type the template declares; a matcher-less event keys its
    # pairs on the empty matcher. Registering only a script the target
    # carries makes this channel-correct: marketplace hooks ship in the plugin.
    template_hooks = template.get("hooks", {})
    hooks = target.get("hooks")
    if not isinstance(template_hooks, dict):
        return []
    if hooks is not None and not isinstance(hooks, dict):
        return []
    hooks = hooks if isinstance(hooks, dict) else {}
    changed: list[str] = []
    for event, template_entries in template_hooks.items():
        if not isinstance(template_entries, list) or not template_entries:
            continue
        entries = hooks.get(event)
        if entries is None:
            entries = []
        elif not isinstance(entries, list):
            continue
        added = _add_missing_matchers(entries, template_entries, event, root)
        if added:
            changed.extend(added)
            hooks[event] = entries
            target["hooks"] = hooks
    return changed


def _add_missing_matchers(
    entries: list[Any], template_entries: list[Any], event: str, root: Path
) -> list[str]:
    # Only the unregistered hooks of an entry are appended: the whole entry
    # would re-register a hook the target already carries under the same
    # matcher, and it would run twice.
    already = registered_hooks(entries)
    changed: list[str] = []
    for entry in template_entries:
        matcher = entry.get("matcher", "")
        missing = []
        for hook in entry.get("hooks", []):
            name = hook_filename(hook.get("command", ""))
            if not name or (matcher, name) in already:
                continue
            path = hook_path(hook.get("command", ""))
            if not path or not (root / path).is_file():
                continue
            missing.append(hook)
            already.add((matcher, name))
            changed.append(
                f"hook:{matcher}:{name}" if matcher else f"hook:{event}:{name}"
            )
        if missing:
            entries.append({**entry, "hooks": missing})
    return changed


def _stays_inside(path: Path, root: Path) -> bool:
    # A dangling or self-referential link is refused with the escaping ones.
    if path.is_symlink() and not path.exists():
        return False
    try:
        return path.resolve().is_relative_to(root)
    except (OSError, RuntimeError):
        return False


def _serialized(target: Settings) -> str:
    # A project's own text stays as it was written. An escaped lone surrogate
    # has no UTF-8 form, so a file that holds one keeps every escape.
    text = json.dumps(target, indent=2, ensure_ascii=False)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return json.dumps(target, indent=2)
    return text


def main(argv: list[str]) -> int:
    """Refresh the target settings from the command line and return the exit code."""
    if len(argv) != ARGS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    target_path, template_path, root = Path(argv[1]), Path(argv[2]), Path(argv[3])
    # The settings file is the project's, so a symlink on its path is
    # untrusted: one that leaves the project would carry the harness hooks
    # into another file, such as the user-level settings.
    if not _stays_inside(target_path, root.resolve()):
        print(
            "refresh-settings: the settings file is a broken symlink, or "
            "leads out of the project through one, so it was not changed. "
            "Replace it with a real file.",
            file=sys.stderr,
        )
        return FAILURE_EXIT
    # The template is harness-owned: a parse error there is a harness bug and raises.
    template = json.loads(template_path.read_text(encoding="utf-8"))
    target = _read_target(target_path)
    if target is None:
        return 0
    changed = (
        _ensure_env(target, template)
        + _ensure_permissions(target, template)
        + _ensure_hooks(target, template, root)
    )
    if changed:
        target_path.write_text(
            _serialized(target) + "\n", encoding=_encoding(target_path)
        )
    print("settings: " + (", ".join(changed) if changed else "no change"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
