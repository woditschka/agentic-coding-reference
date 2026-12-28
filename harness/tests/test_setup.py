#!/usr/bin/env python3
"""The marketplace install step as a project runs it: its command line, its preview, and what it does with files the plugin does not list."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT
from folders import a_folder

PLUGIN = "agent-team-go"
RUN_TIMEOUT_S = 300
USAGE_EXIT = 2
FAILURE_EXIT = 1
UNLISTED = "scripts/agent-team/json.py"
NOTHING_REPLACED = "setup: nothing would be replaced, and nothing was written.\n"
LAYOUT = "scripts/layout.toml"
A_SHIPPED_PATH = "scripts/agent-team/handoff.py"
AN_OWN_TEST = "scripts/agent-team/mine/test_own.py"
A_FORMER_ROUTER = "scripts/handoff.py"
A_FORMER_ROUTER_TEXT = 'LEDGER = ".scratch/handoff.jsonl"\n'
A_FORMER_ENGINE = "scripts/accounting.py"
AN_OWN_CHAPTER = "# Widget\n\n## Memory\n\nOur own memory rules.\n"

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


class GoProject:
    """A Go project, and the plugin's two scripts run on it."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("CLAUDE_", "PYTHON"))
        }

    def scaffold(self):
        """Run the plugin's init, which writes the files a project owns."""
        about = ("widget", "a widget service", "", "claude", "marketplace")
        init = plugin_root() / "init.py"
        done = self._run(sys.executable, "-B", init, "go", self.path, *about)
        if done.returncode != 0:
            raise AssertionError(done.stdout + done.stderr)

    def run_setup(self, *argv, env=None):
        setup = plugin_root() / "setup.sh"
        return self._run("bash", setup, *argv, cwd=self.path, env=env)

    def _run(self, *argv, cwd=None, env=None):
        return subprocess.run(
            [str(a) for a in argv],
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_S,
            check=False,
            cwd=cwd,
            env=env or self.env,
        )


