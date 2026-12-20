"""The recovery run as a project runs it: a stopped rewrite it undoes, and the states it leaves alone."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENTRY = Path(__file__).resolve().parent.parent / "abandon_rewrite.py"
REWIND = ENTRY.with_name("rewind_unpublished_commits.py")
A_FILE = "one.txt"


@unittest.skipIf(shutil.which("git") is None, "git required")
class ARewriteUnderWay(unittest.TestCase):
    """A branch rewound to its base, three commits of one file behind it."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.repo = Path(holder.name).resolve() / "repo"
        self.repo.mkdir()
        for args in (
            ("init", "-q", "-b", "main"),
            ("config", "user.email", "t@example.invalid"),
            ("config", "user.name", "t"),
            ("config", "commit.gpgsign", "false"),
        ):
            self.git(*args)
        self.base = self.commit("a\n")
        self.first = self.commit("a\nb\n")
        self.folded = self.commit("a\nb\nc\n")

    def git(self, *args, check=True):
        done = subprocess.run(
            ["git", *args], cwd=self.repo, check=check, capture_output=True, text=True
        )
        return done.stdout.strip()

    def commit(self, text):
        (self.repo / A_FILE).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "change")
        return self.git("rev-parse", "HEAD")

    def run_it(self, entry=ENTRY, *args):
        return subprocess.run(
            [sys.executable, "-B", str(entry), *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )

    def rewind(self):
        done = self.run_it(REWIND, "--to", self.base, "--starts-regroup")
        self.assertEqual(done.returncode, 0, done.stderr)

    def state(self):
        return (
            self.git("rev-parse", "HEAD"),
            self.git("symbolic-ref", "HEAD"),
            self.git("status", "--porcelain"),
        )

    def test_a_pick_stopped_by_a_conflict_is_undone(self):
        self.rewind()
        self.git("cherry-pick", "--no-commit", self.folded, check=False)
        self.assertIn("U", self.git("status", "--porcelain"))
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.state(), (self.folded, "refs/heads/main", ""))

    def test_a_rewrite_with_a_group_committed_and_a_pick_staged_is_undone(self):
        self.rewind()
        self.git("cherry-pick", "--no-commit", self.first)
        self.git("commit", "-qm", "group 1")
        self.git("cherry-pick", "--no-commit", self.folded)
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.state(), (self.folded, "refs/heads/main", ""))

    def test_a_pick_of_several_commits_in_progress_is_ended(self):
        self.rewind()
        self.git("cherry-pick", self.folded, self.first, check=False)
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.state(), (self.folded, "refs/heads/main", ""))
        self.assertFalse((self.repo / ".git" / "CHERRY_PICK_HEAD").exists())
        self.assertFalse((self.repo / ".git" / "sequencer").exists())

    def test_an_untracked_file_is_left_where_it_is(self):
        self.rewind()
        (self.repo / "notes.txt").write_text("mine\n", encoding="utf-8")
        self.git("cherry-pick", "--no-commit", self.first)
        self.assertEqual(self.run_it().returncode, 0)
        self.assertEqual(
            (self.repo / "notes.txt").read_text(encoding="utf-8"), "mine\n"
        )

    def test_a_branch_no_rewind_moved_is_refused_and_its_edit_kept(self):
        (self.repo / A_FILE).write_text("an edit in progress\n", encoding="utf-8")
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("no rewrite is under way, and nothing changed", done.stderr)
        self.assertEqual(self.state(), before)

    def test_a_branch_that_holds_the_backup_again_is_refused_and_its_edit_kept(self):
        self.rewind()
        self.assertEqual(self.run_it().returncode, 0)
        (self.repo / A_FILE).write_text("an edit after the undo\n", encoding="utf-8")
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("no rewrite is under way, and nothing changed", done.stderr)
        self.assertEqual(self.state(), before)

    def test_a_second_call_after_a_group_was_committed_is_refused(self):
        self.rewind()
        self.git("cherry-pick", "--no-commit", self.first)
        self.git("commit", "-qm", "group 1")
        self.assertEqual(self.run_it().returncode, 0)
        (self.repo / A_FILE).write_text("an edit after the undo\n", encoding="utf-8")
        before = self.state()
        self.assertEqual(self.run_it().returncode, 1)
        self.assertEqual(self.state(), before)

    def test_a_rewind_that_started_no_regroup_is_never_followed(self):
        done = self.run_it(REWIND, "--to", self.first)
        self.assertEqual(done.returncode, 0, done.stderr)
        (self.repo / A_FILE).write_text(
            "an edit after the fold was dropped\n", encoding="utf-8"
        )
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("started no regroup", done.stderr)
        self.assertEqual(self.state(), before)

    def test_a_later_plain_rewind_ends_the_regroup_mark(self):
        self.rewind()
        self.assertEqual(self.run_it(REWIND, "--to", self.folded).returncode, 0)
        self.assertEqual(self.run_it(REWIND, "--to", self.first).returncode, 0)
        self.assertEqual(self.run_it().returncode, 1)

    def test_what_is_discarded_is_kept_as_a_commit(self):
        self.rewind()
        self.git("cherry-pick", "--no-commit", self.first)
        self.git("commit", "-qm", "group 1")
        group = self.git("rev-parse", "HEAD")
        (self.repo / A_FILE).write_text("an edit\n", encoding="utf-8")
        (self.repo / "noted.txt").write_text("to be added\n", encoding="utf-8")
        self.git("add", "-N", "noted.txt")
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        kept = self.git("rev-parse", "refs/prepare-ship/discarded")
        self.assertIn(kept, done.stdout)
        self.assertEqual(self.git("rev-parse", f"{kept}^"), group)
        self.assertEqual(self.git("show", f"{kept}:{A_FILE}"), "an edit")
        self.assertEqual(self.git("show", f"{kept}:noted.txt"), "to be added")

    def test_a_pick_of_a_change_to_a_file_the_branch_lacks_is_undone(self):
        (self.repo / "two.txt").write_text("x\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "add two")
        (self.repo / "two.txt").write_text("x\ny\n", encoding="utf-8")
        self.git("commit", "-qam", "change two")
        tip = self.git("rev-parse", "HEAD")
        self.rewind()
        self.git("cherry-pick", "--no-commit", tip, check=False)
        self.assertIn("DU two.txt", self.git("status", "--porcelain"))
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.state(), (tip, "refs/heads/main", ""))

    def test_a_merge_in_progress_is_refused_and_its_edit_kept(self):
        self.rewind()
        self.git("merge", "--no-commit", "--no-ff", self.first)
        (self.repo / "more.txt").write_text("x\n", encoding="utf-8")
        self.git("add", "more.txt")
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("a merge is in progress", done.stderr)
        self.assertEqual(self.state(), before)

    def test_a_backup_another_rewind_wrote_since_is_refused(self):
        self.rewind()
        self.git("update-ref", "refs/prepare-ship/backup", self.first)
        (self.repo / A_FILE).write_text("an edit\n", encoding="utf-8")
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("started no regroup", done.stderr)
        self.assertEqual(self.state(), before)

    def test_a_tracked_file_an_ignore_rule_matches_is_kept(self):
        (self.repo / ".gitignore").write_text("*.local\n", encoding="utf-8")
        (self.repo / "cfg.local").write_text("orig\n", encoding="utf-8")
        self.git("add", "-f", ".gitignore", "cfg.local")
        self.git("commit", "-qm", "config")
        self.base = self.git("rev-parse", "HEAD")
        tip = self.commit("a\nb\nc\nd\n")
        self.rewind()
        self.git("cherry-pick", "--no-commit", tip)
        (self.repo / "cfg.local").write_text("an edit\n", encoding="utf-8")
        self.assertEqual(self.run_it().returncode, 0)
        kept = self.git("rev-parse", "refs/prepare-ship/discarded")
        self.assertEqual(self.git("show", f"{kept}:cfg.local"), "an edit")

    def test_a_file_where_the_discard_would_write_is_refused_and_kept(self):
        self.rewind()
        self.git("rm", "-q", A_FILE)
        (self.repo / A_FILE).write_text("made again, untracked\n", encoding="utf-8")
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("lies where the current commit holds one", done.stderr)
        self.assertEqual(self.state(), before)
        self.assertEqual(
            (self.repo / A_FILE).read_text(encoding="utf-8"), "made again, untracked\n"
        )

    def test_an_untracked_file_is_neither_kept_nor_touched(self):
        self.rewind()
        self.git("cherry-pick", "--no-commit", self.first)
        (self.repo / "notes.env").write_text("private\n", encoding="utf-8")
        self.assertEqual(self.run_it().returncode, 0)
        kept = self.git("rev-parse", "refs/prepare-ship/discarded")
        self.assertNotIn("notes.env", self.git("ls-tree", "-r", "--name-only", kept))
        self.assertTrue((self.repo / "notes.env").exists())

    def test_a_repeat_after_a_move_git_refused_keeps_the_first_kept_commit(self):
        (self.repo / "new.txt").write_text("x\n", encoding="utf-8")
        self.git("add", "new.txt")
        self.git("commit", "-qm", "new")
        self.rewind()
        self.git("cherry-pick", "--no-commit", self.first)
        (self.repo / A_FILE).write_text("staged work\n", encoding="utf-8")
        (self.repo / "new.txt").write_text("in the way\n", encoding="utf-8")
        stopped = self.run_it()
        self.assertEqual(stopped.returncode, 1)
        first = self.git("rev-parse", "refs/prepare-ship/discarded")
        self.assertIn(f"the commit {first} keeps", stopped.stderr)
        (self.repo / "new.txt").unlink()
        self.assertEqual(self.run_it().returncode, 0)
        second = self.git("rev-parse", "refs/prepare-ship/discarded")
        self.assertEqual(self.git("rev-parse", f"{second}^2"), first)
        self.assertEqual(self.git("show", f"{first}:{A_FILE}"), "staged work")

    def regrouped(self):
        """Finish a regroup of the two commits into one, as the skill's step 6 does."""
        self.rewind()
        self.git("cherry-pick", "--no-commit", self.first, self.folded)
        self.git("commit", "-qm", "one group")

    def test_a_finished_regroup_is_refused_and_a_later_edit_kept(self):
        self.regrouped()
        self.commit("a\nb\nc\nd\n")
        (self.repo / A_FILE).write_text("an edit days later\n", encoding="utf-8")
        (self.repo / "new.txt").write_text("staged\n", encoding="utf-8")
        self.git("add", "new.txt")
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("the regroup is complete, and nothing changed", done.stderr)
        self.assertEqual(self.state(), before)
        self.assertTrue((self.repo / "new.txt").exists())

    def test_another_branch_than_the_one_rewound_is_refused_and_its_edit_kept(self):
        self.rewind()
        self.git("checkout", "-q", "-b", "other")
        self.commit("a\nx\n")
        (self.repo / A_FILE).write_text(
            "an edit on the other branch\n", encoding="utf-8"
        )
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("started no regroup of the branch checked out", done.stderr)
        self.assertEqual(self.state(), before)

    def test_a_rewrite_whose_commits_a_remote_holds_is_refused_before_any_discard(self):
        self.rewind()
        self.git("cherry-pick", "--no-commit", self.first)
        self.git("commit", "-qm", "group 1")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("cherry-pick", "--no-commit", self.folded)
        before = self.state()
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("nothing moved", done.stderr)
        self.assertEqual(self.state(), before)

    def test_a_detached_head_is_refused(self):
        self.rewind()
        self.git("checkout", "-q", "--detach")
        done = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertIn("no rewrite is under way", done.stderr)


if __name__ == "__main__":
    unittest.main()
