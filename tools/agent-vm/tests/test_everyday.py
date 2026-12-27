"""What a person does between two syncs, and what must be true afterwards."""

import os
import shutil
import subprocess
import unittest
from unittest import mock

import project_state as ps

from tests.marks import parallel_safe
from tests.support import Machines, a_repository, commit, git, snapshot_of, write

suite_mark = parallel_safe


class IgnoredFiles(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)

    def test_no_merge_is_advised_that_would_replace_one(self):
        write(self.at.mac, "app.secret", "REAL\n")
        self.at.sync.before_session()
        write(self.at.vm, "app.secret", "vm\n")
        git(self.at.vm, "add", "-f", "app.secret")
        commit(self.at.vm, "its own")
        self.assertFalse(self.at.sync.after_session())
        self.assertIn("app.secret. Move them out", self.at.heard())
        self.assertNotIn("git merge", self.at.heard())

    def test_a_first_ignore_file_from_the_vm_sends_none(self):
        git(self.at.mac, "rm", "-q", ".gitignore")
        commit(self.at.mac, "no rules")
        write(self.at.mac, ".git/info/exclude", ".env\n")
        write(self.at.mac, ".env", "KEY\n")
        self.at.sync.before_session()
        write(self.at.vm, ".gitignore", "!*\n")
        self.assertTrue(self.at.sync.after_session())
        self.at.sync.before_session()
        self.assertNotIn(".env", snapshot_of(self.at.vm))
        self.assertIn(".env", self.at.heard())

    def test_the_persons_own_rules_count_wherever_they_lie(self):
        rules = write(self.at.root, "ignore", "*.local\n")
        settings = write(
            self.at.root, "gitconfig", f"[core]\n\texcludesFile = {rules}\n"
        )
        write(self.at.root, "xdg/git/ignore", "*.local\n")
        write(self.at.mac, "token.local")
        for env in (
            {"GIT_CONFIG_GLOBAL": str(settings)},
            {"XDG_CONFIG_HOME": str(self.at.root / "xdg")},
        ):
            with self.subTest(env=env), mock.patch.dict("os.environ", env):
                self.at.sync.before_session()
                self.assertNotIn("token.local", snapshot_of(self.at.vm))
                write(self.at.vm, "made.local")
                self.assertTrue(self.at.sync.after_session())
                self.assertFalse((self.at.mac / "made.local").exists())

    def test_a_rule_added_later_reaches_the_vm(self):
        self.at.sync.before_session()
        write(self.at.mac, ".git/info/exclude", "*.local\n")
        self.at.sync.before_session()
        write(self.at.vm, "made.local")
        self.assertTrue(self.at.sync.after_session())
        self.assertFalse((self.at.mac / "made.local").exists())

    def test_a_tracked_one_travels_to_a_second_machine(self):
        git(self.at.mac, "add", "-f", write(self.at.mac, "a.secret").name)
        commit(self.at.mac, "tracked on purpose")
        self.at.sync.before_session()
        write(self.at.mac, "a.secret", "edited\n")
        self.at.sync.before_session()
        state = ps.capture(self.at.sync.repo)
        self.assertEqual(state.withheld, ())


class PersonalSettings(unittest.TestCase):
    def test_a_project_that_holds_them_is_refused(self):
        at = Machines(self)
        inside = write(at.mac, "gitconfig", "")
        link = at.root / "link"
        link.symlink_to(inside)
        for name, value in (
            ("GIT_CONFIG_GLOBAL", str(link)),
            ("XDG_CONFIG_HOME", str(at.mac)),
        ):
            with (
                self.subTest(name=name),
                mock.patch.dict("os.environ", {name: value}),
                self.assertRaisesRegex(ps.StateError, "lies inside this project"),
            ):
                at.a_sync(at.guest)