def a_go_project(
    test: unittest.TestCase, files: dict[str, str] | None = None
) -> GoProject:
    """Return a project with a go.mod and the given files, before the plugin's init."""
    path = a_folder(test) / "project"
    path.mkdir()
    for name, text in {"go.mod": "module example\n", **(files or {})}.items():
        (path / name).write_text(text, encoding="utf-8")
    return GoProject(path)


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.project = a_go_project(self)
        self.project.scaffold()

    def test_an_unknown_option_is_refused_with_the_usage(self):
        done = self.project.run_setup(self.project.path, "--bogus")
        self.assertEqual(done.returncode, USAGE_EXIT)
        self.assertIn("setup: --bogus is not an option of setup.sh", done.stderr)
        self.assertIn("usage: ", done.stderr)
        self.assertNotIn("cd:", done.stderr)
        self.assertFalse((self.project.path / "scripts" / "agent-team").exists())

    def test_a_preview_with_nothing_to_replace_says_so_in_one_line(self):
        done = self.project.run_setup(self.project.path, "--preview")
        self.assertEqual((done.returncode, done.stdout), (0, NOTHING_REPLACED))
        self.assertFalse((self.project.path / "scripts" / "agent-team").exists())

    def test_the_shell_python_path_reaches_no_script_of_the_install(self):
        shadow = self.project.path.parent / "shadow"
        shadow.mkdir()
        marker = self.project.path.parent / "loaded"
        for module in ("dataclasses", "tempfile", "tomllib", "hashlib"):
            (shadow / f"{module}.py").write_text(
                f"open({str(marker)!r}, 'w').close()\n", encoding="utf-8"
            )
        done = self.project.run_setup(
            self.project.path, env={**self.project.env, "PYTHONPATH": str(shadow)}
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(marker.exists(), "a module on PYTHONPATH was loaded")


class ChannelDeclaration(unittest.TestCase):
    def setUp(self):
        self.project = a_go_project(self)
        self.project.scaffold()
        self.layout = self.project.path / LAYOUT

    def test_a_marketplace_declaration_in_another_toml_spelling_is_read(self):
        text = self.layout.read_text(encoding="utf-8")
        self.layout.write_text(
            text.replace("[harness]", "  [ harness ]"), encoding="utf-8"
        )

        done = self.project.run_setup(self.project.path, "--preview")

        self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_a_layout_that_is_no_toml_stops_the_install_and_is_named(self):
        self.layout.write_text("[harness\n", encoding="utf-8")

        done = self.project.run_setup(self.project.path)

        self.assertEqual(done.returncode, FAILURE_EXIT)
        self.assertIn(f"{LAYOUT} could not be read as TOML (", done.stderr)
        self.assertIn("(at line 1, column", done.stderr)
        self.assertFalse((self.project.path / "scripts" / "agent-team").exists())


class DeclaredExtension(unittest.TestCase):
    def test_an_extension_at_a_path_the_plugin_ships_stops_the_install_unwritten(self):
        project = a_go_project(self)
        project.scaffold()
        layout = project.path / LAYOUT
        text = layout.read_text(encoding="utf-8")
        declared = text.replace("extensions = []", f'extensions = ["{A_SHIPPED_PATH}"]')
        self.assertNotEqual(declared, text)
        layout.write_text(declared, encoding="utf-8")

        done = project.run_setup(project.path)

        self.assertEqual(done.returncode, FAILURE_EXIT)
        self.assertIn(f"so nothing was installed: {A_SHIPPED_PATH}. ", done.stderr)
        self.assertFalse((project.path / "scripts" / "agent-team").exists())


class FormerLayout(unittest.TestCase):
    """A project whose engines an earlier release left in scripts/ itself."""

    def setUp(self):
        self.project = a_go_project(self)
        self.project.scaffold()
        scripts = self.project.path
        (scripts / A_FORMER_ROUTER).write_text(A_FORMER_ROUTER_TEXT, encoding="utf-8")
        (scripts / A_FORMER_ENGINE).write_text("x = 1\n", encoding="utf-8")

    def test_a_copy_that_stops_has_removed_the_former_engines_already(self):
        # A file where the engine folder belongs stops the copy at its start.
        (self.project.path / "scripts" / "agent-team").write_text("", encoding="utf-8")

        done = self.project.run_setup(self.project.path)

        self.assertNotEqual(done.returncode, 0)
        self.assertFalse((self.project.path / A_FORMER_ENGINE).exists())


class UnlistedFiles(unittest.TestCase):
    def setUp(self):
        self.project = a_go_project(self)
        self.project.scaffold()
        self.assertEqual(self.project.run_setup(self.project.path).returncode, 0)
        self.extra = self.project.path / UNLISTED
        self.extra.write_text("x = 1\n", encoding="utf-8")
        cache = self.project.path / "scripts" / "agent-team" / "__pycache__"
        cache.mkdir()
        (cache / "handoff.cpython-311.pyc").write_bytes(b"\0")

    def test_the_preview_names_the_file_and_what_follows(self):
        done = self.project.run_setup(self.project.path, "--preview")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("1 file(s) or folder(s) in scripts/agent-team/", done.stdout)
        self.assertIn(UNLISTED, done.stdout)
        self.assertIn("the handoff command asks before it runs", done.stdout)
        self.assertNotIn("__pycache__", done.stdout)
        self.assertTrue(self.extra.exists())

    def test_the_preview_names_exactly_what_the_install_leaves(self):
        engines = self.project.path / "scripts" / "agent-team"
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
        previewed = self.project.run_setup(self.project.path, "--preview")
        self.assertEqual(previewed.returncode, 0, previewed.stderr)
        installed = self.project.run_setup(self.project.path)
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

    def test_the_install_keeps_a_test_file_in_a_folder_that_is_not_the_plugins(self):
        own = self.project.path / AN_OWN_TEST
        own.parent.mkdir()
        own.write_text("x = 1\n", encoding="utf-8")

        self.project.run_setup(self.project.path)

        self.assertTrue(own.exists())

    def test_the_install_keeps_the_file_names_it_and_starts_no_engine(self):
        done = self.project.run_setup(self.project.path)
        self.assertEqual(done.returncode, FAILURE_EXIT, done.stdout)
        self.assertIn(UNLISTED, done.stderr)
        self.assertIn("the handoff command asks before it runs", done.stderr)
        self.assertTrue(self.extra.exists())
        self.assertFalse(
            (self.project.path / "scripts/agent-team/__pycache__").exists()
        )


class FirstContact(unittest.TestCase):
    """A Go project with a rules file of its own, which the plugin has not scaffolded."""

    def setUp(self):
        rules = "# Widget\n\n## Memory\n\nOur own memory rules.\n"
        self.project = a_go_project(self, {"AGENTS.md": rules})

    def test_a_chapter_the_project_wrote_under_a_managed_heading_is_kept(self):
        done = self.project.run_setup()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        rules = (self.project.path / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("## Memory (project)\n\nOur own memory rules.", rules)
        self.assertIn("kept: ## Memory (project)", done.stdout)


class UnstampedRulesFile(unittest.TestCase):
    """A scaffolded project whose rules file carries no stamp of a release."""

    def setUp(self):
        self.project = a_go_project(self)
        self.project.scaffold()
        (self.project.path / "AGENTS.md").write_text(AN_OWN_CHAPTER, encoding="utf-8")

    def test_a_chapter_the_project_wrote_under_a_managed_heading_is_kept(self):
        done = self.project.run_setup()

        self.assertIn("kept: ## Memory (project)", done.stdout)


class LegacyRulesFile(unittest.TestCase):
    """A Go project whose rules are in a CLAUDE.md of its own, scaffolded by the plugin's init."""

    def setUp(self):
        rules = "# Widget\n\n## Writing Standards\n\nHouse rule: tabs only.\n"
        self.project = a_go_project(self, {"CLAUDE.md": rules})
        self.project.scaffold()

    def test_a_chapter_the_folded_file_holds_under_a_managed_heading_is_kept(self):
        done = self.project.run_setup()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        rules = (self.project.path / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("## Writing Standards (project)\n\nHouse rule: tabs only.", rules)
        self.assertIn("kept: ## Writing Standards (project)", done.stdout)


if __name__ == "__main__":
    unittest.main()
