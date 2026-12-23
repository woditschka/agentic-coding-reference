#!/usr/bin/env python3
"""The generated branches, shown on the marketplace one: one commit per release, and a push held to its tag.

Each test builds on the push gate's scratch repository, with the real branch
script beside the real hook and push script.
"""

import subprocess
import unittest

from gated_checkout import Checkout, a_gated_checkout, succeeded
from marks import parallel_safe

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


class MarketplaceBranch:
    """The generated branch of a checkout, and the steps that release and build it."""

    def __init__(self, checkout: Checkout) -> None:
        self.checkout = checkout

    def release(self, version):
        self.checkout.commit(f"release-{version}")
        self.checkout.tag(f"v{version}")

    def script(self, *args):
        return self.checkout.run_script(SCRIPT, *args)

    def build(self, version=A_RELEASE):
        succeeded(self.script("build", BRANCH, version))

    def files(self):
        return self.checkout.git("ls-tree", "-r", "--name-only", BRANCH).splitlines()

    def add_a_commit(self, subject):
        git = self.checkout.git
        tree = git("rev-parse", "HEAD^{tree}")
        commit = git("commit-tree", tree, "-p", BRANCH, "-m", subject)
        git("update-ref", f"refs/heads/{BRANCH}", commit)


def a_marketplace_branch(test: unittest.TestCase) -> MarketplaceBranch:
    """Return the branch of a checkout that holds one release and has built nothing yet."""
    checkout = a_gated_checkout(test)
    checkout.copy_from_the_reference(SCRIPT, TEMPLATE, IGNORES)
    checkout.write(".claude-plugin/marketplace.json", "{}")
    checkout.write(A_PLUGIN_FILE, "as released")
    checkout.write("LICENSE", "a license")
    checkout.write("docs/guide.md", "not a plugin file")
    branch = MarketplaceBranch(checkout)
    branch.release(A_RELEASE)
    return branch


