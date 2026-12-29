#!/usr/bin/env python3
"""The Python floor: every script a project runs answers an older interpreter with one readable line."""

import ast
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from _loader import ROOT

ENGINES = ROOT / "core" / "scripts" / "agent-team"
HOOKS = ROOT / "core" / ".claude" / "hooks"
# The hook Codex CLI alone runs, from its own directory.
CODEX_HOOKS = (ROOT / "core" / ".codex" / "hooks" / "codex_agent_guard.py",)
# The hook Mistral Vibe alone runs, from its own directory.
VIBE_HOOKS = (ROOT / "core" / ".vibe" / "hooks" / "vibe_spawn_guard.py",)
# The hook a plugin alone carries; the plugin runs every other hook from HOOKS.
PLUGIN_HOOKS = (ROOT / "marketplace" / "engines-notice.py",)
FLOOR = (3, 11)
# The oldest grammar the check itself is written for: the entry file must
# parse there, or the interpreter fails before the check can answer.
OLDEST_PARSED = (3, 8)
OLDER_INTERPRETERS = ("python3.9", "python3.10", "/usr/bin/python3")
RUN_TIMEOUT_S = 30
ENGINE_EXIT = 2
HOOK_EXIT = 1
# A guard that fails closed owes the deny code: Claude Code lets a call
# through on any other non-zero exit.
FAIL_CLOSED_HOOKS = frozenset(
    {"sendmessage-continue-only.py", "codex_agent_guard.py", "vibe_spawn_guard.py"}
)
DENY_EXIT = 2
MESSAGE_RE = (
    r"^{name}: needs Python 3\.11 or later, found (\d+\.\d+\.\d+\S*) at (\S.*)\. "
    r"Install Python 3\.11 or later and put it first on the PATH\.\n$"
)


def entry_scripts() -> list[tuple[Path, int]]:
    """Return every script a project or its tool starts directly, with the exit code its check owes."""
    engines = [(path, ENGINE_EXIT) for path in sorted(ENGINES.glob("*.py"))]
    hooks = [
        (path, DENY_EXIT if path.name in FAIL_CLOSED_HOOKS else HOOK_EXIT)
        for path in sorted(HOOKS.glob("*.py"))
        if not path.name.startswith("test_")
    ]
    producers = [
        (ROOT / "init.py", ENGINE_EXIT),
        (ROOT / "materialize.py", ENGINE_EXIT),
    ]
    plugin_hooks = [
        (path, DENY_EXIT if path.name in FAIL_CLOSED_HOOKS else HOOK_EXIT)
        for path in (*PLUGIN_HOOKS, *CODEX_HOOKS, *VIBE_HOOKS)
    ]
    return engines + hooks + plugin_hooks + producers


def older_interpreter() -> str | None:
    """Return an interpreter below the floor on this machine, or None."""
    for name in OLDER_INTERPRETERS:
        path = shutil.which(name)
        if path is None:
            continue
        shown = subprocess.run(
            [path, "-c", "import sys; print(sys.version_info[0], sys.version_info[1])"],
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_S,
            check=False,
        )
        if shown.returncode != 0:
            continue
        major, minor = (int(part) for part in shown.stdout.split())
        if (major, minor) < FLOOR:
            return path
    return None


class Check(unittest.TestCase):
    def test_the_roster_covers_engines_hooks_and_the_install_scripts(self):
        names = {path.name for path, _ in entry_scripts()}
        self.assertLessEqual(
            {
                "handoff.py",
                "doctor.py",
                "handoff-allow.py",
                "engines-notice.py",
                "engine_copies.py",
                "codex_agent_guard.py",
                "vibe_spawn_guard.py",
                "materialize.py",
            },
            names,
        )

    def test_every_entry_script_checks_before_its_first_other_import(self):
        for path, code in entry_scripts():
            with self.subTest(script=path.name):
                body = ast.parse(path.read_text(encoding="utf-8")).body
                self.assertIsInstance(body[0], ast.Expr, "a docstring opens the file")
                self.assertEqual(ast.unparse(body[1]), "import sys")
                check = body[2]
                self.assertIsInstance(check, ast.If)
                self.assertEqual(ast.unparse(check.test), f"sys.version_info < {FLOOR}")
                self.assertEqual(
                    ast.unparse(check.body[-1]), f"raise SystemExit({code})"
                )
                self.assertIn(f'"{path.name}: needs Python', path.read_text("utf-8"))

    def test_a_guard_that_fails_closed_denies_on_an_older_interpreter(self):
        scripts = {path.name: (path, code) for path, code in entry_scripts()}
        for name in FAIL_CLOSED_HOOKS:
            with self.subTest(hook=name):
                path, code = scripts[name]
                self.assertEqual(code, DENY_EXIT)
                self.assertIn("fails closed", path.read_text("utf-8"))

    def test_every_entry_script_parses_on_an_older_interpreter(self):
        for path, _ in entry_scripts():
            with self.subTest(script=path.name):
                ast.parse(
                    path.read_text(encoding="utf-8"), feature_version=OLDEST_PARSED
                )

    def test_an_older_interpreter_gets_the_version_and_the_path_it_runs(self):
        older = older_interpreter()
        if older is None:
            self.skipTest("no interpreter below the floor on this machine")
        for path, code in entry_scripts():
            with self.subTest(script=path.name):
                result = subprocess.run(
                    [older, "-B", str(path)],
                    input="{}",
                    capture_output=True,
                    text=True,
                    timeout=RUN_TIMEOUT_S,
                    check=False,
                )
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertRegex(
                    result.stderr, MESSAGE_RE.format(name=re.escape(path.name))
                )
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