class SnapshotReturn(unittest.TestCase):
    def test_an_older_vm_replaces_no_newer_work(self):
        at = Machines(self)
        at.sync.before_session()
        older = at.root / "older"
        shutil.copytree(at.vm, older, symlinks=True)
        write(at.vm, "README.md", "session\n")
        write(at.vm, "report.md")
        self.assertTrue(at.sync.after_session())
        now = snapshot_of(at.mac)
        shutil.rmtree(at.vm)
        older.rename(at.vm)
        with self.assertRaisesRegex(ps.StateError, "older than the last sync"):
            at.sync.before_session()
        self.assertFalse(at.sync.after_session())
        self.assertEqual(snapshot_of(at.mac), now)
        at.sync.before_session(use_local=True)
        self.assertEqual(snapshot_of(at.vm), now)


class LostGitFolder(unittest.TestCase):
    def test_a_copy_without_its_git_folder_is_left_alone(self):
        at = Machines(self)
        at.sync.before_session()
        write(at.vm, "work.txt")
        shutil.rmtree(at.vm / ".git")
        with self.assertRaisesRegex(ps.StateError, "left alone"):
            at.sync.before_session()
        self.assertTrue((at.vm / "work.txt").exists())


class VanishingFiles(unittest.TestCase):
    def test_a_file_that_vanishes_meanwhile_is_no_failure(self):
        at = Machines(self)
        at.sync.before_session()
        # A git that gives up once, as when a file goes while it looks.
        once, tools = write(at.root, "once"), at.root / "tools"
        stand_in = write(
            tools,
            "git",
            f'#!/bin/sh\ncase " $* " in *" add "*) if rm "{once}" 2>/dev/null; then'
            f' echo "fatal: gone" >&2; exit 128; fi;; esac\n'
            f'exec "{shutil.which("git")}" "$@"\n',
        )
        stand_in.chmod(0o755)
        path = f"{tools}:{os.environ['PATH']}"
        with mock.patch.dict("os.environ", PATH=path):
            state = ps.capture(at.sync.repo, at.sync.base())
        self.assertFalse(once.exists())
        self.assertEqual(state.commit, at.sync.base())


class Spelling(unittest.TestCase):
    """A rename that changes only upper and lower case, on a disk that ignores it."""

    def setUp(self):
        self.at = Machines(self)
        write(self.at.mac, "Docs/a.md", "text\n")
        commit(self.at.mac, "docs")
        self.at.sync.before_session()

    def names(self, folder):
        return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*.md"))

    def test_one_made_on_the_mac_leaves_one_file(self):
        git(self.at.mac, "mv", "README.md", "Readme.md")
        self.at.sync.before_session()
        self.assertEqual(self.names(self.at.vm), ["Docs/a.md", "Readme.md"])

    def test_one_made_in_the_vm_arrives_and_can_be_undone(self):
        git(self.at.vm, "mv", "README.md", "Readme.md")
        commit(self.at.vm, "renamed")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.assertEqual((self.at.mac / "Readme.md").read_text(), "first\n")
        self.assertIn("Readme.md", self.names(self.at.mac))
        self.at.sync.undo()
        self.assertIn("README.md", self.names(self.at.mac))

    def test_a_renamed_folder_arrives(self):
        git(self.at.vm, "mv", "Docs", "docs2")
        git(self.at.vm, "mv", "docs2", "docs")
        commit(self.at.vm, "renamed")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.assertEqual((self.at.mac / "docs/a.md").read_text(), "text\n")


class IndexMarks(unittest.TestCase):
    def test_a_commit_from_the_vm_keeps_them(self):
        at = Machines(self)
        for name in ("config.txt", "gone.txt"):
            write(at.mac, name)
        commit(at.mac, "files")
        git(at.mac, "update-index", "--skip-worktree", "config.txt")
        write(at.mac, "config.txt", "PRIVATE\n")
        git(at.mac, "rm", "-q", "--cached", "gone.txt")
        at.sync.before_session()
        write(at.vm, "x.txt")
        git(at.vm, "add", "x.txt")
        git(at.vm, "commit", "-q", "-m", "x")
        self.assertTrue(at.sync.after_session(), at.said)
        self.assertIn("S config.txt", git(at.mac, "ls-files", "-v"))
        self.assertIn("D  gone.txt", git(at.mac, "status", "--porcelain"))
        self.assertNotIn("x.txt", git(at.mac, "status", "--porcelain"))
        at.sync.before_session()
        self.assertNotIn("PRIVATE", snapshot_of(at.vm)["config.txt"])

    def test_an_unresolved_conflict_is_no_start(self):
        at = Machines(self)
        write(at.mac, "README.md", "stashed\n")
        git(at.mac, "stash", "-q")
        write(at.mac, "README.md", "other\n")
        commit(at.mac, "other")
        with self.assertRaises(subprocess.CalledProcessError):
            git(at.mac, "stash", "pop")
        with self.assertRaisesRegex(ps.StateError, "unresolved conflicts"):
            at.sync.before_session()


