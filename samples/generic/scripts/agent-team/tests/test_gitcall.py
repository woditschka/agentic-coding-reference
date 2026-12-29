"""The engines' git operations, each against a real scratch repository, the canonical environment, and a missing binary."""

import os
import shutil
import subprocess
import unittest
import unittest.mock
from pathlib import Path

import gitcall
from gitcall import Comparison, IgnoreRule, git_environment

from tests.built_repository import History, Repo
from tests.folders import a_folder, work_in

A_DIFF_DRIVER = "/usr/bin/true"
A_SPACED_NAME = "a b; c.log"
LATIN1_BYTES = b"caf\xe9\n"
A_MEMBER_PREFIX = "../product-api/"
AN_UNKNOWN_COMMIT = "0" * 40
AN_OPTION_VALUE = "--output="
A_NON_ASCII_SUBJECT = "Pr\u00fcfung"
A_SUBJECT_WITH_A_SEPARATOR = "one\x1ftwo"
TWO_HUNKS = 2
# Each names which repository, index, object store or configuration git
# reads, rewrites a diff, or changes how git reads a pathspec.
REDIRECTING = (
    "GIT_EXTERNAL_DIFF",
    "GIT_DIFF_OPTS",
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_NAMESPACE",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_KEY_0",
    "GIT_CONFIG_VALUE_0",
    "GIT_CONFIG_PARAMETERS",
    "GIT_LITERAL_PATHSPECS",
    "GIT_GLOB_PATHSPECS",
    "GIT_NOGLOB_PATHSPECS",
    "GIT_ICASE_PATHSPECS",
)
# Each isolates or describes the caller's git without naming another
# repository: a suite's scratch configuration, an author, a search ceiling.
KEPT = (
    "GIT_CONFIG_GLOBAL",
    "GIT_CONFIG_SYSTEM",
    "GIT_CONFIG_NOSYSTEM",
    "GIT_AUTHOR_NAME",
    "GIT_COMMITTER_DATE",
    "GIT_CEILING_DIRECTORIES",
    "HOME",
)
# A program that leaves a file behind when git starts it.
MARKER_SCRIPT = "#!/bin/sh\ntouch '{marker}'\nexit 1\n"
# A commit object whose gpgsig header asks git to verify it when shown.
SIGNED_COMMIT = (
    "tree {tree}\n"
    "parent {parent}\n"
    "author s <s@example.invalid> 1700000000 +0000\n"
    "committer s <s@example.invalid> 1700000000 +0000\n"
    "gpgsig -----BEGIN PGP SIGNATURE-----\n"
    " \n"
    " AAAA\n"
    " -----END PGP SIGNATURE-----\n"
    "\n"
    "signed\n"
)
# Git reads GIT_NO_LAZY_FETCH from 2.45 on.
NO_LAZY_FETCH_SINCE = (2, 45)


def _git_version() -> tuple[int, int]:
    words = subprocess.run(
        ["git", "--version"], check=True, capture_output=True, text=True
    ).stdout.split()
    major, minor = words[2].split(".")[:2]
    return int(major), int(minor)


A_SUBMODULE = "inner"


def commit_empty(repository: Path, subject: str) -> None:
    """Make an empty commit in a repository outside the fixture."""
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "-c",
            "user.email=t@example.invalid",
            "-c",
            "user.name=t",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            subject,
        ],
        check=True,
        capture_output=True,
    )


def add_a_submodule(test: unittest.TestCase, repo: Repo) -> Path:
    """Stage a submodule with one commit in the repository and return its checkout."""
    origin = a_folder(test)
    subprocess.run(["git", "-C", str(origin), "init", "-q", "-b", "main"], check=True)
    commit_empty(origin, "inner")
    repo.git(
        "-c",
        "protocol.file.allow=always",
        "submodule",
        "add",
        "-q",
        str(origin),
        A_SUBMODULE,
    )
    return repo.path / A_SUBMODULE


class GitEnvironment(unittest.TestCase):
    def test_the_variables_that_redirect_a_diff_are_dropped(self):
        environment = git_environment(
            {"GIT_EXTERNAL_DIFF": A_DIFF_DRIVER, "GIT_DIFF_OPTS": "-u9", "HOME": "/h"}
        )

        self.assertNotIn("GIT_EXTERNAL_DIFF", environment)
        self.assertNotIn("GIT_DIFF_OPTS", environment)
        self.assertEqual(environment["HOME"], "/h")

    def test_the_variables_that_name_another_repository_are_dropped(self):
        environment = git_environment(dict.fromkeys((*REDIRECTING, *KEPT), "x"))

        self.assertEqual([name for name in REDIRECTING if name in environment], [])
        self.assertEqual([name for name in KEPT if name not in environment], [])

    def test_lazy_fetch_is_off_whatever_the_caller_sets(self):
        environment = git_environment({"GIT_NO_LAZY_FETCH": "0"})

        self.assertEqual(environment["GIT_NO_LAZY_FETCH"], "1")

    def test_a_read_takes_no_optional_lock_whatever_the_caller_sets(self):
        environment = git_environment({"GIT_OPTIONAL_LOCKS": "1"})

        self.assertEqual(environment["GIT_OPTIONAL_LOCKS"], "0")


class OutputLines(unittest.TestCase):
    def test_a_line_ends_at_the_newline_alone(self):
        for inside in ("\r", "\f", "\u2028"):
            with self.subTest(inside=inside):
                line = f"x{inside}@@ -1 +1 @@"

                self.assertEqual(
                    gitcall.output_lines(f"{line}\nnext\n"), [line, "next"]
                )


def two_commits(top: Path) -> tuple[str, str]:
    """Return a base that names a requirement, and a change with a file that is not UTF-8."""
    repo = Repo(top / "repo").init()
    repo.write("keep.txt", "a\n")
    repo.write("vendor/lib.txt", "a\n")
    repo.write(".gitignore", "*.log\n")
    base = repo.commit("base REQ-DEMO-001")
    repo.write("keep.txt", "b\n")
    (repo.path / "latin1.txt").write_bytes(LATIN1_BYTES)
    return base, repo.commit("change")


