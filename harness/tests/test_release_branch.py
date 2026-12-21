#!/usr/bin/env python3
"""The generated branches, shown on the marketplace one: one commit per release, and a push held to its tag.

Each test builds on the push gate's scratch repository, with the real branch
script beside the real hook and push script.
"""

import shutil
import subprocess
import unittest

from marks import parallel_safe
from test_push_gate import REPO, PushGateCase

# Every test here writes only under its own temporary folder and only reads
# the repository, so the battery runs this script beside the others.
suite_mark = parallel_safe

SCRIPT = "harness/release-branch.sh"
TEMPLATE = "harness/marketplace/branch-readme.md"
IGNORES = "harness/marketplace/branch-gitignore"
THE_BRANCH_IGNORES = [".DS_Store", "Thumbs.db", "__pycache__/", "*.pyc"]
BRANCH = "marketplace"
A_RELEASE = "1.2.3"
THE_NEXT_RELEASE = "1.2.4"
A_PLUGIN_FILE = "plugins/agent-team-x/skills/a/SKILL.md"
PACKAGER = "harness/package-marketplace.py"
A_PACKAGER = f"""
import pathlib, sys
out = pathlib.Path(sys.argv[1])
for name, text in (
    (".claude-plugin/marketplace.json", "{{}}"),
    ("{A_PLUGIN_FILE}", "as built"),
):
    (out / name).parent.mkdir(parents=True)
    (out / name).write_text(text)
(out / "{A_PLUGIN_FILE}").chmod(0o755)
"""
BRANCH_FILES = [
    ".claude-plugin/marketplace.json",
    ".gitignore",
    "LICENSE",
    "README.md",
    A_PLUGIN_FILE,
]


class BranchCase(PushGateCase):
    def setUp(self):
        super().setUp()
        for path in (SCRIPT, TEMPLATE, IGNORES):
            target = self.work / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / path, target)
        self.write(".claude-plugin/marketplace.json", "{}")
        self.write(A_PLUGIN_FILE, "as released")
        self.write("LICENSE", "a license")
        self.write("docs/guide.md", "not a plugin file")
        self.release(A_RELEASE)

    def write(self, path, text):
        target = self.work / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def release(self, version):
        self.commit(f"release-{version}")
        self.tag(f"v{version}")

    def branch_script(self, *args):
        return self.run_script(SCRIPT, *args)

    def built(self, version=A_RELEASE):
        result = self.branch_script("build", BRANCH, version)
        self.assertEqual(result.returncode, 0, result.stderr)

    def git(self, *args):
        return self._git(self.work, *args)

    def git_fails(self, *args):
        return subprocess.run(
            ["git", *args],
            cwd=self.work,
            env=self.env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )

    def branch_files(self):
        return self.git("ls-tree", "-r", "--name-only", BRANCH).splitlines()

    def a_commit_on_the_branch(self, subject):
        tree = self.git("rev-parse", "HEAD^{tree}")
        commit = self.git("commit-tree", tree, "-p", BRANCH, "-m", subject)
        self.git("update-ref", f"refs/heads/{BRANCH}", commit)


