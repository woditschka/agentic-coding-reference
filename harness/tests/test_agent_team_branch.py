#!/usr/bin/env python3
"""The agent-team branch: a clone of it installs what the reference installs, on the channels it serves.

The scratch repository holds the real installer, its sources and the two
skills, committed as a release. The branch is built from that release and
cloned the way its README says. What both generated branches share is tested
in test_release_branch.py.
"""

import filecmp
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from marks import parallel_safe
from test_push_gate import REPO, PushGateCase

# Every test here writes only under its own temporary folder and only reads
# the repository, so the battery runs this script beside the others.
suite_mark = parallel_safe

SCRIPT = "harness/release-branch.sh"
SOURCES = "harness/agent-team-branch"
PATHS = f"{SOURCES}/branch-paths.txt"
BRANCH = "agent-team"
A_RELEASE = "1.2.3"
THE_NEXT_RELEASE = "1.2.4"
A_DATE = "2026-12-05"
A_LATER_DATE = "2026-12-09"
AN_ENGINE = "scripts/agent-team/handoff.py"
STACK_MARKERS = {"go": "go.mod", "java-spring-boot": "pom.xml", "generic": "Makefile"}
# What the two skills and the procedure name of the main branch alone.
MAIN_BRANCH_ONLY = {"harness/materialize-samples.sh"}
A_HARNESS_PATH = re.compile(r"(?<![\w./-])harness/[\w./-]*\w")
A_RELATIVE_LINK = re.compile(r"\]\((?!https?:|#)([^)#]+)")
ROOT_BASELINE = ".skillspector-baseline.yaml"
RENDERER = "harness/render-branch-baseline.py"
BRANCH_REASONS = f"{SOURCES}/skillspector-baseline.toml"
# What the build runs to print the branch's scanner baseline, and its sources.
BASELINE_SOURCES = (
    RENDERER,
    "harness/scan_baseline.py",
    "harness/marketplace/skillspector-baseline.toml",
)
A_REASON_FOR_THE_README = """
[[rules]]
id = 'P2'
path = 'README.md'
message = 'agent-team'
reason = 'The name of the branch.'
"""
A_REASON_NO_FILE_HOLDS = """
[[rules]]
id = 'AST4'
path = 'harness/materialize.py'
message = 'a text no file of the branch holds'
reason = 'None.'
"""
BRANCH_TOP = [
    ".agents",
    ".claude",
    ".gitignore",
    ROOT_BASELINE,
    "LICENSE",
    "README.md",
    "harness",
]


def listed_sources():
    lines = (REPO / PATHS).read_text().splitlines()
    return [line.split()[0] for line in lines if line and not line.startswith("#")]


def same_tree(left: Path, right: Path) -> list[str]:
    """Return every path that is missing on one side or differs, git's own folder aside."""
    compared = filecmp.dircmp(left, right, ignore=[".git", "__pycache__"])
    found = []
    pending = [("", compared)]
    while pending:
        prefix, here = pending.pop()
        _, differing, unreadable = filecmp.cmpfiles(
            here.left, here.right, here.common_files, shallow=False
        )
        names = [*here.left_only, *here.right_only, *differing, *unreadable]
        found += [prefix + name for name in names]
        pending += [(f"{prefix}{name}/", sub) for name, sub in here.subdirs.items()]
    return sorted(found)


