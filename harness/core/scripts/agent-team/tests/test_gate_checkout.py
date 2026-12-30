"""The gate checkout run as a project runs it: the one folder it makes, and the folders it never removes."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from tests.built_repository import History, Repo

ENTRY = Path(__file__).resolve().parent.parent / "gate_checkout.py"
REHEARSAL = {
    "GIT_AUTHOR_NAME": "rehearsal",
    "GIT_AUTHOR_EMAIL": "rehearsal@invalid",
    "GIT_COMMITTER_NAME": "rehearsal",
    "GIT_COMMITTER_EMAIL": "rehearsal@invalid",
}
GIT_ON_A_FOLDER_IT_STILL_RECORDS = "registered worktree"
HOOK = "#!/bin/sh\ntouch ../hook-ran\n"


def unreached_commits(top: Path) -> tuple[str, str, str]:
    """Return the head and two commits no ref reaches: one made by hand, one by a rehearsal."""
    repo = Repo(top / "repo").init()
    repo.write("a.txt", "a\n")
    head = repo.commit("one")
    unreached = ("commit-tree", "HEAD^{tree}", "-p", head, "-m")
    rehearsal = {**os.environ, **REHEARSAL}
    return (
        head,
        repo.git(*unreached, "mine"),
        repo.git(*unreached, "rehearsed", env=rehearsal),
    )


UNREACHED_COMMITS = History(unreached_commits)


@unittest.skipIf(shutil.which("git") is None, "git required")
class RehearsedCommit(unittest.TestCase):
    """A repository with one commit on main and one commit no ref reaches."""

    def setUp(self):
        top, commits = UNREACHED_COMMITS.copy_for(self)
        self.head, self.by_hand, self.rehearsed = commits
        self.repo = Repo(top / "repo")
        self.folder = top / "gate"

    def run_it(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(ENTRY), *args],
            cwd=self.repo.path,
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
        refs = self.repo.git("for-each-ref")
        done = self.add()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((self.folder / "a.txt").read_text(encoding="utf-8"), "a\n")
        self.assertEqual(
            self.repo.git("rev-parse", "HEAD", cwd=self.folder), self.rehearsed
        )
        self.assertEqual(
            (self.repo.git("for-each-ref"), self.repo.git("rev-parse", "HEAD")),
            (refs, self.head),
        )

    def test_the_checkout_runs_no_hook(self):
        hook = self.repo.path / ".git" / "hooks" / "post-checkout"
        hook.write_text(HOOK, encoding="utf-8")
        hook.chmod(0o755)
        self.add()
        self.assertFalse((self.folder.parent / "hook-ran").exists())

    def test_a_checkout_is_removed_with_what_the_gate_left(self):
        self.add()
        (self.folder / "left-by-the-gate.txt").write_text("x\n", encoding="utf-8")
        done = self.remove()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(self.folder.exists())
        self.assertEqual(len(self.repo.git("worktree", "list").splitlines()), 1)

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
        self.repo.git(
            "worktree", "add", "-q", "--detach", str(self.folder), self.by_hand
        )
        (self.folder / "work.txt").write_text("mine\n", encoding="utf-8")
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertTrue((self.folder / "work.txt").exists())

    def test_a_gate_checkout_the_gate_committed_in_is_never_removed(self):
        self.add()
        self.repo.git(
            "commit", "-q", "--allow-empty", "-m", "by the gate", cwd=self.folder
        )
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertTrue(self.folder.exists())

    def test_a_failed_git_command_is_reported_in_git_s_words(self):
        self.add()
        shutil.rmtree(self.folder)

        done = self.add()

        self.assertEqual(done.returncode, 1)
        self.assertIn(GIT_ON_A_FOLDER_IT_STILL_RECORDS, done.stderr)

    def test_a_folder_that_holds_another_worktree_is_never_removed(self):
        self.add()
        inner = self.folder / "inner"
        self.repo.git("worktree", "add", "-q", "-b", "mine", str(inner), self.head)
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
        inside = self.repo.path / ".git" / "gate"
        done = self.add(folder=inside)
        self.assertEqual(done.returncode, 1)
        self.assertIn("the repository's own git folder", done.stderr)
        self.assertFalse(inside.exists())

    def test_a_log_encoding_setting_does_not_hide_a_rehearsed_commit(self):
        self.repo.git("config", "i18n.logOutputEncoding", "UTF-16")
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
        self.repo.git("checkout", "-q", "--detach", self.rehearsed)
        done = self.remove(self.repo.path)
        self.assertEqual(done.returncode, 1)
        self.assertTrue((self.repo.path / "a.txt").exists())

    def test_a_worktree_on_a_branch_is_never_removed(self):
        self.repo.git("worktree", "add", "-q", "-b", "work", str(self.folder))
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertIn("git lists no detached worktree at the folder", done.stderr)
        self.assertTrue(self.folder.exists())

    def test_a_detached_worktree_at_a_commit_of_the_history_is_never_removed(self):
        self.repo.git("worktree", "add", "-q", "--detach", str(self.folder), self.head)
        done = self.remove()
        self.assertEqual(done.returncode, 1)
        self.assertIn("no commit the rehearsal built that no ref reaches", done.stderr)
        self.assertTrue(self.folder.exists())


if __name__ == "__main__":
    unittest.main()
