#!/usr/bin/env python3
"""The approval hook in a plugin approves a handoff command only after its comparison finds the project's engines match the plugin's checksum list."""

import hashlib
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from _loader import ROOT, load
from folders import a_folder

packager = load("package_marketplace", "package-marketplace.py")
project = load("project", "core/scripts/agent-team/project.py")

_HOOKS = ROOT / "core" / ".claude" / "hooks"
_HOOK = "handoff-allow.py"
_COMPARISON = "engine_copies.py"
# The hooks that decide by where they sit, each with its own copy of the rule.
LOCATED_HOOKS = (_HOOK, "intake-stop-guard.py", "sendmessage-continue-only.py")
RUN_TIMEOUT_S = 30

HANDOFF = "scripts/agent-team/handoff.py"
LAYOUT = "scripts/layout.toml"
ENGINE = "print('handoff')\n"
APPROVED = "python3 scripts/agent-team/handoff.py view"
ALLOW = {
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "allow",
    }
}
ASK = {
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": (
            "agent-team: this command waits for approval because the project's "
            "harness engine folders differ from the plugin's or could not be "
            "checked; allowing it runs them as they are. Run "
            "/agent-team:materialize, which lists the differing files before it "
            "replaces anything."
        ),
    }
}
ASK_ELSEWHERE = {
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": (
            "agent-team: this command waits for approval because the folder it "
            "runs from holds no regular scripts/layout.toml, so the plugin "
            "compared no engines the command would run. Run it from the "
            "project's top folder, or allow it to run those engines unchecked."
        ),
    }
}


def load_hook(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plugin_layout(plugin, project):
    """Write a plugin's checksum list over a project holding a matching engine."""
    (plugin / "engine.sha256").write_text(
        f"{hashlib.sha256(ENGINE.encode()).hexdigest()}  {HANDOFF}\n",
        encoding="utf-8",
    )
    engine = project / HANDOFF
    engine.parent.mkdir(parents=True)
    engine.write_text(ENGINE, encoding="utf-8")
    (project / LAYOUT).write_text("", encoding="utf-8")
    return engine


class PackagedHooks:
    """The hooks as the packager renders them into a plugin, with the checksum list, beside a project with a matching engine."""

    def __init__(self, top: Path) -> None:
        self.holder = top
        self.plugin = top / "plugin"
        self.plugin.mkdir()
        with packager.write_guard.write_scope(self.plugin):
            packager._render_hooks(self.plugin)
        self.project = top / "project"
        self.engine = plugin_layout(self.plugin, self.project)

    def hooks_json(self):
        return json.loads((self.plugin / "hooks/hooks.json").read_text("utf-8"))

    def bash_commands(self):
        return [
            hook["command"]
            for entry in self.hooks_json()["hooks"]["PreToolUse"]
            if entry.get("matcher") == "Bash"
            for hook in entry["hooks"]
        ]

    def registered(self):
        (command,) = [c for c in self.bash_commands() if _HOOK in c]
        argv = shlex.split(command.replace("${CLAUDE_PLUGIN_ROOT}", str(self.plugin)))
        return [sys.executable if argv[0] == "python3" else argv[0], *argv[1:]]

    def run_hook(self, command=APPROVED, cwd=None, env_extra=None, argv=None):
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "cwd": str(cwd or self.project),
        }
        env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
        result = subprocess.run(
            argv or self.registered(),
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_S,
            check=False,
            env={**env, **(env_extra or {})},
        )
        if (result.returncode, result.stderr) != (0, ""):
            raise AssertionError(f"exit {result.returncode}: {result.stderr}")
        return json.loads(result.stdout) if result.stdout else None


def packaged_hooks(test: unittest.TestCase) -> PackagedHooks:
    return PackagedHooks(a_folder(test))