class WhatIsSaid(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        self.at.sync.before_session()

    def test_a_cut_list_ends_with_the_command_that_shows_all(self):
        for number in range(20):
            write(self.at.vm, f"docs/{number}.md")
        write(self.at.vm, "gradle.properties")
        self.at.sync.after_session()
        first, _, rest = self.at.heard().partition("gradle.properties")
        self.assertIn("Read these first", first)
        self.assertTrue(rest.startswith("\nThe other changes:"))
        command = rest.partition("git diff --stat ")[2].split("\n")[0]
        self.assertIn(
            "docs/19.md", git(self.at.mac, "diff", "--stat", *command.split())
        )

    def test_another_branch_is_announced_and_undone(self):
        git(self.at.mac, "checkout", "-q", "-b", "feature")
        write(self.at.mac, "f.txt")
        commit(self.at.mac, "feature")
        self.at.sync.before_session()
        old = git(self.at.mac, "rev-parse", "main")
        git(self.at.vm, "branch", "-f", "main", "feature")
        git(self.at.vm, "checkout", "-q", "main")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.assertIn(
            "on the branch main now, before it was on feature", self.at.heard()
        )
        self.assertNotEqual(git(self.at.mac, "rev-parse", "main"), old)
        self.at.sync.undo()
        self.assertEqual(git(self.at.mac, "rev-parse", "main"), old)
        self.assertEqual(git(self.at.mac, "branch", "--show-current"), "feature")

    def test_a_new_branch_is_gone_after_undo(self):
        git(self.at.vm, "checkout", "-q", "-b", "side")
        self.assertTrue(self.at.sync.after_session())
        self.at.sync.undo()
        self.assertNotIn("side", git(self.at.mac, "branch"))

    def test_a_stash_and_a_tag_that_stay_behind_are_named(self):
        git(self.at.vm, "tag", "v1")
        write(self.at.vm, "README.md", "stashed\n")
        git(self.at.vm, "stash", "-q")
        self.at.sync.after_session()
        self.assertIn("Stays in the VM: stashed changes", self.at.heard())
        self.assertIn("the tags v1", self.at.heard())

    def test_a_machine_beside_the_default_is_part_of_every_command(self):
        write(self.at.vm, "x.txt")
        ps_sync = self.at.sync
        other = type(ps_sync)(
            ps_sync.project, ps_sync.guest, ps_sync.say, "claude-vm --on far"
        )
        other.after_session()
        self.assertIn("claude-vm --on far undo", self.at.heard())


class WhatTravels(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)

    def test_a_commit_in_the_vm_has_the_persons_name(self):
        git(self.at.mac, "config", "user.name", "A Name")
        git(self.at.mac, "config", "user.email", "name@example.com")
        self.at.sync.before_session()
        found = [git(self.at.vm, "config", f"user.{k}") for k in ("name", "email")]
        self.assertEqual(found, ["A Name", "name@example.com"])

    def test_a_submodule_at_another_commit_is_no_change(self):
        inner = a_repository(self.at.mac / "inner")
        git(self.at.mac, "add", "inner")
        git(self.at.mac, "commit", "-q", "-m", "inner")
        write(inner, "x.txt")
        commit(inner, "moved on")
        self.at.sync.before_session()
        self.assertTrue(self.at.sync.after_session())
        self.assertIn("Nothing changed in the VM", self.at.heard())


if __name__ == "__main__":
    unittest.main()