class AgentTeamCase(PushGateCase):
    def setUp(self):
        super().setUp()
        for rel in {SCRIPT, SOURCES, *BASELINE_SOURCES, *listed_sources()}:
            source, target = REPO / rel, self.work / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                skip = shutil.ignore_patterns("__pycache__")
                shutil.copytree(source, target, dirs_exist_ok=True, ignore=skip)
            else:
                shutil.copy(source, target)
        self.release(A_RELEASE, A_DATE)

    def release(self, version, date):
        (self.work / "harness/VERSION").write_text(f"{version}\n")
        (self.work / "harness/VERSION-DATE").write_text(f"{date}\n")
        self.commit(f"release-{version}")
        self.tag(f"v{version}")

    def build(self, version=A_RELEASE):
        result = self.run_script(SCRIPT, "build", BRANCH, version)
        self.assertEqual(result.returncode, 0, result.stderr)

    def branch_clone(self):
        """Push the branch and clone it as its README says."""
        self._git(self.work, "push", "-q", "--no-verify", "--tags", "origin", BRANCH)
        clone = self.work.parent / "agent-team"
        self._git(
            self.work.parent,
            *("clone", "-q", "--branch", BRANCH, "--single-branch"),
            # By URL: a clone by path copies every object of the remote.
            *(self.remote.as_uri(), str(clone)),
        )
        return clone

    def project(self, name, stack="go"):
        target = self.work.parent / name
        target.mkdir()
        self._git(target, "init", "-q")
        (target / STACK_MARKERS[stack]).write_text("module x\n")
        return target

    def installer(self, tree, script, *args):
        return subprocess.run(
            [sys.executable, "-B", str(tree / "harness" / script), *map(str, args)],
            cwd=tree,
            env=self.env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )

    def install(self, tree, target, stack="go", channel="copy"):
        self.scaffold(tree, target, stack, channel)
        # The installed suites run in the battery's own steps.
        result = self.installer(tree, "materialize.py", stack, target, "--no-verify")
        self.assertEqual(result.returncode, 0, result.stderr)

    def scaffold(self, tree, target, stack="go", channel="copy"):
        named = ("a-project", "A project.", "", "claude,codex,vibe", channel)
        result = self.installer(tree, "init.py", stack, target, *named)
        self.assertEqual(result.returncode, 0, result.stderr)

    def a_marketplace_project(self):
        target = self.project("plugin-project")
        self.scaffold(REPO, target, channel="marketplace")
        return target


class Content(AgentTeamCase):
    def test_the_branch_holds_the_installer_and_no_other_part_of_the_reference(self):
        self.build()
        top = self._git(self.work, "ls-tree", "--name-only", BRANCH).splitlines()
        self.assertEqual(sorted(top), BRANCH_TOP)

    def test_every_tool_finds_both_commands(self):
        self.build()
        names = self._git(self.work, "ls-tree", "-r", "--name-only", BRANCH)
        for folder in (".agents/skills", ".claude/skills"):
            for command in ("materialize", "init"):
                self.assertIn(f"{folder}/{command}/SKILL.md", names.splitlines())

    def test_every_file_the_commands_name_is_on_the_branch(self):
        self.build()
        clone = self.branch_clone()
        texts = [
            clone / "harness/materialize-procedure.md",
            *clone.glob(".agents/skills/*/SKILL.md"),
            *clone.glob(".claude/skills/*/SKILL.md"),
        ]
        self.assertEqual(len(texts), 5)
        for text in texts:
            content = text.read_text()
            for link in A_RELATIVE_LINK.findall(content):
                with self.subTest(text=text.parent.name, link=link):
                    self.assertTrue((text.parent / link).exists())
            for path in set(A_HARNESS_PATH.findall(content)) - MAIN_BRANCH_ONLY:
                with self.subTest(text=text.parent.name, path=path):
                    self.assertTrue((clone / path).exists())

    def test_a_script_stays_executable(self):
        self.build()
        entry = self._git(self.work, "ls-tree", BRANCH, "harness/materialize.py")
        self.assertTrue(entry.startswith("100755"), entry)

    def test_a_release_that_lacks_a_listed_path_is_not_built(self):
        with (self.work / PATHS).open("a") as listed:
            listed.write("harness/absent.py harness/absent.py\n")
        self.release(THE_NEXT_RELEASE, A_LATER_DATE)
        result = self.run_script(SCRIPT, "build", BRANCH, THE_NEXT_RELEASE)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("holds no harness/absent.py", result.stderr)


