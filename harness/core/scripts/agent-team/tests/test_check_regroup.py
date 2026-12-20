"""The regroup check run as a project runs it: what it passes, what it names new, and what it refuses."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENTRY = Path(__file__).resolve().parent.parent / "check_regroup.py"
NAME = "check_regroup.py: "
A_FILE, ANOTHER_FILE = "one.txt", "two.txt"


@unittest.skipIf(shutil.which("git") is None, "git required")
class ARehearsedRegroup(unittest.TestCase):
    """A range of three commits over two files, and rehearsals of it built beside it."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.repo = Path(holder.name).resolve()
        for args in (
            ("init", "-q", "-b", "main"),
            ("config", "user.email", "t@example.invalid"),
            ("config", "user.name", "t"),
            ("config", "commit.gpgsign", "false"),
        ):
            self.git(*args)
        self.base = self.commit(A_FILE, "a\n")
        self.first = self.commit(A_FILE, "a\nb\n")
        self.other = self.commit(ANOTHER_FILE, "x\n")
        self.fix = self.commit(A_FILE, "a\nb\nc\n")
        self.plan = self.repo.parent / f"{self.repo.name}.plan"
        self.addCleanup(self.plan.unlink, missing_ok=True)

    def git(self, *args):
        done = subprocess.run(
            ["git", *args], cwd=self.repo, check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    def commit(self, name, text):
        (self.repo / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "change")
        return self.git("rev-parse", "HEAD")

    def rehearse(self, *groups):
        """Build one commit a group on a detached HEAD at the base, and return its tip."""
        self.git("checkout", "-q", "--detach", self.base)
        for group in groups:
            self.git("cherry-pick", "--no-commit", *group)
            self.git("commit", "-qm", "group")
        tip = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "main")
        self.plan.write_text(
            "".join(" ".join(group) + "\n" for group in groups), encoding="utf-8"
        )
        return tip

    def check(self, rehearsed, **changed):
        values = {
            "--base": self.base,
            "--folded": self.fix,
            "--rehearsed": rehearsed,
            "--plan": str(self.plan),
            **changed,
        }
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(ENTRY),
                *(v for pair in values.items() for v in pair),
            ],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )

    def states(self, done):
        return [line.split()[-1] for line in done.stdout.splitlines()[:-1]]

    def test_groups_in_range_order_hold_only_trees_the_range_had(self):
        done = self.check(self.rehearse([self.first], [self.other, self.fix]))
        self.assertEqual((done.returncode, self.states(done)), (0, ["kept", "kept"]))

    def test_a_commit_moved_ahead_of_another_leaves_a_new_tree(self):
        done = self.check(self.rehearse([self.first, self.fix], [self.other]))
        self.assertEqual((done.returncode, self.states(done)), (0, ["new", "kept"]))
        self.assertIn("1 tree(s) are new and take a gate run", done.stdout)

    def test_a_rehearsal_that_lost_a_change_fails(self):
        rehearsed = self.rehearse([self.first], [self.other])
        self.plan.write_text(
            f"{self.first}\n{self.other} {self.fix}\n", encoding="utf-8"
        )
        done = self.check(rehearsed)
        self.assertEqual(done.returncode, 1)
        self.assertIn("not the tree of the folded commit", done.stderr)

    def test_a_plan_that_leaves_a_commit_out_fails(self):
        rehearsed = self.rehearse([self.first, self.fix], [self.other])
        self.plan.write_text(f"{self.first}\n{self.other}\n", encoding="utf-8")
        done = self.check(rehearsed)
        self.assertEqual(done.returncode, 1)
        self.assertIn(f"leaves a range commit out: {self.fix}", done.stderr)

    def test_a_plan_that_picks_a_commit_twice_fails(self):
        rehearsed = self.rehearse([self.first, self.fix], [self.other])
        self.plan.write_text(
            f"{self.first} {self.fix}\n{self.other} {self.fix}\n", encoding="utf-8"
        )
        self.assertIn("picks a commit twice", self.check(rehearsed).stderr)

    def test_a_plan_that_picks_a_commit_outside_the_range_fails(self):
        rehearsed = self.rehearse([self.first, self.fix], [self.other])
        self.plan.write_text(
            f"{self.first} {self.fix} {self.base}\n{self.other}\n", encoding="utf-8"
        )
        self.assertIn("outside the range", self.check(rehearsed).stderr)

    def test_a_plan_with_another_number_of_groups_than_the_rehearsal_fails(self):
        rehearsed = self.rehearse([self.first, self.fix], [self.other])
        self.plan.write_text(
            f"{self.first}\n{self.fix}\n{self.other}\n", encoding="utf-8"
        )
        done = self.check(rehearsed)
        self.assertEqual(done.returncode, 1)
        self.assertIn("names 3 group(s) and the rehearsal holds 2", done.stderr)

    def test_a_rehearsal_that_does_not_start_at_the_base_fails(self):
        rehearsed = self.rehearse([self.first, self.fix], [self.other])
        self.plan.write_text(f"{self.other}\n{self.fix}\n", encoding="utf-8")
        done = self.check(rehearsed, **{"--base": self.first})
        self.assertEqual(done.returncode, 1)
        self.assertIn("no line of commits from the base", done.stderr)

    def test_a_range_with_a_merge_fails(self):
        self.git("checkout", "-q", "-b", "side", self.base)
        self.commit("side.txt", "s\n")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "side")
        merged = self.git("rev-parse", "HEAD")
        self.plan.write_text(f"{self.first}\n", encoding="utf-8")
        done = self.check(merged, **{"--folded": merged})
        self.assertEqual(done.returncode, 1)
        self.assertIn("no line of commits from the base", done.stderr)

    def test_a_short_commit_id_is_refused_and_not_printed(self):
        done = self.check(self.fix[:12])
        self.assertEqual(done.returncode, 1)
        self.assertEqual(
            done.stderr.strip(),
            f"{NAME}every commit option takes a full commit id",
        )

    def test_a_plan_word_that_is_no_commit_id_is_refused_and_not_printed(self):
        rehearsed = self.rehearse([self.first, self.fix], [self.other])
        self.plan.write_text("\x1b[2J --option\n", encoding="utf-8")
        done = self.check(rehearsed)
        self.assertEqual(done.returncode, 1)
        self.assertEqual(
            done.stderr.strip(),
            f"{NAME}the plan holds a word that is no full commit id",
        )

    def test_a_plan_that_is_a_folder_fails(self):
        rehearsed = self.rehearse([self.first, self.fix], [self.other])
        done = self.check(rehearsed, **{"--plan": str(self.repo)})
        self.assertEqual(done.returncode, 1)
        self.assertIn("no regular file", done.stderr)

    def test_the_check_changes_nothing(self):
        rehearsed = self.rehearse([self.first, self.fix], [self.other])
        before = (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain"))
        self.check(rehearsed)
        after = (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain"))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