class Registration(unittest.TestCase):
    def setUp(self):
        self.world = packaged_hooks(self)

    def test_the_plugin_registers_the_project_install_s_approval_hook(self):
        names = [Path(shlex.split(c)[-1]).name for c in self.world.bash_commands()]
        self.assertIn(_HOOK, names)
        self.assertTrue((self.world.plugin / "hooks" / _COMPARISON).is_file())

    def test_the_plugin_registers_the_project_install_s_hook_files_by_name(self):
        skeleton = json.loads(
            (ROOT / "init/core/.claude/settings.json").read_text("utf-8")
        )

        def names(hooks):
            return {
                event: sorted(
                    Path(shlex.split(hook["command"])[-1]).name
                    for entry in entries
                    for hook in entry["hooks"]
                )
                for event, entries in hooks.items()
            }

        plugin = names(self.world.hooks_json()["hooks"])
        plugin["SessionStart"].remove("engines-notice.py")
        self.assertEqual(plugin, names(skeleton["hooks"]))

    def test_every_plugin_hook_starts_isolated_without_bytecode(self):
        commands = [
            hook["command"]
            for entries in self.world.hooks_json()["hooks"].values()
            for entry in entries
            for hook in entry["hooks"]
        ]
        self.assertTrue(commands)
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(shlex.split(command)[:3], ["python3", "-I", "-B"])

    def test_the_approval_hook_registration_carries_a_timeout(self):
        (timeout,) = [
            hook.get("timeout")
            for entry in self.world.hooks_json()["hooks"]["PreToolUse"]
            for hook in entry["hooks"]
            if _HOOK in hook["command"]
        ]
        self.assertIsInstance(timeout, int)
        self.assertGreater(timeout, 0)


class Approval(unittest.TestCase):
    def setUp(self):
        self.world = packaged_hooks(self)

    def test_matching_engines_are_approved(self):
        self.assertEqual(self.world.run_hook(), ALLOW)

    def test_an_edited_engine_asks_with_the_reason(self):
        self.world.engine.write_text("print('edited')\n", encoding="utf-8")
        self.assertEqual(self.world.run_hook(), ASK)

    def test_a_link_to_identical_bytes_asks(self):
        aside = self.world.holder / "aside.py"
        aside.write_text(ENGINE, encoding="utf-8")
        self.world.engine.unlink()
        self.world.engine.symlink_to(aside)
        self.assertEqual(self.world.run_hook(), ASK)

    def test_a_file_the_list_does_not_name_beside_the_engine_asks(self):
        # Python loads it in place of the standard module of that name.
        (self.world.engine.parent / "json.py").write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(self.world.run_hook(), ASK)

    def test_bytecode_beside_the_engine_asks(self):
        cache = self.world.engine.parent / "__pycache__"
        cache.mkdir()
        (cache / "handoff.cpython-311.pyc").write_bytes(b"\0")
        self.assertEqual(self.world.run_hook(), ASK)

    def test_a_schema_the_list_does_not_name_asks(self):
        # The handoff command reads every schema there as a record type.
        schemas = self.world.project / "schemas" / "scratch"
        schemas.mkdir(parents=True)
        (schemas / "mine.schema.json").write_text("{}\n", encoding="utf-8")
        self.assertEqual(self.world.run_hook(), ASK)

    def test_a_working_directory_without_the_engines_asks(self):
        subfolder = self.world.project / "src"
        subfolder.mkdir()
        self.assertEqual(self.world.run_hook(cwd=subfolder), ASK_ELSEWHERE)

    def test_an_edited_engine_declared_as_an_extension_still_asks(self):
        self.world.engine.write_text("print('extended')\n", encoding="utf-8")
        (self.world.project / "scripts" / "layout.toml").write_text(
            f'[harness]\nchannel = "marketplace"\nextensions = ["{HANDOFF}"]\n',
            encoding="utf-8",
        )
        self.assertEqual(self.world.run_hook(), ASK)

    def test_a_missing_or_unreadable_checksum_list_asks(self):
        listing = self.world.plugin / "engine.sha256"
        for text in (None, b"\xff\xfe not a list\n", b""):
            with self.subTest(text=text):
                if text is None:
                    listing.unlink(missing_ok=True)
                else:
                    listing.write_bytes(text)
                self.assertEqual(self.world.run_hook(), ASK)

    def test_a_missing_comparison_module_asks(self):
        (self.world.plugin / "hooks" / _COMPARISON).unlink()
        self.assertEqual(self.world.run_hook(), ASK)

    def test_a_command_the_matcher_leaves_alone_gets_no_answer(self):
        for command in (
            "ls -la",
            "python3 scripts/agent-team/handoff.py append human-decision",
        ):
            with self.subTest(command=command):
                self.assertIsNone(self.world.run_hook(command=command))

    def test_a_comparison_that_raises_or_ends_the_process_asks(self):
        for body in ("raise RuntimeError('x')\n", "raise SystemExit(0)\n"):
            with self.subTest(body=body):
                (self.world.plugin / "hooks" / _COMPARISON).write_text(
                    body, encoding="utf-8"
                )
                self.assertEqual(self.world.run_hook(), ASK)

    def test_a_python_path_variable_reaches_no_import(self):
        # Under -I the interpreter ignores PYTHONPATH: a module of a standard
        # name on that path never stands in for the standard one.
        planted = self.world.holder / "planted"
        planted.mkdir()
        for name in ("shlex.py", "engine_copies.py"):
            (planted / name).write_text("raise ImportError\n", encoding="utf-8")
        self.assertEqual(
            self.world.run_hook(env_extra={"PYTHONPATH": str(planted)}), ALLOW
        )

    def test_the_hook_writes_nothing_into_the_project_or_the_plugin(self):
        self.world.engine.write_text("print('edited')\n", encoding="utf-8")
        before = sorted(str(p) for p in self.world.holder.rglob("*"))
        self.assertEqual(self.world.run_hook(), ASK)
        self.assertEqual(self.world.run_hook(command="ls"), None)
        self.world.engine.write_text(ENGINE, encoding="utf-8")
        self.assertEqual(self.world.run_hook(), ALLOW)
        self.assertEqual(sorted(str(p) for p in self.world.holder.rglob("*")), before)


