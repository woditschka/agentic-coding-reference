#!/usr/bin/env python3
"""The push gate: one battery run per committed tree, and a push only after a green one.

Each test holds the scratch repository of gated_checkout.py.
"""

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from _loader import ROOT
from gated_checkout import BRANCH, HOOK, PUSH, RECORD, REPO, a_gated_checkout
from marks import parallel_safe

sys.path.insert(0, str(ROOT))
from verify_harness import battery

# Every test here writes only under its own temporary folder and only reads
# the repository, so the battery runs this script beside the others.
suite_mark = parallel_safe

A_FORGOTTEN_FILE = "forgotten"


class Hook(unittest.TestCase):
    def setUp(self):
        self.checkout = a_gated_checkout(self)

    def hook(self):
        return self.checkout.run_script(HOOK)

    def bare_push(self, *refspecs):
        return self.checkout.try_git("push", "origin", *refspecs)

    def test_a_tree_with_no_recorded_pass_is_refused_without_a_battery_run(self):
        result = self.hook()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(PUSH, result.stderr)
        self.assertEqual(self.checkout.battery_runs(), [])

    def test_the_repository_ignores_the_record(self):
        # A record git tracked or reported would itself be a pending change,
        # and the hook would refuse every tree.
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", RECORD],
            cwd=REPO,
            env=self.checkout.env,
            check=False,
        )
        self.assertEqual(ignored.returncode, 0)

    def test_the_record_is_written_outside_the_git_directory(self):
        self.checkout.push("--yes")
        self.assertTrue((self.checkout.work / RECORD).is_file())
        self.assertEqual(self.checkout.git("status", "--porcelain"), "")

    def test_a_pushed_tree_passes(self):
        self.checkout.push("--yes")
        self.assertEqual(self.hook().returncode, 0)

    def test_a_new_commit_is_refused(self):
        self.checkout.push("--yes")
        self.checkout.commit("second")
        self.assertNotEqual(self.hook().returncode, 0)

    def test_pending_changes_on_a_passed_tree_are_refused(self):
        self.checkout.push("--yes")
        (self.checkout.work / "pending").write_text("x")
        result = self.hook()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("pending changes", result.stderr)

    def test_a_red_battery_records_no_pass(self):
        (self.checkout.control / "fail").touch()
        self.checkout.push("--yes")
        self.assertNotEqual(self.hook().returncode, 0)

    def test_a_bare_git_push_of_an_unpassed_tree_is_rejected(self):
        result = self.bare_push(BRANCH)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(PUSH, result.stderr)
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_branch_outside_the_passed_history_is_refused(self):
        self.checkout.push("--yes")
        self.checkout.git("checkout", "-q", "-b", "side")
        self.checkout.commit("aside")
        self.checkout.git("checkout", "-q", BRANCH)
        result = self.bare_push("side")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refs/heads/side", result.stderr)
        self.assertEqual(self.checkout.pushed_ref("refs/heads/side"), "")

    def test_an_earlier_commit_is_refused_as_a_branch_tip(self):
        self.checkout.commit("second")
        self.checkout.push("--yes")
        self.checkout.git("branch", "earlier", "HEAD~1")
        result = self.bare_push("earlier")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refs/heads/earlier", result.stderr)
        self.assertEqual(self.checkout.pushed_ref("refs/heads/earlier"), "")

    def test_a_tag_on_an_earlier_commit_is_pushed(self):
        self.checkout.commit("second")
        self.checkout.push("--yes")
        self.checkout.git("tag", "-a", "v0.0.1", "-m", "v0.0.1", "HEAD~1")
        result = self.bare_push("v0.0.1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(self.checkout.pushed_ref("refs/tags/v0.0.1"), "")

    def test_a_tag_outside_the_passed_history_is_refused(self):
        self.checkout.push("--yes")
        self.checkout.git("checkout", "-q", "-b", "side")
        self.checkout.commit("aside")
        self.checkout.git("tag", "-a", "v9.9.9", "-m", "v9.9.9")
        self.checkout.git("checkout", "-q", BRANCH)
        result = self.bare_push("v9.9.9")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.checkout.pushed_ref("refs/tags/v9.9.9"), "")

    def test_a_tracked_record_is_no_pass(self):
        self.checkout.push("--yes")
        self.checkout.git("add", "-f", RECORD)
        self.checkout.git("commit", "-q", "-m", "track the record")
        (self.checkout.work / RECORD).write_text(
            self.checkout.git("rev-parse", "HEAD^{tree}") + "\n"
        )
        self.checkout.git("add", "-f", RECORD)
        self.checkout.git("commit", "-q", "-m", "a record for itself")
        result = self.hook()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("tracked", result.stderr)

    def test_a_record_behind_a_linked_folder_is_no_pass(self):
        elsewhere = self.checkout.control / "elsewhere"
        elsewhere.mkdir()
        (self.checkout.work / RECORD).parent.symlink_to(elsewhere)
        self.checkout.git("add", "-f", ".scratch")
        self.checkout.git("commit", "-q", "-m", "a link under the folder's name")
        (elsewhere / Path(RECORD).name).write_text(
            self.checkout.git("rev-parse", "HEAD^{tree}") + "\n"
        )
        result = self.hook()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("link", result.stderr)

    def test_a_deletion_is_pushed(self):
        self.checkout.push("--yes")
        self.checkout.git("branch", "gone", "HEAD")
        self.bare_push("gone")
        result = self.bare_push("--delete", "gone")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.checkout.pushed_ref("refs/heads/gone"), "")


