#!/usr/bin/env python3
"""Upgrade a consumer scaffolded by a past release with the current tree, on every stack and channel.

The consumer is built by the release's own scaffolder and installer, read out of
git, so the test holds the upgrade a real project goes through. A release older
than the upgrade floor stops before the first write and installs with
--fresh: the rules file renamed to AGENTS.md with the project's text kept,
the managed chapters refreshed, the session-start hook silent, and the
installed doctor free of failures. The floor release itself upgrades with no
flag.
"""

import functools
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT
from folders import a_folder
from marks import parallel_safe

# Every test here writes only under its own temporary folder and only reads
# the repository, so the battery runs this script beside the others.
suite_mark = parallel_safe

RULES_FILE_GUARD = ".claude/hooks/rules-file-guard.py"
PLUGIN_RULES_FILE_GUARD = "hooks/rules-file-guard.py"
REPO = ROOT.parent
# The last release whose rules file is CLAUDE.md, and the first with AGENTS.md.
LAST_CLAUDE_MD_RELEASE = "v0.4.13"
FIRST_AGENTS_MD_RELEASE = "v0.5.0"
# The oldest release the current tree upgrades, as the tree itself ships it.
# Its rules file is CLAUDE.md and its scaffold predates the gate table.
FLOOR_RELEASE = (ROOT / "UPGRADE-FLOOR").read_text(encoding="utf-8").split()[1]
OUTSIDE_WINDOW_EXIT = 3
# A release date before every supported one.
BEFORE_THE_WINDOW = "2026-07-14"
FRESH = "--fresh"
STACKS = ("go", "java-spring-boot", "generic")
BUILD_MARKER = {"go": "go.mod", "java-spring-boot": "build.gradle"}
PLUGIN = {
    "go": "agent-team-go",
    "java-spring-boot": "agent-team-spring-boot",
    "generic": "agent-team-generic",
}
OWNED_LINE = "A convention this project wrote itself."
SOME_NAME, SOME_DESCRIPTION = "widget", "a widget service"

# The plugins of the tree under test, beside those of the past releases.
BUILT = "built"
_releases: dict[str, Path] = {}
_holders: list[tempfile.TemporaryDirectory[str]] = []


def setUpModule():
    # A skip would pass the battery unseen, so a clone without the release
    # tags fails here and says how to get them.
    git = shutil.which("git")
    if git is None:
        raise RuntimeError(
            "git is not on PATH; the upgrade test reads past releases out of git"
        )
    holder = tempfile.TemporaryDirectory()
    _holders.append(holder)
    for tag in (LAST_CLAUDE_MD_RELEASE, FIRST_AGENTS_MD_RELEASE, FLOOR_RELEASE):
        # A release up to v0.6.6 holds its plugins; only this one's are read.
        paths = ["harness", "plugins"] if tag == LAST_CLAUDE_MD_RELEASE else ["harness"]
        archive = subprocess.run(
            [git, "-C", str(REPO), "archive", tag, *paths],
            capture_output=True,
            check=False,
        )
        if archive.returncode != 0:
            raise RuntimeError(
                f"release {tag} is not in this clone — run git fetch --tags "
                "(a shallow clone carries none)"
            )
        dest = Path(holder.name) / tag
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
            tar.extractall(dest, filter="data")
        _releases[tag] = dest
    built = Path(holder.name) / "built"
    built.mkdir()
    subprocess.run(
        [sys.executable, "-B", REPO / "harness/package-marketplace.py", built],
        capture_output=True,
        check=True,
    )
    _releases[BUILT] = built


def tearDownModule():
    for holder in _holders:
        holder.cleanup()


def run(*argv, cwd=None):
    return subprocess.run(
        [str(a) for a in argv], capture_output=True, text=True, check=False, cwd=cwd
    )


def scaffold(harness, stack, project, channel):
    about = (SOME_NAME, SOME_DESCRIPTION, "", "claude", channel)
    return run(sys.executable, "-B", harness / "init.py", stack, project, *about)


def materialize(harness, stack, project, *flags):
    script = harness / "materialize.py"
    return run(sys.executable, "-B", script, stack, project, "--no-verify", *flags)


def a_project(test, stack):
    project = a_folder(test) / "project"
    project.mkdir()
    if stack in BUILD_MARKER:
        (project / BUILD_MARKER[stack]).write_text("", encoding="utf-8")
    return project


