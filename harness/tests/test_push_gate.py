#!/usr/bin/env python3
"""The push gate: one battery run per committed tree, and a push only after a green one.

Each test builds a scratch repository holding the real hook and the real push
script beside a stand-in battery, so both run unchanged. The
stand-in records every run outside the repository and takes its behavior from
marker files there.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT
from marks import parallel_safe

# Every test here writes only under its own temporary folder and only reads
# the repository, so the battery runs this script beside the others.
suite_mark = parallel_safe

REPO = ROOT.parent
HOOK = ".githooks/pre-push"
PUSH = "scripts/push.sh"
BATTERY = "harness/verify-harness.py"
BRANCH = "main"
RECORD = ".scratch/battery-pass"

STAND_IN_BATTERY = """#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

control = Path({control!r})
with (control / "runs").open("a") as runs:
    runs.write(" ".join(sys.argv[1:]) + "\\n")
if (control / "leave-a-file").exists():
    Path("left-by-the-battery").write_text("x")
if (control / "commit").exists():
    Path("made-by-the-battery").write_text("x")
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-q", "-m", "made by the battery"], check=True)
sys.exit(1 if (control / "fail").exists() else 0)
"""


def _git_env() -> dict[str, str]:
    # The battery can run under a real push, whose GIT_* variables would point
    # every git call below at the pushing repository.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@example.invalid",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@example.invalid",
    )
    return env


class PushGateCase(unittest.TestCase):
    def setUp(self):
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        self.control = base / "control"
        self.remote = base / "remote.git"
        self.work = base / "work"
        self.control.mkdir()
        self.env = _git_env()
        self._git(base, "init", "-q", "--bare", "-b", BRANCH, str(self.remote))
        self._git(base, "init", "-q", "-b", BRANCH, str(self.work))
        for script in (HOOK, PUSH):
            target = self.work / script
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / script, target)
        battery = self.work / BATTERY
        battery.parent.mkdir(parents=True)
        battery.write_text(STAND_IN_BATTERY.format(control=str(self.control)))
        battery.chmod(0o755)
        (self.work / ".gitignore").write_text(f"/{RECORD}\n")
        self._git(self.work, "config", "core.hooksPath", ".githooks")
        self._git(self.work, "remote", "add", "origin", str(self.remote))
        self.commit("first")

    def _git(self, cwd, *args):
        return subprocess.run(
            ["git", *args],
            cwd=cwd,
            env=self.env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def commit(self, name):
        (self.work / name).write_text(name)
        self._git(self.work, "add", "-A")
        self._git(self.work, "commit", "-q", "-m", name)

    def run_script(self, script, *args):
        return subprocess.run(
            ["sh", script, *args],
            cwd=self.work,
            env=self.env,
            # A battery run from a terminal would otherwise hand the script
            # that terminal, and its question would wait for an answer.
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )

    def push(self, *args):
        # The test process has no terminal, so --yes stands in for the answer.
        return self.run_script(PUSH, *args)

    def tag(self, name):
        self._git(self.work, "tag", "-a", name, "-m", name)

    def pushed_tag(self, name):
        return self.pushed_ref(f"refs/tags/{name}")

    def battery_runs(self):
        runs = self.control / "runs"
        return runs.read_text().splitlines() if runs.exists() else []

    def pushed_commit(self):
        return self.pushed_ref(f"refs/heads/{BRANCH}")

    def pushed_ref(self, ref):
        result = subprocess.run(
            ["git", "rev-parse", "--verify", "-q", ref],
            cwd=self.remote,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )
        return result.stdout.strip()


class Hook(PushGateCase):
    def hook(self):
        return self.run_script(HOOK)

    def bare_push(self, *refspecs):
        return subprocess.run(
            ["git", "push", "origin", *refspecs],
            cwd=self.work,
            env=self.env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_tree_with_no_recorded_pass_is_refused_without_a_battery_run(self):
        result = self.hook()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(PUSH, result.stderr)
        self.assertEqual(self.battery_runs(), [])

    def test_the_repository_ignores_the_record(self):
        # A record git tracked or reported would itself be a pending change,
        # and the hook would refuse every tree.
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", RECORD],
            cwd=REPO,
            env=self.env,
            check=False,
        )
        self.assertEqual(ignored.returncode, 0)

    def test_the_record_is_written_outside_the_git_directory(self):
        self.push("--yes")
        self.assertTrue((self.work / RECORD).is_file())
        self.assertEqual(self._git(self.work, "status", "--porcelain"), "")

    def test_a_pushed_tree_passes(self):
        self.push("--yes")
        self.assertEqual(self.hook().returncode, 0)

    def test_a_new_commit_is_refused(self):
        self.push("--yes")
        self.commit("second")
        self.assertNotEqual(self.hook().returncode, 0)

    def test_pending_changes_on_a_passed_tree_are_refused(self):
        self.push("--yes")
        (self.work / "pending").write_text("x")
        result = self.hook()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("pending changes", result.stderr)

    def test_a_red_battery_records_no_pass(self):
        (self.control / "fail").touch()
        self.push("--yes")
        self.assertNotEqual(self.hook().returncode, 0)

    def test_a_bare_git_push_of_an_unpassed_tree_is_rejected(self):
        result = self.bare_push(BRANCH)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(PUSH, result.stderr)
        self.assertEqual(self.pushed_commit(), "")

    def test_a_branch_outside_the_passed_history_is_refused(self):
        self.push("--yes")
        self._git(self.work, "checkout", "-q", "-b", "side")
        self.commit("aside")
        self._git(self.work, "checkout", "-q", BRANCH)
        result = self.bare_push("side")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refs/heads/side", result.stderr)
        self.assertEqual(self.pushed_ref("refs/heads/side"), "")

    def test_an_earlier_commit_is_refused_as_a_branch_tip(self):
        self.commit("second")
        self.push("--yes")
        self._git(self.work, "branch", "earlier", "HEAD~1")
        result = self.bare_push("earlier")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refs/heads/earlier", result.stderr)
        self.assertEqual(self.pushed_ref("refs/heads/earlier"), "")

    def test_a_tag_on_an_earlier_commit_is_pushed(self):
        self.commit("second")
        self.push("--yes")
        self._git(self.work, "tag", "-a", "v0.0.1", "-m", "v0.0.1", "HEAD~1")
        result = self.bare_push("v0.0.1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(self.pushed_ref("refs/tags/v0.0.1"), "")

    def test_a_tag_outside_the_passed_history_is_refused(self):
        self.push("--yes")
        self._git(self.work, "checkout", "-q", "-b", "side")
        self.commit("aside")
        self._git(self.work, "tag", "-a", "v9.9.9", "-m", "v9.9.9")
        self._git(self.work, "checkout", "-q", BRANCH)
        result = self.bare_push("v9.9.9")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.pushed_ref("refs/tags/v9.9.9"), "")

    def test_a_tracked_record_is_no_pass(self):
        self.push("--yes")
        self._git(self.work, "add", "-f", RECORD)
        self._git(self.work, "commit", "-q", "-m", "track the record")
        (self.work / RECORD).write_text(
            self._git(self.work, "rev-parse", "HEAD^{tree}") + "\n"
        )
        self._git(self.work, "add", "-f", RECORD)
        self._git(self.work, "commit", "-q", "-m", "a record for itself")
        result = self.hook()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("tracked", result.stderr)

    def test_a_record_behind_a_linked_folder_is_no_pass(self):
        elsewhere = self.control / "elsewhere"
        elsewhere.mkdir()
        (self.work / RECORD).parent.symlink_to(elsewhere)
        self._git(self.work, "add", "-f", ".scratch")
        self._git(self.work, "commit", "-q", "-m", "a link under the folder's name")
        (elsewhere / Path(RECORD).name).write_text(
            self._git(self.work, "rev-parse", "HEAD^{tree}") + "\n"
        )
        result = self.hook()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("link", result.stderr)

    def test_a_deletion_is_pushed(self):
        self.push("--yes")
        self._git(self.work, "branch", "gone", "HEAD")
        self.bare_push("gone")
        result = self.bare_push("--delete", "gone")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.pushed_ref("refs/heads/gone"), "")


class Push(PushGateCase):
    def test_a_green_tree_is_pushed_after_one_battery_run(self):
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.pushed_commit(), self._git(self.work, "rev-parse", "HEAD")
        )
        self.assertEqual(self.battery_runs(), ["--strict"])

    def test_the_list_names_each_commit_and_tag_the_remote_lacks(self):
        self.push("--yes")
        self.commit("second")
        self.commit("third")
        self.tag("v1.2.3")
        result = self.push("--yes")
        self.assertIn(f"branch {BRANCH}, 2 commit(s)", result.stdout)
        self.assertIn(" second\n", result.stdout)
        self.assertIn(" third\n", result.stdout)
        self.assertNotIn(" first\n", result.stdout)
        self.assertIn("tag v1.2.3", result.stdout)

    def test_a_release_tag_is_pushed_with_its_branch(self):
        self.tag("v1.2.3")
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.pushed_tag("v1.2.3"), self._git(self.work, "rev-parse", "v1.2.3")
        )

    def test_a_release_without_its_generated_branch_is_not_pushed(self):
        for name, marker in (
            ("marketplace", "harness/marketplace/branch-readme.md"),
            ("agent-team", "harness/agent-team-branch/branch-readme.md"),
        ):
            with self.subTest(branch=name):
                self.assertTrue((REPO / marker).is_file())
                path = self.work / marker
                path.parent.mkdir(parents=True)
                path.write_text("readme")
                self._git(self.work, "add", "-A")
                self._git(self.work, "commit", "-q", "-m", name)
                self.tag("v1.2.3")
                result = self.push("--yes")
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"no local branch {name}", result.stderr)
                self.assertEqual(self.pushed_commit(), "")
                self._git(self.work, "tag", "-d", "v1.2.3")
                self._git(self.work, "rm", "-q", marker)
                self._git(self.work, "commit", "-q", "-m", "without")

    def test_a_release_tag_left_behind_by_an_earlier_push_is_pushed(self):
        self.push("--yes")
        self.tag("v1.2.3")
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(self.pushed_tag("v1.2.3"), "")
        # The tree is the one already passed, so the battery did not run again.
        self.assertEqual(len(self.battery_runs()), 1)

    def test_a_new_commit_runs_the_battery_again(self):
        self.push("--yes")
        self.commit("second")
        self.push("--yes")
        self.assertEqual(len(self.battery_runs()), 2)

    def test_a_revert_to_the_passed_tree_needs_no_new_run(self):
        self.push("--yes")
        self.commit("second")
        self._git(self.work, "revert", "--no-edit", "HEAD")
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.battery_runs()), 1)

    def test_a_tag_that_is_no_release_tag_stays_local(self):
        self.tag("scratch")
        self.push("--yes")
        self.assertEqual(self.pushed_tag("scratch"), "")

    def test_a_release_tag_off_the_branch_stays_local(self):
        self.push("--yes")
        self._git(self.work, "checkout", "-q", "-b", "side")
        self.commit("aside")
        self.tag("v9.9.9")
        self._git(self.work, "checkout", "-q", BRANCH)
        self.commit("second")
        self.push("--yes")
        self.assertEqual(self.pushed_tag("v9.9.9"), "")

    def test_a_branch_new_to_the_remote_lists_only_its_own_commits(self):
        self.push("--yes")
        self._git(self.work, "checkout", "-q", "-b", "feature")
        self.commit("second")
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("branch feature, 1 commit(s)", result.stdout)
        self.assertNotIn(" first\n", result.stdout)

    def test_control_bytes_in_a_subject_never_reach_the_terminal(self):
        (self.work / "second").write_text("second")
        self._git(self.work, "add", "-A")
        self._git(self.work, "commit", "-q", "-m", "second\x1b[1A\x1b[2Kthird")
        result = self.push("--yes")
        self.assertIn("second[1A[2Kthird", result.stdout)
        self.assertNotIn("\x1b", result.stdout)

    def test_a_record_committed_as_a_link_is_never_written_through(self):
        victim = self.control / "victim"
        victim.write_text("untouched")
        (self.work / RECORD).parent.mkdir()
        (self.work / RECORD).symlink_to(victim)
        self._git(self.work, "add", "-f", RECORD)
        self._git(self.work, "commit", "-q", "-m", "a link under the record's name")
        result = self.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(victim.read_text(), "untouched")
        self.assertEqual(self.pushed_commit(), "")

    def test_a_folder_committed_as_a_link_is_never_written_through(self):
        elsewhere = self.control / "elsewhere"
        elsewhere.mkdir()
        (self.work / RECORD).parent.symlink_to(elsewhere)
        self._git(self.work, "add", "-f", ".scratch")
        self._git(self.work, "commit", "-q", "-m", "a link under the folder's name")
        result = self.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(elsewhere.iterdir()), [])
        self.assertEqual(self.pushed_commit(), "")

    def test_the_push_goes_to_the_remote_a_plain_push_would_use(self):
        other = self.remote.parent / "other.git"
        self._git(self.work, "init", "-q", "--bare", "-b", BRANCH, str(other))
        self._git(self.work, "remote", "add", "other", str(other))
        self._git(self.work, "config", "remote.pushDefault", "other")
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("push to other:", result.stdout)
        self.assertEqual(self.pushed_commit(), "")

    def test_a_branch_whose_remote_is_missing_is_named(self):
        self._git(self.work, "remote", "rename", "origin", "upstream")
        result = self.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no remote named 'origin'", result.stderr)
        self.assertEqual(self.battery_runs(), [])

    def test_nothing_to_push_runs_no_battery(self):
        self.push("--yes")
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("nothing to push", result.stdout)
        self.assertEqual(len(self.battery_runs()), 1)

    def test_without_a_terminal_or_yes_nothing_is_pushed(self):
        result = self.push()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"branch {BRANCH}, 1 commit(s)", result.stdout)
        self.assertEqual(self.battery_runs(), [])
        self.assertEqual(self.pushed_commit(), "")

    def test_a_remote_ahead_of_the_clone_stops_before_the_battery(self):
        self.push("--yes")
        self.commit("second")
        self.push("--yes")
        self._git(self.work, "reset", "-q", "--hard", "HEAD~1")
        self.commit("diverged")
        runs = len(self.battery_runs())
        result = self.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not build on", result.stderr)
        self.assertEqual(len(self.battery_runs()), runs)

    def test_pending_changes_are_refused_before_the_battery_runs(self):
        (self.work / "pending").write_text("x")
        result = self.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("pending changes", result.stderr)
        self.assertEqual(self.battery_runs(), [])
        self.assertEqual(self.pushed_commit(), "")

    def test_a_red_battery_pushes_nothing(self):
        (self.control / "fail").touch()
        result = self.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.pushed_commit(), "")

    def test_a_battery_that_leaves_changes_pushes_nothing(self):
        (self.control / "leave-a-file").touch()
        result = self.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("left changes", result.stderr)
        self.assertEqual(self.pushed_commit(), "")

    def test_a_commit_made_during_the_battery_pushes_nothing(self):
        (self.control / "commit").touch()
        result = self.push("--yes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("HEAD moved", result.stderr)
        self.assertEqual(self.pushed_commit(), "")
        self.assertFalse((self.work / RECORD).exists())

    def test_the_gate_runs_without_the_hook_installed(self):
        self._git(self.work, "config", "--unset", "core.hooksPath")
        result = self.push("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.battery_runs()), 1)

    def test_an_unknown_argument_is_refused(self):
        result = self.push("origin")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.pushed_commit(), "")


if __name__ == "__main__":
    unittest.main()
