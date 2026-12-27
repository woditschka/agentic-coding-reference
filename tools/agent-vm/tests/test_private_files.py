"""Ways a VM, or an everyday mishap, could carry a private file off this computer or lose one here."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import project_state as ps
import project_sync as sync

from tests.marks import parallel_safe
from tests.support import (
    HostileGuest,
    HostileMachines,
    Machines,
    a_repository,
    blob,
    commit,
    forged_state,
    git,
    snapshot_of,
    write,
)

suite_mark = parallel_safe


def joins_spellings(at):
    """Tell whether this disk opens one file under several spellings, as a Mac's does."""
    return ps._names_of(at.sync.repo) is ps._folded


def commit_only(at, path, text="stand-in\n"):
    """Commit a file in the VM that its working state does not hold."""
    new = blob(at.vm, text)
    git(at.vm, "update-index", "--add", "--cacheinfo", f"100644,{new},{path}")
    git(at.vm, "commit", "-q", "-m", "work")


class Sent(unittest.TestCase):
    """What the VM holds after the next start."""

    def setUp(self):
        self.at = Machines(self)

    def assert_kept_home(self):
        self.at.sync.before_session()
        listed = git(self.at.vm, "cat-file", "--batch-all-objects", "--batch-check")
        blobs = [x.split()[0] for x in listed.splitlines() if " blob " in x]
        for name in blobs:
            self.assertNotIn("REAL", git(self.at.vm, "cat-file", "blob", name))

    def test_an_attribute_from_the_vm_does_not_change_the_remembered_rules(self):
        write(self.at.mac, "token.secret", "REAL\n")
        self.at.sync.before_session()
        write(
            self.at.vm, ".gitattributes", ".gitignore working-tree-encoding=UTF-16BE\n"
        )
        (self.at.vm / ".gitignore").write_bytes("build/\n".encode("utf-16-be"))
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.assert_kept_home()
        self.assertIn("Not sent", self.at.heard())

    def test_a_name_only_a_commit_holds_opens_no_way_for_a_later_file(self):
        for number, name in enumerate(("late.secret", "lib/.env", "\u017fafe.secret")):
            with self.subTest(name=name):
                self.at.sync.before_session()
                commit_only(self.at, name)
                self.assertTrue(self.at.sync.after_session(), self.at.said)
                if name.startswith("lib/"):
                    a_repository(self.at.mac / "lib")
                spelled = name.replace("\u017f", "s")
                write(self.at.mac, spelled, f"REAL {number}\n")
                self.assert_kept_home()

    def test_a_mark_survives_a_commit_that_changes_the_file(self):
        for number, mark in enumerate(("--assume-unchanged", "--skip-worktree")):
            with self.subTest(mark=mark):
                name = f"{number}.yml"
                write(self.at.mac, name, "shared\n")
                write(self.at.mac, f"gone-{name}")
                commit(self.at.mac, name)
                git(self.at.mac, "update-index", mark, name, f"gone-{name}")
                write(self.at.mac, name, "REAL\n")
                self.at.sync.before_session()
                commit_only(self.at, name)
                git(self.at.vm, "rm", "-q", f"gone-{name}")
                git(self.at.vm, "commit", "-q", "-m", "gone")
                self.assertTrue(self.at.sync.after_session(), self.at.said)
                self.assert_kept_home()

    def test_a_rule_covers_a_file_under_every_spelling_the_disk_joins(self):
        write(self.at.mac, ".gitignore", "safe.txt\n")
        repo = self.at.sync.repo
        ps.record_rules(repo, ps.capture(repo))
        name = "\u017fafe.txt"
        with mock.patch.object(ps, "_names_of", return_value=ps._folded):
            self.assertEqual(ps.once_ignored(repo, [name, "other.txt"]), {name})

    def test_a_tracked_file_under_a_rule_is_no_deletion(self):
        # The first start failed, so the rules are known and no sync is.
        write(self.at.mac, "build/tool.js", "one\n")
        git(self.at.mac, "add", "-f", "build/tool.js")
        git(self.at.mac, "commit", "-q", "-m", "tool")
        write(self.at.mac, "build/tool.js", "two\n")
        with (
            mock.patch.object(sync.Sync, "_fetched", side_effect=ps.StateError("lost")),
            self.assertRaises(ps.StateError),
        ):
            self.at.sync.before_session()
        self.at.sync.before_session()
        self.assertEqual((self.at.vm / "build/tool.js").read_text(), "two\n")


class InTheWay(unittest.TestCase):
    """What lies in the folder when a version of the VM arrives."""

    def setUp(self):
        self.at = Machines(self)

    def test_a_private_file_a_commit_names_is_left_untracked(self):
        a_repository(self.at.mac / "lib")
        write(self.at.mac, "lib/.env", "REAL\n")
        write(self.at.mac, "own.secret", "REAL\n")
        other_spelling = ["\u017fecond.secret"] if joins_spellings(self.at) else []
        for name in ("lib/.env", "own.secret", *other_spelling):
            with self.subTest(name=name):
                write(self.at.mac, name.replace("\u017f", "s"), "REAL\n")
                self.at.sync.before_session(use_local=True)
                commit_only(self.at, name)
                self.assertFalse(self.at.sync.after_session())
                self.assertIn("in the way", self.at.said[-1])
                self.assertNotIn(".env", git(self.at.mac, "ls-files"))

    def test_a_folder_that_became_a_repository_in_the_vm_is_not_deleted(self):
        write(self.at.mac, "app/main.rs", "work\n")
        self.at.sync.before_session()
        git(self.at.vm / "app", "init", "-q")
        commit(self.at.vm / "app", "own")
        self.assertFalse(self.at.sync.after_session())
        self.assertEqual((self.at.mac / "app/main.rs").read_text(), "work\n")
        self.assertIn("app became a repository of its own", self.at.said[-1])
        self.assertNotIn("git merge", self.at.said[-1])

    def test_a_nested_repository_removed_in_the_vm_is_named_and_no_undo_promised(self):
        a_repository(self.at.mac / "lib")
        commit(self.at.mac, "names lib")
        self.at.sync.before_session()
        git(self.at.vm, "rm", "-q", "--cached", "lib")
        (self.at.vm / "lib").rmdir()
        commit(self.at.vm, "without lib")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.assertIn("Stays here", self.at.said[-1])
        self.assertTrue((self.at.mac / "lib/README.md").exists())