class HiddenUntrackedFiles(unittest.TestCase):
    """A checkout whose git setting keeps untracked files out of a plain status."""

    def setUp(self):
        self.checkout = a_gated_checkout(self)
        self.checkout.push("--yes")
        self.checkout.git("config", "status.showUntrackedFiles", "no")
        (self.checkout.work / A_FORGOTTEN_FILE).write_text("x")

    def test_the_push_refuses_the_tree_as_one_with_pending_changes(self):
        result = self.checkout.push("--yes")

        self.assertIn("pending changes", result.stderr)

    def test_the_hook_refuses_the_tree_as_one_with_pending_changes(self):
        result = self.checkout.run_script(HOOK)

        self.assertIn("pending changes", result.stderr)

    def test_the_battery_reads_the_file_as_a_pending_change(self):
        with (
            mock.patch.object(battery, "ROOT", self.checkout.work),
            mock.patch.dict("os.environ", self.checkout.env, clear=True),
        ):
            status = battery.git_status()

        self.assertIn(A_FORGOTTEN_FILE, status)


class Push(unittest.TestCase):
    def setUp(self):
        self.checkout = a_gated_checkout(self)

    def test_a_green_tree_is_pushed_after_one_battery_run(self):
        result = self.checkout.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.checkout.pushed_commit(), self.checkout.git("rev-parse", "HEAD")
        )
        self.assertEqual(self.checkout.battery_runs(), ["--strict"])

    def test_the_list_names_each_commit_and_tag_the_remote_lacks(self):
        self.checkout.push("--yes")
        self.checkout.commit("second")
        self.checkout.commit("third")
        self.checkout.tag("v1.2.3")
        result = self.checkout.push("--yes")
        self.assertIn(f"branch {BRANCH}, 2 commit(s)", result.stdout)
        self.assertIn(" second\n", result.stdout)
        self.assertIn(" third\n", result.stdout)
        self.assertNotIn(" first\n", result.stdout)
        self.assertIn("tag v1.2.3", result.stdout)

    def test_a_release_tag_is_pushed_with_its_branch_as_it_was_listed(self):
        self.checkout.tag("v1.2.3")
        listed = self.checkout.git("rev-parse", "v1.2.3")
        self.checkout.retag_during_the_battery("v1.2.3")

        result = self.checkout.push("--yes")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.checkout.pushed_tag("v1.2.3"), listed)

    def test_a_release_without_its_generated_branch_is_not_pushed(self):
        for name, marker in (
            ("marketplace", "harness/marketplace/branch-readme.md"),
            ("agent-team", "harness/agent-team-branch/branch-readme.md"),
        ):
            with self.subTest(branch=name):
                self.assertTrue((REPO / marker).is_file())
                path = self.checkout.work / marker
                path.parent.mkdir(parents=True)
                path.write_text("readme")
                self.checkout.git("add", "-A")
                self.checkout.git("commit", "-q", "-m", name)
                self.checkout.tag("v1.2.3")
                result = self.checkout.push("--yes")
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"no local branch {name}", result.stderr)
                self.assertEqual(self.checkout.pushed_commit(), "")
                self.checkout.git("tag", "-d", "v1.2.3")
                self.checkout.git("rm", "-q", marker)
                self.checkout.git("commit", "-q", "-m", "without")

    def test_a_release_tag_left_behind_by_an_earlier_push_is_pushed(self):
        self.checkout.push("--yes")
        self.checkout.tag("v1.2.3")
        result = self.checkout.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(self.checkout.pushed_tag("v1.2.3"), "")
        # The tree is the one already passed, so the battery did not run again.
        self.assertEqual(len(self.checkout.battery_runs()), 1)

    def test_a_new_commit_runs_the_battery_again(self):
        self.checkout.push("--yes")
        self.checkout.commit("second")
        self.checkout.push("--yes")
        self.assertEqual(len(self.checkout.battery_runs()), 2)

    def test_a_revert_to_the_passed_tree_needs_no_new_run(self):
        self.checkout.push("--yes")
        self.checkout.commit("second")
        self.checkout.git("revert", "--no-edit", "HEAD")
        result = self.checkout.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.checkout.battery_runs()), 1)

    def test_a_tag_that_is_no_release_tag_stays_local(self):
        self.checkout.tag("scratch")
        self.checkout.push("--yes")
        self.assertEqual(self.checkout.pushed_tag("scratch"), "")

    def test_a_tag_git_is_set_to_send_along_stays_local_too(self):
        self.checkout.git("config", "push.followTags", "true")
        self.checkout.tag("scratch")

        self.checkout.push("--yes")

        self.assertNotEqual(self.checkout.pushed_commit(), "")
        self.assertEqual(self.checkout.pushed_tag("scratch"), "")

    def test_a_release_tag_off_the_branch_stays_local(self):
        self.checkout.push("--yes")
        self.checkout.git("checkout", "-q", "-b", "side")
        self.checkout.commit("aside")
        self.checkout.tag("v9.9.9")
        self.checkout.git("checkout", "-q", BRANCH)
        self.checkout.commit("second")
        self.checkout.push("--yes")
        self.assertEqual(self.checkout.pushed_tag("v9.9.9"), "")

    def test_a_branch_new_to_the_remote_lists_only_its_own_commits(self):
        self.checkout.push("--yes")
        self.checkout.git("checkout", "-q", "-b", "feature")
        self.checkout.commit("second")
        result = self.checkout.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("branch feature, 1 commit(s)", result.stdout)
        self.assertNotIn(" first\n", result.stdout)

    def test_control_bytes_in_a_subject_never_reach_the_terminal(self):
        (self.checkout.work / "second").write_text("second")
        self.checkout.git("add", "-A")
        self.checkout.git("commit", "-q", "-m", "second\x1b[1A\x1b[2Kthird")
        result = self.checkout.push("--yes")
        self.assertIn("second[1A[2Kthird", result.stdout)
        self.assertNotIn("\x1b", result.stdout)

    def test_a_record_committed_as_a_link_is_never_written_through(self):
        victim = self.checkout.control / "victim"
        victim.write_text("untouched")
        (self.checkout.work / RECORD).parent.mkdir()
        (self.checkout.work / RECORD).symlink_to(victim)
        self.checkout.git("add", "-f", RECORD)
        self.checkout.git("commit", "-q", "-m", "a link under the record's name")
        result = self.checkout.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(victim.read_text(), "untouched")
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_folder_committed_as_a_link_is_never_written_through(self):
        elsewhere = self.checkout.control / "elsewhere"
        elsewhere.mkdir()
        (self.checkout.work / RECORD).parent.symlink_to(elsewhere)
        self.checkout.git("add", "-f", ".scratch")
        self.checkout.git("commit", "-q", "-m", "a link under the folder's name")
        result = self.checkout.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(elsewhere.iterdir()), [])
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_the_push_goes_to_the_remote_a_plain_push_would_use(self):
        other = self.checkout.remote.parent / "other.git"
        self.checkout.git("init", "-q", "--bare", "-b", BRANCH, str(other))
        self.checkout.git("remote", "add", "other", str(other))
        self.checkout.git("config", "remote.pushDefault", "other")
        result = self.checkout.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("push to other:", result.stdout)
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_branch_whose_remote_is_missing_is_named(self):
        self.checkout.git("remote", "rename", "origin", "upstream")
        result = self.checkout.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no remote named 'origin'", result.stderr)
        self.assertEqual(self.checkout.battery_runs(), [])

    def test_nothing_to_push_runs_no_battery(self):
        self.checkout.push("--yes")
        result = self.checkout.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("nothing to push", result.stdout)
        self.assertEqual(len(self.checkout.battery_runs()), 1)

    def test_without_a_terminal_or_yes_nothing_is_pushed(self):
        result = self.checkout.push()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"branch {BRANCH}, 1 commit(s)", result.stdout)
        self.assertEqual(self.checkout.battery_runs(), [])
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_remote_ahead_of_the_clone_stops_before_the_battery(self):
        self.checkout.push("--yes")
        self.checkout.commit("second")
        self.checkout.push("--yes")
        self.checkout.git("reset", "-q", "--hard", "HEAD~1")
        self.checkout.commit("diverged")
        runs = len(self.checkout.battery_runs())
        result = self.checkout.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not build on", result.stderr)
        self.assertEqual(len(self.checkout.battery_runs()), runs)

    def test_pending_changes_are_refused_before_the_battery_runs(self):
        (self.checkout.work / "pending").write_text("x")
        result = self.checkout.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("pending changes", result.stderr)
        self.assertEqual(self.checkout.battery_runs(), [])
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_red_battery_pushes_nothing(self):
        (self.checkout.control / "fail").touch()
        result = self.checkout.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_battery_that_leaves_changes_pushes_nothing(self):
        (self.checkout.control / "leave-a-file").touch()
        result = self.checkout.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("left changes", result.stderr)
        self.assertEqual(self.checkout.pushed_commit(), "")

    def test_a_commit_made_during_the_battery_pushes_nothing(self):
        (self.checkout.control / "commit").touch()
        result = self.checkout.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("HEAD moved", result.stderr)
        self.assertEqual(self.checkout.pushed_commit(), "")
        self.assertFalse((self.checkout.work / RECORD).exists())

    def test_a_commit_dropped_after_the_list_was_built_is_not_pushed(self):
        self.checkout.push("--yes")
        passed = self.checkout.pushed_commit()
        self.checkout.commit("second")
        # Without the hook, which holds a branch to the checked-out commit.
        self.checkout.git("config", "--unset", "core.hooksPath")
        self.checkout.move_head_during_the_evaluation(passed)

        result = self.checkout.push("--yes")

        self.assertIn("HEAD moved", result.stderr)
        self.assertEqual(self.checkout.pushed_commit(), passed)

    def test_the_gate_runs_without_the_hook_installed(self):
        self.checkout.git("config", "--unset", "core.hooksPath")
        result = self.checkout.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.checkout.battery_runs()), 1)

    def test_an_unknown_argument_is_refused(self):
        result = self.checkout.push("origin")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.checkout.pushed_commit(), "")


if __name__ == "__main__":
    unittest.main()
