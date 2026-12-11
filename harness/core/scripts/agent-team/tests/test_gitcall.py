"""The engines' git operations, each against a real scratch repository, the canonical environment, and a missing binary."""

import os
import shutil
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import gitcall
from gitcall import Comparison, IgnoreRule, git_environment

A_DIFF_DRIVER = "/usr/bin/true"
A_SPACED_NAME = "a b; c.log"
LATIN1_BYTES = b"caf\xe9\n"
A_MEMBER_PREFIX = "../product-api/"
AN_UNKNOWN_COMMIT = "0" * 40
AN_OPTION_VALUE = "--output="
# Each names which repository, index, object store or configuration git
# reads, or rewrites a diff.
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


def _scratch(test: unittest.TestCase) -> Path:
    holder = tempfile.TemporaryDirectory()
    test.addCleanup(holder.cleanup)
    return Path(holder.name).resolve()


@unittest.skipIf(shutil.which("git") is None, "git required")
class Operations(unittest.TestCase):
    """A repository whose second commit changes keep.txt and adds a Latin-1 file; the process runs in it."""

    def setUp(self):
        self.repo = _scratch(self)
        cwd = Path.cwd()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, cwd)
        for args in (
            ("init", "-q"),
            ("config", "user.email", "t@example.invalid"),
            ("config", "user.name", "t"),
            ("config", "commit.gpgsign", "false"),
        ):
            self.git(*args)
        self.write("keep.txt", "a\n")
        self.write("vendor/lib.txt", "a\n")
        self.write(".gitignore", "*.log\n")
        self.commit("base REQ-DEMO-001")
        self.write("keep.txt", "b\n")
        (self.repo / "latin1.txt").write_bytes(LATIN1_BYTES)
        self.commit("change")
        self.head = self.git("rev-parse", "HEAD")
        self.base = self.git("rev-parse", "HEAD~1")

    def git(self, *args):
        done = subprocess.run(
            ["git", *args], check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    def write(self, name, text):
        (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / name).write_text(text, encoding="utf-8")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def test_inside_repository(self):
        self.assertTrue(gitcall.inside_repository(self.repo))
        self.assertFalse(gitcall.inside_repository(_scratch(self)))

    def test_has_commits(self):
        unborn = _scratch(self)
        self.git("init", "-q", str(unborn))

        self.assertTrue(gitcall.has_commits())
        self.assertFalse(gitcall.has_commits(unborn))

    def test_head_commit(self):
        self.assertEqual(gitcall.head_commit(self.repo), self.head)
        self.assertIsNone(gitcall.head_commit(_scratch(self)))

    def test_head_commit_seconds(self):
        stamp = float(self.git("log", "-1", "--format=%ct"))

        self.assertEqual(gitcall.head_commit_seconds(), stamp)

    def test_commit_messages_and_the_failure_naming_stderr(self):
        self.assertIn("base REQ-DEMO-001", gitcall.commit_messages(self.repo))
        with self.assertRaises(gitcall.GitError) as raised:
            gitcall.commit_messages(_scratch(self))

        self.assertIn("not a git repository", raised.exception.stderr)
        self.assertTrue(str(raised.exception).startswith("git log failed: "))

    def test_path_prefix(self):
        self.assertEqual(gitcall.path_prefix(), "")
        os.chdir(self.repo / "vendor")

        self.assertEqual(gitcall.path_prefix(), "vendor/")

    def test_committed_at_head_and_lines_at_head(self):
        self.assertTrue(gitcall.committed_at_head("keep.txt"))
        self.assertFalse(gitcall.committed_at_head("absent.txt"))
        self.assertEqual(gitcall.lines_at_head("keep.txt"), ["b"])
        self.assertIsNone(gitcall.lines_at_head("absent.txt"))

    def test_the_working_paths_against_head(self):
        self.write("keep.txt", "c\n")
        self.write("new.txt", "x\n")
        self.write("x.log", "x\n")
        specs = ("keep.txt", "new.txt", "x.log")

        self.assertEqual(gitcall.paths_changed_since_head(specs), ["keep.txt"])
        self.assertEqual(gitcall.untracked_paths(specs), ["new.txt"])
        self.assertEqual(gitcall.ignored_paths(specs), ["x.log"])

    def test_last_commit_time(self):
        self.assertRegex(gitcall.last_commit_time(["keep.txt"]), r"^\d{4}-\d\d-\d\dT")
        self.assertEqual(gitcall.last_commit_time(["absent.txt"]), "")

    def test_tracked_files_and_ignored_untracked_files(self):
        self.write("vendor/x.log", "x\n")

        self.assertEqual(
            gitcall.tracked_files(["vendor"], self.repo), ["vendor/lib.txt"]
        )
        self.assertEqual(
            gitcall.ignored_untracked_files(["vendor"], self.repo), ["vendor/x.log"]
        )
        self.assertIsNone(gitcall.tracked_files(["vendor"], _scratch(self)))

    def test_both_ignore_rule_reads_pass_a_spaced_name_unsplit(self):
        self.write(A_SPACED_NAME, "x\n")
        rule = IgnoreRule(".gitignore", "1", "*.log", A_SPACED_NAME)

        self.assertEqual(gitcall.ignore_rules_for([A_SPACED_NAME], self.repo), [rule])
        self.assertEqual(
            gitcall.reported_ignore_rules([A_SPACED_NAME], self.repo), [rule]
        )
        self.assertEqual(gitcall.ignore_rules_for(["keep.txt"], self.repo), [])

    def test_only_the_strict_ignore_rule_read_raises_on_failure(self):
        elsewhere = _scratch(self)

        self.assertEqual(gitcall.reported_ignore_rules(["a.log"], elsewhere), [])
        with self.assertRaises(gitcall.GitError):
            gitcall.ignore_rules_for(["a.log"], elsewhere)

    def test_top_level_and_git_path(self):
        self.assertEqual(gitcall.top_level(self.repo / "vendor"), self.repo)
        self.assertEqual(gitcall.git_path("info/exclude"), ".git/info/exclude")
        with self.assertRaises(gitcall.GitError):
            gitcall.top_level(_scratch(self))

    def test_unignored_files_and_ignored_entries(self):
        self.write("new.txt", "x\n")
        self.write("logs/a.log", "x\n")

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
        written = self.repo.parent / f"{self.repo.name}-diff-output"
        self.addCleanup(written.unlink, missing_ok=True)
        option = f"{AN_OPTION_VALUE}{written}"
        reads = {
            "changed_paths": gitcall.changed_paths,
            "commit_authors": gitcall.commit_authors,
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

    def test_tree_of(self):
        self.assertEqual(
            gitcall.tree_of(self.head), self.git("rev-parse", "HEAD^{tree}")
        )
        self.assertIsNone(gitcall.tree_of(AN_UNKNOWN_COMMIT))

    def test_merge_base_and_is_ancestor_of_head(self):
        unrelated = self.git("commit-tree", "HEAD^{tree}", "-m", "alone")

        self.assertEqual(gitcall.merge_base(self.head, self.base), self.base)
        self.assertIsNone(gitcall.merge_base(self.head, unrelated))
        self.assertTrue(gitcall.is_ancestor_of_head(self.base))
        self.assertFalse(gitcall.is_ancestor_of_head(unrelated))
        self.assertIsNone(gitcall.is_ancestor_of_head(AN_UNKNOWN_COMMIT))

    def test_commit_authors(self):
        self.assertEqual(gitcall.commit_authors(self.base, self.head), ["t"])

    def test_changed_paths_and_the_listing(self):
        self.git("mv", "keep.txt", "moved.txt")
        self.commit("move")
        span = Comparison("HEAD~1", "HEAD", [":(top)", ":(top,glob,exclude)x/**"])

        self.assertEqual(
            gitcall.changed_paths("HEAD~1", "HEAD"), ["keep.txt", "moved.txt"]
        )
        self.assertEqual(
            gitcall.changed_path_listing(span, pair_renames=True), "moved.txt\n"
        )
        self.assertEqual(
            gitcall.changed_path_listing(span, pair_renames=False),
            "keep.txt\nmoved.txt\n",
        )

    def test_line_counts(self):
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
        (self.repo / ".git" / "info" / "attributes").write_text("*.txt diff=hide\n")
        for key, value in (
            ("diff.external", A_DIFF_DRIVER),
            ("diff.hide.textconv", A_DIFF_DRIVER),
            ("diff.dstPrefix", "zz/"),
            ("diff.noprefix", "true"),
            ("diff.mnemonicPrefix", "true"),
        ):
            with self.subTest(key=key):
                self.git("config", key, value)
                self.addCleanup(self.git, "config", "--unset", key)

                self.assertEqual(
                    gitcall.patch(span, prefix="", zero_context=False), plain
                )

    def test_tree_of_working_copy_leaves_the_real_index_alone(self):
        self.write("new.txt", "x\n")
        index = _scratch(self) / "index"

        tree = gitcall.tree_of_working_copy(index)

        self.assertIn("new.txt", self.git("ls-tree", "--name-only", tree))
        self.assertEqual(self.git("status", "--porcelain"), "?? new.txt")

    def test_a_git_dir_variable_never_redirects_the_root(self):
        other = _scratch(self)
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
                self.assertEqual(gitcall.head_commit(self.repo), self.head)

    def test_the_scratch_index_wins_over_a_callers_index_variable(self):
        self.write("new.txt", "x\n")
        callers = _scratch(self) / "callers-index"
        index = _scratch(self) / "index"

        with unittest.mock.patch.dict(os.environ, {"GIT_INDEX_FILE": str(callers)}):
            tree = gitcall.tree_of_working_copy(index)

        self.assertIn("new.txt", self.git("ls-tree", "--name-only", tree))
        self.assertTrue(index.exists())
        self.assertFalse(callers.exists())

    def test_tree_of_working_copy_starts_no_monitor_and_no_hook(self):
        markers = _scratch(self)
        monitor = markers / "monitor.sh"
        monitor.write_text(MARKER_SCRIPT.format(marker=markers / "monitor-ran"))
        hook = self.repo / ".git" / "hooks" / "post-index-change"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(MARKER_SCRIPT.format(marker=markers / "hook-ran"))
        for program in (monitor, hook):
            program.chmod(0o755)
        self.git("config", "core.fsmonitor", str(monitor))
        self.write("keep.txt", "c\n")
        self.write("new.txt", "x\n")

        gitcall.tree_of_working_copy(_scratch(self) / "index")
        gitcall.paths_changed_since_head(["keep.txt"])

        self.assertEqual(sorted(p.name for p in markers.iterdir()), ["monitor.sh"])

    def test_the_log_reads_start_no_signature_program(self):
        markers = _scratch(self)
        program = markers / "gpg.sh"
        program.write_text(MARKER_SCRIPT.format(marker=markers / "gpg-ran"))
        program.chmod(0o755)
        self.write("keep.txt", "c\n")
        self.git("add", "-A")
        signed = subprocess.run(
            ["git", "hash-object", "-t", "commit", "-w", "--stdin"],
            input=SIGNED_COMMIT.format(tree=self.git("write-tree"), parent=self.head),
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        self.git("update-ref", "HEAD", signed)

        def reads():
            return (
                gitcall.head_commit_seconds(),
                gitcall.commit_messages(),
                gitcall.last_commit_time(["keep.txt"]),
                gitcall.commit_authors(self.base, "HEAD"),
                gitcall.lines_at_head("keep.txt"),
            )

        plain = reads()
        self.git("config", "log.showSignature", "true")
        self.git("config", "gpg.program", str(program))

        self.assertEqual(reads(), plain)
        self.assertEqual(sorted(p.name for p in markers.iterdir()), ["gpg.sh"])

    def test_tree_of_working_copy_keeps_the_clean_filter_s_tree(self):
        self.git("config", "filter.upper.clean", "tr a-z A-Z")
        self.write(".gitattributes", "new.txt filter=upper\n")
        self.write("new.txt", "x\n")
        index = _scratch(self) / "plain-index"
        env = {**os.environ, "GIT_INDEX_FILE": str(index)}
        for args in (("add", "-A"), ("write-tree",)):
            done = subprocess.run(
                ["git", *args], env=env, check=True, capture_output=True, text=True
            )

        tree = gitcall.tree_of_working_copy(_scratch(self) / "index")

        self.assertEqual(tree, done.stdout.strip())
        self.assertEqual(self.git("cat-file", "-p", f"{tree}:new.txt"), "X")

    def test_the_canonical_environment_overrides_the_callers(self):
        with unittest.mock.patch.dict(os.environ, {"GIT_PAGER": "less"}):
            pager = gitcall._run("var", "GIT_PAGER")

        self.assertEqual(pager.stdout, "cat\n")

    def test_a_missing_git_binary_raises_os_error(self):
        with (
            unittest.mock.patch.dict(os.environ, {"PATH": str(self.repo)}),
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
        scratch = _scratch(self)
        source = scratch / "source"
        self.markers = scratch / "markers"
        self.markers.mkdir()
        program = self.markers / "transport.sh"
        program.write_text(MARKER_SCRIPT.format(marker=self.markers / "fetch-ran"))
        program.chmod(0o755)
        self.git("init", "-q", str(source))
        for args in (
            ("config", "uploadpack.allowFilter", "true"),
            ("config", "user.email", "t@example.invalid"),
            ("config", "user.name", "t"),
            ("config", "commit.gpgsign", "false"),
        ):
            self.git("-C", str(source), *args)
        for text in ("a\n", "b\n"):
            (source / "keep.txt").write_text(text)
            self.git("-C", str(source), "add", "-A")
            self.git("-C", str(source), "commit", "-qm", text.strip())
        clone = scratch / "clone"
        self.git(
            "clone",
            "-q",
            "--no-checkout",
            "--filter=blob:none",
            f"file://{source}",
            str(clone),
        )
        self.git("-C", str(clone), "config", "protocol.ext.allow", "always")
        self.git("-C", str(clone), "remote", "set-url", "origin", f"ext::{program}")
        cwd = Path.cwd()
        os.chdir(clone)
        self.addCleanup(os.chdir, cwd)

    def git(self, *args):
        subprocess.run(["git", *args], check=True, capture_output=True, text=True)

    def test_a_missing_object_is_never_fetched(self):
        self.assertIsNone(gitcall.lines_at_head("keep.txt"))
        with self.assertRaises(gitcall.GitError):
            gitcall.line_counts(Comparison("HEAD~1", "HEAD"))

        self.assertEqual(
            sorted(p.name for p in self.markers.iterdir()), ["transport.sh"]
        )


if __name__ == "__main__":
    unittest.main()