class ComparedFolder(unittest.TestCase):
    """The hook approves only where the folder it compared is the folder the engine enters."""

    SCHEMA = "schemas/scratch/build-pass.schema.json"
    SCHEMA_TEXT = '{"type": "object"}\n'

    def setUp(self):
        self.world = packaged_hooks(self)
        (self.world.project / ".git").mkdir()
        lines = []
        for rel, text in ((HANDOFF, ENGINE), (self.SCHEMA, self.SCHEMA_TEXT)):
            digest = hashlib.sha256(text.encode()).hexdigest()
            lines.append(f"{digest}  {rel}\n")
            for place in (self.world.project, self.world.project / "sub"):
                (place / rel).parent.mkdir(parents=True, exist_ok=True)
                (place / rel).write_text(text, encoding="utf-8")
        (self.world.plugin / "engine.sha256").write_text(
            "".join(lines), encoding="utf-8"
        )

    def test_a_subfolder_holding_its_own_engine_copies_asks(self):
        # The engine run from sub/ enters the project above it and reads the
        # schemas there, which the comparison of sub/ never saw.
        (self.world.project / self.SCHEMA).write_text('{"type": "array"}\n', "utf-8")
        (self.world.project / "schemas/scratch/extra.schema.json").write_text(
            "{}\n", "utf-8"
        )
        sub = self.world.project / "sub"
        self.assertEqual(project.find_project_root(sub), self.world.project)
        self.assertEqual(self.world.run_hook(cwd=sub), ASK_ELSEWHERE)

    def test_the_project_s_top_folder_with_matching_copies_is_approved(self):
        self.assertEqual(
            project.find_project_root(self.world.project), self.world.project
        )
        self.assertEqual(self.world.run_hook(), ALLOW)

    def test_a_layout_file_reached_through_a_link_asks(self):
        layout = self.world.project / LAYOUT
        aside = self.world.holder / "layout.toml"
        layout.rename(aside)
        layout.symlink_to(aside)
        self.assertEqual(self.world.run_hook(), ASK_ELSEWHERE)

    def test_a_folder_named_like_the_layout_file_asks(self):
        layout = self.world.project / LAYOUT
        layout.unlink()
        layout.mkdir()
        self.assertEqual(self.world.run_hook(), ASK_ELSEWHERE)


