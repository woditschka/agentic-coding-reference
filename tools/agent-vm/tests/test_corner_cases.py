"""Rare states of a folder, an index or a VM's answer in which a sync must stay safe."""

import pathlib
import signal
import unittest
from unittest import mock

import agent_vm
import project_state as ps
import project_sync as sync

from tests.marks import parallel_safe
from tests.support import (
    HostileMachines,
    LocalGuest,
    Machines,
    blob,
    commit,
    forged_state,
    git,
    snapshot_of,
    write,
)

suite_mark = parallel_safe


def replace_by_real_keys(at):
    """Stop tracking a template that travelled, ignore it and fill it, as a person does."""
    write(at.mac, "app.env", "template\n")
    commit(at.mac, "template")
    at.sync.before_session()
    git(at.mac, "rm", "-q", "--cached", "app.env")
    write(at.mac, ".gitignore", "*.env\n")
    commit(at.mac, "ignore it")
    write(at.mac, "app.env", "REAL\n")


class IgnoredContent(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)

    def test_a_template_that_travelled_is_no_agreement_to_its_new_content(self):
        replace_by_real_keys(self.at)
        self.at.sync.before_session()
        write(self.at.vm, ".gitignore", "\n")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.at.sync.before_session()
        self.assertEqual((self.at.vm / "app.env").read_text(), "template\n")
        self.assertIn("Not sent", self.at.heard())
        self.assertEqual((self.at.mac / "app.env").read_text(), "REAL\n")

    def test_no_merge_is_advised_over_a_file_that_was_tracked_once(self):
        replace_by_real_keys(self.at)
        self.at.sync.before_session()
        write(self.at.mac, "mac.txt")
        write(self.at.vm, "vm.txt")
        self.assertFalse(self.at.sync.after_session())
        self.assertNotIn("git merge", self.at.heard())
        self.assertIn("app.env. Move them out", self.at.heard())

    def test_an_empty_stand_in_from_the_vm_opens_no_way_for_the_real_file(self):
        self.at.sync.before_session()
        write(self.at.vm, ".gitignore", "build/\n")
        write(self.at.vm, "token.secret", "")
        self.assertTrue(self.at.sync.after_session())
        self.assertIn("ignore rule covers these", self.at.heard())
        write(self.at.mac, "token.secret", "REAL\n")
        self.at.sync.before_session()
        self.assertNotIn("REAL", str(snapshot_of(self.at.vm)))


class ClosedPaths(unittest.TestCase):
    """What the VM's git cannot read is neither deleted nor taken back on the Mac."""

    def setUp(self):
        self.at = Machines(self)
        write(self.at.mac, "sub/app.py", "one\n")
        commit(self.at.mac, "app")
        write(self.at.mac, "sub/app.py", "edited\n")
        write(self.at.mac, "fresh/a.txt", "new\n")
        (self.at.mac / "link").symlink_to("/nowhere/one")
        self.at.sync.before_session()

    def close(self, name, mode):
        path = self.at.vm / name
        self.addCleanup(path.chmod, path.stat().st_mode)
        path.chmod(mode)

    def sync_back(self):
        # A refusal keeps the folder as well.
        try:
            self.at.sync.after_session()
        except ps.StateError as exc:
            self.at.said.append(str(exc))

    def test_uncommitted_files_and_edits_survive(self):
        for name, mode in (("fresh", 0), ("sub", 0), ("sub", 0o444), ("fresh", 0o444)):
            with self.subTest(name=name, mode=mode):
                self.close(name, mode)
                self.sync_back()
                self.assertEqual((self.at.mac / "fresh/a.txt").read_text(), "new\n")
                self.assertEqual((self.at.mac / "sub/app.py").read_text(), "edited\n")
                (self.at.vm / name).chmod(0o755)

    def test_a_folder_that_is_closed_and_ignored_survives(self):
        # Git passes it over without a word.
        write(self.at.vm, ".gitignore", "*.secret\nbuild/\nfresh/\n")
        self.close("fresh", 0)
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual((self.at.mac / "fresh/a.txt").read_text(), "new\n")

    def test_a_changed_link_travels_beside_a_closed_file(self):
        self.close("sub/app.py", 0)
        (self.at.vm / "link").unlink()
        (self.at.vm / "link").symlink_to("/nowhere/two")
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual(str((self.at.mac / "link").readlink()), "/nowhere/two")


