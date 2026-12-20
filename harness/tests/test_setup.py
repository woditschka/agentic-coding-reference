#!/usr/bin/env python3
"""The marketplace install step as a project runs it: its command line, its preview, and what it does with files the plugin does not list."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT

PLUGIN = "agent-team-go"
RUN_TIMEOUT_S = 300
USAGE_EXIT = 2
FAILURE_EXIT = 1
UNLISTED = "scripts/agent-team/json.py"
NOTHING_REPLACED = "setup: nothing would be replaced, and nothing was written.\n"

_holder: list[tempfile.TemporaryDirectory[str]] = []


def setUpModule():
    holder = tempfile.TemporaryDirectory()
    _holder.append(holder)
    out = Path(holder.name)
    rendered = subprocess.run(
        [sys.executable, "-B", str(ROOT / "package-marketplace.py"), str(out)],
        capture_output=True,
        text=True,
        timeout=RUN_TIMEOUT_S,
        check=False,
    )
    if rendered.returncode != 0:
        raise RuntimeError(f"the marketplace did not render: {rendered.stderr}")


def tearDownModule():
    for holder in _holder:
        holder.cleanup()


def plugin_root() -> Path:
    return Path(_holder[0].name) / "plugins" / PLUGIN


class SetupCase(unittest.TestCase):
    """A Go project scaffolded by the plugin's own init, before its first install."""

    def setUp(self):
        holder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, holder)
        self.project = holder / "project"
        self.project.mkdir()
        (self.project / "go.mod").write_text("module example\n", encoding="utf-8")
        self.plant()
        self.env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("CLAUDE_", "PYTHON"))
        }
        self.must(
            sys.executable,
            "-B",
            plugin_root() / "init.py",
            "go",
            self.project,
            "widget",
            "a widget service",
            "",
            "claude",
            "marketplace",
        )

    def plant(self):
        """Write what the project holds before the plugin's init meets it."""

    def run_setup(self, *argv, env=None):
        return subprocess.run(
            ["bash", str(plugin_root() / "setup.sh"), *map(str, argv)],
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_S,
            check=False,
            cwd=self.project,
            env=env or self.env,
        )

    def must(self, *argv):
        done = subprocess.run(
            [str(a) for a in argv],
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_S,
            check=False,
            env=self.env,
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done


class CommandLine(SetupCase):
    def test_an_unknown_option_is_refused_with_the_usage(self):
        done = self.run_setup(self.project, "--bogus")
        self.assertEqual(done.returncode, USAGE_EXIT)
        self.assertIn("setup: --bogus is not an option of setup.sh", done.stderr)
        self.assertIn("usage: ", done.stderr)
        self.assertNotIn("cd:", done.stderr)
        self.assertFalse((self.project / "scripts" / "agent-team").exists())

    def test_a_preview_with_nothing_to_replace_says_so_in_one_line(self):
        done = self.run_setup(self.project, "--preview")
        self.assertEqual((done.returncode, done.stdout), (0, NOTHING_REPLACED))
        self.assertFalse((self.project / "scripts" / "agent-team").exists())

    def test_the_shell_python_path_reaches_no_script_of_the_install(self):
        shadow = self.project.parent / "shadow"
        shadow.mkdir()
        marker = self.project.parent / "loaded"
        for module in ("dataclasses", "tempfile", "tomllib", "hashlib"):
            (shadow / f"{module}.py").write_text(
                f"open({str(marker)!r}, 'w').close()\n", encoding="utf-8"
            )
        done = self.run_setup(self.project, env={**self.env, "PYTHONPATH": str(shadow)})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(marker.exists(), "a module on PYTHONPATH was loaded")


class UnlistedFiles(SetupCase):
    def setUp(self):
        super().setUp()
        self.assertEqual(self.run_setup(self.project).returncode, 0)
        self.extra = self.project / UNLISTED
        self.extra.write_text("x = 1\n", encoding="utf-8")
        cache = self.project / "scripts" / "agent-team" / "__pycache__"
        cache.mkdir()
        (cache / "handoff.cpython-311.pyc").write_bytes(b"\0")

    def test_the_preview_names_the_file_and_what_follows(self):
        done = self.run_setup(self.project, "--preview")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("1 file(s) or folder(s) in scripts/agent-team/", done.stdout)
        self.assertIn(UNLISTED, done.stdout)
        self.assertIn("the handoff command asks before it runs", done.stdout)
        self.assertNotIn("__pycache__", done.stdout)
        self.assertTrue(self.extra.exists())

    def test_the_preview_names_exactly_what_the_install_leaves(self):
        engines = self.project / "scripts" / "agent-team"
        self.extra.unlink()
        # Setup removes a regular test_*.py file, a tests folder and a
        # bytecode folder; a link, a folder or a plain file under those names
        # stays, and so does a Finder .DS_Store, which no check counts.
        (engines / "test_plain.py").write_text("x\n", encoding="utf-8")
        (engines / "test_link.py").symlink_to(engines / "handoff.py")
        (engines / "test_dir.py").mkdir()
        (engines / "test_dir.py" / "inner.py").write_text("x\n", encoding="utf-8")
        (engines / "tests").write_text("x\n", encoding="utf-8")
        (engines / "handoff" / "__pycache__").write_text("x\n", encoding="utf-8")
        (engines / ".DS_Store").write_bytes(b"\0")
        previewed = self.run_setup(self.project, "--preview")
        self.assertEqual(previewed.returncode, 0, previewed.stderr)
        installed = self.run_setup(self.project)
        self.assertEqual(installed.returncode, FAILURE_EXIT, installed.stdout)
        notice = "file(s) or folder(s) in scripts/agent-team/"
        (named,) = [
            line.removeprefix("setup: ")
            for line in previewed.stdout.splitlines()
            if notice in line
        ]
        (left,) = [
            line.removeprefix("verify: ")
            for line in installed.stderr.splitlines()
            if notice in line
        ]
        self.assertEqual(named, left)
        self.assertIn("4 file(s)", named)
        self.assertFalse((engines / "test_plain.py").exists())

    def test_the_install_keeps_the_file_names_it_and_starts_no_engine(self):
        done = self.run_setup(self.project)
        self.assertEqual(done.returncode, FAILURE_EXIT, done.stdout)
        self.assertIn(UNLISTED, done.stderr)
        self.assertIn("the handoff command asks before it runs", done.stderr)
        self.assertTrue(self.extra.exists())
        self.assertFalse((self.project / "scripts/agent-team/__pycache__").exists())


class FirstContact(SetupCase):
    """A Go project with a rules file of its own, which the plugin has not scaffolded."""

    def setUp(self):
        holder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, holder)
        self.project = holder / "project"
        self.project.mkdir()
        (self.project / "go.mod").write_text("module example\n", encoding="utf-8")
        (self.project / "AGENTS.md").write_text(
            "# Widget\n\n## Memory\n\nOur own memory rules.\n", encoding="utf-8"
        )
        self.env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("CLAUDE_", "PYTHON"))
        }

    def test_a_chapter_the_project_wrote_under_a_managed_heading_is_kept(self):
        done = self.run_setup()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        rules = (self.project / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("## Memory (project)\n\nOur own memory rules.", rules)
        self.assertIn("kept: ## Memory (project)", done.stdout)


class LegacyRulesFile(SetupCase):
    """A Go project whose rules are in a CLAUDE.md of its own, scaffolded by the plugin's init."""

    def plant(self):
        (self.project / "CLAUDE.md").write_text(
            "# Widget\n\n## Writing Standards\n\nHouse rule: tabs only.\n",
            encoding="utf-8",
        )

    def test_a_chapter_the_folded_file_holds_under_a_managed_heading_is_kept(self):
        done = self.run_setup()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        rules = (self.project / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("## Writing Standards (project)\n\nHouse rule: tabs only.", rules)
        self.assertIn("kept: ## Writing Standards (project)", done.stdout)


if __name__ == "__main__":
    unittest.main()