class ProjectPlacedList(unittest.TestCase):
    """A file named engine.sha256 the project places changes no hook's decision."""

    def setUp(self):
        self.world = packaged_hooks(self)

    def place_lists(self, text):
        for place in (self.world.project, self.world.project / ".claude"):
            place.mkdir(exist_ok=True)
            (place / "engine.sha256").write_text(text, encoding="utf-8")

    def test_a_plugin_hook_reads_the_plugin_s_list_alone(self):
        edited = "print('edited')\n"
        self.place_lists(f"{hashlib.sha256(edited.encode()).hexdigest()}  {HANDOFF}\n")
        self.assertEqual(self.world.run_hook(), ALLOW)
        self.world.engine.write_text(edited, encoding="utf-8")
        self.assertEqual(self.world.run_hook(), ASK)

    def test_a_project_install_s_hook_compares_nothing_beside_such_a_list(self):
        hooks = self.world.project / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(_HOOKS / _HOOK, hooks / _HOOK)
        shutil.copy(_HOOKS / _COMPARISON, hooks / _COMPARISON)
        argv = [sys.executable, str(hooks / _HOOK)]
        for text in ("", "0  scripts/agent-team/handoff.py\n"):
            with self.subTest(text=text):
                self.place_lists(text)
                self.assertEqual(self.world.run_hook(argv=argv), ALLOW)
                self.world.engine.write_text("print('edited')\n", encoding="utf-8")
                self.assertEqual(self.world.run_hook(argv=argv), ALLOW)
                self.world.engine.write_text(ENGINE, encoding="utf-8")


class Location(unittest.TestCase):
    """Each hook tells a plugin from a project install by where its file sits, by one rule."""

    def test_each_hook_finds_the_plugin_root_by_its_own_folder_alone(self):
        with tempfile.TemporaryDirectory() as td:
            top = Path(td).resolve()
            plugin = top / "agent-team-go" / "hooks"
            plugin.mkdir(parents=True)
            (top / "project" / ".claude").mkdir(parents=True)
            # A project that links its hooks folder to a plugin's stays a project.
            (top / "project" / ".claude" / "hooks").symlink_to(plugin)
            places = {
                top / "project" / ".claude" / "hooks" / "h.py": None,
                top / "project" / ".vibe" / "hooks" / "h.py": None,
                top / "project" / "tools" / "h.py": None,
                plugin / "h.py": plugin.parent,
            }
            for name in LOCATED_HOOKS:
                hook = load_hook(_HOOKS / name, name.replace("-", "_"))
                self.assertIsNone(hook.PLUGIN_ROOT, name)
                for place, expected in places.items():
                    with self.subTest(hook=name, place=place.relative_to(top)):
                        self.assertEqual(hook.plugin_root(str(place)), expected)


class Deadline(unittest.TestCase):
    """The rendered hook loaded in this process, so its deadline can be shortened."""

    SLOW_COMPARISON = (
        "import time\n"
        "def differing(plugin_root, project):\n"
        "    time.sleep(5)\n"
        "    return []\n"
    )

    def setUp(self):
        self.world = packaged_hooks(self)
        (self.world.plugin / "hooks" / _COMPARISON).write_text(
            self.SLOW_COMPARISON, encoding="utf-8"
        )
        self.module = load_hook(self.world.plugin / "hooks" / _HOOK, "hook_under_test")

    def test_a_comparison_that_outlasts_the_deadline_asks(self):
        self.assertEqual(self.module.PLUGIN_ROOT, self.world.plugin)
        self.module.COMPARISON_DEADLINE_S = 0.2
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": APPROVED},
            "cwd": str(self.world.project),
        }
        started = time.monotonic()
        decision = self.module.decide(json.dumps(payload))
        self.assertLess(time.monotonic() - started, 4)
        self.assertEqual(json.loads(decision), ASK)


if __name__ == "__main__":
    unittest.main()