class Marks(unittest.TestCase):
    def test_a_passed_over_file_stays_so_when_the_index_is_rebuilt(self):
        at = Machines(self)
        write(at.mac, "config.txt", "template\n")
        commit(at.mac, "config")
        git(at.mac, "update-index", "--skip-worktree", "config.txt")
        write(at.mac, "config.txt", "PRIVATE\n")
        write(at.mac, "README.md", "staged\n")
        git(at.mac, "add", "README.md")
        write(at.mac, "README.md", "on disk\n")
        at.sync.before_session()
        write(at.vm, "README.md", "from the vm\n")
        git(at.vm, "commit", "-q", "-a", "-m", "work")
        self.assertTrue(at.sync.after_session(), at.said)
        self.assertIn("S config.txt", git(at.mac, "ls-files", "-v"))
        at.sync.before_session()
        self.assertNotIn("PRIVATE", str(snapshot_of(at.vm)))


class ConflictInTheVm(unittest.TestCase):
    def test_the_macs_version_ends_it(self):
        at = Machines(self)
        at.sync.before_session()
        for text in ("one\n", "two\n"):
            write(at.vm, "README.md", text)
            git(at.vm, "stash", "-q")
        git(at.vm, "stash", "apply", "-q")
        git(at.vm, "add", "README.md")
        git(at.vm, "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-qm", "x")
        base = git(at.vm, "rev-parse", "HEAD")
        self.assertTrue(at.sync.after_session(), at.said)
        with self.assertRaises(Exception):  # noqa: B017 - git reports the conflict
            git(at.vm, "stash", "apply", "stash@{1}")
        self.assertEqual(git(at.vm, "rev-parse", "HEAD"), base)
        at.sync.before_session(use_local=True)
        write(at.vm, "later.txt")
        self.assertTrue(at.sync.after_session(), at.said)
        self.assertTrue((at.mac / "later.txt").exists())


class Interrupted(unittest.TestCase):
    """A closed terminal sends two signals, and Ctrl-C is easily pressed twice."""

    def test_every_later_signal_leaves_the_restoring_alone(self):
        for name in agent_vm.ENDINGS:
            self.addCleanup(signal.signal, name, signal.getsignal(name))
        for first in agent_vm.ENDINGS:
            with self.subTest(first=first):
                for name in agent_vm.ENDINGS:
                    signal.signal(name, agent_vm._stopped)
                with self.assertRaises(KeyboardInterrupt):
                    signal.raise_signal(first)
                for name in agent_vm.ENDINGS:
                    signal.raise_signal(name)


class References(unittest.TestCase):
    def test_all_move_or_none(self):
        at = Machines(self)
        head = git(at.mac, "rev-parse", "HEAD")
        repo = at.sync.repo
        ps.set_refs(repo, {"refs/x/a": head, "refs/x/gone": None})
        with self.assertRaises(ps.StateError):
            ps.set_refs(repo, {"refs/x/a": None, "refs/x/b": "12" * 20})
        self.assertEqual(ps.names_below(repo, "refs/x"), ["a"])


class PersonalSettings(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)

    def opened_with(self, name, value):
        with mock.patch.dict("os.environ", {name: str(value)}):
            return self.at.a_sync(self.at.guest)

    def test_a_system_file_inside_the_project_is_refused(self):
        inside = write(self.at.mac, "etc/gitconfig", "")
        with self.assertRaisesRegex(ps.StateError, "lies inside this project"):
            self.opened_with("GIT_CONFIG_SYSTEM", inside)

    def test_settings_that_depend_on_the_branch_are_refused(self):
        text = '[includeIf "onbranch:work"]\n\tpath = /nowhere/else\n'
        personal = write(self.at.root, "personal", text)
        with self.assertRaisesRegex(ps.StateError, "include another file"):
            self.opened_with("GIT_CONFIG_GLOBAL", personal)

    def test_line_endings_travel_as_they_lie_on_disk(self):
        personal = write(self.at.root, "personal", "[core]\n\tautocrlf = true\n")
        with mock.patch.dict("os.environ", GIT_CONFIG_GLOBAL=str(personal)):
            self.at.sync.before_session()
            (self.at.vm / "dos.txt").write_bytes(b"a\r\nb\r\n")
            self.assertTrue(self.at.sync.after_session())
            self.assertEqual((self.at.mac / "dos.txt").read_bytes(), b"a\r\nb\r\n")
            self.at.sync.undo()
        self.assertFalse((self.at.mac / "dos.txt").exists())