class Build(BranchCase):
    def test_the_branch_holds_the_plugins_the_license_and_a_readme(self):
        self.built()

        self.assertEqual(self.branch_files(), BRANCH_FILES)

    def test_the_ignore_file_keeps_system_and_bytecode_files_out(self):
        self.built()

        ignores = self.git("show", f"{BRANCH}:.gitignore").splitlines()
        for line in THE_BRANCH_IGNORES:
            self.assertIn(line, ignores)

    def test_a_release_cut_before_the_ignore_file_builds_without_it(self):
        self.git("rm", "-q", IGNORES)
        self.release(THE_NEXT_RELEASE)

        self.built(THE_NEXT_RELEASE)

        self.assertNotIn(".gitignore", self.branch_files())

    def test_a_release_without_the_plugins_in_its_tag_builds_them(self):
        self.built()
        self.git("rm", "-rq", "plugins", ".claude-plugin")
        self.write(PACKAGER, A_PACKAGER)
        self.release(THE_NEXT_RELEASE)
        self.write(PACKAGER, "raise SystemExit('the working tree was read')")

        self.built(THE_NEXT_RELEASE)

        self.assertEqual(self.branch_files(), BRANCH_FILES)
        self.assertEqual(self.git("show", f"{BRANCH}:{A_PLUGIN_FILE}"), "as built")
        mode = self.git("ls-tree", BRANCH, A_PLUGIN_FILE).split()[0]
        self.assertEqual(mode, "100755")
        self.assertEqual(self.branch_script("check", BRANCH).returncode, 0)

    def test_a_baseline_the_packager_writes_for_the_branch_is_carried_at_its_root(
        self,
    ):
        self.built()
        self.git("rm", "-rq", "plugins", ".claude-plugin")
        writes_it = "(out / '.skillspector-baseline.yaml').write_text('version: 2')\n"
        self.write(PACKAGER, A_PACKAGER + writes_it)
        self.release(THE_NEXT_RELEASE)

        self.built(THE_NEXT_RELEASE)

        self.assertIn(".skillspector-baseline.yaml", self.branch_files())
        self.assertEqual(
            self.git("show", f"{BRANCH}:.skillspector-baseline.yaml"), "version: 2"
        )
        self.assertEqual(self.branch_script("check", BRANCH).returncode, 0)

    def test_an_export_holds_the_files_a_release_of_the_commit_would_ship(self):
        folder = self.work.parent / "exported"
        self.write("harness/VERSION", f"{A_RELEASE}\n")
        self.commit("a-stamped-version")

        result = self.branch_script("export", BRANCH, str(folder))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.built()
        exported = sorted(
            path.relative_to(folder).as_posix()
            for path in folder.rglob("*")
            if path.is_file()
        )
        self.assertEqual(exported, self.branch_files())

    def test_the_user_s_line_endings_do_not_reach_the_built_plugins(self):
        self.git("rm", "-rq", "plugins", ".claude-plugin")
        copies_itself = A_PACKAGER.replace(
            '"as built"', "pathlib.Path(__file__).read_bytes().decode()"
        )
        self.write(PACKAGER, copies_itself)
        self.release(THE_NEXT_RELEASE)
        self.git("config", "core.autocrlf", "true")

        self.built(THE_NEXT_RELEASE)

        blob = subprocess.run(
            ["git", "cat-file", "blob", f"{BRANCH}:{A_PLUGIN_FILE}"],
            cwd=self.work,
            env=self.env,
            capture_output=True,
            check=True,
        )
        self.assertEqual(blob.stdout.decode(), copies_itself)

    def test_a_release_whose_plugins_do_not_build_changes_nothing(self):
        self.built()
        before = self.git("rev-parse", BRANCH)
        self.git("rm", "-rq", "plugins", ".claude-plugin")
        self.write(PACKAGER, "raise SystemExit('a broken packager')")
        self.release(THE_NEXT_RELEASE)

        result = self.branch_script("build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("a broken packager", result.stderr)
        self.assertEqual(self.git("rev-parse", BRANCH), before)

    def test_the_readme_names_the_release(self):
        self.built()

        readme = self.git("show", f"{BRANCH}:README.md")
        self.assertIn(f"release {A_RELEASE}", readme)
        self.assertNotIn("{{", readme)

    def test_the_content_is_the_tag_s_not_the_working_tree_s(self):
        self.write(A_PLUGIN_FILE, "edited after the release")
        self.commit("later")

        self.built()

        self.assertEqual(self.git("show", f"{BRANCH}:{A_PLUGIN_FILE}"), "as released")

    def test_the_slim_tag_names_the_branch_commit(self):
        self.built()

        self.assertEqual(
            self.git("rev-parse", f"mp-v{A_RELEASE}^{{commit}}"),
            self.git("rev-parse", BRANCH),
        )

    def test_a_second_build_of_one_release_changes_nothing(self):
        self.built()
        first = self.git("rev-parse", BRANCH)

        self.built()

        self.assertEqual(self.git("rev-parse", BRANCH), first)

    def test_the_next_release_is_one_commit_on_the_last(self):
        self.built()
        first = self.git("rev-parse", BRANCH)
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)

        self.built(THE_NEXT_RELEASE)

        self.assertEqual(self.git("rev-parse", f"{BRANCH}^"), first)
        self.assertEqual(
            self.git("show", f"{BRANCH}:{A_PLUGIN_FILE}"), "the next content"
        )

    def test_an_older_release_is_not_built_on_a_newer_one(self):
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)
        self.built(THE_NEXT_RELEASE)
        tip = self.git("rev-parse", BRANCH)

        result = self.branch_script("build", BRANCH, A_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"v{A_RELEASE} is older", result.stderr)
        self.assertEqual(self.git("rev-parse", BRANCH), tip)

    def test_a_tag_on_another_commit_leaves_the_branch_where_it_was(self):
        self.built()
        tip = self.git("rev-parse", BRANCH)
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)
        self.git("tag", "-a", f"mp-v{THE_NEXT_RELEASE}", "-m", "x", "HEAD")

        result = self.branch_script("build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exists on another commit", result.stderr)
        self.assertEqual(self.git("rev-parse", BRANCH), tip)

    def test_a_tip_that_is_no_marketplace_commit_is_not_built_on(self):
        self.built()
        self.a_commit_on_the_branch("a hand-made commit")
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)

        result = self.branch_script("build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no marketplace commit", result.stderr)

    def test_versions_compare_by_number_not_by_text(self):
        for version in ("1.2.9", "1.2.10", "1.10.0"):
            self.write(A_PLUGIN_FILE, f"content of {version}")
            self.release(version)
            self.built(version)

        result = self.branch_script("build", BRANCH, "1.2.10")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("v1.2.10 is older", result.stderr)

    def test_a_local_branch_behind_the_published_one_continues_from_it(self):
        self.built()
        stale = self.git("rev-parse", BRANCH)
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)
        self.built(THE_NEXT_RELEASE)
        published = self.git("rev-parse", BRANCH)
        self.git("update-ref", f"refs/remotes/origin/{BRANCH}", published)
        self.git("update-ref", f"refs/heads/{BRANCH}", stale)
        self.write(A_PLUGIN_FILE, "the third content")
        self.release("1.2.5")

        self.built("1.2.5")

        self.assertEqual(self.git("rev-parse", f"{BRANCH}^"), published)

    def test_the_published_branch_is_read_from_the_push_remote(self):
        self.built()
        published = self.git("rev-parse", BRANCH)
        self.git("update-ref", "-d", f"refs/heads/{BRANCH}")
        self.git("config", "remote.pushDefault", "upstream")
        self.git("update-ref", f"refs/remotes/upstream/{BRANCH}", published)
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)

        self.built(THE_NEXT_RELEASE)

        self.assertEqual(self.git("rev-parse", f"{BRANCH}^"), published)

    def test_a_clone_without_the_branch_continues_the_published_one(self):
        self.built()
        self.push("--yes")
        published = self.git("rev-parse", BRANCH)
        self.git("update-ref", "-d", f"refs/heads/{BRANCH}")
        self.git("update-ref", f"refs/remotes/origin/{BRANCH}", published)
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)

        self.built(THE_NEXT_RELEASE)

        self.assertEqual(self.git("rev-parse", f"{BRANCH}^"), published)

    def test_a_branch_built_without_the_published_one_is_named_with_its_remedy(self):
        self.built()
        self.push("--yes")
        published = self.git("rev-parse", BRANCH)
        self.git("update-ref", "-d", f"refs/heads/{BRANCH}")
        self.git("update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)
        self.built(THE_NEXT_RELEASE)
        self.git("update-ref", f"refs/remotes/origin/{BRANCH}", published)

        result = self.branch_script("build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not build on origin", result.stderr)
        self.assertIn(f"git branch -D {BRANCH}", result.stderr)

        self.git("branch", "-D", BRANCH)
        self.git("tag", "-d", f"mp-v{THE_NEXT_RELEASE}")
        self.built(THE_NEXT_RELEASE)

        self.assertEqual(self.git("rev-parse", f"{BRANCH}^"), published)

    def test_a_version_without_a_release_tag_is_refused(self):
        result = self.branch_script("build", BRANCH, "9.9.9")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no release tag v9.9.9", result.stderr)

    def test_a_version_that_is_no_version_is_refused(self):
        result = self.branch_script("build", BRANCH, "1.2.3; echo x")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no MAJOR.MINOR.PATCH version", result.stderr)

    def test_a_release_cut_before_the_template_is_refused(self):
        self.git("rm", "-q", TEMPLATE)
        self.release("0.9.0")

        result = self.branch_script("build", BRANCH, "0.9.0")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("predates the marketplace branch", result.stderr)

    def test_the_index_and_the_working_tree_stay_as_they_were(self):
        self.built()

        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD"), "main")


class Check(BranchCase):
    def test_a_clone_without_the_branch_passes(self):
        result = self.branch_script("check", BRANCH)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("nothing to compare", result.stdout)

    def test_a_built_branch_passes(self):
        self.built()

        self.assertEqual(self.branch_script("check", BRANCH).returncode, 0)

    def test_a_branch_behind_the_latest_release_fails(self):
        self.built()
        self.release(THE_NEXT_RELEASE)

        result = self.branch_script("check", BRANCH)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"build {BRANCH} {THE_NEXT_RELEASE}", result.stderr)

    def test_a_commit_with_other_content_fails(self):
        self.built()
        self.a_commit_on_the_branch(f"marketplace v{A_RELEASE}")

        result = self.branch_script("check", BRANCH)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not hold the plugins", result.stderr)

    def test_a_commit_that_says_more_than_its_release_fails(self):
        self.built()
        tree = self.git("rev-parse", f"{BRANCH}^{{tree}}")
        message = f"{BRANCH} v{A_RELEASE}\n\nmore"
        commit = self.git("commit-tree", tree, "-m", message)
        self.git("update-ref", f"refs/heads/{BRANCH}", commit)
        result = self.branch_script("check", BRANCH)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("is no marketplace commit of", result.stderr)

    def test_a_commit_that_names_no_release_fails(self):
        self.built()
        self.a_commit_on_the_branch("a hand-made commit")

        self.assertNotEqual(self.branch_script("check", BRANCH).returncode, 0)


