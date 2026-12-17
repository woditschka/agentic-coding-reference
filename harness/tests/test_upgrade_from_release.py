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


class UpgradeCase(unittest.TestCase):
    def a_project(self, stack):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        project = Path(holder.name) / "project"
        project.mkdir()
        if stack in BUILD_MARKER:
            (project / BUILD_MARKER[stack]).write_text("", encoding="utf-8")
        return project

    def must(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def scaffold_missing(self, init, stack, project, channel):
        """Run the procedure's scaffold step, which adds the files a release brought."""
        self.must(
            run(
                sys.executable,
                "-B",
                init,
                stack,
                project,
                SOME_NAME,
                SOME_DESCRIPTION,
                "",
                "claude",
                channel,
            )
        )
        self.assertTrue((project / "scripts" / "stack.sh").is_file())

    def assert_stopped_untouched(self, result, project):
        # An install older than the floor stops before the first write.
        self.assertEqual(result.returncode, OUTSIDE_WINDOW_EXIT, result.stderr)
        self.assertIn("CLAUDE.md records a harness of", result.stderr)
        self.assertIn(FRESH, result.stderr)
        self.assertFalse((project / "AGENTS.md").exists())
        self.assertIn(OWNED_LINE, (project / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertFalse((project / "scripts" / "agent-team").exists())

    def assert_unmigrated_notice(self, hook, project):
        # Before the upgrade the new hook names the file still to rename.
        result = subprocess.run(
            [sys.executable, "-B", str(hook)],
            input=json.dumps({"cwd": str(project)}),
            capture_output=True,
            text=True,
            check=False,
            env={"HOME": str(project.parent), "PATH": os.environ.get("PATH", "")},
        )
        self.assertIn("rules file is still", result.stdout)

    def add_project_text(self, project):
        rules = project / "CLAUDE.md"
        self.assertTrue(rules.is_file(), "the release did not scaffold CLAUDE.md")
        rules.write_text(
            rules.read_text(encoding="utf-8") + f"\n## Our Own\n\n{OWNED_LINE}\n",
            encoding="utf-8",
        )

    def backdate(self, project):
        """Give the project the stamp of a release older than the floor."""
        rules = project / "CLAUDE.md"
        dated, found = re.subn(
            r"<!-- harness: \d{4}-\d{2}-\d{2} -->",
            f"<!-- harness: {BEFORE_THE_WINDOW} -->",
            rules.read_text(encoding="utf-8"),
        )
        self.assertEqual(found, 1)
        rules.write_text(dated, encoding="utf-8")

    def assert_migrated(self, project):
        self.assertFalse((project / "CLAUDE.md").exists())
        rules = (project / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(OWNED_LINE, rules)
        self.assertIn("Never create `CLAUDE.md`", rules)
        report = run(
            sys.executable, "-B", "scripts/agent-team/doctor.py", "check", cwd=project
        )
        self.assertRegex(report.stdout, r"(?m)^\s*0 failure\(s\)", report.stdout[-600:])
        # The doctor that ran is the upgraded one: it holds the rules-file check.
        self.assertIn("rules-file-shadow", report.stdout)

    def assert_hook_silent(self, hook, project):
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
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)


class CopyAndManifest(UpgradeCase):
    def upgrade(self, tag, stack, channel, *, outside=False):
        old = _releases[tag] / "harness"
        project = self.a_project(stack)
        self.must(
            run(
                sys.executable,
                "-B",
                old / "init.py",
                stack,
                project,
                SOME_NAME,
                SOME_DESCRIPTION,
                "",
                "claude",
                channel,
            )
        )
        self.must(
            run(
                sys.executable,
                "-B",
                old / "materialize.py",
                stack,
                project,
                "--no-verify",
            )
        )
        self.add_project_text(project)
        if outside:
            self.backdate(project)
            self.assert_stopped_untouched(
                run(
                    sys.executable,
                    "-B",
                    ROOT / "materialize.py",
                    stack,
                    project,
                    "--no-verify",
                ),
                project,
            )
        self.scaffold_missing(ROOT / "init.py", stack, project, channel)
        result = self.must(
            run(
                sys.executable,
                "-B",
                ROOT / "materialize.py",
                stack,
                project,
                "--no-verify",
                *([FRESH] if outside else []),
            )
        )
        self.assertIn("rules file: CLAUDE.md → AGENTS.md", result.stdout)
        self.assert_migrated(project)
        settings = (project / ".claude" / "settings.json").read_text(encoding="utf-8")
        # The hooks an older release registered stay where they are.
        self.assertIn(RULES_FILE_GUARD, settings)
        self.assertNotIn("}/scripts/agent-team/", settings)
        self.assert_hook_silent(
            (project if channel == "copy" else ROOT / "core") / RULES_FILE_GUARD,
            project,
        )
        # A second upgrade is inside the window and finds nothing left to migrate.
        again = self.must(
            run(
                sys.executable,
                "-B",
                ROOT / "materialize.py",
                stack,
                project,
                "--no-verify",
            )
        )
        self.assertNotIn("rules file:", again.stdout)

    def test_every_stack_and_channel_upgrades_from_the_first_agents_md_release(self):
        old = _releases[FIRST_AGENTS_MD_RELEASE] / "harness"
        for stack in STACKS:
            for channel in ("copy", "manifest"):
                with self.subTest(stack=stack, channel=channel):
                    project = self.a_project(stack)
                    self.must(
                        run(
                            sys.executable,
                            "-B",
                            old / "init.py",
                            stack,
                            project,
                            SOME_NAME,
                            SOME_DESCRIPTION,
                            "",
                            "claude",
                            channel,
                        )
                    )
                    self.must(
                        run(
                            sys.executable,
                            "-B",
                            old / "materialize.py",
                            stack,
                            project,
                            "--no-verify",
                        )
                    )
                    self.scaffold_missing(ROOT / "init.py", stack, project, channel)
                    self.must(
                        run(
                            sys.executable,
                            "-B",
                            ROOT / "materialize.py",
                            stack,
                            project,
                            "--no-verify",
                        )
                    )
                    self.assertTrue(
                        (project / "scripts" / "agent-team" / "doctor.py").is_file()
                    )

    def test_every_stack_and_channel_upgrades_from_the_last_claude_md_release(self):
        for stack in STACKS:
            for channel in ("copy", "manifest"):
                with self.subTest(stack=stack, channel=channel):
                    self.upgrade(LAST_CLAUDE_MD_RELEASE, stack, channel)

    def test_every_stack_and_channel_upgrades_from_the_floor_release(self):
        for stack in STACKS:
            for channel in ("copy", "manifest"):
                with self.subTest(stack=stack, channel=channel):
                    self.upgrade(FLOOR_RELEASE, stack, channel)

    def test_an_install_older_than_the_floor_stops_and_installs_fresh(self):
        for channel in ("copy", "manifest"):
            with self.subTest(channel=channel):
                self.upgrade(LAST_CLAUDE_MD_RELEASE, "go", channel, outside=True)


class Marketplace(UpgradeCase):
    def test_every_stack_upgrades_through_the_plugin_setup(self):
        for stack in STACKS:
            with self.subTest(stack=stack):
                self.upgrade(stack, outside=False)

    def test_an_install_older_than_the_floor_stops_and_installs_fresh(self):
        self.upgrade("go", outside=True)

    def upgrade(self, stack, *, outside):
        old = _releases[LAST_CLAUDE_MD_RELEASE] / "plugins" / PLUGIN[stack]
        project = self.a_project(stack)
        self.must(
            run(
                sys.executable,
                "-B",
                old / "init.py",
                stack,
                project,
                SOME_NAME,
                SOME_DESCRIPTION,
                "",
                "claude",
                "marketplace",
            )
        )
        self.must(run("bash", old / "setup.sh", project))
        self.add_project_text(project)
        self.assert_unmigrated_notice(
            _releases[BUILT] / "plugins" / PLUGIN[stack] / PLUGIN_RULES_FILE_GUARD,
            project,
        )
        setup = _releases[BUILT] / "plugins" / PLUGIN[stack] / "setup.sh"
        if outside:
            self.backdate(project)
            self.assert_stopped_untouched(run("bash", setup, project), project)
        self.scaffold_missing(
            _releases[BUILT] / "plugins" / PLUGIN[stack] / "init.py",
            stack,
            project,
            "marketplace",
        )
        result = self.must(run("bash", setup, project, *([FRESH] if outside else [])))
        self.assertIn("rules file: CLAUDE.md → AGENTS.md", result.stdout)
        self.assert_migrated(project)
        plugin = _releases[BUILT] / "plugins" / PLUGIN[stack]
        self.assert_hook_silent(plugin / PLUGIN_RULES_FILE_GUARD, project)


if __name__ == "__main__":
    unittest.main()