class Limits(unittest.TestCase):
    """A few packed bytes can name more than a Mac can hold or show."""

    def setUp(self):
        self.at = HostileMachines(self)

    def folder_of(self, *rows):
        return git(self.at.evil, "mktree", stdin="".join(rows).encode())

    def assert_refused(self, tree, *, committed=False):
        evil, head = self.at.evil, self.at.head
        if committed:
            head = git(evil, "commit-tree", tree, "-p", head, "-m", "big")
            tree = git(evil, "rev-parse", f"{self.at.head}^{{tree}}")
        text = ps._state_text(tree, head, "main")
        with self.assertRaisesRegex(ps.StateError, "larger than a sync carries"):
            self.at.fetch(forged_state(evil, [], message=text))
        self.at.assert_untouched()

    def test_folders_that_hold_nothing_count(self):
        tree = self.folder_of()
        for _ in range(40):
            tree = self.folder_of(
                f"040000 tree {tree}\ta\n", f"040000 tree {tree}\tb\n"
            )
        self.assert_refused(tree)

    def test_long_names_and_the_last_commit_count(self):
        content = blob(self.at.evil, "")
        rows = (f"100644 blob {content}\t{n:0>240}\n" for n in range(50))
        with mock.patch.object(ps, "MAX_NAME_BYTES", 10_000):
            self.assert_refused(self.folder_of(*rows), committed=True)

    def test_unpacked_bytes_count(self):
        content = blob(self.at.evil, "x" * 5000)
        rows = (f"100644 blob {content}\t{n}\n" for n in range(9))
        with mock.patch.object(ps, "MAX_STATE_BYTES", 40_000):
            self.assert_refused(self.folder_of(*rows))

    def test_a_long_subject_is_cut_and_cannot_pose_as_a_line_of_the_tool(self):
        tree = git(self.at.evil, "rev-parse", f"{self.at.head}^{{tree}}")
        subject = "ok" + " " * 70 + "NOT TAKEN OVER" + "x" * 5000
        head = git(self.at.evil, "commit-tree", tree, "-p", self.at.head, "-m", subject)
        text = ps._state_text(tree, head, "main")
        self.at.fetch(forged_state(self.at.evil, [], message=text))
        line = next(s for s in self.at.said if s.startswith("  commit"))
        self.assertIn("ok NOT TAKEN OVER", line)
        self.assertLess(len(line), 300)

    def test_a_project_too_large_to_come_back_is_not_sent(self):
        at = Machines(self)
        with (
            mock.patch.object(ps, "MAX_STATE_FILES", 1),
            self.assertRaisesRegex(ps.StateError, "larger than a sync carries"),
        ):
            at.sync.before_session()
        self.assertFalse(at.vm.exists())


class LargeFolders(unittest.TestCase):
    def test_each_folder_is_listed_once(self):
        at = Machines(self)
        for number in range(300):
            write(at.mac, f"many/{number}.txt")
        listed = mock.patch.object(
            pathlib.Path, "iterdir", autospec=True, side_effect=pathlib.Path.iterdir
        )
        disk = ps._Disk(at.mac)
        with listed as listings:
            found = [disk.mode(f"many/{number}.txt") for number in range(300)]
        self.assertNotIn(None, found)
        self.assertEqual(listings.call_count, 2)


class HiddenInCommits(unittest.TestCase):
    def test_files_that_act_by_themselves_are_all_named_and_can_be_read(self):
        at = Machines(self)
        at.sync.before_session()
        names = [f"a{n}.txt" for n in range(9)] + ["z/one.sh", "z/two.sh"]
        for name in names:
            write(at.vm, name, "text\n")
        commit(at.vm, "all")
        for name in names:
            (at.vm / name).unlink()
        self.assertTrue(at.sync.after_session())
        for name in ("z/one.sh", "z/two.sh"):
            self.assertIn(name, at.heard())
        command = at.heard().partition("git show ")[2].partition(":<file>")[0]
        self.assertEqual(git(at.mac, "show", f"{command}:z/one.sh"), "text")

    def test_the_parts_of_a_planted_repository_and_every_ending_count(self):
        for path in (
            "docs/HEAD",
            "docs/config",
            "Taskfile.yaml",
            ".lefthook.yml",
            "compose.override.yaml",
            "docker-compose.override.yml",
            ".mise.toml",
        ):
            with self.subTest(path=path):
                change = ps.Change(path, "000000", "100644", "0" * 40)
                self.assertTrue(sync.acts_by_itself(change))


class DeafGuest(LocalGuest):
    """A VM whose connection ends before the last message of a sync."""

    def __init__(self, guest):
        self.home = guest.home

    def ask(self, verb, folder, out):
        if verb.startswith("settle"):
            raise ps.StateError("the connection ended")
        super().ask(verb, folder, out)


class LostMessages(unittest.TestCase):
    def test_a_lost_confirmation_heals_at_the_next_contact(self):
        at = Machines(self)
        at.sync.before_session()
        write(at.vm, "notes.md")
        self.assertTrue(at.a_sync(DeafGuest(at.guest)).after_session())
        write(at.vm, ".gitignore", "*.secret\nbuild/\nnotes.md\n")
        self.assertTrue(at.sync.after_session())
        self.assertTrue((at.mac / "notes.md").exists())


if __name__ == "__main__":
    unittest.main()