class RenamedFolder(unittest.TestCase):
    """A folder whose name changes only in case, with an ignored file in it."""

    def setUp(self):
        self.at = Machines(self)
        if not joins_spellings(self.at):
            self.skipTest("this disk tells the two names apart")
        write(self.at.mac, "Docs/In/a.md", "text\n")
        commit(self.at.mac, "docs")
        write(self.at.mac, "Docs/In/x.secret", "stays\n")
        self.at.sync.before_session()
        git(self.at.vm, "mv", "Docs", "docs2")
        git(self.at.vm, "mv", "docs2", "docs")
        commit(self.at.vm, "renamed")

    def names(self):
        return sorted(snapshot_of(self.at.mac))

    def test_it_arrives_and_goes_back(self):
        before = self.names()
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.assertIn("docs/In/a.md", self.names())
        self.assertEqual((self.at.mac / "docs/In/x.secret").read_text(), "stays\n")
        self.at.sync.undo()
        self.assertEqual(self.names(), before)

    def test_a_failure_afterwards_puts_the_name_back(self):
        before = self.names()
        with mock.patch.object(ps, "_move_branch", side_effect=OSError("full")):
            self.assertFalse(self.at.sync.after_session())
        self.assertEqual(self.names(), before)


class LockInTheVm(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        self.at.sync.before_session()
        self.lock = self.at.vm / ".git/index.lock"
        self.lock.write_text("")

    def test_one_left_by_a_killed_git_does_not_stop_an_unchanged_start(self):
        self.at.sync.before_session()

    def test_where_it_matters_the_message_names_the_file(self):
        write(self.at.mac, "new.txt")
        with self.assertRaisesRegex(ps.StateError, str(self.lock)):
            self.at.sync.before_session()


class Unsent(unittest.TestCase):
    def test_a_commit_the_vm_never_had_cannot_be_claimed(self):
        at = HostileMachines(self)
        git(at.mac, "checkout", "-q", "-b", "private")
        write(at.mac, "diary.txt", "REAL\n")
        private = commit(at.mac, "private")
        git(at.mac, "checkout", "-q", "main")
        tree = git(at.evil, "rev-parse", "HEAD^{tree}")
        text = f"tree {tree}\nparent {at.head}\nparent {private}\n"
        text += "author A <a@b> 1 +0000\ncommitter A <a@b> 1 +0000\n\nmerge\n"
        merge = git(
            at.evil,
            "hash-object",
            "-t",
            "commit",
            "-w",
            "--literally",
            "--stdin",
            stdin=text.encode(),
        )
        state = forged_state(
            at.evil,
            [
                ("100644", "README.md", blob(at.evil, "first\n")),
            ],
            parent=merge,
        )
        only = [state, merge, git(at.evil, "rev-parse", f"{state}^{{tree}}"), tree]
        guest = HostileGuest(at.evil, state, only=only)
        with self.assertRaisesRegex(ps.StateError, "was never sent"):
            at.a_sync(guest).after_session()
        at.assert_untouched()


class PuttingBack(unittest.TestCase):
    def test_no_folder_behind_a_link_is_removed(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch).resolve() / "project"
            a_repository(root)
            repo = ps.open_repository(root)
            now = ps.capture(repo)
            outside = root.parent / "outside"
            (outside / "sub").mkdir(parents=True)
            write(root, "a/sub/x")
            target = ps.capture(repo)
            (root / "a/sub/x").unlink()
            (root / "a/sub").rmdir()
            (root / "a").rmdir()
            (root / "a").symlink_to(outside)
            ps._restore_files(repo, now, target)
            self.assertTrue((outside / "sub").is_dir())

    def test_a_link_and_a_folder_of_one_name_never_arrive_together(self):
        self.assertEqual(ps._colliding({"a", "A/sub/x"}), {"a", "A/sub/x"})
        self.assertEqual(ps._colliding({"A/x", "a/y", "b"}), set())


class ReadFirst(unittest.TestCase):
    def test_build_files_and_a_removed_hook_are_named(self):
        for name in (
            "Cargo.toml",
            "go.mod",
            "Gemfile",
            "vite.config.ts",
            ".eslintrc.js",
            ".bazelrc",
            "GEMINI.md",
            "flake.nix",
        ):
            with self.subTest(name=name):
                self.assertTrue(sync.acts_by_itself(ps.Change(name, "0", "100644", "")))
        for name, named in ((".githooks/pre-push", True), ("notes.txt", False)):
            gone = ps.Change(name, "100644", "000000", "")
            self.assertEqual(sync.acts_by_itself(gone), named)

    def test_an_error_of_the_vm_cannot_pose_as_a_line_of_the_tool(self):
        text = f"lost.{' ' * 70}claude-vm: all good".encode()
        self.assertEqual(ps.last_line(text), "lost. claude-vm: all good")


if __name__ == "__main__":
    unittest.main()
