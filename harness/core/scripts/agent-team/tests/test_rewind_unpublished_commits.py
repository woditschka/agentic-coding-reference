"""The rewind command run as a project runs it: its report, its undo line, and its refusals."""

import contextlib
import io
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import gitcall
import rewind_unpublished_commits

ENTRY = Path(__file__).resolve().parent.parent / "rewind_unpublished_commits.py"
NAME = "rewind_unpublished_commits.py: "


@unittest.skipIf(shutil.which("git") is None, "git required")
class RewindCommand(unittest.TestCase):
    """A repository of two commits; the command runs in it."""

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
        self.base = self.commit("a\n")
        self.head = self.commit("b\n")

    def git(self, *args):
        done = subprocess.run(
            ["git", *args], cwd=self.repo, check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    def commit(self, text):
        (self.repo / "keep.txt").write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "change")
        return self.git("rev-parse", "HEAD")

    def run_command(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, "-B", str(ENTRY), *args],
            cwd=cwd or self.repo,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_rewind_reports_both_commits_and_an_undo_line_that_works(self):
        done = self.run_command("--to", self.base)

        self.assertEqual(done.returncode, 0, done.stderr)
        report, undo = done.stdout.splitlines()
        self.assertEqual(
            report, f"{NAME}the branch main moved from {self.head} to {self.base}."
        )
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        command = shlex.split(undo.split("To undo: ")[1])
        self.assertEqual(command[0], "python3")
        undone = subprocess.run(
            [sys.executable, "-B", *command[1:]],
            cwd=self.repo,
            capture_output=True,
            check=False,
        )
        self.assertEqual(undone.returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.head)

    def rewind_with_a_command_the_range_added(self):
        """Commit the command into the repository, rewind past that commit, and return the added commit and the run."""
        for name in ("gitcall.py", ENTRY.name):
            shutil.copy(ENTRY.parent / name, self.repo / name)
        self.git("add", "-A")
        self.git("commit", "-qm", "add the command")
        added = self.git("rev-parse", "HEAD")
        done = subprocess.run(
            [sys.executable, "-B", ENTRY.name, "--to", self.base],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse((self.repo / ENTRY.name).exists())
        return added, done

    def test_where_the_rewind_removes_the_command_the_undo_is_gits_own(self):
        added, done = self.rewind_with_a_command_the_range_added()

        command = shlex.split(done.stdout.split("To undo: ")[1])
        self.assertEqual(command[:2], ["git", "checkout"])
        subprocess.run(command, cwd=self.repo, check=True, capture_output=True)
        self.assertEqual(self.git("rev-parse", "HEAD"), added)
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD"), "main")

    def test_an_undo_line_the_report_would_alter_is_not_printed(self):
        self.git("branch", "-m", "fix\u200b")

        _, done = self.rewind_with_a_command_the_range_added()

        self.assertNotIn("To undo:", done.stdout)
        self.assertIn("No undo line is printed", done.stdout)

    def test_a_move_git_did_not_make_is_one_line_in_gits_words(self):
        failure = gitcall.RewindFailedError(
            "error: a\nfatal: b\u202e\n", self.head, self.head
        )
        errors = io.StringIO()
        with (
            unittest.mock.patch.object(
                rewind_unpublished_commits,
                "rewind_unpublished_commits",
                side_effect=failure,
            ),
            contextlib.redirect_stderr(errors),
        ):
            code = rewind_unpublished_commits.main(["--to", self.base])

        self.assertEqual(code, 1)
        self.assertEqual(
            errors.getvalue(),
            f"{NAME}git did not make the move. HEAD still names the starting "
            "commit. Files may have changed: read git status before the "
            "command runs again. git said: error: a fatal: b\n",
        )

    def test_a_refusal_exits_1_under_the_commands_name_and_moves_nothing(self):
        done = self.run_command("--to=--hard")

        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout, "")
        self.assertTrue(done.stderr.startswith(NAME), done.stderr)
        self.assertIn("nothing moved", done.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.head)

    def test_a_missing_target_is_a_usage_error(self):
        self.assertEqual(self.run_command().returncode, 2)

    def test_outside_a_repository_the_command_refuses(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)

        done = self.run_command("--to", self.base, cwd=holder.name)

        self.assertEqual(done.returncode, 1)
        self.assertTrue(done.stderr.startswith(NAME), done.stderr)
