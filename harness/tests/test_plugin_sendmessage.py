#!/usr/bin/env python3
"""The message guard in a plugin holds a message to "continue" when the session's project or the working directory lies in a harness project."""

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT, load

packager = load("package_marketplace", "package-marketplace.py")
guard = load("sendmessage_guard", "core/.claude/hooks/sendmessage-continue-only.py")
project = load("project", "core/scripts/agent-team/project.py")

_GUARD = "sendmessage-continue-only.py"
RUN_TIMEOUT_S = 60
DENY_EXIT = 2
LAYOUT = "scripts/layout.toml"
NEW_WORK = "also fix the login page"


class PluginSendMessageGuard(unittest.TestCase):
    """The hooks as the packager renders them into a plugin, beside a harness project and a plain repository."""

    def setUp(self):
        holder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, holder)
        self.holder = holder
        self.plugin = holder / "plugin"
        self.plugin.mkdir()
        with packager.write_guard.write_scope(self.plugin):
            packager._render_hooks(self.plugin)
        self.harness = holder / "harness-project"
        (self.harness / ".git").mkdir(parents=True)
        (self.harness / "scripts").mkdir()
        (self.harness / LAYOUT).write_text("", encoding="utf-8")
        (self.harness / "src" / "deep").mkdir(parents=True)
        self.plain = holder / "plain-project"
        (self.plain / ".git").mkdir(parents=True)
        self.project_dir = None

    def command(self):
        hooks = json.loads((self.plugin / "hooks/hooks.json").read_text("utf-8"))
        (command,) = [
            hook["command"]
            for entry in hooks["hooks"]["PreToolUse"]
            if entry.get("matcher") == "SendMessage"
            for hook in entry["hooks"]
        ]
        argv = shlex.split(command.replace("${CLAUDE_PLUGIN_ROOT}", str(self.plugin)))
        return [sys.executable if argv[0] == "python3" else argv[0], *argv[1:]]

    def send(self, message, cwd=None, payload=None, argv=None):
        if payload is None:
            payload = json.dumps(
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "SendMessage",
                    "tool_input": {"to": "agent-1", "message": message},
                    "cwd": str(cwd),
                }
            )
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        # The session's project folder, as Claude Code sets it; None leaves it unset.
        if self.project_dir is not None:
            env["CLAUDE_PROJECT_DIR"] = str(self.project_dir)
        return subprocess.run(
            argv or self.command(),
            input=payload,
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_S,
            check=False,
            env=env,
        )

    def test_the_plugin_registers_the_guard_itself(self):
        self.assertEqual(Path(self.command()[-1]).name, _GUARD)

    def test_outside_a_harness_project_any_message_passes_without_a_word(self):
        done = self.send(NEW_WORK, self.plain)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))

    def test_inside_a_harness_project_new_work_is_refused(self):
        done = self.send(NEW_WORK, self.harness / "src" / "deep")
        self.assertEqual(done.returncode, DENY_EXIT)
        self.assertIn("carries only the word 'continue'", done.stderr)

    def test_inside_a_harness_project_the_bare_continuation_passes(self):
        done = self.send("continue", self.harness)
        self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_a_layout_above_the_repository_is_another_project_s(self):
        (self.holder / "scripts").mkdir()
        (self.holder / LAYOUT).write_text("", encoding="utf-8")
        done = self.send(NEW_WORK, self.plain)
        self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_a_payload_without_a_working_directory_fails_closed(self):
        for payload in (
            "not json",
            "[]",
            json.dumps({"tool_input": {"message": "x"}}),
            json.dumps({"tool_input": {"message": "x"}, "cwd": 7}),
        ):
            with self.subTest(payload=payload):
                done = self.send(NEW_WORK, payload=payload)
                self.assertEqual(done.returncode, DENY_EXIT)
                self.assertIn(f"{_GUARD}:", done.stderr)

    def test_a_session_in_a_harness_project_refuses_new_work_from_any_folder(self):
        vendored = self.harness / "vendor" / "lib"
        (vendored / ".git").mkdir(parents=True)
        linked_worktree = self.harness / "worktree"
        linked_worktree.mkdir()
        (linked_worktree / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
        self.project_dir = self.harness
        for cwd in (
            vendored,
            linked_worktree,
            self.plain,
            Path(tempfile.gettempdir()),
            Path("/"),
        ):
            with self.subTest(cwd=cwd):
                done = self.send(NEW_WORK, cwd)
                self.assertEqual(done.returncode, DENY_EXIT)
                self.assertIn("carries only the word 'continue'", done.stderr)
                done = self.send("continue", cwd)
                self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_a_folder_in_a_harness_project_refuses_new_work_whatever_the_session(self):
        for project_dir in (self.plain, None):
            with self.subTest(project_dir=project_dir):
                self.project_dir = project_dir
                done = self.send(NEW_WORK, self.harness)
                self.assertEqual(done.returncode, DENY_EXIT)

    def test_neither_the_session_nor_the_folder_in_a_harness_project_passes(self):
        self.project_dir = self.plain
        done = self.send(NEW_WORK, self.plain)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))

    def test_a_payload_without_a_working_directory_fails_closed_in_any_session(self):
        payload = json.dumps({"tool_input": {"message": NEW_WORK}})
        for project_dir in (self.plain, self.harness, None):
            with self.subTest(project_dir=project_dir):
                self.project_dir = project_dir
                done = self.send(NEW_WORK, payload=payload)
                self.assertEqual(done.returncode, DENY_EXIT)

    def test_a_project_install_s_guard_refuses_outside_a_harness_project_too(self):
        hooks = self.plain / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(ROOT / "core" / ".claude" / "hooks" / _GUARD, hooks / _GUARD)
        (self.plain / ".claude" / "engine.sha256").write_text("", encoding="utf-8")
        done = self.send(
            NEW_WORK, self.plain, argv=[sys.executable, str(hooks / _GUARD)]
        )
        self.assertEqual(done.returncode, DENY_EXIT)


class ProjectRuleAgreement(unittest.TestCase):
    """The guard finds a project where the engines' own lookup does, and nowhere else."""

    def test_the_guard_and_the_engines_agree_on_each_place(self):
        with tempfile.TemporaryDirectory() as td:
            top = Path(td).resolve()
            repo = top / "repo"
            (repo / ".git").mkdir(parents=True)
            (repo / "nested" / "scripts").mkdir(parents=True)
            (repo / "nested" / LAYOUT).write_text("", encoding="utf-8")
            (repo / "nested" / "deep").mkdir()
            (repo / "other").mkdir()
            loose = top / "loose"
            (loose / "scripts").mkdir(parents=True)
            (loose / LAYOUT).write_text("", encoding="utf-8")
            (loose / "child").mkdir()
            (top / "scripts").mkdir()
            (top / LAYOUT).write_text("", encoding="utf-8")
            for place in (
                repo,
                repo / "nested",
                repo / "nested" / "deep",
                repo / "other",
                loose,
                loose / "child",
            ):
                with self.subTest(place=place.relative_to(top)):
                    try:
                        project.find_project_root(place)
                        found = True
                    except project.NoProjectError:
                        found = False
                    self.assertEqual(guard.in_harness_project(str(place)), found)


if __name__ == "__main__":
    unittest.main()