class Build(unittest.TestCase):
    def setUp(self):
        self.branch = a_marketplace_branch(self)
        self.checkout = self.branch.checkout

    def test_the_branch_holds_the_plugins_the_license_and_a_readme(self):
        self.branch.build()

        self.assertEqual(self.branch.files(), BRANCH_FILES)

    def test_the_ignore_file_keeps_system_and_bytecode_files_out(self):
        self.branch.build()

        ignores = self.checkout.git("show", f"{BRANCH}:.gitignore").splitlines()
        for line in THE_BRANCH_IGNORES:
            self.assertIn(line, ignores)

    def test_a_release_cut_before_the_ignore_file_builds_without_it(self):
        self.checkout.git("rm", "-q", IGNORES)
        self.branch.release(THE_NEXT_RELEASE)

        self.branch.build(THE_NEXT_RELEASE)

        self.assertNotIn(".gitignore", self.branch.files())

    def test_a_release_without_the_plugins_in_its_tag_builds_them(self):
        self.branch.build()
        self.checkout.git("rm", "-rq", "plugins", ".claude-plugin")
        self.checkout.write(PACKAGER, A_PACKAGER)
        self.branch.release(THE_NEXT_RELEASE)
        self.checkout.write(PACKAGER, "raise SystemExit('the working tree was read')")

        self.branch.build(THE_NEXT_RELEASE)

        self.assertEqual(self.branch.files(), BRANCH_FILES)
        self.assertEqual(
            self.checkout.git("show", f"{BRANCH}:{A_PLUGIN_FILE}"), "as built"
        )
        mode = self.checkout.git("ls-tree", BRANCH, A_PLUGIN_FILE).split()[0]
        self.assertEqual(mode, "100755")
        self.assertEqual(self.branch.script("check", BRANCH).returncode, 0)

    def test_a_baseline_the_packager_writes_for_the_branch_is_carried_at_its_root(
        self,
    ):
        self.branch.build()
        self.checkout.git("rm", "-rq", "plugins", ".claude-plugin")
        writes_it = "(out / '.skillspector-baseline.yaml').write_text('version: 2')\n"
        self.checkout.write(PACKAGER, A_PACKAGER + writes_it)
        self.branch.release(THE_NEXT_RELEASE)

        self.branch.build(THE_NEXT_RELEASE)

        self.assertIn(".skillspector-baseline.yaml", self.branch.files())
        self.assertEqual(
            self.checkout.git("show", f"{BRANCH}:.skillspector-baseline.yaml"),
            "version: 2",
        )
        self.assertEqual(self.branch.script("check", BRANCH).returncode, 0)

    def test_an_export_holds_the_files_a_release_of_the_commit_would_ship(self):
        folder = self.checkout.work.parent / "exported"
        self.checkout.write("harness/VERSION", f"{A_RELEASE}\n")
        self.checkout.commit("a-stamped-version")

        result = self.branch.script("export", BRANCH, str(folder))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.branch.build()
        exported = sorted(
            path.relative_to(folder).as_posix()
            for path in folder.rglob("*")
            if path.is_file()
        )
        self.assertEqual(exported, self.branch.files())

    def test_the_user_s_line_endings_do_not_reach_the_built_plugins(self):
        self.checkout.git("rm", "-rq", "plugins", ".claude-plugin")
        copies_itself = A_PACKAGER.replace(
            '"as built"', "pathlib.Path(__file__).read_bytes().decode()"
        )
        self.checkout.write(PACKAGER, copies_itself)
        self.branch.release(THE_NEXT_RELEASE)
        self.checkout.git("config", "core.autocrlf", "true")

        self.branch.build(THE_NEXT_RELEASE)

        blob = subprocess.run(
            ["git", "cat-file", "blob", f"{BRANCH}:{A_PLUGIN_FILE}"],
            cwd=self.checkout.work,
            env=self.checkout.env,
            capture_output=True,
            check=True,
        )
        self.assertEqual(blob.stdout.decode(), copies_itself)

    def test_a_release_whose_plugins_do_not_build_changes_nothing(self):
        self.branch.build()
        before = self.checkout.git("rev-parse", BRANCH)
        self.checkout.git("rm", "-rq", "plugins", ".claude-plugin")
        self.checkout.write(PACKAGER, "raise SystemExit('a broken packager')")
        self.branch.release(THE_NEXT_RELEASE)

        result = self.branch.script("build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("a broken packager", result.stderr)
        self.assertEqual(self.checkout.git("rev-parse", BRANCH), before)

    def test_the_readme_names_the_release(self):
        self.branch.build()

        readme = self.checkout.git("show", f"{BRANCH}:README.md")
        self.assertIn(f"release {A_RELEASE}", readme)
        self.assertNotIn("{{", readme)

    def test_the_content_is_the_tag_s_not_the_working_tree_s(self):
        self.checkout.write(A_PLUGIN_FILE, "edited after the release")
        self.checkout.commit("later")

        self.branch.build()

        self.assertEqual(
            self.checkout.git("show", f"{BRANCH}:{A_PLUGIN_FILE}"), "as released"
        )

    def test_the_slim_tag_names_the_branch_commit(self):
        self.branch.build()

        self.assertEqual(
            self.checkout.git("rev-parse", f"mp-v{A_RELEASE}^{{commit}}"),
            self.checkout.git("rev-parse", BRANCH),
        )

    def test_a_second_build_of_one_release_changes_nothing(self):
        self.branch.build()
        first = self.checkout.git("rev-parse", BRANCH)

        self.branch.build()

        self.assertEqual(self.checkout.git("rev-parse", BRANCH), first)

    def test_the_next_release_is_one_commit_on_the_last(self):
        self.branch.build()
        first = self.checkout.git("rev-parse", BRANCH)
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)

        self.branch.build(THE_NEXT_RELEASE)

        self.assertEqual(self.checkout.git("rev-parse", f"{BRANCH}^"), first)
        self.assertEqual(
            self.checkout.git("show", f"{BRANCH}:{A_PLUGIN_FILE}"), "the next content"
        )

    def test_an_older_release_is_not_built_on_a_newer_one(self):
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)
        self.branch.build(THE_NEXT_RELEASE)
        tip = self.checkout.git("rev-parse", BRANCH)

        result = self.branch.script("build", BRANCH, A_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"v{A_RELEASE} is older", result.stderr)
        self.assertEqual(self.checkout.git("rev-parse", BRANCH), tip)

    def test_a_tag_on_another_commit_leaves_the_branch_where_it_was(self):
        self.branch.build()
        tip = self.checkout.git("rev-parse", BRANCH)
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)
        self.checkout.git("tag", "-a", f"mp-v{THE_NEXT_RELEASE}", "-m", "x", "HEAD")

        result = self.branch.script("build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exists on another commit", result.stderr)
        self.assertEqual(self.checkout.git("rev-parse", BRANCH), tip)

    def test_a_tip_that_is_no_marketplace_commit_is_not_built_on(self):
        self.branch.build()
        self.branch.add_a_commit("a hand-made commit")
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)

        result = self.branch.script("build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no marketplace commit", result.stderr)

    def test_versions_compare_by_number_not_by_text(self):
        for version in ("1.2.9", "1.2.10", "1.10.0"):
            self.checkout.write(A_PLUGIN_FILE, f"content of {version}")
            self.branch.release(version)
            self.branch.build(version)

        result = self.branch.script("build", BRANCH, "1.2.10")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("v1.2.10 is older", result.stderr)

    def test_a_local_branch_behind_the_published_one_continues_from_it(self):
        self.branch.build()
        stale = self.checkout.git("rev-parse", BRANCH)
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)
        self.branch.build(THE_NEXT_RELEASE)
        published = self.checkout.git("rev-parse", BRANCH)
        self.checkout.git("update-ref", f"refs/remotes/origin/{BRANCH}", published)
        self.checkout.git("update-ref", f"refs/heads/{BRANCH}", stale)
        self.checkout.write(A_PLUGIN_FILE, "the third content")
        self.branch.release("1.2.5")

        self.branch.build("1.2.5")

        self.assertEqual(self.checkout.git("rev-parse", f"{BRANCH}^"), published)

    def test_the_published_branch_is_read_from_the_push_remote(self):
        self.branch.build()
        published = self.checkout.git("rev-parse", BRANCH)
        self.checkout.git("update-ref", "-d", f"refs/heads/{BRANCH}")
        self.checkout.git("config", "remote.pushDefault", "upstream")
        self.checkout.git("update-ref", f"refs/remotes/upstream/{BRANCH}", published)
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)

        self.branch.build(THE_NEXT_RELEASE)

        self.assertEqual(self.checkout.git("rev-parse", f"{BRANCH}^"), published)

    def test_a_clone_without_the_branch_continues_the_published_one(self):
        self.branch.build()
        self.checkout.push("--yes")
        published = self.checkout.git("rev-parse", BRANCH)
        self.checkout.git("update-ref", "-d", f"refs/heads/{BRANCH}")
        self.checkout.git("update-ref", f"refs/remotes/origin/{BRANCH}", published)
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)

        self.branch.build(THE_NEXT_RELEASE)

        self.assertEqual(self.checkout.git("rev-parse", f"{BRANCH}^"), published)

    def test_a_branch_built_without_the_published_one_is_named_with_its_remedy(self):
        self.branch.build()
        self.checkout.push("--yes")
        published = self.checkout.git("rev-parse", BRANCH)
        self.checkout.git("update-ref", "-d", f"refs/heads/{BRANCH}")
        self.checkout.git("update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)
        self.branch.build(THE_NEXT_RELEASE)
        self.checkout.git("update-ref", f"refs/remotes/origin/{BRANCH}", published)

        result = self.branch.script("build", BRANCH, THE_NEXT_RELEASE)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not build on origin", result.stderr)
        self.assertIn(f"git branch -D {BRANCH}", result.stderr)

        self.checkout.git("branch", "-D", BRANCH)
        self.checkout.git("tag", "-d", f"mp-v{THE_NEXT_RELEASE}")
        self.branch.build(THE_NEXT_RELEASE)

        self.assertEqual(self.checkout.git("rev-parse", f"{BRANCH}^"), published)

    def test_a_version_without_a_release_tag_is_refused(self):
        result = self.branch.script("build", BRANCH, "9.9.9")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no release tag v9.9.9", result.stderr)

    def test_a_version_that_is_no_version_is_refused(self):
        result = self.branch.script("build", BRANCH, "1.2.3; echo x")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no MAJOR.MINOR.PATCH version", result.stderr)

    def test_a_release_cut_before_the_template_is_refused(self):
        self.checkout.git("rm", "-q", TEMPLATE)
        self.branch.release("0.9.0")

        result = self.branch.script("build", BRANCH, "0.9.0")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("predates the marketplace branch", result.stderr)

    def test_the_index_and_the_working_tree_stay_as_they_were(self):
        self.branch.build()

        self.assertEqual(self.checkout.git("status", "--porcelain"), "")
        self.assertEqual(self.checkout.git("symbolic-ref", "--short", "HEAD"), "main")


class Check(unittest.TestCase):
    def setUp(self):
        self.branch = a_marketplace_branch(self)
        self.checkout = self.branch.checkout

    def test_a_clone_without_the_branch_passes(self):
        result = self.branch.script("check", BRANCH)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("nothing to compare", result.stdout)

    def test_a_built_branch_passes(self):
        self.branch.build()

        self.assertEqual(self.branch.script("check", BRANCH).returncode, 0)

    def test_a_branch_behind_the_latest_release_fails(self):
        self.branch.build()
        self.branch.release(THE_NEXT_RELEASE)

        result = self.branch.script("check", BRANCH)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"build {BRANCH} {THE_NEXT_RELEASE}", result.stderr)

    def test_a_commit_with_other_content_fails(self):
        self.branch.build()
        self.branch.add_a_commit(f"marketplace v{A_RELEASE}")

        result = self.branch.script("check", BRANCH)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not hold the plugins", result.stderr)

    def test_a_commit_that_says_more_than_its_release_fails(self):
        self.branch.build()
        tree = self.checkout.git("rev-parse", f"{BRANCH}^{{tree}}")
        message = f"{BRANCH} v{A_RELEASE}\n\nmore"
        commit = self.checkout.git("commit-tree", tree, "-m", message)
        self.checkout.git("update-ref", f"refs/heads/{BRANCH}", commit)
        result = self.branch.script("check", BRANCH)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("is no marketplace commit of", result.stderr)

    def test_a_commit_that_names_no_release_fails(self):
        self.branch.build()
        self.branch.add_a_commit("a hand-made commit")

        self.assertNotEqual(self.branch.script("check", BRANCH).returncode, 0)


