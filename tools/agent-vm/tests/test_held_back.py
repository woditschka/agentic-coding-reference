"""Private files, whatever git, an undo or the VM says about them, and syncs that were cut off."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import project_state as ps
import project_sync as sync

from tests.marks import parallel_safe
from tests.support import (
    LocalGuest,
    Machines,
    a_repository,
    commit,
    git,
    snapshot_of,
    write,
)
from tests.test_private_files import commit_only, joins_spellings

suite_mark = parallel_safe


def blobs_with(folder, text):
    """Count the file versions in a repository that hold a text."""
    listed = git(folder, "cat-file", "--batch-all-objects", "--batch-check")
    names = [x.split()[0] for x in listed.splitlines() if " blob " in x]
    return sum(text in git(folder, "cat-file", "blob", name) for name in names)


class StaysPrivate(unittest.TestCase):
    """A file that was private once travels only as the person staged it."""

    def setUp(self):
        self.at = Machines(self)

    def arrives(self):
        self.assertTrue(self.at.sync.after_session(), self.at.said)

    def assert_kept_home(self, *, named=True):
        self.at.sync.before_session()
        self.assertEqual(blobs_with(self.at.vm, "REAL"), 0)
        if named:
            self.assertIn("Not sent", self.at.heard())

    def an_untracked_env(self):
        """Let .env travel as an example, then untrack it and give it real content."""
        write(self.at.mac, ".env", "example\n")
        commit(self.at.mac, "example")
        self.at.sync.before_session()
        git(self.at.mac, "rm", "-q", "--cached", ".env")
        write(self.at.mac, ".gitignore", ".env\n")
        commit(self.at.mac, "untracked")
        write(self.at.mac, ".env", "REAL\n")

    def test_a_commit_that_tracks_it_again_does_not_send_it(self):
        self.an_untracked_env()
        self.at.sync.before_session()
        git(self.at.vm, "revert", "--no-edit", "HEAD")
        self.arrives()
        self.assertEqual((self.at.mac / ".env").read_text(), "REAL\n")
        self.assert_kept_home()

    def test_an_undo_of_that_commit_leaves_its_content_alone(self):
        self.an_untracked_env()
        self.at.sync.before_session()
        git(self.at.vm, "revert", "--no-edit", "HEAD")
        self.arrives()
        self.at.sync.undo()
        self.assertEqual((self.at.mac / ".env").read_text(), "REAL\n")
        self.assertIn(".env", (self.at.mac / ".gitignore").read_text())
        self.assert_kept_home(named=False)

    def test_a_marked_file_the_vm_untracks_is_not_sent(self):
        write(self.at.mac, "config.yml", "shared\n")
        commit(self.at.mac, "config")
        git(self.at.mac, "update-index", "--skip-worktree", "config.yml")
        write(self.at.mac, "config.yml", "REAL\n")
        self.at.sync.before_session()
        git(self.at.vm, "rm", "-q", "--cached", "config.yml")
        git(self.at.vm, "commit", "-q", "-m", "untracked")
        self.arrives()
        self.assert_kept_home()

    def test_going_back_to_a_commit_of_the_vm_does_not_send_it(self):
        self.at.sync.before_session()
        commit_only(self.at, "token.secret")
        git(self.at.vm, "rm", "-q", "--cached", "token.secret")
        git(self.at.vm, "commit", "-q", "-m", "gone again")
        self.arrives()
        write(self.at.mac, "token.secret", "REAL\n")
        self.at.sync.before_session()
        git(self.at.mac, "reset", "-q", "HEAD~1")
        self.assert_kept_home()

    def test_an_undo_does_not_send_it(self):
        write(self.at.mac, ".env", "example\n")
        commit(self.at.mac, "example")
        write(self.at.mac, ".git/info/exclude", ".env\n")
        git(self.at.mac, "rm", "-q", "--cached", ".env")
        write(self.at.mac, ".env", "REAL\n")
        self.at.sync.before_session()
        write(self.at.vm, "new.txt")
        commit(self.at.vm, "work")
        self.arrives()
        self.at.sync.undo()
        self.assert_kept_home(named=False)

    def test_the_end_of_a_rule_outside_the_project_does_not_send_it(self):
        write(self.at.mac, ".git/info/exclude", "keys/\n")
        write(self.at.mac, "keys/deploy", "REAL\n")
        self.at.sync.before_session()
        write(self.at.mac, ".git/info/exclude", "")
        self.assert_kept_home()

    def test_a_name_with_a_colon_is_a_name(self):
        write(self.at.mac, ".gitignore", ":memory:\n")
        write(self.at.mac, ":memory:", "REAL\n")
        self.at.sync.before_session()
        write(self.at.mac, ".gitignore", "")
        write(self.at.vm, ":-build")
        write(self.at.vm, ":!x")
        self.assertFalse(self.at.sync.after_session())
        self.at.sync.before_session(use_local=True)
        write(self.at.vm, ":-build")
        self.arrives()
        self.assertTrue((self.at.mac / ":-build").exists())
        self.assert_kept_home()

    def test_another_spelling_of_its_folder_does_not_send_it(self):
        if not joins_spellings(self.at):
            self.skipTest("this disk tells the two names apart")
        # A rule outside the project: only the name is remembered then.
        write(self.at.mac, ".git/info/exclude", "/\u00fcberweisungen/\n")
        write(self.at.mac, "\u00fcberweisungen/mai.txt", "REAL\n")
        self.at.sync.before_session()
        write(self.at.vm, "\u00dcberweisungen/notes.txt")
        commit(self.at.vm, "notes")
        self.at.sync.after_session()
        self.at.sync.before_session(use_local=True)
        self.assertEqual(blobs_with(self.at.vm, "REAL"), 0)

    def test_a_second_machine_does_not_get_what_the_first_has(self):
        write(self.at.mac, "deploy.key", "REAL\n")
        self.at.sync.before_session()
        write(self.at.mac, ".gitignore", "*.key\n")
        self.at.sync.before_session()
        write(self.at.mac, ".gitignore", "")
        other = LocalGuest(self.at.root / "second")
        project = sync.open_project(self.at.mac, "second")
        sync.Sync(project, other, self.at.said.append).before_session()
        copy = self.at.root / "second/work" / project.folder
        self.assertEqual(blobs_with(copy, "REAL"), 0)
        self.assertIn("deploy.key", self.at.heard())
        # The first machine has it already and keeps it.
        self.at.sync.before_session()
        self.assertTrue((self.at.vm / "deploy.key").exists())

    def test_a_file_the_person_commits_later_travels_as_committed_or_staged(self):
        write(self.at.mac, "build/index.md", "one\n")
        self.at.sync.before_session()
        write(self.at.mac, ".gitignore", "*.secret\n")
        commit(self.at.mac, "the folder counts now")
        there = self.at.vm / "build/index.md"
        write(self.at.mac, "build/index.md", "two\n")
        self.at.sync.before_session()
        self.assertEqual(there.read_text(), "one\n")
        self.assertIn("Not sent", self.at.heard())
        git(self.at.mac, "add", "build/index.md")
        self.at.sync.before_session()
        self.assertEqual(there.read_text(), "two\n")

    def test_content_put_away_for_a_while_is_not_sent_when_it_returns(self):
        write(self.at.mac, ":app.yml", "a\nb\nc\nd\ne\n")
        commit(self.at.mac, "app")
        git(self.at.mac, "update-index", "--skip-worktree", ":app.yml")
        write(self.at.mac, ":app.yml", "a\nb\nc\nd\nREAL\n")
        self.at.sync.before_session()
        git(self.at.mac, "update-index", "--no-skip-worktree", ":app.yml")
        git(self.at.mac, "stash", "-q")
        self.at.sync.before_session()
        # A version from anywhere else, such as a colleague, says nothing about this one.
        write(self.at.mac, ":app.yml", "new\nb\nc\nd\ne\n")
        commit(self.at.mac, "from a colleague")
        self.at.sync.before_session()
        git(self.at.mac, "stash", "pop", "-q")
        self.assertIn("REAL", (self.at.mac / ":app.yml").read_text())
        self.assert_kept_home()

    def test_a_folder_one_branch_ignores_is_never_deleted_on_the_other(self):
        git(self.at.mac, "checkout", "-q", "-b", "pages")
        write(self.at.mac, ".gitignore", "")
        write(self.at.mac, "build/index.md", "one\n")
        commit(self.at.mac, "pages")
        for number in range(2):
            git(self.at.mac, "checkout", "-q", "main")
            write(self.at.mac, "build/tool.o")
            self.at.sync.before_session()
            (self.at.mac / "build/tool.o").unlink()
            git(self.at.mac, "checkout", "-q", "pages")
            write(self.at.mac, "build/index.md", f"edit {number}\n")
            self.at.sync.before_session()
            self.assertEqual((self.at.vm / "build/index.md").read_text(), "one\n")
            git(self.at.mac, "checkout", "-q", "--", ".")
        self.assertIn("Not sent", self.at.heard())

    def test_a_first_start_names_what_it_holds_back(self):
        write(self.at.mac, "app.yml", "shared\n")
        commit(self.at.mac, "app")
        git(self.at.mac, "update-index", "--skip-worktree", "app.yml")
        write(self.at.mac, "app.yml", "REAL\n")
        ps.record_private(self.at.sync.repo)
        git(self.at.mac, "update-index", "--no-skip-worktree", "app.yml")
        self.assert_kept_home()
        self.assertEqual((self.at.vm / "app.yml").read_text(), "shared\n")

    def test_staging_it_sends_it_as_it_is_then(self):
        write(self.at.mac, "own.secret", "one\n")
        self.at.sync.before_session()
        git(self.at.mac, "add", "-f", "own.secret")
        self.at.sync.before_session()
        self.assertEqual((self.at.vm / "own.secret").read_text(), "one\n")
        write(self.at.mac, "own.secret", "REAL\n")
        self.assert_kept_home()
        self.assertEqual((self.at.vm / "own.secret").read_text(), "one\n")

    def test_a_folder_ignored_again_covers_a_file_staged_before(self):
        write(self.at.mac, ".git/info/exclude", "out/\n")
        write(self.at.mac, "out/a.txt", "one\n")
        self.at.sync.before_session()
        git(self.at.mac, "add", "-f", "out/a.txt")
        self.at.sync.before_session()
        git(self.at.mac, "rm", "-q", "--cached", "out/a.txt")
        write(self.at.mac, "out/a.txt", "REAL\n")
        self.at.sync.before_session()
        write(self.at.mac, ".git/info/exclude", "")
        self.assert_kept_home()


class Names(unittest.TestCase):
    def test_a_private_folder_is_known_under_every_spelling(self):
        with tempfile.TemporaryDirectory() as scratch:
            repo = ps.open_repository(a_repository(Path(scratch).resolve() / "p"))
            with mock.patch.object(ps, "_names_of", return_value=ps._folded):
                private = ps._Private(repo)
                private.add(["\u00fcber"])
                self.assertTrue(private.covers("\u00dcber/mai.txt"))
                self.assertFalse(private.covers("other/mai.txt"))


class PrivateHere(unittest.TestCase):
    """An ignored file that travelled earlier and differs on both sides."""

    def setUp(self):
        self.at = Machines(self)
        write(self.at.mac, "dist/app.js", "one\n")
        self.at.sync.before_session()
        write(self.at.mac, ".gitignore", "dist/\n")
        write(self.at.mac, "dist/app.js", "here\n")
        self.at.sync.before_session()

    def test_it_stays_and_the_other_work_arrives(self):
        for number in range(2):
            write(self.at.vm, "dist/app.js", f"there {number}\n")
            write(self.at.vm, "src.js", f"{number}\n")
            self.assertTrue(self.at.sync.after_session(), self.at.said)
            self.assertEqual((self.at.mac / "src.js").read_text(), f"{number}\n")
            self.assertEqual((self.at.mac / "dist/app.js").read_text(), "here\n")
            self.assertIn("Left as they are here", self.at.heard())
            write(self.at.mac, "more.txt", f"{number}\n")
            self.at.sync.before_session()
        self.assertEqual((self.at.vm / "dist/app.js").read_text(), "there 1\n")

    def test_undo_works_when_the_vm_left_it_alone(self):
        before = snapshot_of(self.at.mac)
        write(self.at.vm, "src.js")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.at.sync.undo()
        self.assertEqual(snapshot_of(self.at.mac), before)

    def test_undo_leaves_it_alone(self):
        before = snapshot_of(self.at.mac)
        write(self.at.vm, "src.js")
        (self.at.vm / "dist/app.js").unlink()
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.at.sync.undo()
        self.assertEqual(snapshot_of(self.at.mac), before)


class OneFileOneName(unittest.TestCase):
    """Names that differ only in case or in how an accent is written."""

    def setUp(self):
        self.at = Machines(self)
        if not joins_spellings(self.at):
            self.skipTest("this disk tells the two names apart")

    def renamed(self, old, new):
        write(self.at.mac, old, "text\n")
        commit(self.at.mac, "file")
        self.at.sync.before_session()
        # Staged, because a VM's disk and index know both names and this one does not.
        git(self.at.vm, "mv", Path(old).parts[0], "between")
        git(self.at.vm, "mv", "between", Path(new).parts[0])
        write(self.at.vm, "more.txt")
        self.assertTrue(self.at.sync.after_session(), self.at.said)

    def test_a_renamed_file_is_one_file_and_survives(self):
        for old, new in (("readme.txt", "ReadMe.txt"), ("Src/a.txt", "src/a.txt")):
            with self.subTest(old=old):
                self.renamed(old, new)
                self.at.sync.undo()
                self.assertIn(old, snapshot_of(self.at.mac))
                self.at.sync.before_session(use_local=True)

    def test_the_next_start_sends_it_once(self):
        self.renamed("readme.txt", "ReadMe.txt")
        self.at.sync.before_session()
        names = [n for n in snapshot_of(self.at.vm) if n.casefold() == "readme.txt"]
        self.assertEqual(names, ["ReadMe.txt"])

    def test_a_composed_accent_makes_no_second_file(self):
        self.at.sync.before_session()
        git(self.at.vm, "config", "core.precomposeUnicode", "false")
        write(self.at.vm, "u\u0308ber.txt", "text\n")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        repo = self.at.sync.repo
        self.assertEqual(
            ps.capture(repo, self.at.sync.base()).commit, self.at.sync.base()
        )
        self.at.sync.undo()


class SettingsBehindALink(unittest.TestCase):
    def test_a_link_under_another_name_is_followed(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch).resolve()
            project = a_repository(root / "Dotfiles")
            write(project, "gitconfig", "")
            (project / "hop").symlink_to(write(root, "outside", ""))
            spelled = "dotfiles" if (root / "dotfiles").exists() else "Dotfiles"
            for place in ("gitconfig", "hop"):
                with self.subTest(place=place):
                    link = root / f"link-{place}"
                    link.symlink_to(f"{spelled}/{place}")
                    env = {"GIT_CONFIG_GLOBAL": str(link)}
                    with (
                        mock.patch.dict(os.environ, env),
                        self.assertRaisesRegex(ps.StateError, "inside this project"),
                    ):
                        ps.open_repository(project)


class CutOff(unittest.TestCase):
    """A sync that ended before its last step."""

    def setUp(self):
        self.at = Machines(self)

    def a_lost_answer(self):
        self.at.sync.before_session()
        write(self.at.mac, "new.txt", "one\n")
        with (
            mock.patch.object(sync, "read_answer", self.lose_the_second()),
            self.assertRaises(KeyboardInterrupt),
        ):
            self.at.sync.before_session()

    def lose_the_second(self):
        calls, real = [], sync.read_answer

        def answer(raw):
            calls.append(raw)
            if len(calls) == 2:
                raise KeyboardInterrupt
            return real(raw)

        return answer

    def test_a_start_whose_answer_was_lost_is_no_conflict(self):
        self.a_lost_answer()
        write(self.at.mac, "new.txt", "two\n")
        self.at.sync.before_session()
        self.assertEqual((self.at.vm / "new.txt").read_text(), "two\n")

    def test_it_does_not_come_back_as_work_of_the_vm(self):
        self.a_lost_answer()
        (self.at.mac / "new.txt").unlink()
        self.at.sync.before_session()
        self.assertFalse((self.at.mac / "new.txt").exists())
        self.assertFalse((self.at.vm / "new.txt").exists())

    def test_an_older_copy_of_this_side_needs_no_reading(self):
        self.at.sync.before_session()
        old = self.at.sync.base()
        write(self.at.mac, "new.txt", "one\n")
        self.at.sync.before_session()
        git(self.at.vm, "clean", "-qfd")
        git(self.at.vm, "update-ref", "-d", "refs/claude-vm/base")
        with mock.patch.object(ps, "read_pack", side_effect=ps.StateError("strict")):
            self.at.sync.before_session(use_local=True)
        self.assertNotEqual(self.at.sync.base(), old)
        self.assertTrue((self.at.vm / "new.txt").exists())

    def fails_while_writing(self, error):
        """Let git write a file and cut it off before the error."""
        write(self.at.mac, "big.txt", "old\n")
        self.at.sync.before_session()
        write(self.at.vm, "big.txt", "new text\n" * 100)

        def cut(*_args):
            write(self.at.mac, "big.txt", "new text\n" * 10)
            raise error

        return mock.patch.object(ps, "_respell_folders", side_effect=cut)

    def test_a_file_cut_off_by_a_full_disk_is_put_back(self):
        with self.fails_while_writing(OSError("disk full")) as respell:
            real = respell.side_effect
            respell.side_effect = lambda *a: (
                real(*a) if respell.call_count < 2 else None
            )
            self.assertFalse(self.at.sync.after_session())
        self.assertEqual((self.at.mac / "big.txt").read_text(), "old\n")

    def test_an_interrupt_stays_one_when_a_file_was_saved_meanwhile(self):
        self.at.sync.before_session()
        write(self.at.vm, "a.txt")

        def saved(*_args):
            write(self.at.mac, "a.txt", "by hand\n")
            raise KeyboardInterrupt

        with (
            mock.patch.object(ps, "_refuse_leftovers", side_effect=saved),
            self.assertRaisesRegex(KeyboardInterrupt, "changed meanwhile: a.txt"),
        ):
            self.at.sync.after_session()


class Refused(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)

    def test_a_branch_without_a_commit_does_not_lead_to_another_one(self):
        git(self.at.mac, "switch", "-q", "--orphan", "docs")
        self.at.sync.before_session()
        git(self.at.vm, "branch", "-m", "main")
        self.assertFalse(self.at.sync.after_session())
        self.assertEqual(git(self.at.mac, "branch", "--show-current"), "docs")

    def test_an_undo_brings_a_file_back_where_a_folder_was(self):
        write(self.at.mac, "a", "file\n")
        commit(self.at.mac, "a file")
        self.at.sync.before_session()
        (self.at.vm / "a").unlink()
        write(self.at.vm, "a/x")
        commit(self.at.vm, "a folder")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.at.sync.undo()
        self.assertEqual((self.at.mac / "a").read_text(), "file\n")

    def test_an_undo_brings_back_a_folder_not_yet_committed_over_a_file(self):
        write(self.at.mac, "a", "file\n")
        commit(self.at.mac, "a file")
        (self.at.mac / "a").unlink()
        write(self.at.mac, "a/x", "mine\n")
        self.at.sync.before_session()
        write(self.at.vm, "more.txt")
        commit(self.at.vm, "work")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.at.sync.undo()
        self.assertEqual((self.at.mac / "a/x").read_text(), "mine\n")

    def test_line_ends_go_back_under_attributes_of_the_person(self):
        attributes = write(self.at.root, "attributes", "* text=auto\n")
        settings = write(
            self.at.root, "settings", f"[core]\nattributesFile = {attributes}\n"
        )
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(settings)}):
            self.at.sync.before_session()
            (self.at.vm / "dos.txt").write_bytes(b"one\r\ntwo\r\n")
            self.assertTrue(self.at.sync.after_session(), self.at.said)
            self.at.sync.undo()
        self.assertFalse((self.at.mac / "dos.txt").exists())

    def test_an_executable_bit_goes_back_where_git_was_told_to_overlook_it(self):
        git(self.at.mac, "config", "core.fileMode", "false")
        self.at.sync.before_session()
        (self.at.vm / "README.md").chmod(0o755)
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.at.sync.undo()

    def test_a_private_file_behind_a_replaced_link_is_named_before_a_merge(self):
        write(self.at.mac, "real/app.env", "template\n")
        write(self.at.mac, "app.env", "template\n")
        (self.at.mac / "docs").symlink_to("real")
        commit(self.at.mac, "link")
        self.at.sync.before_session()
        git(self.at.mac, "rm", "-q", "--cached", "app.env")
        write(self.at.mac, ".gitignore", "app.env\n")
        write(self.at.mac, "app.env", "REAL\n")
        (self.at.vm / "docs").unlink()
        for number in range(5):
            write(self.at.vm, f"docs/{number}.md")
        commit(self.at.vm, "a folder")
        self.assertFalse(self.at.sync.after_session())
        self.assertIn("app.env", self.at.said[-1])
        self.assertNotIn("git merge", self.at.said[-1])


if __name__ == "__main__":
    unittest.main()