class ScannerBaseline(AgentTeamCase):
    def test_the_branch_carries_the_reasons_for_its_own_files_at_its_root(self):
        self.build()
        clone = self.branch_clone()
        carried = (clone / ROOT_BASELINE).read_text()
        # The branch's files alone: git's own folder is no part of the tree.
        files = self.work.parent / "branch-files"
        shutil.copytree(clone, files, ignore=shutil.ignore_patterns(".git"))

        printed = subprocess.run(
            [sys.executable, "-B", str(REPO / RENDERER), str(files)],
            env=self.env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout

        self.assertEqual(carried, printed)
        self.assertIn('path: "harness/materialize.py"', carried)

    def test_the_baseline_is_no_file_of_the_release_itself(self):
        tracked = self._git(self.work, "ls-files", "--", f"{SOURCES}/*.yaml")
        self.assertEqual(tracked, "")

    def test_a_release_without_the_renderer_carries_no_baseline(self):
        self._git(self.work, "rm", "-q", RENDERER)
        self.release(THE_NEXT_RELEASE, A_LATER_DATE)

        self.build(THE_NEXT_RELEASE)

        top = self._git(self.work, "ls-tree", "--name-only", BRANCH).splitlines()
        self.assertNotIn(ROOT_BASELINE, top)

    def test_a_reason_for_the_readme_is_carried(self):
        with (self.work / BRANCH_REASONS).open("a") as reasons:
            reasons.write(A_REASON_FOR_THE_README)
        self.release(THE_NEXT_RELEASE, A_LATER_DATE)

        self.build(THE_NEXT_RELEASE)

        carried = self._git(self.work, "show", f"{BRANCH}:{ROOT_BASELINE}")
        self.assertIn('path: "README.md"', carried)

    def test_the_user_s_line_endings_do_not_reach_the_baseline(self):
        self.build()
        as_built = self._git(self.work, "rev-parse", f"{BRANCH}^{{tree}}")
        self._git(self.work, "config", "core.autocrlf", "true")
        self._git(self.work, "config", "core.eol", "crlf")

        self._git(self.work, "branch", "-D", BRANCH)
        self._git(self.work, "tag", "-d", f"cp-v{A_RELEASE}")
        self.build()

        again = self._git(self.work, "rev-parse", f"{BRANCH}^{{tree}}")
        self.assertEqual(again, as_built)

    def test_a_reason_no_branch_file_holds_stops_the_build(self):
        with (self.work / BRANCH_REASONS).open("a") as reasons:
            reasons.write(A_REASON_NO_FILE_HOLDS)
        self.release(THE_NEXT_RELEASE, A_LATER_DATE)

        result = self.run_script(SCRIPT, "build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no file of the branch holds", result.stderr)


class Export(AgentTeamCase):
    """A scan before the cut reads the tree a release of the checked-out commit would ship."""

    def exported(self, folder):
        return self.run_script(SCRIPT, "export", BRANCH, str(folder))

    def test_the_folder_holds_what_the_branch_gets_from_the_same_commit(self):
        folder = self.work.parent / "exported"

        result = self.exported(folder)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.build()
        self.assertEqual(same_tree(self.branch_clone(), folder), [])

    def test_a_staged_tree_is_exported_in_place_of_the_commit(self):
        (self.work / "harness/VERSION").write_text(f"{THE_NEXT_RELEASE}\n")
        self._git(self.work, "add", "-A")
        staged = self._git(self.work, "write-tree").strip()
        folder = self.work.parent / "exported"

        result = self.run_script(SCRIPT, "export", BRANCH, str(folder), staged)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (folder / "harness/VERSION").read_text(), f"{THE_NEXT_RELEASE}\n"
        )
        self.assertIn(THE_NEXT_RELEASE, (folder / "README.md").read_text())

    def test_no_ref_moves(self):
        before = self._git(self.work, "for-each-ref")

        self.exported(self.work.parent / "exported")

        self.assertEqual(self._git(self.work, "for-each-ref"), before)

    def test_a_folder_that_exists_is_refused(self):
        folder = self.work.parent / "exported"
        folder.mkdir()
        (folder / "kept.txt").write_text("kept\n")

        result = self.exported(folder)

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([p.name for p in folder.iterdir()], ["kept.txt"])