class Pushed(unittest.TestCase):
    def setUp(self):
        self.branch = a_marketplace_branch(self)
        self.checkout = self.branch.checkout

    def test_the_branch_and_its_tag_are_pushed_with_the_release(self):
        self.branch.build()

        result = self.checkout.push("--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.checkout.pushed_ref(f"refs/heads/{BRANCH}"),
            self.checkout.git("rev-parse", BRANCH),
        )
        self.assertNotEqual(self.checkout.pushed_tag(f"mp-v{A_RELEASE}"), "")
        self.assertNotEqual(self.checkout.pushed_tag(f"v{A_RELEASE}"), "")

    def test_the_list_names_the_branch_and_its_tag(self):
        self.branch.build()

        result = self.checkout.push("--yes")

        self.assertIn(f"branch {BRANCH}", result.stdout)
        self.assertIn(f"tag mp-v{A_RELEASE}", result.stdout)

    def test_a_branch_the_remote_holds_is_not_pushed_again(self):
        self.branch.build()
        self.checkout.push("--yes")

        result = self.checkout.push("--yes")

        self.assertIn("nothing to push", result.stdout)

    def test_a_new_release_without_its_branch_is_not_pushed(self):
        result = self.checkout.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"build {BRANCH} {A_RELEASE}", result.stderr)
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_clone_without_the_branch_pushes_later_commits(self):
        self.branch.build()
        self.checkout.push("--yes")
        self.checkout.git("branch", "-D", BRANCH)
        self.checkout.write("notes.md", "a later commit")
        self.checkout.git("add", "-A")
        self.checkout.git("commit", "-q", "-m", "a later commit")

        result = self.checkout.push("--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.checkout.pushed_commit(), self.checkout.git("rev-parse", "HEAD")
        )

    def test_a_branch_with_other_content_is_refused_by_the_hook(self):
        self.branch.build()
        self.branch.add_a_commit(f"marketplace v{A_RELEASE}")

        result = self.checkout.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.checkout.pushed_ref(f"refs/heads/{BRANCH}"), "")
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_bare_push_of_a_hand_made_branch_is_refused(self):
        self.branch.build()
        self.checkout.push("--yes")
        self.branch.add_a_commit("a hand-made commit")

        result = self.checkout.try_git("push", "origin", BRANCH)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not the content of a release", result.stderr)

    def test_a_slim_tag_on_a_commit_with_other_content_is_refused(self):
        self.branch.build()
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)
        self.checkout.push("--yes")
        self.checkout.git("tag", "-a", f"mp-v{THE_NEXT_RELEASE}", "-m", "x", "HEAD")

        result = self.checkout.try_git("push", "origin", f"mp-v{THE_NEXT_RELEASE}")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            f"does not hold the plugins of v{THE_NEXT_RELEASE}", result.stderr
        )
        self.assertEqual(
            self.checkout.pushed_ref(f"refs/tags/mp-v{THE_NEXT_RELEASE}"), ""
        )

    def test_a_marketplace_commit_on_other_history_is_refused(self):
        self.branch.build()
        tree = self.checkout.git("rev-parse", f"{BRANCH}^{{tree}}")
        commit = self.checkout.git(
            "commit-tree", tree, "-p", "HEAD", "-m", f"marketplace v{A_RELEASE}"
        )

        result = self.branch.script("verify", commit, f"refs/heads/{BRANCH}")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("carries a commit that is no marketplace commit", result.stderr)

    def test_an_earlier_commit_with_other_content_is_refused(self):
        tree = self.checkout.git("rev-parse", "HEAD^{tree}")
        root = self.checkout.git("commit-tree", tree, "-m", f"marketplace v{A_RELEASE}")
        self.checkout.git("update-ref", f"refs/heads/{BRANCH}", root)
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)
        self.branch.build(THE_NEXT_RELEASE)

        result = self.branch.script("check", BRANCH)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"does not hold the plugins of v{A_RELEASE}", result.stderr)

    def test_a_slim_tag_on_another_release_s_commit_is_refused(self):
        self.branch.build()
        commit = self.checkout.git("rev-parse", BRANCH)

        result = self.branch.script("verify", commit, "refs/tags/mp-v1.2.3")
        self.assertEqual(result.returncode, 0, result.stderr)
        tree = self.checkout.git("rev-parse", f"{BRANCH}^{{tree}}")
        other = self.checkout.git("commit-tree", tree, "-m", "marketplace v9.9.9")
        result = self.branch.script("verify", other, f"refs/tags/mp-v{A_RELEASE}")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"no marketplace commit of v{A_RELEASE}", result.stderr)

    def test_a_slim_tag_with_other_content_is_refused_without_the_hook(self):
        self.branch.build()
        self.checkout.push("--yes")
        self.checkout.git("config", "--unset", "core.hooksPath")
        self.branch.add_a_commit(f"marketplace v{A_RELEASE}")
        self.checkout.git("push", "-q", "origin", BRANCH)
        self.checkout.git("tag", "-d", f"mp-v{A_RELEASE}")
        self.checkout.git("tag", "-d", f"mp-v{A_RELEASE}", cwd=self.checkout.remote)
        self.checkout.git("tag", "-a", f"mp-v{A_RELEASE}", "-m", "x", BRANCH)
        self.checkout.commit("later")

        result = self.checkout.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"tag mp-v{A_RELEASE} is not the content", result.stderr)
        self.assertEqual(self.checkout.pushed_ref(f"refs/tags/mp-v{A_RELEASE}"), "")

    def test_a_branch_with_other_content_is_refused_without_the_hook(self):
        self.branch.build()
        self.branch.add_a_commit(f"marketplace v{A_RELEASE}")
        self.checkout.git("config", "--unset", "core.hooksPath")

        result = self.checkout.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not the content of a release", result.stderr)
        self.assertEqual(self.checkout.pushed_ref(f"refs/heads/{BRANCH}"), "")
        self.assertEqual(self.checkout.battery_runs(), [])

    def test_a_remote_branch_this_clone_has_not_fetched_asks_for_a_fetch(self):
        self.branch.build()
        self.checkout.push("--yes")
        published = self.checkout.git("rev-parse", BRANCH)
        other = self.checkout.git(
            "commit-tree",
            f"{published}^{{tree}}",
            "-p",
            published,
            "-m",
            "x",
            cwd=self.checkout.remote,
        )
        self.checkout.git(
            "update-ref", f"refs/heads/{BRANCH}", other, cwd=self.checkout.remote
        )
        self.checkout.commit("later")

        result = self.checkout.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("git fetch origin", result.stderr)

    def test_a_local_branch_behind_the_remote_one_does_not_stop_the_push(self):
        self.branch.build()
        stale = self.checkout.git("rev-parse", BRANCH)
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)
        self.branch.build(THE_NEXT_RELEASE)
        self.checkout.push("--yes")
        published = self.checkout.git("rev-parse", BRANCH)
        self.checkout.git("update-ref", f"refs/heads/{BRANCH}", stale)
        self.checkout.commit("later")

        result = self.checkout.push("--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.checkout.pushed_ref(f"refs/heads/{BRANCH}"), published)

    def test_a_remote_branch_the_local_one_does_not_build_on_stops_the_push(self):
        self.branch.build()
        self.checkout.push("--yes")
        self.checkout.git("update-ref", "-d", f"refs/heads/{BRANCH}")
        self.checkout.git("tag", "-d", f"mp-v{A_RELEASE}")
        self.checkout.git("update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
        self.checkout.write(A_PLUGIN_FILE, "the next content")
        self.branch.release(THE_NEXT_RELEASE)
        self.branch.build(THE_NEXT_RELEASE)

        result = self.checkout.push("--yes")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not build on", result.stderr)
        self.assertIn(f"git branch -D {BRANCH}", result.stderr)
        self.assertEqual(len(self.checkout.battery_runs()), 1)


if __name__ == "__main__":
    unittest.main()