class Pushed(BranchCase):
    def test_the_branch_and_its_tag_are_pushed_with_the_release(self):
        self.built()

        result = self.push("--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.pushed_ref(f"refs/heads/{BRANCH}"), self.git("rev-parse", BRANCH)
        )
        self.assertNotEqual(self.pushed_tag(f"mp-v{A_RELEASE}"), "")
        self.assertNotEqual(self.pushed_tag(f"v{A_RELEASE}"), "")

    def test_the_list_names_the_branch_and_its_tag(self):
        self.built()

        result = self.push("--yes")

        self.assertIn(f"branch {BRANCH}", result.stdout)
        self.assertIn(f"tag mp-v{A_RELEASE}", result.stdout)

    def test_a_branch_the_remote_holds_is_not_pushed_again(self):
        self.built()
        self.push("--yes")

        result = self.push("--yes")

        self.assertIn("nothing to push", result.stdout)

    def test_a_new_release_without_its_branch_is_not_pushed(self):
        result = self.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"build {BRANCH} {A_RELEASE}", result.stderr)
        self.assertEqual(self.pushed_commit(), "")

    def test_a_clone_without_the_branch_pushes_later_commits(self):
        self.built()
        self.push("--yes")
        self.git("branch", "-D", BRANCH)
        self.write("notes.md", "a later commit")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "a later commit")

        result = self.push("--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.pushed_commit(), self.git("rev-parse", "HEAD"))

    def test_a_branch_with_other_content_is_refused_by_the_hook(self):
        self.built()
        self.a_commit_on_the_branch(f"marketplace v{A_RELEASE}")

        result = self.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.pushed_ref(f"refs/heads/{BRANCH}"), "")
        self.assertEqual(self.pushed_commit(), "")

    def test_a_bare_push_of_a_hand_made_branch_is_refused(self):
        self.built()
        self.push("--yes")
        self.a_commit_on_the_branch("a hand-made commit")

        result = self.git_fails("push", "origin", BRANCH)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not the content of a release", result.stderr)

    def test_a_slim_tag_on_a_commit_with_other_content_is_refused(self):
        self.built()
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)
        self.push("--yes")
        self.git("tag", "-a", f"mp-v{THE_NEXT_RELEASE}", "-m", "x", "HEAD")

        result = self.git_fails("push", "origin", f"mp-v{THE_NEXT_RELEASE}")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            f"does not hold the plugins of v{THE_NEXT_RELEASE}", result.stderr
        )
        self.assertEqual(self.pushed_ref(f"refs/tags/mp-v{THE_NEXT_RELEASE}"), "")

    def test_a_marketplace_commit_on_other_history_is_refused(self):
        self.built()
        tree = self.git("rev-parse", f"{BRANCH}^{{tree}}")
        commit = self.git(
            "commit-tree", tree, "-p", "HEAD", "-m", f"marketplace v{A_RELEASE}"
        )

        result = self.branch_script("verify", commit, f"refs/heads/{BRANCH}")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("carries a commit that is no marketplace commit", result.stderr)

    def test_an_earlier_commit_with_other_content_is_refused(self):
        tree = self.git("rev-parse", "HEAD^{tree}")
        root = self.git("commit-tree", tree, "-m", f"marketplace v{A_RELEASE}")
        self.git("update-ref", f"refs/heads/{BRANCH}", root)
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)
        self.built(THE_NEXT_RELEASE)

        result = self.branch_script("check", BRANCH)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"does not hold the plugins of v{A_RELEASE}", result.stderr)

    def test_a_slim_tag_on_another_release_s_commit_is_refused(self):
        self.built()
        commit = self.git("rev-parse", BRANCH)

        result = self.branch_script("verify", commit, "refs/tags/mp-v1.2.3")
        self.assertEqual(result.returncode, 0, result.stderr)
        tree = self.git("rev-parse", f"{BRANCH}^{{tree}}")
        other = self.git("commit-tree", tree, "-m", "marketplace v9.9.9")
        result = self.branch_script("verify", other, f"refs/tags/mp-v{A_RELEASE}")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"no marketplace commit of v{A_RELEASE}", result.stderr)

    def test_a_slim_tag_with_other_content_is_refused_without_the_hook(self):
        self.built()
        self.push("--yes")
        self.git("config", "--unset", "core.hooksPath")
        self.a_commit_on_the_branch(f"marketplace v{A_RELEASE}")
        self.git("push", "-q", "origin", BRANCH)
        self.git("tag", "-d", f"mp-v{A_RELEASE}")
        self._git(self.remote, "tag", "-d", f"mp-v{A_RELEASE}")
        self.git("tag", "-a", f"mp-v{A_RELEASE}", "-m", "x", BRANCH)
        self.commit("later")

        result = self.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"tag mp-v{A_RELEASE} is not the content", result.stderr)
        self.assertEqual(self.pushed_ref(f"refs/tags/mp-v{A_RELEASE}"), "")

    def test_a_branch_with_other_content_is_refused_without_the_hook(self):
        self.built()
        self.a_commit_on_the_branch(f"marketplace v{A_RELEASE}")
        self.git("config", "--unset", "core.hooksPath")

        result = self.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not the content of a release", result.stderr)
        self.assertEqual(self.pushed_ref(f"refs/heads/{BRANCH}"), "")
        self.assertEqual(self.battery_runs(), [])

    def test_a_remote_branch_this_clone_has_not_fetched_asks_for_a_fetch(self):
        self.built()
        self.push("--yes")
        published = self.git("rev-parse", BRANCH)
        other = self._git(
            self.remote,
            "commit-tree",
            f"{published}^{{tree}}",
            "-p",
            published,
            "-m",
            "x",
        )
        self._git(self.remote, "update-ref", f"refs/heads/{BRANCH}", other)
        self.commit("later")

        result = self.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("git fetch origin", result.stderr)

    def test_a_local_branch_behind_the_remote_one_does_not_stop_the_push(self):
        self.built()
        stale = self.git("rev-parse", BRANCH)
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)
        self.built(THE_NEXT_RELEASE)
        self.push("--yes")
        published = self.git("rev-parse", BRANCH)
        self.git("update-ref", f"refs/heads/{BRANCH}", stale)
        self.commit("later")

        result = self.push("--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.pushed_ref(f"refs/heads/{BRANCH}"), published)

    def test_a_remote_branch_the_local_one_does_not_build_on_stops_the_push(self):
        self.built()
        self.push("--yes")
        self.git("update-ref", "-d", f"refs/heads/{BRANCH}")
        self.git("tag", "-d", f"mp-v{A_RELEASE}")
        self.git("update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
        self.write(A_PLUGIN_FILE, "the next content")
        self.release(THE_NEXT_RELEASE)
        self.built(THE_NEXT_RELEASE)

        result = self.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not build on", result.stderr)
        self.assertIn(f"git branch -D {BRANCH}", result.stderr)
        self.assertEqual(len(self.battery_runs()), 1)


if __name__ == "__main__":
    unittest.main()