class Clone(AgentTeamCase):
    def test_a_clone_of_the_branch_holds_no_commit_of_the_reference(self):
        self.build()
        clone = self.branch_clone()
        self.assertEqual(self._git(clone, "tag"), f"cp-v{A_RELEASE}")
        self.assertEqual(self._git(clone, "rev-list", "--all", "--count"), "1")


class Install(AgentTeamCase):
    def test_every_stack_and_served_channel_installs_as_the_reference_does(self):
        self.build()
        clone = self.branch_clone()
        for stack in STACK_MARKERS:
            for channel in ("copy", "manifest"):
                with self.subTest(stack=stack, channel=channel):
                    from_branch = self.project(f"b-{stack}-{channel}", stack)
                    from_reference = self.project(f"r-{stack}-{channel}", stack)
                    self.install(clone, from_branch, stack, channel)
                    self.install(self.work, from_reference, stack, channel)
                    self.assertTrue((from_branch / AN_ENGINE).is_file())
                    self.assertEqual(same_tree(from_branch, from_reference), [])

    def test_an_installed_project_s_own_engine_change_is_read_after_an_update(self):
        self.build()
        clone = self.branch_clone()
        target = self.project("changed")
        self.install(clone, target)
        with (target / AN_ENGINE).open("a") as engine:
            engine.write("# the project's own line\n")
        self.release(THE_NEXT_RELEASE, A_LATER_DATE)
        self.build(THE_NEXT_RELEASE)
        self._git(self.work, "push", "-q", "--no-verify", "--tags", "origin", BRANCH)
        self._git(clone, "pull", "-q")
        result = self.installer(clone, "own_changes.py", "go", target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"cp-v{A_RELEASE}", result.stdout)
        self.assertIn(AN_ENGINE, result.stdout)


class MarketplaceProject(AgentTeamCase):
    def setUp(self):
        super().setUp()
        self.build()
        self.clone = self.branch_clone()

    def refused(self, target, script, *args):
        before = {p: p.read_bytes() for p in target.rglob("*") if p.is_file()}
        result = self.installer(self.clone, script, *args)
        after = {p: p.read_bytes() for p in target.rglob("*") if p.is_file()}
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("/agent-team:materialize", result.stderr)
        self.assertEqual(after, before)

    def test_an_install_is_refused_before_it_writes(self):
        target = self.a_marketplace_project()
        self.refused(target, "materialize.py", "go", target)

    def test_recording_the_tools_is_refused_before_it_writes(self):
        target = self.a_marketplace_project()
        layout = target / "scripts/layout.toml"
        kept = [x for x in layout.read_text().splitlines() if not x.startswith("tools")]
        layout.write_text("\n".join(kept) + "\n")
        self.refused(target, "materialize.py", "record-tools", target)

    def test_a_scaffold_for_the_plugin_is_refused_before_it_writes(self):
        target = self.project("new")
        named = ("a-project", "A project.", "", "claude", "marketplace")
        self.refused(target, "init.py", "go", target, *named)


class Push(AgentTeamCase):
    def test_the_branch_and_its_tag_are_pushed_with_the_release(self):
        self.build()
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"branch {BRANCH}", result.stdout)
        self.assertEqual(
            self.pushed_ref(f"refs/heads/{BRANCH}"),
            self._git(self.work, "rev-parse", BRANCH),
        )
        self.assertTrue(self.pushed_tag(f"cp-v{A_RELEASE}"))

    def test_a_commit_with_other_content_is_refused_by_the_hook(self):
        self.build()
        self.assertEqual(self.push("--yes").returncode, 0)
        tree = self._git(self.work, "rev-parse", "HEAD^{tree}")
        other = self._git(
            self.work,
            *("commit-tree", tree, "-p", BRANCH, "-m", f"{BRANCH} v{A_RELEASE}"),
        )
        refspec = f"{other}:refs/heads/{BRANCH}"
        result = subprocess.run(
            ["git", "push", "origin", refspec],
            cwd=self.work,
            env=self.env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not hold the installer", result.stderr)


if __name__ == "__main__":
    unittest.main()
