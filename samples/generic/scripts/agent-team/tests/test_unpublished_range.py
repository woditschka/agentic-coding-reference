"""The range command run as a project runs it: the boundaries it prints and each precondition it refuses on."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENTRY = Path(__file__).resolve().parent.parent / "unpublished_range.py"
NAME = "unpublished_range.py: "
OWN, OTHER = "own@example.invalid", "other@example.invalid"


@unittest.skipIf(shutil.which("git") is None, "git required")
class AFeatureBranch(unittest.TestCase):
    """A clone two commits ahead of its remote's default branch, one of them an ADR."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        top = Path(holder.name).resolve()
        self.remote, self.repo = top / "remote.git", top / "repo"
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True
        )
        subprocess.run(
            ["git", "clone", "-q", str(self.remote), str(self.repo)],
            check=True,
            capture_output=True,
        )
        for key, value in (
            ("user.email", OWN),
            ("user.name", "t"),
            ("commit.gpgsign", "false"),
        ):
            self.git("config", key, value)
        self.published = self.commit("docs/adr/2026-01-01-old.md", "old\n")
        self.git("push", "-q", "-u", "origin", "main")
        self.git("remote", "set-head", "origin", "main")
        self.first = self.commit("docs/adr/2026-01-02-new.md", "new\n")
        self.second = self.commit("docs/adr/2026-01-01-old.md", "old, amended\n")

    def git(self, *args):
        done = subprocess.run(
            ["git", *args], cwd=self.repo, check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    def commit(self, name, text, subject="change", author=None):
        file = self.repo / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        extra = ["--author", f"o <{author}>"] if author else []
        self.git("commit", "-qm", subject, *extra)
        return self.git("rev-parse", "HEAD")

    def run_it(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(ENTRY), *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )

    def refusal(self, *args):
        done = self.run_it(*args)
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        return done.stderr.strip().removeprefix(NAME)

    def test_the_boundaries_the_commits_and_the_adrs_are_printed(self):
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        lines = done.stdout.splitlines()
        self.assertEqual(
            lines[:5],
            [
                f"head {self.second}",
                f"published {self.published}",
                f"unpushed {self.published}",
                "fold 2",
                "regroup 2",
            ],
        )
        self.assertEqual(
            [line.split()[1] for line in lines if line.startswith("commit ")],
            [self.first, self.second],
        )
        self.assertEqual(
            lines[-2:],
            [
                "adr docs/adr/2026-01-01-old.md published",
                "adr docs/adr/2026-01-02-new.md draft",
            ],
        )

    def test_a_pushed_feature_branch_still_folds_and_regroups_nothing(self):
        self.git("checkout", "-q", "-b", "feature")
        self.git("push", "-q", "-u", "origin", "feature")
        lines = self.run_it().stdout.splitlines()
        self.assertEqual(lines[2:5], [f"unpushed {self.second}", "fold 2", "regroup 0"])

    def test_a_subject_is_printed_without_its_control_characters(self):
        self.commit("a.txt", "a\n", subject="a \x1b[31mred\x07 subject")
        shown = self.run_it().stdout
        self.assertIn("a [31mred subject", shown)
        self.assertNotIn("\x1b", shown)

    def test_an_untracked_file_is_refused(self):
        (self.repo / "stray.txt").write_text("x\n", encoding="utf-8")
        self.assertIn("differs from HEAD", self.refusal())

    def test_a_detached_head_is_refused(self):
        self.git("checkout", "-q", "--detach")
        self.assertEqual(self.refusal(), "no branch with a commit is checked out")

    def test_a_published_ref_that_names_no_commit_is_refused(self):
        self.assertIn("names no commit", self.refusal("--published", "origin/absent"))

    def test_a_published_ref_that_is_an_option_or_a_range_is_refused(self):
        for ref in ("--all", "main..HEAD", "HEAD:docs"):
            with self.subTest(ref=ref):
                self.assertIn("no plain ref name", self.refusal(f"--published={ref}"))

    def test_a_published_branch_is_refused(self):
        self.git("push", "-q", "origin", "main")
        self.assertIn("there is nothing to fold", self.refusal())

    def test_a_merge_in_the_range_is_refused(self):
        self.git("checkout", "-q", "-b", "side", self.first)
        self.commit("side.txt", "s\n")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "side")
        self.assertEqual(self.refusal(), "the regroup range holds a merge")

    def test_a_commit_another_remote_branch_holds_is_refused(self):
        self.git("push", "-q", "origin", f"{self.first}:refs/heads/elsewhere")
        self.assertEqual(self.refusal(), "a remote holds a commit of the regroup range")

    def test_a_tag_in_the_range_is_refused(self):
        self.git("tag", "v1", self.first)
        self.assertIn("a tag names a commit of the regroup range", self.refusal())

    def test_another_authors_commit_is_refused(self):
        self.commit("b.txt", "b\n", author=OTHER)
        self.assertIn("another author than user.email", self.refusal())

    def test_a_transitional_line_the_range_added_to_a_doc_is_listed(self):
        self.commit("docs/design.md", "The engine reads.\nIt no longer writes.\n")
        self.commit("docs/adr/2026-01-03-x.md", "The check is no longer run.\n")
        lines = self.run_it("--docs", "docs").stdout.splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("transitional ")],
            ["transitional docs/design.md: It no longer writes."],
        )

    def test_a_transitional_line_behind_a_form_feed_is_listed(self):
        self.commit("docs/design.md", "A page break.\x0cIt no longer writes.\n")
        lines = self.run_it("--docs", "docs").stdout.splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("transitional ")],
            ["transitional docs/design.md: A page break. It no longer writes."],
        )

    def test_a_transitional_line_behind_a_carriage_return_is_listed(self):
        self.git("config", "core.autocrlf", "false")
        self.commit("docs/design.md", "Fine.\rIt no longer reads.\n")
        lines = self.run_it("--docs", "docs").stdout.splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("transitional ")],
            ["transitional docs/design.md: Fine. It no longer reads."],
        )

    def test_a_transitional_line_of_a_crlf_doc_is_listed_once(self):
        self.git("config", "core.autocrlf", "false")
        self.commit("docs/design.md", "The engine reads.\r\nIt no longer writes.\r\n")
        lines = self.run_it("--docs", "docs").stdout.splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("transitional ")],
            ["transitional docs/design.md: It no longer writes."],
        )

    def test_a_transitional_line_in_a_doc_with_a_quoted_name_names_that_doc(self):
        self.commit("docs/design.md", "The engine reads.\n")
        self.commit('docs/we"ird.md', "It no longer writes.\n")
        lines = self.run_it("--docs", "docs").stdout.splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("transitional ")],
            ['transitional docs/we"ird.md: It no longer writes.'],
        )

    def test_a_doc_line_that_names_a_range_commit_is_listed(self):
        self.commit("docs/design.md", f"Fixed in {self.first[:7]}.\n")
        lines = self.run_it("--docs", "docs").stdout.splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("names-commit ")],
            [f"names-commit docs/design.md:1: Fixed in {self.first[:7]}."],
        )

    def test_an_added_line_that_begins_like_a_file_header_keeps_its_file(self):
        self.commit("docs/design.md", "++ formerly plus\nIt no longer does.\n")
        lines = self.run_it("--docs", "docs").stdout.splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("transitional ")],
            [
                "transitional docs/design.md: ++ formerly plus",
                "transitional docs/design.md: It no longer does.",
            ],
        )

    def test_a_run_below_the_top_folder_is_refused(self):
        done = subprocess.run(
            [sys.executable, "-B", str(ENTRY)],
            cwd=self.repo / "docs",
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 1)
        self.assertIn("from the repository's top folder", done.stderr)

    def test_a_published_ref_in_reflog_syntax_is_refused(self):
        self.assertIn("no plain ref name", self.refusal("--published", "HEAD@{1}"))

    def test_a_doc_path_with_pathspec_magic_is_refused(self):
        done = self.run_it("--docs", ":(top)docs")
        self.assertEqual(done.returncode, 1)
        self.assertIn("--docs takes a plain path", done.stderr)

    def test_the_command_changes_nothing(self):
        before = (self.git("for-each-ref"), self.git("status", "--porcelain"))
        self.run_it()
        self.assertEqual(
            (self.git("for-each-ref"), self.git("status", "--porcelain")), before
        )


if __name__ == "__main__":
    unittest.main()
