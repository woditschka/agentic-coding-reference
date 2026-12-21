"""The gate checkout run as a project runs it: the one folder it makes, and the folders it never removes."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENTRY = Path(__file__).resolve().parent.parent / "gate_checkout.py"
REHEARSAL = {
    "GIT_AUTHOR_NAME": "rehearsal",
    "GIT_AUTHOR_EMAIL": "rehearsal@invalid",
    "GIT_COMMITTER_NAME": "rehearsal",
    "GIT_COMMITTER_EMAIL": "rehearsal@invalid",
}
HOOK = "#!/bin/sh\ntouch ../hook-ran\n"


@unittest.skipIf(shutil.which("git") is None, "git required")
class ARehearsedCommit(unittest.TestCase):
    """A repository with one commit on main and one commit no ref reaches."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.top = Path(holder.name).resolve()
        self.repo, self.folder = self.top / "repo", self.top / "gate"
        self.repo.mkdir()
        for args in (
            ("init", "-q", "-b", "main"),
            ("config", "user.email", "t@example.invalid"),
            ("config", "user.name", "t"),
            ("config", "commit.gpgsign", "false"),
        ):
            self.git(*args)
        (self.repo / "a.txt").write_text("a\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "one")
        self.head = self.git("rev-parse", "HEAD")
        tree = self.git("rev-parse", "HEAD^{tree}")
        self.by_hand = self.git("commit-tree", tree, "-p", self.head, "-m", "mine")
        self.rehearsed = subprocess.run(
            ["git", "commit-tree", tree, "-p", self.head, "-m", "rehearsed"],
            cwd=self.repo,
            check=True,
            capture_output=True,
            text=True,
            env={**os.environ, **REHEARSAL},
        ).stdout.strip()

    def git(self, *args, cwd=None):
        done = subprocess.run(
            ["git", *args],
            cwd=cwd or self.repo,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    def run_it(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(ENTRY), *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )

    def add(self, commit=None, folder=None):
        return self.run_it(
            "add",
            "--commit",
            commit or self.rehearsed,
            "--at",
            str(folder or self.folder),
        )

    def remove(self, folder=None):
        return self.run_it("remove", "--at", str(folder or self.folder))

    def test_a_rehearsed_commit_is_checked_out_detached_and_no_ref_changes(self):
        refs = self.git("for-each-ref")
        done = self.add()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((self.folder / "a.txt").read_text(encoding="utf-8"), "a\n")
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=self.folder), self.rehearsed)
        self.assertEqual(
            (self.git("for-each-ref"), self.git("rev-parse", "HEAD")), (refs, self.head)
        )

    def test_the_checkout_runs_no_hook(self):
        hook = self.repo / ".git" / "hooks" / "post-checkout"
        hook.write_text(HOOK, encoding="utf-8")
        hook.chmod(0o755)
        self.add()
        self.assertFalse((self.top / "hook-ran").exists())

    def test_a_checkout_is_removed_with_what_the_gate_left(self):
        self.add()
        (self.folder / "left-by-the-gate.txt").write_text("x\n", encoding="utf-8")
        done = self.remove()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(self.folder.exists())
        self.assertEqual(len(self.git("worktree", "list").splitlines()), 1)

    def test_a_commit_a_branch_reaches_is_refused(self):
        done = self.add(commit=self.head)
        self.assertEqual(done.returncode, 1)
        self.assertIn("not one the rehearsal built that no ref reaches", done.stderr)
        self.assertFalse(self.folder.exists())

    def test_a_commit_made_by_hand_that_no_ref_reaches_is_refused(self):
        done = self.add(commit=self.by_hand)
        self.assertEqual(done.returncode, 1)
        self.assertIn("not one the rehearsal built", done.stderr)
        self.assertFalse(self.folder.exists())

    def test_a_worktree_at_a_commit_made_by_hand_is_never_removed(self):
        self.git("worktree", "add", "-q", "--detach", str(self.folder), self.by_hand)
        (self.folder / "work.txt").write_text("mine\n", encoding="utf-8")
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertTrue((self.folder / "work.txt").exists())

    def test_a_gate_checkout_the_gate_committed_in_is_never_removed(self):
        self.add()
        self.git("commit", "-q", "--allow-empty", "-m", "by the gate", cwd=self.folder)
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertTrue(self.folder.exists())

    def test_a_folder_that_holds_another_worktree_is_never_removed(self):
        self.add()
        inner = self.folder / "inner"
        self.git("worktree", "add", "-q", "-b", "mine", str(inner), self.head)
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertIn("holds another worktree", done.stderr)
        self.assertTrue(inner.exists())

    def test_a_removal_run_inside_the_folder_is_refused(self):
        self.add()
        done = subprocess.run(
            [sys.executable, "-B", str(ENTRY), "remove", "--at", "."],
            cwd=self.folder,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 1)
        self.assertIn("runs inside the folder", done.stderr)
        self.assertTrue(self.folder.exists())

    def test_a_folder_in_the_git_folder_is_refused(self):
        inside = self.repo / ".git" / "gate"
        done = self.add(folder=inside)
        self.assertEqual(done.returncode, 1)
        self.assertIn("the repository's own git folder", done.stderr)
        self.assertFalse(inside.exists())

    def test_a_log_encoding_setting_does_not_hide_a_rehearsed_commit(self):
        self.git("config", "i18n.logOutputEncoding", "UTF-16")
        self.assertEqual(self.add().returncode, 0)
        self.assertEqual(self.remove().returncode, 0)

    def test_a_short_or_dash_led_commit_is_refused(self):
        for commit in (self.rehearsed[:12], "--orphan"):
            with self.subTest(commit=commit):
                done = self.run_it(
                    "add", f"--commit={commit}", "--at", str(self.folder)
                )
                self.assertEqual(done.returncode, 1)
                self.assertIn("no full commit id", done.stderr)

    def test_an_existing_folder_is_refused_and_left_alone(self):
        self.folder.mkdir()
        (self.folder / "mine.txt").write_text("m\n", encoding="utf-8")
        done = self.add()
        self.assertEqual(done.returncode, 1)
        self.assertIn("the folder exists already", done.stderr)
        self.assertTrue((self.folder / "mine.txt").exists())

    def test_a_folder_git_does_not_list_is_never_removed(self):
        self.folder.mkdir()
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertIn("git lists no detached worktree at the folder", done.stderr)
        self.assertTrue(self.folder.exists())

    def test_the_main_checkout_is_never_removed(self):
        self.git("checkout", "-q", "--detach", self.rehearsed)
        done = self.remove(self.repo)
        self.assertEqual(done.returncode, 1)
        self.assertTrue((self.repo / "a.txt").exists())

    def test_a_worktree_on_a_branch_is_never_removed(self):
        self.git("worktree", "add", "-q", "-b", "work", str(self.folder))
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertIn("git lists no detached worktree at the folder", done.stderr)
        self.assertTrue(self.folder.exists())

    def test_a_detached_worktree_at_a_commit_of_the_history_is_never_removed(self):
        self.git("worktree", "add", "-q", "--detach", str(self.folder), self.head)
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertIn("no commit the rehearsal built that no ref reaches", done.stderr)
        self.assertTrue(self.folder.exists())


if __name__ == "__main__":
    unittest.main()