def must(result):
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return result


def scaffold_missing(harness, stack, project, channel):
    """Run the procedure's scaffold step, which adds the files a release brought."""
    must(scaffold(harness, stack, project, channel))
    bindings = project / "scripts" / "stack.sh"
    assert bindings.is_file(), "the scaffold step left scripts/stack.sh out"


def assert_stopped_untouched(test, result, project):
    # An install older than the floor stops before the first write.
    test.assertEqual(result.returncode, OUTSIDE_WINDOW_EXIT, result.stderr)
    test.assertIn("CLAUDE.md records a harness of", result.stderr)
    test.assertIn(FRESH, result.stderr)
    test.assertFalse((project / "AGENTS.md").exists())
    test.assertIn(OWNED_LINE, (project / "CLAUDE.md").read_text(encoding="utf-8"))
    test.assertFalse((project / "scripts" / "agent-team").exists())


def assert_unmigrated_notice(test, hook, project):
    # Before the upgrade the new hook names the file still to rename.
    result = subprocess.run(
        [sys.executable, "-B", str(hook)],
        input=json.dumps({"cwd": str(project)}),
        capture_output=True,
        text=True,
        check=False,
        env={"HOME": str(project.parent), "PATH": os.environ.get("PATH", "")},
    )
    test.assertIn("rules file is still", result.stdout)


def add_project_text(project):
    rules = project / "CLAUDE.md"
    assert rules.is_file(), "the release did not scaffold CLAUDE.md"
    rules.write_text(
        rules.read_text(encoding="utf-8") + f"\n## Our Own\n\n{OWNED_LINE}\n",
        encoding="utf-8",
    )


def backdate(project):
    """Give the project the stamp of a release older than the floor."""
    rules = project / "CLAUDE.md"
    dated, found = re.subn(
        r"<!-- harness: \d{4}-\d{2}-\d{2} -->",
        f"<!-- harness: {BEFORE_THE_WINDOW} -->",
        rules.read_text(encoding="utf-8"),
    )
    assert found == 1, f"the rules file carries {found} stamps, not one"
    rules.write_text(dated, encoding="utf-8")


def assert_migrated(test, project):
    test.assertFalse((project / "CLAUDE.md").exists())
    rules = (project / "AGENTS.md").read_text(encoding="utf-8")
    test.assertIn(OWNED_LINE, rules)
    test.assertIn("Never create `CLAUDE.md`", rules)
    report = run(
        sys.executable, "-B", "scripts/agent-team/doctor.py", "check", cwd=project
    )
    test.assertRegex(report.stdout, r"(?m)^\s*0 failure\(s\)", report.stdout[-600:])
    # The doctor that ran is the upgraded one: it holds the rules-file check.
    test.assertIn("rules-file-shadow", report.stdout)


def assert_hook_silent(test, hook, project):
    # The guard that ships with the upgrade has nothing to say afterwards.
    home = project.parent / "home"
    home.mkdir(exist_ok=True)
    result = subprocess.run(
        [sys.executable, "-B", str(hook)],
        input=json.dumps({"cwd": str(project)}),
        capture_output=True,
        text=True,
        check=False,
        env={"HOME": str(home), "PATH": os.environ.get("PATH", "")},
    )
    test.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)


def an_old_install(test, tag, stack, channel):
    """A project the release tag scaffolded and installed, with text of its own."""
    old = _releases[tag] / "harness"
    project = a_project(test, stack)
    must(scaffold(old, stack, project, channel))
    must(materialize(old, stack, project))
    add_project_text(project)
    return project


@functools.cache
def _old_plugin_install(stack):
    # The old setup.sh runs the release's own suites, so each stack's install is
    # built once; a test gets a copy and never writes here.
    old = _releases[LAST_CLAUDE_MD_RELEASE] / "plugins" / PLUGIN[stack]
    project = Path(tempfile.mkdtemp(prefix=f"{stack}-", dir=_holders[0].name))
    if stack in BUILD_MARKER:
        (project / BUILD_MARKER[stack]).write_text("", encoding="utf-8")
    must(scaffold(old, stack, project, "marketplace"))
    must(run("bash", old / "setup.sh", project))
    add_project_text(project)
    return project