TWO_COMMITS = History(two_commits)


@unittest.skipIf(shutil.which("git") is None, "git required")
class Operations(unittest.TestCase):
    """A repository whose second commit changes keep.txt and adds a Latin-1 file; the process runs in it."""

    def setUp(self):
        top, (self.base, self.head) = TWO_COMMITS.copy_for(self)
        self.repo = Repo(top / "repo")
        work_in(self, self.repo.path)

    def test_only_a_folder_git_tracks_is_inside_a_repository(self):
        self.assertTrue(gitcall.inside_repository(self.repo.path))
        self.assertFalse(gitcall.inside_repository(a_folder(self)))

    def test_an_unborn_repository_has_no_commits(self):
        unborn = a_folder(self)
        self.repo.git("init", "-q", str(unborn))

        self.assertTrue(gitcall.has_commits())
        self.assertFalse(gitcall.has_commits(unborn))

    def test_the_head_is_read_and_is_none_outside_a_repository(self):
        self.assertEqual(gitcall.head_commit(self.repo.path), self.head)
        self.assertIsNone(gitcall.head_commit(a_folder(self)))

    def test_the_head_time_is_the_committers_time(self):
        stamp = float(self.repo.git("log", "-1", "--format=%ct"))

        self.assertEqual(gitcall.head_commit_seconds(), stamp)

    def test_commit_messages_and_the_failure_naming_stderr(self):
        self.assertIn("base REQ-DEMO-001", gitcall.commit_messages(self.repo.path))
        with self.assertRaises(gitcall.GitError) as raised:
            gitcall.commit_messages(a_folder(self))

        self.assertIn("not a git repository", raised.exception.stderr)
        self.assertTrue(str(raised.exception).startswith("git log failed: "))

    def test_a_commit_message_outside_utf8_is_read_with_the_byte_replaced(self):
        self.repo.git("config", "i18n.logOutputEncoding", "ISO-8859-1")
        self.repo.commit(A_NON_ASCII_SUBJECT, "--allow-empty")

        self.assertIn(
            A_NON_ASCII_SUBJECT.replace("\u00fc", "\ufffd"),
            gitcall.commit_messages(),
        )

    def test_only_a_depth_limited_clone_is_shallow(self):
        clone = a_folder(self) / "clone"
        self.repo.git(
            "clone", "-q", "--depth", "1", self.repo.path.as_uri(), str(clone)
        )

        self.assertTrue(gitcall.is_shallow(clone))
        self.assertFalse(gitcall.is_shallow())

    def test_the_prefix_is_the_folder_below_the_top(self):
        self.assertEqual(gitcall.path_prefix(), "")
        os.chdir(self.repo.path / "vendor")

        self.assertEqual(gitcall.path_prefix(), "vendor/")

    def test_a_folder_name_with_a_form_feed_is_the_whole_prefix(self):
        folder = self.repo.path / "a\x0cb"
        folder.mkdir()
        os.chdir(folder)

        self.assertEqual(gitcall.path_prefix(), "a\x0cb/")

    def test_a_bare_carriage_return_in_a_changed_line_stays_inside_the_line(self):
        self.repo.git("config", "core.autocrlf", "false")
        (self.repo.path / "cr.txt").write_bytes(b"one\rtwo\n")
        self.repo.commit("a line with a carriage return")
        span = gitcall.Comparison("HEAD~1", "HEAD", ["cr.txt"])

        patch = gitcall.patch(span, prefix="", zero_context=True)

        self.assertIn("+one\rtwo\n", patch)

    def test_a_line_of_a_crlf_file_keeps_its_carriage_return(self):
        # The line ends are stored as written, whatever the user's own setting.
        self.repo.git("config", "core.autocrlf", "false")
        (self.repo.path / "crlf.txt").write_bytes(b"one\r\ntwo\r\n")
        self.repo.commit("a file with CRLF line ends")
        span = gitcall.Comparison("HEAD~1", "HEAD", ["crlf.txt"])

        patch = gitcall.patch(span, prefix="", zero_context=True)

        self.assertIn("+one\r\n+two\r\n", patch)

    def test_a_file_name_with_a_carriage_return_is_listed_as_stored(self):
        self.repo.write("cr\r.txt", "x\n")

        self.assertEqual(gitcall.untracked_paths(["."]), ["cr\r.txt"])

    def test_an_author_name_with_a_line_separator_is_one_author(self):
        self.repo.git("config", "user.name", "a\u2028b")
        self.repo.write("keep.txt", "c\n")
        self.repo.commit("by another author")

        authors = gitcall.commit_authors(self.head, "HEAD")

        self.assertEqual(authors, ["a\u2028b"])

    def test_committed_at_head_and_lines_at_head(self):
        self.assertTrue(gitcall.committed_at_head("keep.txt"))
        self.assertFalse(gitcall.committed_at_head("absent.txt"))
        self.assertEqual(gitcall.lines_at_head("keep.txt"), ["b"])
        self.assertIsNone(gitcall.lines_at_head("absent.txt"))

    def test_a_path_is_listed_under_each_spelling_the_index_or_head_stores(self):
        self.repo.git("mv", "keep.txt", "Keep.TXT")

        self.assertEqual(
            gitcall.stored_spellings("KEEP.txt", with_head=False), ["Keep.TXT"]
        )
        self.assertEqual(
            gitcall.stored_spellings("KEEP.txt", with_head=True),
            ["Keep.TXT", "keep.txt"],
        )
        self.assertEqual(gitcall.stored_spellings("absent.txt", with_head=True), [])

    def test_the_staged_text_and_paths_against_head(self):
        self.repo.write("keep.txt", "staged\n")
        self.repo.git("add", "keep.txt")
        self.repo.write("keep.txt", "b\n")

        self.assertEqual(gitcall.text_in_index("keep.txt"), "staged\n")
        self.assertIsNone(gitcall.text_in_index("absent.txt"))
        self.assertEqual(gitcall.paths_staged_since_head(["keep.txt"]), ["keep.txt"])

    def test_a_renamed_path_is_listed_under_both_names(self):
        self.repo.git("mv", "keep.txt", "moved.txt")

        self.assertEqual(
            gitcall.paths_staged_since_head(["."]), ["keep.txt", "moved.txt"]
        )
        self.assertEqual(
            gitcall.paths_changed_since_head(["."]), ["keep.txt", "moved.txt"]
        )

    def test_the_working_paths_against_head(self):
        self.repo.write("keep.txt", "c\n")
        self.repo.write("new.txt", "x\n")
        self.repo.write("x.log", "x\n")
        specs = ("keep.txt", "new.txt", "x.log")

        self.assertEqual(gitcall.paths_changed_since_head(specs), ["keep.txt"])
        self.assertEqual(gitcall.untracked_paths(specs), ["new.txt"])
        self.assertEqual(gitcall.ignored_paths(specs), ["x.log"])

    def test_the_last_commit_time_is_empty_for_an_untracked_path(self):
        self.assertRegex(gitcall.last_commit_time(["keep.txt"]), r"^\d{4}-\d\d-\d\dT")
        self.assertEqual(gitcall.last_commit_time(["absent.txt"]), "")

    def test_tracked_files_and_ignored_untracked_files(self):
        self.repo.write("vendor/x.log", "x\n")

        self.assertEqual(
            gitcall.tracked_files(["vendor"], self.repo.path), ["vendor/lib.txt"]
        )
        self.assertEqual(
            gitcall.ignored_untracked_files(["vendor"], self.repo.path),
            ["vendor/x.log"],
        )
        self.assertIsNone(gitcall.tracked_files(["vendor"], a_folder(self)))
        self.assertIsNone(gitcall.ignored_untracked_files(["vendor"], a_folder(self)))

    def test_is_ignored_reads_the_directory_above_a_dead_reinclude(self):
        self.repo.write(".gitignore", "bare/\n!bare/kept/\nstar/*\n!star/kept/\n")
        self.repo.write("bare/kept/x", "x\n")
        self.repo.write("star/kept/x", "x\n")

        self.assertIs(gitcall.is_ignored("bare/kept", self.repo.path), True)
        self.assertIs(gitcall.is_ignored("star/kept", self.repo.path), False)
        self.assertIsNone(gitcall.is_ignored("star/kept", a_folder(self)))

    def test_is_ignored_answers_none_where_git_fails_in_another_encoding(self):
        with (self.repo.path / ".git" / "config").open("ab") as config:
            config.write(b"[core]\n\tbare = \xff\xfe\n")

        self.assertIsNone(gitcall.is_ignored("keep.txt", self.repo.path))

    def test_both_ignore_rule_reads_pass_a_spaced_name_unsplit(self):
        self.repo.write(A_SPACED_NAME, "x\n")
        rule = IgnoreRule(".gitignore", "1", "*.log", A_SPACED_NAME)

        self.assertEqual(
            gitcall.ignore_rules_for([A_SPACED_NAME], self.repo.path), [rule]
        )
        self.assertEqual(
            gitcall.reported_ignore_rules([A_SPACED_NAME], self.repo.path), [rule]
        )
        self.assertEqual(gitcall.ignore_rules_for(["keep.txt"], self.repo.path), [])

    def test_only_the_strict_ignore_rule_read_raises_on_failure(self):
        elsewhere = a_folder(self)

        self.assertEqual(gitcall.reported_ignore_rules(["a.log"], elsewhere), [])
        with self.assertRaises(gitcall.GitError):
            gitcall.ignore_rules_for(["a.log"], elsewhere)

    def test_top_level_and_git_path(self):
        self.assertEqual(gitcall.top_level(self.repo.path / "vendor"), self.repo.path)
        self.assertEqual(gitcall.git_path("info/exclude"), ".git/info/exclude")
        with self.assertRaises(gitcall.GitError):
            gitcall.top_level(a_folder(self))

    def test_unignored_files_and_ignored_entries(self):
        self.repo.write("new.txt", "x\n")
        self.repo.write("logs/a.log", "x\n")

        self.assertEqual(
            gitcall.unignored_files(),
            ["new.txt", ".gitignore", "keep.txt", "latin1.txt", "vendor/lib.txt"],
        )
        self.assertIn("logs/", gitcall.ignored_entries())

    def test_commit_of_refuses_a_dash_led_or_empty_value_before_git(self):
        self.assertEqual(gitcall.commit_of("HEAD"), self.head)
        self.assertIsNone(gitcall.commit_of("nope"))
        with unittest.mock.patch.object(gitcall, "_run") as run:
            self.assertIsNone(gitcall.commit_of("--output=/tmp/out"))
            self.assertIsNone(gitcall.commit_of(""))
        run.assert_not_called()

    def test_the_revision_reads_refuse_a_dash_led_or_empty_value_before_git(self):
        for value in (AN_OPTION_VALUE, ""):
            with (
                self.subTest(value=value),
                unittest.mock.patch.object(gitcall, "_run") as run,
            ):
                self.assertIsNone(gitcall.tree_of(value))
                self.assertIsNone(gitcall.merge_base(value, "HEAD"))
                self.assertIsNone(gitcall.merge_base("HEAD", value))
                self.assertIsNone(gitcall.is_ancestor_of_head(value))
                run.assert_not_called()

    def test_the_change_reads_raise_on_a_dash_led_or_empty_value_before_git(self):
        written = self.repo.path.parent / f"{self.repo.path.name}-diff-output"
        self.addCleanup(written.unlink, missing_ok=True)
        option = f"{AN_OPTION_VALUE}{written}"
        reads = {
            "changed_paths": gitcall.changed_paths,
            "commit_authors": gitcall.commit_authors,
            "range_commits": gitcall.range_commits,
            "range_log": gitcall.range_log,
            "range_messages": gitcall.range_messages,
            "commits_no_remote_holds": gitcall.commits_no_remote_holds,
            "tags_in_range": gitcall.tags_in_range,
            "changed_path_listing": lambda a, b: gitcall.changed_path_listing(
                Comparison(a, b), pair_renames=True
            ),
            "line_counts": lambda a, b: gitcall.line_counts(Comparison(a, b)),
            "patch": lambda a, b: gitcall.patch(
                Comparison(a, b), prefix="", zero_context=False
            ),
        }
        for name, read in reads.items():
            for pair in ((option, "HEAD"), ("HEAD", option), ("", "HEAD")):
                with self.subTest(read=name, pair=pair):
                    with self.assertRaises(gitcall.GitError):
                        read(*pair)
                    self.assertFalse(written.exists())

    def test_the_single_commit_reads_refuse_a_dash_led_or_empty_value_before_git(
        self,
    ):
        with unittest.mock.patch.object(gitcall.subprocess, "run") as run:
            for value in (AN_OPTION_VALUE, ""):
                with self.subTest(value=value):
                    self.assertFalse(gitcall.holds_path(value, "a-path"))
                    with self.assertRaises(gitcall.GitError):
                        gitcall.reached_by_a_ref(value)
            run.assert_not_called()

    def test_the_range_reads_of_a_feature(self):
        self.repo.git("tag", "marked", self.head)
        self.repo.git("update-ref", "refs/remotes/origin/main", self.base)

        (logged,) = gitcall.range_log(self.base, self.head)
        self.assertEqual(logged.commit, self.head)
        self.assertEqual(logged.email, self.repo.git("log", "-1", "--format=%ae"))
        self.assertEqual(logged.subject, self.repo.git("log", "-1", "--format=%s"))
        self.assertIn(logged.subject, gitcall.range_messages(self.base, self.head))
        self.assertEqual(
            gitcall.commits_no_remote_holds(self.base, self.head), [self.head]
        )
        self.assertEqual(gitcall.tags_in_range(self.base, self.head), ["marked"])
        self.assertTrue(gitcall.reached_by_a_ref(self.base))
        self.assertEqual(
            gitcall.current_branch(), self.repo.git("branch", "--show-current")
        )
        self.assertFalse(gitcall.has_uncommitted_changes())
        self.assertEqual(
            gitcall.configured_email(), self.repo.git("config", "user.email")
        )

    def test_a_commit_resolves_to_its_tree_and_an_unknown_one_to_none(self):
        self.assertEqual(
            gitcall.tree_of(self.head), self.repo.git("rev-parse", "HEAD^{tree}")
        )
        self.assertIsNone(gitcall.tree_of(AN_UNKNOWN_COMMIT))

    def test_merge_base_and_is_ancestor_of_head(self):
        unrelated = self.repo.git("commit-tree", "HEAD^{tree}", "-m", "alone")

        self.assertEqual(gitcall.merge_base(self.head, self.base), self.base)
        self.assertIsNone(gitcall.merge_base(self.head, unrelated))
        self.assertTrue(gitcall.is_ancestor_of_head(self.base))
        self.assertFalse(gitcall.is_ancestor_of_head(unrelated))
        self.assertIsNone(gitcall.is_ancestor_of_head(AN_UNKNOWN_COMMIT))

    def test_range_commits_names_each_commit_with_its_tree_and_parents_oldest_first(
        self,
    ):
        (only,) = gitcall.range_commits(self.base, self.head)

        self.assertEqual(only.commit, self.head)
        self.assertEqual(only.tree, self.repo.git("rev-parse", "HEAD^{tree}"))
        self.assertEqual(only.parents, (self.base,))
        self.assertEqual(gitcall.range_commits(self.head, self.head), [])

    def test_the_authors_of_a_range_are_listed(self):
        self.assertEqual(gitcall.commit_authors(self.base, self.head), ["t"])

    def test_changed_paths_and_the_listing(self):
        self.repo.git("mv", "keep.txt", "moved.txt")
        self.repo.commit("move")
        span = Comparison("HEAD~1", "HEAD", [":(top)", ":(top,glob,exclude)x/**"])

        self.assertEqual(
            gitcall.changed_paths("HEAD~1", "HEAD"), ["keep.txt", "moved.txt"]
        )
        self.assertEqual(
            gitcall.changed_path_listing(span, pair_renames=True), ["moved.txt"]
        )
        self.assertEqual(
            gitcall.changed_path_listing(span, pair_renames=False),
            ["keep.txt", "moved.txt"],
        )

    def test_the_listing_names_a_file_with_a_quote_or_a_backslash_as_stored(self):
        for name in ('we"ird.txt', "back\\slash.txt"):
            self.repo.write(name, "x\n")
        self.repo.commit("names git quotes in a line-separated listing")
        span = Comparison("HEAD~1", "HEAD")

        self.assertEqual(
            gitcall.changed_path_listing(span, pair_renames=True),
            ["back\\slash.txt", 'we"ird.txt'],
        )

    def test_the_line_counts_carry_modes_and_paths(self):
        counts = gitcall.line_counts(Comparison(self.base, self.head))

        self.assertIn("1\t1\tkeep.txt\0", counts)
        self.assertTrue(counts.startswith(":100644 100644 "))

    def test_patch_spells_the_prefix_and_replaces_undecodable_bytes(self):
        span = Comparison(self.base, self.head)

        whole = gitcall.patch(span, prefix=A_MEMBER_PREFIX, zero_context=False)
        self.assertIn(f"\n+++ b/{A_MEMBER_PREFIX}keep.txt\n", whole)
        self.assertIn("\n+caf\ufffd\n", whole)
        self.assertIn(
            "@@ -1 +1 @@\n", gitcall.patch(span, prefix="", zero_context=True)
        )

    def test_a_configured_diff_driver_prefix_or_converter_never_changes_the_patch(self):
        span = Comparison("HEAD~1", "HEAD", ["keep.txt"])
        plain = gitcall.patch(span, prefix="", zero_context=False)
        self.assertIn("\n+++ b/keep.txt\n", plain)
        self.repo.write(".git/info/attributes", "*.txt diff=hide\n")
        for key, value in (
            ("diff.external", A_DIFF_DRIVER),
            ("diff.hide.textconv", A_DIFF_DRIVER),
            ("diff.dstPrefix", "zz/"),
            ("diff.noprefix", "true"),
            ("diff.mnemonicPrefix", "true"),
            ("color.ui", "always"),
            ("color.diff", "always"),
        ):
            with self.subTest(key=key):
                self.repo.git("config", key, value)
                self.addCleanup(self.repo.git, "config", "--unset", key)

                self.assertEqual(
                    gitcall.patch(span, prefix="", zero_context=False), plain
                )

    def test_two_distant_changes_are_two_hunks_under_a_setting_that_joins_them(self):
        self.repo.write("lines.txt", "".join(f"{n}\n" for n in range(8)))
        self.repo.commit("eight lines")
        self.repo.write(
            "lines.txt", "".join(f"{n}\n" for n in ("0", "B", 2, 3, 4, 5, "G", 7))
        )
        self.repo.commit("change the second and the seventh")
        self.repo.git("config", "diff.interHunkContext", "10")
        span = Comparison("HEAD~1", "HEAD", ["lines.txt"])

        hunks = gitcall.patch(span, prefix="", zero_context=True).count("\n@@ ")

        self.assertEqual(hunks, TWO_HUNKS)

    def test_an_untracked_file_is_an_uncommitted_change_under_a_setting_that_hides_it(
        self,
    ):
        self.repo.git("config", "status.showUntrackedFiles", "no")
        self.repo.write("notes.txt", "x\n")

        self.assertTrue(gitcall.has_uncommitted_changes())

    def test_a_subject_that_holds_the_field_separator_stays_one_logged_commit(self):
        head = self.repo.commit(A_SUBJECT_WITH_A_SEPARATOR, "--allow-empty")

        (logged,) = gitcall.range_log(self.head, head)

        self.assertEqual(logged.subject, A_SUBJECT_WITH_A_SEPARATOR)

    def test_tree_of_working_copy_keeps_an_executable_s_mode_where_git_ignores_modes(
        self,
    ):
        self.repo.write("run.sh", "#!/bin/sh\n")
        (self.repo.path / "run.sh").chmod(0o755)
        self.repo.commit("an executable")
        self.repo.git("config", "core.fileMode", "false")

        tree = gitcall.tree_of_working_copy(a_folder(self) / "index")

        self.assertEqual(gitcall.changed_paths("HEAD", tree), [])

    def test_tree_of_working_copy_leaves_the_real_index_alone(self):
        self.repo.write("new.txt", "x\n")
        index = a_folder(self) / "index"

        tree = gitcall.tree_of_working_copy(index)

        self.assertIn("new.txt", self.repo.git("ls-tree", "--name-only", tree))
        self.assertEqual(self.repo.git("status", "--porcelain"), "?? new.txt")

    def test_tree_of_working_copy_holds_the_tracked_files_an_ignore_rule_matches(self):
        self.repo.write("kept.bin", "old\n")
        self.repo.write("gone.bin", "old\n")
        self.repo.commit("two files")
        self.repo.write(".gitignore", "*.bin\n")
        self.repo.commit("ignore them")
        self.repo.write("kept.bin", "edited\n")
        (self.repo.path / "gone.bin").unlink()
        self.repo.write("gone.bin/now-a-folder.txt", "x\n")

        tree = gitcall.tree_of_working_copy(a_folder(self) / "index")

        self.assertEqual(self.repo.git("show", f"{tree}:kept.bin"), "edited")
        self.assertEqual(self.repo.git("ls-tree", "--name-only", tree, "gone.bin"), "")

    def test_a_moved_submodule_is_a_change_under_a_setting_that_ignores_them(self):
        inner = add_a_submodule(self, self.repo)
        self.repo.commit("add a submodule")
        self.repo.git("config", "diff.ignoreSubmodules", "all")
        commit_empty(inner, "moved")

        tree = gitcall.tree_of_working_copy(a_folder(self) / "index")

        self.assertEqual(gitcall.changed_paths("HEAD", tree), [A_SUBMODULE])

    def test_a_git_dir_variable_never_redirects_the_root(self):
        other = a_folder(self)
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        for name, value in (
            ("GIT_DIR", str(other / ".git")),
            ("GIT_WORK_TREE", str(other)),
            ("GIT_OBJECT_DIRECTORY", str(other / ".git" / "objects")),
        ):
            with (
                self.subTest(name=name),
                unittest.mock.patch.dict(os.environ, {name: value}),
            ):
                self.assertEqual(gitcall.head_commit(self.repo.path), self.head)

    def test_the_scratch_index_wins_over_a_callers_index_variable(self):
        self.repo.write("new.txt", "x\n")
        callers = a_folder(self) / "callers-index"
        index = a_folder(self) / "index"

        with unittest.mock.patch.dict(os.environ, {"GIT_INDEX_FILE": str(callers)}):
            tree = gitcall.tree_of_working_copy(index)

        self.assertIn("new.txt", self.repo.git("ls-tree", "--name-only", tree))
        self.assertTrue(index.exists())
        self.assertFalse(callers.exists())

    def test_tree_of_working_copy_starts_no_monitor_and_no_hook(self):
        markers = a_folder(self)
        monitor = markers / "monitor.sh"
        monitor.write_text(MARKER_SCRIPT.format(marker=markers / "monitor-ran"))
        hook = self.repo.path / ".git" / "hooks" / "post-index-change"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(MARKER_SCRIPT.format(marker=markers / "hook-ran"))
        for program in (monitor, hook):
            program.chmod(0o755)
        self.repo.git("config", "core.fsmonitor", str(monitor))
        self.repo.write("keep.txt", "c\n")
        self.repo.write("new.txt", "x\n")

        gitcall.tree_of_working_copy(a_folder(self) / "index")
        gitcall.paths_changed_since_head(["keep.txt"])

        self.assertEqual(sorted(p.name for p in markers.iterdir()), ["monitor.sh"])

    def test_the_log_reads_start_no_signature_program(self):
        markers = a_folder(self)
        program = markers / "gpg.sh"
        program.write_text(MARKER_SCRIPT.format(marker=markers / "gpg-ran"))
        program.chmod(0o755)
        self.repo.write("keep.txt", "c\n")
        self.repo.git("add", "-A")
        signed = subprocess.run(
            ["git", "hash-object", "-t", "commit", "-w", "--stdin"],
            input=SIGNED_COMMIT.format(
                tree=self.repo.git("write-tree"), parent=self.head
            ),
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        self.repo.git("update-ref", "HEAD", signed)

        def reads():
            return (
                gitcall.head_commit_seconds(),
                gitcall.commit_messages(),
                gitcall.last_commit_time(["keep.txt"]),
                gitcall.commit_authors(self.base, "HEAD"),
                gitcall.lines_at_head("keep.txt"),
            )

        plain = reads()
        self.repo.git("config", "log.showSignature", "true")
        self.repo.git("config", "gpg.program", str(program))

        self.assertEqual(reads(), plain)
        self.assertEqual(sorted(p.name for p in markers.iterdir()), ["gpg.sh"])

    def test_tree_of_working_copy_keeps_the_clean_filter_s_tree(self):
        self.repo.git("config", "filter.upper.clean", "tr a-z A-Z")
        self.repo.write(".gitattributes", "new.txt filter=upper\n")
        self.repo.write("new.txt", "x\n")
        index = a_folder(self) / "plain-index"
        env = {**os.environ, "GIT_INDEX_FILE": str(index)}
        for args in (("add", "-A"), ("write-tree",)):
            done = subprocess.run(
                ["git", *args], env=env, check=True, capture_output=True, text=True
            )

        tree = gitcall.tree_of_working_copy(a_folder(self) / "index")

        self.assertEqual(tree, done.stdout.strip())
        self.assertEqual(self.repo.git("cat-file", "-p", f"{tree}:new.txt"), "X")

    def test_the_canonical_environment_overrides_the_callers(self):
        with unittest.mock.patch.dict(os.environ, {"GIT_PAGER": "less"}):
            pager = gitcall._run("var", "GIT_PAGER")

        self.assertEqual(pager.stdout, "cat\n")

    def test_a_missing_git_binary_raises_os_error(self):
        with (
            unittest.mock.patch.dict(os.environ, {"PATH": str(self.repo.path)}),
            self.assertRaises(OSError),
        ):
            gitcall.inside_repository()


@unittest.skipIf(
    shutil.which("git") is None or _git_version() < NO_LAZY_FETCH_SINCE,
    "git 2.45 or later required: older git ignores GIT_NO_LAZY_FETCH",
)
class PartialClone(unittest.TestCase):
    """A blob-less clone whose promisor remote names a transport that starts a program; the process runs in it."""

    def setUp(self):
        scratch = a_folder(self)
        self.markers = scratch / "markers"
        self.markers.mkdir()
        program = self.markers / "transport.sh"
        program.write_text(MARKER_SCRIPT.format(marker=self.markers / "fetch-ran"))
        program.chmod(0o755)
        source = Repo(scratch / "source").init()
        source.git("config", "uploadpack.allowFilter", "true")
        for text in ("a\n", "b\n"):
            source.write("keep.txt", text)
            source.commit()
        clone = Repo(scratch / "clone")
        Repo(scratch).git(
            "clone",
            "-q",
            "--no-checkout",
            "--filter=blob:none",
            f"file://{source.path}",
            str(clone.path),
        )
        clone.git("config", "protocol.ext.allow", "always")
        clone.git("remote", "set-url", "origin", f"ext::{program}")
        work_in(self, clone.path)

    def test_a_missing_object_is_never_fetched(self):
        self.assertIsNone(gitcall.lines_at_head("keep.txt"))
        with self.assertRaises(gitcall.GitError):
            gitcall.line_counts(Comparison("HEAD~1", "HEAD"))

        self.assertEqual(
            sorted(p.name for p in self.markers.iterdir()), ["transport.sh"]
        )


def three_commits(top: Path) -> tuple[str, str, str]:
    """Return three commits; the second adds a file in a folder."""
    repo = Repo(top / "repo").init()
    repo.write("keep.txt", "a\n")
    base = repo.commit("base")
    repo.write("keep.txt", "b\n")
    repo.write("sub/new.txt", "x\n")
    second = repo.commit("second")
    repo.write("keep.txt", "c\n")
    return base, second, repo.commit("third")


THREE_COMMITS = History(three_commits)


@unittest.skipIf(shutil.which("git") is None, "git required")
class RewindUnpublishedCommits(unittest.TestCase):
    """A repository of three commits on main: base, a second that changes keep.txt and adds sub/new.txt, a third that changes keep.txt again."""

    def setUp(self):
        top, (self.base, self.second, self.head) = THREE_COMMITS.copy_for(self)
        self.repo = Repo(top / "repo")

    def refusal(self, target):
        with self.assertRaises(gitcall.RewindRefusedError) as raised:
            gitcall.rewind_unpublished_commits(target, self.repo.path)
        self.assertEqual(self.repo.git("rev-parse", "HEAD"), self.head)
        self.assertIn("nothing moved", str(raised.exception))
        return str(raised.exception)

    def not_made(self, target):
        """Rewind to the target, expect git not to make the move, and return its words."""
        with self.assertRaises(gitcall.RewindFailedError) as raised:
            gitcall.rewind_unpublished_commits(target, self.repo.path)
        self.assertEqual(raised.exception.old, self.head)
        self.assertEqual(raised.exception.head, self.head)
        return raised.exception.stderr

    def test_the_branch_the_index_and_the_tree_move_and_the_backup_names_the_start(
        self,
    ):
        done = gitcall.rewind_unpublished_commits(self.base, self.repo.path)

        self.assertEqual(
            done, gitcall.Rewind(branch="main", old=self.head, backed_up=True)
        )
        self.assertEqual(self.repo.git("rev-parse", "refs/heads/main"), self.base)
        self.assertEqual(self.repo.git("symbolic-ref", "HEAD"), "refs/heads/main")
        self.assertEqual(
            self.repo.git("rev-parse", gitcall.REWIND_BACKUP_REF), self.head
        )
        self.assertEqual(self.repo.git("status", "--porcelain"), "")
        self.assertEqual(self.repo.read("keep.txt"), "a\n")
        self.assertFalse((self.repo.path / "sub").exists())

    def test_the_backup_is_a_target_from_commits_made_after_the_rewind(self):
        gitcall.rewind_unpublished_commits(self.base, self.repo.path)
        self.repo.write("other.txt", "y\n")
        regrouped = self.repo.commit("regrouped")

        done = gitcall.rewind_unpublished_commits(self.head, self.repo.path)

        self.assertEqual(done.old, regrouped)
        self.assertEqual(self.repo.git("rev-parse", "HEAD"), self.head)
        self.assertEqual(
            self.repo.git("rev-parse", gitcall.REWIND_BACKUP_REF), regrouped
        )

    def test_a_target_that_is_no_full_commit_id_is_refused(self):
        tree = self.repo.git("rev-parse", "HEAD^{tree}")
        self.repo.git("branch", "side", self.base)
        for target in (
            "",
            "side",
            "HEAD~1",
            self.base[:12],
            self.base.upper(),
            f"{self.base}^",
            "--force",
            tree,
            AN_UNKNOWN_COMMIT,
        ):
            with self.subTest(target=target):
                self.refusal(target)

    def test_the_current_commit_is_refused(self):
        self.assertIn("nothing to rewind", self.refusal(self.head))

    def test_a_commit_off_the_branch_that_is_not_the_backup_is_refused(self):
        self.repo.git("checkout", "-q", "-b", "side", self.base)
        self.repo.write("side.txt", "s\n")
        side = self.repo.commit("side")
        self.repo.git("checkout", "-q", "main")

        self.assertIn("neither an ancestor", self.refusal(side))

    def test_a_detached_head_is_refused(self):
        self.repo.git("checkout", "-q", "--detach")

        self.assertIn("no branch", self.refusal(self.base))

    def test_a_changed_tracked_file_and_a_staged_change_are_refused(self):
        self.repo.write("keep.txt", "edited\n")
        self.assertIn("a tracked file or the index", self.refusal(self.base))

        self.repo.git("add", "keep.txt")
        self.assertIn("a tracked file or the index", self.refusal(self.base))

    def test_an_edit_git_was_told_to_assume_unchanged_is_refused_and_kept(self):
        self.repo.git("update-index", "--assume-unchanged", "keep.txt")
        self.repo.write("keep.txt", "mine\n")

        self.assertIn("would be overwritten", self.not_made(self.base))
        self.assertEqual(self.repo.read("keep.txt"), "mine\n")

    def test_an_untracked_file_out_of_the_way_stays(self):
        self.repo.write("notes.txt", "mine\n")

        gitcall.rewind_unpublished_commits(self.base, self.repo.path)

        self.assertEqual(self.repo.read("notes.txt"), "mine\n")

    def test_a_file_no_commit_holds_where_the_target_holds_a_path_is_refused_and_kept(
        self,
    ):
        self.repo.git("rm", "-qr", "sub")
        self.repo.write(".gitignore", "ignored\n")
        self.head = self.repo.commit("remove sub")
        for name, place in (("sub/new.txt", "the path"), ("sub", "its folder")):
            for ignored in (False, True):
                with self.subTest(place=place, ignored=ignored):
                    self.repo.write(".git/info/exclude", "sub\n" if ignored else "")
                    self.repo.write(name, "mine\n")

                    self.assertIn("would be overwritten", self.not_made(self.second))
                    self.assertEqual(self.repo.read(name), "mine\n")
                    shutil.rmtree(self.repo.path / "sub", ignore_errors=True)
                    (self.repo.path / "sub").unlink(missing_ok=True)

    def test_each_unfinished_operation_is_refused(self):
        for name, operation in gitcall._UNFINISHED_OPERATION_STATE:
            with self.subTest(state=name):
                state = self.repo.path / ".git" / name
                state.write_text(self.second, encoding="utf-8")

                self.assertIn(f"{operation} is in progress", self.refusal(self.base))
                state.unlink()

    def test_a_commit_a_remote_tracking_branch_holds_is_never_dropped(self):
        self.repo.git("update-ref", "refs/remotes/origin/main", self.second)

        message = self.refusal(self.base)

        self.assertIn(f"holds {self.second}", message)
        gitcall.rewind_unpublished_commits(self.second, self.repo.path)
        self.assertEqual(self.repo.git("rev-parse", "HEAD"), self.second)

    @unittest.skipIf(os.geteuid() == 0, "root writes everywhere")
    def test_a_folder_or_a_file_that_takes_no_write_is_refused_before_the_backup(
        self,
    ):
        folder = self.repo.path / "sub"
        folder.chmod(0o555)
        self.addCleanup(folder.chmod, 0o755)
        self.assertIn(f"the folder {folder} takes no write", self.refusal(self.base))

        folder.chmod(0o755)
        (self.repo.path / "keep.txt").chmod(0o444)
        self.assertIn("keep.txt takes no write", self.refusal(self.base))
        self.assertIsNone(gitcall.commit_of(gitcall.REWIND_BACKUP_REF, self.repo.path))

    @unittest.skipIf(os.geteuid() == 0, "root writes everywhere")
    def test_a_file_outside_the_folder_the_rewind_runs_in_is_asked_too(self):
        (self.repo.path / "keep.txt").chmod(0o444)
        self.addCleanup((self.repo.path / "keep.txt").chmod, 0o644)

        with self.assertRaises(gitcall.RewindRefusedError) as raised:
            gitcall.rewind_unpublished_commits(self.base, self.repo.path / "sub")

        self.assertIn("keep.txt takes no write", str(raised.exception))

    @unittest.skipIf(os.geteuid() == 0, "root enters every folder")
    def test_a_folder_that_cannot_be_entered_above_a_path_is_refused(self):
        self.repo.write("deep/er/x.txt", "x\n")
        self.head = self.repo.commit("a nested path")
        folder = self.repo.path / "deep"
        folder.chmod(0o000)
        self.addCleanup(folder.chmod, 0o755)

        self.assertIn("takes no write", self.refusal(self.second))

    def checkout_replaced_by(self, *replacement):
        """Patch the runner so the rewind's checkout runs the replacement git command instead."""
        run = gitcall._run

        def runner(*args, **options):
            return run(*(replacement if args[0] == "checkout" else args), **options)

        return unittest.mock.patch.object(gitcall, "_run", side_effect=runner)

    def test_a_checkout_that_exits_0_without_moving_has_not_landed(self):
        with self.checkout_replaced_by("rev-parse", "--git-dir"):
            self.not_made(self.base)

    def test_a_checkout_that_leaves_the_branch_has_not_landed(self):
        with (
            self.checkout_replaced_by("checkout", "--quiet", "--detach", self.base),
            self.assertRaises(gitcall.RewindFailedError) as raised,
        ):
            gitcall.rewind_unpublished_commits(self.base, self.repo.path)

        self.assertEqual(raised.exception.head, self.base)

    def test_a_backup_that_cannot_be_written_is_reported_with_the_move(self):
        gitcall.rewind_unpublished_commits(self.second, self.repo.path)
        lock = self.repo.path / ".git" / "refs" / "prepare-ship" / "backup.lock"
        lock.touch()

        done = gitcall.rewind_unpublished_commits(self.base, self.repo.path)

        self.assertFalse(done.backed_up)
        self.assertEqual(self.repo.git("rev-parse", "HEAD"), self.base)

    def test_a_move_git_does_not_make_writes_no_backup(self):
        (self.repo.path / ".git" / "index.lock").touch()

        self.assertIn("index.lock", self.not_made(self.base))
        self.assertIsNone(gitcall.commit_of(gitcall.REWIND_BACKUP_REF, self.repo.path))

    def test_an_undo_git_does_not_make_keeps_the_backup_it_needs(self):
        gitcall.rewind_unpublished_commits(self.base, self.repo.path)
        self.repo.write("sub/new.txt", "mine\n")

        with self.assertRaises(gitcall.RewindFailedError):
            gitcall.rewind_unpublished_commits(self.head, self.repo.path)

        self.assertEqual(
            self.repo.git("rev-parse", gitcall.REWIND_BACKUP_REF), self.head
        )
        (self.repo.path / "sub/new.txt").unlink()
        gitcall.rewind_unpublished_commits(self.head, self.repo.path)
        self.assertEqual(self.repo.git("rev-parse", "HEAD"), self.head)

    def test_a_checkout_that_wrote_the_tree_and_not_the_branch_has_not_landed(self):
        (self.repo.path / ".git" / "refs" / "heads" / "main.lock").touch()

        self.assertIn("main.lock", self.not_made(self.base))
        self.assertEqual(self.repo.read("keep.txt"), "a\n")
        self.assertIsNone(gitcall.commit_of(gitcall.REWIND_BACKUP_REF, self.repo.path))

    def test_a_checkout_that_stops_after_writing_a_new_file_has_not_landed(self):
        self.repo.write(".gitattributes", "z-filtered.txt filter=stops\n")
        self.repo.write("a-plain.txt", "x\n")
        self.repo.write("z-filtered.txt", "x\n")
        with_both = self.repo.commit("two files, one filtered")
        self.repo.git("rm", "-q", "a-plain.txt", "z-filtered.txt")
        self.head = self.repo.commit("remove both")
        self.repo.git("config", "filter.stops.smudge", "false")
        self.repo.git("config", "filter.stops.required", "true")

        self.not_made(with_both)

        self.assertEqual(self.repo.read("a-plain.txt"), "x\n")

    def test_a_tag_named_like_the_branch_does_not_change_which_branch_moves(self):
        self.repo.git("tag", "main", self.second)

        done = gitcall.rewind_unpublished_commits(self.base, self.repo.path)

        self.assertEqual(done.branch, "main")
        self.assertEqual(self.repo.git("symbolic-ref", "HEAD"), "refs/heads/main")
        self.assertEqual(self.repo.git("rev-parse", "refs/heads/main"), self.base)

    def test_a_tracked_folder_the_target_holds_as_a_file_is_replaced(self):
        self.repo.git("rm", "-qr", "sub")
        self.repo.write("sub", "a file\n")
        as_file = self.repo.commit("sub as a file")
        self.repo.git("rm", "-q", "sub")
        self.repo.write("sub/new.txt", "x\n")
        self.head = self.repo.commit("sub as a folder again")

        gitcall.rewind_unpublished_commits(as_file, self.repo.path)

        self.assertEqual(self.repo.read("sub"), "a file\n")

    def test_an_untracked_file_inside_a_submodule_is_no_tracked_change(self):
        add_a_submodule(self, self.repo)
        self.head = self.repo.commit("add a submodule")
        self.repo.write("inner/build.out", "junk\n")

        gitcall.rewind_unpublished_commits(self.second, self.repo.path)

        self.assertEqual(self.repo.git("rev-parse", "HEAD"), self.second)

    def test_a_replace_ref_does_not_stand_in_for_the_target(self):
        self.repo.git("replace", self.base, self.second)

        gitcall.rewind_unpublished_commits(self.base, self.repo.path)

        self.assertEqual(self.repo.read("keep.txt"), "a\n")

    def test_a_tracked_file_named_like_a_revision_does_not_stop_the_rewind(self):
        self.repo.write("HEAD", "a file\n")
        self.head = self.repo.commit("a file named HEAD")

        gitcall.rewind_unpublished_commits(self.base, self.repo.path)

        self.assertEqual(self.repo.git("rev-parse", "HEAD"), self.base)

    def test_the_rewind_starts_no_hook(self):
        markers = a_folder(self)
        hooks = self.repo.path / ".git" / "hooks"
        hooks.mkdir(exist_ok=True)
        for name in ("reference-transaction", "post-index-change", "post-checkout"):
            (hooks / name).write_text(MARKER_SCRIPT.format(marker=markers / name))
            (hooks / name).chmod(0o755)

        gitcall.rewind_unpublished_commits(self.base, self.repo.path)

        self.assertEqual(list(markers.iterdir()), [])

    def test_outside_a_repository_no_branch_is_checked_out(self):
        with self.assertRaises(gitcall.RewindRefusedError):
            gitcall.rewind_unpublished_commits(self.base, a_folder(self))


if __name__ == "__main__":
    unittest.main()
