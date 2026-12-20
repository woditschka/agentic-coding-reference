"""The rehearsal run as a project runs it: the commits it builds, what it names new, and what it leaves alone."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENTRY = Path(__file__).resolve().parent.parent / "rehearse_regroup.py"
CHECK = ENTRY.with_name("check_regroup.py")
NAME = "rehearse_regroup.py: "
A_FILE, ANOTHER_FILE = "one.txt", "two.txt"


def _git_version() -> tuple[int, int]:
    words = subprocess.run(
        ["git", "version"], capture_output=True, text=True, check=False
    ).stdout.split()
    major, minor = words[2].split(".")[:2] if len(words) > 2 else ("0", "0")
    return int(major), int(minor)


@unittest.skipIf(
    shutil.which("git") is None or _git_version() < (2, 45),
    "git 2.45 or later required: the rehearsal refuses an older git",
)
class ARehearsal(unittest.TestCase):
    """A range of three commits over two files: a change, another file, a fix of the change."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.repo = Path(holder.name).resolve() / "repo"
        self.repo.mkdir()
        self.messages = self.repo.parent / "messages"
        self.messages.mkdir()
        self.plan = self.repo.parent / "plan"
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

    def git(self, *args, env=None):
        done = subprocess.run(
            ["git", *args],
            cwd=self.repo,
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )
        return done.stdout.strip()

    def commit(self, name, text, date=None):
        (self.repo / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "change", *(["--date", date] if date else []))
        return self.git("rev-parse", "HEAD")

    def rehearse(self, *groups, messages=None, blank=0, link=0, **changed):
        self.plan.write_text(
            "".join(" ".join(group) + "\n" for group in groups), encoding="utf-8"
        )
        for number in range(1, (messages or len(groups)) + 1):
            file = self.messages / f"group-{number}.msg"
            if number == link:
                file.symlink_to(self.repo.parent / "elsewhere")
            else:
                text = "\n \n" if number == blank else f"group {number}\n"
                file.write_text(text, encoding="utf-8")
        values = {
            "--base": self.base,
            "--folded": self.fix,
            "--plan": str(self.plan),
            "--messages": str(self.messages),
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

    def groups(self, done):
        """Return each printed group as its commit and its state."""
        lines = [line.split() for line in done.stdout.splitlines()[:-1]]
        return [(words[2], words[-1]) for words in lines]

    def test_a_fix_moved_to_its_change_leaves_one_new_tree(self):
        done = self.rehearse([self.first, self.fix], [self.other])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([state for _, state in self.groups(done)], ["new", "kept"])
        self.assertIn("1 tree(s) are new and take a gate run", done.stdout)

    def test_each_group_holds_the_tree_a_cherry_pick_leaves(self):
        (moved, _), (last, _) = self.groups(
            self.rehearse([self.first, self.fix], [self.other])
        )
        self.git("checkout", "-q", "--detach", self.base)
        self.git("cherry-pick", "--no-commit", self.first, self.fix)
        picked = self.git("write-tree")
        self.git("reset", "-q", "--hard")
        self.git("checkout", "-q", "main")
        self.assertEqual(self.git("rev-parse", f"{moved}^{{tree}}"), picked)
        self.assertEqual(
            self.git("rev-parse", f"{last}^{{tree}}"),
            self.git("rev-parse", f"{self.fix}^{{tree}}"),
        )

    def test_a_rehearsal_moves_no_branch_and_changes_no_file(self):
        before = (
            self.git("rev-parse", "HEAD"),
            self.git("status", "--porcelain"),
            self.git("for-each-ref"),
        )
        self.rehearse([self.first, self.fix], [self.other])
        after = (
            self.git("rev-parse", "HEAD"),
            self.git("status", "--porcelain"),
            self.git("for-each-ref"),
        )
        self.assertEqual(before, after)

    def test_a_pick_that_does_not_apply_in_the_planned_order_is_refused(self):
        done = self.rehearse([self.fix], [self.first, self.other])
        self.assertEqual(done.returncode, 1)
        self.assertEqual(
            done.stderr.strip(),
            f"{NAME}{self.fix} does not apply cleanly in the order the plan "
            "gives it; nothing moved",
        )

    def test_a_plan_that_leaves_a_commit_out_is_refused(self):
        done = self.rehearse([self.first, self.fix])
        self.assertEqual(done.returncode, 1)
        self.assertIn("leaves a range commit out", done.stderr)

    def test_a_group_without_a_message_file_is_refused(self):
        done = self.rehearse([self.first, self.fix], [self.other], messages=1)
        self.assertEqual(done.returncode, 1)
        self.assertIn("group-2.msg is no regular file of message size", done.stderr)

    def test_a_message_of_blank_lines_is_refused(self):
        done = self.rehearse([self.first, self.fix], [self.other], blank=2)
        self.assertEqual(done.returncode, 1)
        self.assertIn("group-2.msg holds no text", done.stderr)

    def test_a_message_that_is_a_link_is_refused(self):
        (self.repo.parent / "elsewhere").write_text("text\n", encoding="utf-8")
        done = self.rehearse([self.first, self.fix], [self.other], link=2)
        self.assertEqual(done.returncode, 1)
        self.assertIn("group-2.msg is no regular file of message size", done.stderr)

    def test_a_refused_plan_writes_no_object(self):
        before = self.git("count-objects", "-v")
        done = self.rehearse([self.first, self.fix], [self.other, self.base])
        self.assertEqual(done.returncode, 1)
        self.assertIn("picks a commit outside the range", done.stderr)
        self.assertEqual(self.git("count-objects", "-v"), before)

    def test_a_group_whose_picks_cancel_out_is_refused(self):
        self.git("revert", "--no-edit", self.fix)
        undone = self.git("rev-parse", "HEAD")
        done = self.rehearse(
            [self.first], [self.other], [self.fix, undone], **{"--folded": undone}
        )
        self.assertEqual(done.returncode, 1)
        self.assertIn("leaves no change, and git commits no empty group", done.stderr)

    def test_a_repository_with_a_merge_driver_is_refused(self):
        self.git("config", "merge.ours.driver", "true")
        before = self.git("count-objects", "-v")
        done = self.rehearse([self.first, self.fix], [self.other])
        self.assertEqual(done.returncode, 1)
        self.assertIn("names a merge driver, a program the rehearsal", done.stderr)
        self.assertEqual(self.git("count-objects", "-v"), before)

    def test_an_attribute_takes_effect_only_once_its_commit_is_picked(self):
        log = "CHANGELOG"
        (self.repo / log).write_text("start\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "log")
        base = self.git("rev-parse", "HEAD")
        one = self.commit(log, "start\none\n")
        union = self.commit(".gitattributes", f"{log} merge=union\n")
        two = self.commit(log, "start\none\ntwo\n")
        done = self.rehearse([two], [one, union], **{"--base": base, "--folded": two})
        self.assertEqual(done.returncode, 1)
        self.assertIn("does not apply cleanly", done.stderr)

    def test_a_commit_of_another_repository_is_refused_and_not_printed(self):
        done = self.rehearse(
            [self.first, self.fix], [self.other], **{"--base": "0" * 40}
        )
        self.assertEqual(done.returncode, 1)
        self.assertNotIn("0" * 40, done.stderr)

    def test_a_base_named_by_a_ref_is_refused_before_git(self):
        done = self.rehearse([self.first], **{"--base": "HEAD~3"})
        self.assertEqual(done.returncode, 1)
        self.assertIn("each take a full commit id", done.stderr)

    def test_the_real_rewrite_is_held_to_the_gated_rehearsal(self):
        done = self.rehearse([self.first, self.fix], [self.other])
        rehearsed = done.stdout.split(" up to ")[1].split(";")[0]
        entry = [sys.executable, "-B", str(CHECK), "--base", self.base]
        common = ["--folded", self.fix, "--plan", str(self.plan)]

        def check(*groups, gated_by):
            self.git("checkout", "-q", "--detach", self.base)
            for group in groups:
                self.git("cherry-pick", "--no-commit", *group)
                self.git("commit", "-qm", "group")
            rewritten = self.git("rev-parse", "HEAD")
            return subprocess.run(
                [
                    *check_,
                    "--rehearsed",
                    rewritten,
                    "--gated-by",
                    gated_by or rewritten,
                ],
                cwd=self.repo,
                capture_output=True,
                text=True,
                check=False,
            )

        check_ = [*entry, *common]
        held = check([self.first, self.fix], [self.other], gated_by=rehearsed)
        self.git("commit", "-q", "--amend", "-m", "typed, with the same trees")
        typed = self.git("rev-parse", "HEAD")
        by_hand = check([self.first, self.fix], [self.other], gated_by=typed)
        self.assertEqual(by_hand.returncode, 1)
        self.assertIn("a commit the rehearsal did not build", by_hand.stderr)
        itself = check([self.first, self.fix], [self.other], gated_by=None)
        off_plan = check([self.first], [self.other, self.fix], gated_by=rehearsed)
        self.assertEqual(held.returncode, 0, held.stderr)
        self.assertIn("hold the rehearsed trees", held.stdout)
        self.assertEqual(itself.returncode, 1)
        self.assertIn("names the rewrite itself", itself.stderr)
        self.assertEqual(off_plan.returncode, 1)
        self.assertIn(
            "group 1 holds another tree than the rehearsal built", off_plan.stderr
        )

    def test_a_requirement_id_the_rewrite_dropped_fails_the_check(self):
        self.commit(ANOTHER_FILE, "x\ny\n")
        self.git("commit", "-q", "--amend", "-m", "more, for req-core-007")
        named = self.git("rev-parse", "HEAD")
        done = self.rehearse(
            [self.first, self.fix], [self.other, named], **{"--folded": named}
        )
        rehearsed = done.stdout.split(" up to ")[1].split(";")[0]
        self.git("checkout", "-q", "--detach", self.base)
        for group in ([self.first, self.fix], [self.other, named]):
            self.git("cherry-pick", "--no-commit", *group)
            self.git("commit", "-qm", "group")
        rewritten = self.git("rev-parse", "HEAD")
        check = subprocess.run(
            [
                sys.executable,
                "-B",
                str(CHECK),
                *("--base", self.base, "--folded", named, "--plan", str(self.plan)),
                *("--rehearsed", rewritten, "--gated-by", rehearsed),
            ],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(check.returncode, 1)
        self.assertIn("name no REQ-CORE-007, which the range named", check.stderr)

    def test_a_rewrite_that_is_not_checked_out_fails_the_check(self):
        first = self.rehearse([self.first, self.fix], [self.other])
        second = self.rehearse([self.first, self.fix], [self.other])
        tips = [
            done.stdout.split(" up to ")[1].split(";")[0] for done in (first, second)
        ]
        check = subprocess.run(
            [
                sys.executable,
                "-B",
                str(CHECK),
                *("--base", self.base, "--folded", self.fix, "--plan", str(self.plan)),
                *("--rehearsed", tips[0], "--gated-by", tips[1]),
            ],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(check.returncode, 1)
        self.assertIn("is not the commit checked out", check.stderr)


@unittest.skipIf(shutil.which("git") is None, "git required")
class AnOlderGit(unittest.TestCase):
    """A git that names version 2.44, first on the PATH."""

    def test_the_rehearsal_is_refused_and_writes_nothing(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        repo = Path(holder.name).resolve() / "repo"
        older = Path(holder.name).resolve() / "bin"
        repo.mkdir()
        older.mkdir()
        real = shutil.which("git")
        (older / "git").write_text(
            "#!/bin/sh\n"
            "for word; do last=$word; done\n"
            '[ "$last" = version ] && { echo "git version 2.44.0"; exit 0; }\n'
            f'exec "{real}" "$@"\n',
            encoding="utf-8",
        )
        (older / "git").chmod(0o755)
        ids = []
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        for text in ("a\n", "a\nb\n"):
            (repo / "one.txt").write_text(text, encoding="utf-8")
            for args in (
                ["add", "-A"],
                [
                    *("-c", "user.name=t", "-c", "user.email=t@example.invalid"),
                    *("-c", "commit.gpgsign=false", "commit", "-qm", "change"),
                ],
            ):
                subprocess.run(["git", *args], cwd=repo, check=True)
            ids.append(
                subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=repo,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()
            )
        notes = Path(holder.name).resolve() / "notes"
        notes.mkdir()
        (notes / "plan").write_text(ids[1] + "\n", encoding="utf-8")
        (notes / "group-1.msg").write_text("change\n", encoding="utf-8")
        done = subprocess.run(
            [
                sys.executable,
                "-B",
                str(ENTRY),
                *("--base", ids[0], "--folded", ids[1]),
                *("--plan", str(notes / "plan"), "--messages", str(notes)),
            ],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "PATH": f"{older}{os.pathsep}{os.environ['PATH']}"},
        )
        self.assertEqual(done.returncode, 1)
        self.assertIn("needs git 2.45 or later", done.stderr)


if __name__ == "__main__":
    unittest.main()