def an_old_plugin_install(test, stack):
    """A project of its own that the last CLAUDE.md release's plugin set up."""
    project = a_folder(test) / "project"
    shutil.copytree(_old_plugin_install(stack), project, symlinks=True)
    return project


class CopyAndManifest(unittest.TestCase):
    def assert_upgrades(self, project, stack, channel, *flags):
        scaffold_missing(ROOT, stack, project, channel)
        result = must(materialize(ROOT, stack, project, *flags))
        self.assertIn("rules file: CLAUDE.md → AGENTS.md", result.stdout)
        assert_migrated(self, project)
        settings = (project / ".claude" / "settings.json").read_text(encoding="utf-8")
        # The hooks an older release registered stay where they are.
        self.assertIn(RULES_FILE_GUARD, settings)
        self.assertNotIn("}/scripts/agent-team/", settings)
        assert_hook_silent(
            self,
            (project if channel == "copy" else ROOT / "core") / RULES_FILE_GUARD,
            project,
        )
        # A second upgrade is inside the window and finds nothing left to migrate.
        again = must(materialize(ROOT, stack, project))
        self.assertNotIn("rules file:", again.stdout)

    def test_every_stack_and_channel_upgrades_from_the_first_agents_md_release(self):
        old = _releases[FIRST_AGENTS_MD_RELEASE] / "harness"
        for stack in STACKS:
            for channel in ("copy", "manifest"):
                with self.subTest(stack=stack, channel=channel):
                    project = a_project(self, stack)
                    must(scaffold(old, stack, project, channel))
                    must(materialize(old, stack, project))
                    scaffold_missing(ROOT, stack, project, channel)
                    must(materialize(ROOT, stack, project))
                    self.assertTrue(
                        (project / "scripts" / "agent-team" / "doctor.py").is_file()
                    )

    def test_every_stack_and_channel_upgrades_from_the_last_claude_md_release(self):
        for stack in STACKS:
            for channel in ("copy", "manifest"):
                with self.subTest(stack=stack, channel=channel):
                    project = an_old_install(
                        self, LAST_CLAUDE_MD_RELEASE, stack, channel
                    )
                    self.assert_upgrades(project, stack, channel)

    def test_every_stack_and_channel_upgrades_from_the_floor_release(self):
        for stack in STACKS:
            for channel in ("copy", "manifest"):
                with self.subTest(stack=stack, channel=channel):
                    project = an_old_install(self, FLOOR_RELEASE, stack, channel)
                    self.assert_upgrades(project, stack, channel)

    def test_an_install_older_than_the_floor_stops_and_installs_fresh(self):
        for channel in ("copy", "manifest"):
            with self.subTest(channel=channel):
                project = an_old_install(self, LAST_CLAUDE_MD_RELEASE, "go", channel)
                backdate(project)
                stopped = materialize(ROOT, "go", project)
                assert_stopped_untouched(self, stopped, project)
                self.assert_upgrades(project, "go", channel, FRESH)


class Marketplace(unittest.TestCase):
    def assert_upgrades(self, project, stack, *flags):
        plugin = _releases[BUILT] / "plugins" / PLUGIN[stack]
        scaffold_missing(plugin, stack, project, "marketplace")
        result = must(run("bash", plugin / "setup.sh", project, *flags))
        self.assertIn("rules file: CLAUDE.md → AGENTS.md", result.stdout)
        assert_migrated(self, project)
        assert_hook_silent(self, plugin / PLUGIN_RULES_FILE_GUARD, project)

    def test_every_stack_upgrades_through_the_plugin_setup(self):
        for stack in STACKS:
            with self.subTest(stack=stack):
                project = an_old_plugin_install(self, stack)
                plugin = _releases[BUILT] / "plugins" / PLUGIN[stack]
                assert_unmigrated_notice(
                    self, plugin / PLUGIN_RULES_FILE_GUARD, project
                )
                self.assert_upgrades(project, stack)

    def test_an_install_older_than_the_floor_stops_and_installs_fresh(self):
        project = an_old_plugin_install(self, "go")
        backdate(project)
        setup = _releases[BUILT] / "plugins" / PLUGIN["go"] / "setup.sh"
        assert_stopped_untouched(self, run("bash", setup, project), project)
        self.assert_upgrades(project, "go", FRESH)


if __name__ == "__main__":
    unittest.main()
