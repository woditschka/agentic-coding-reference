import contextlib
import os
import subprocess
import tarfile
import tempfile
import unittest
from unittest import mock

import project_state as ps
import project_sync as sync

from tests.marks import parallel_safe
from tests.support import (
    MACHINE,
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

A_HEADER_LINE_OF_ONE_WORD = b"encoding"
A_JSON_LIST = "[]"
DEEPLY_NESTED_JSON = "[" * 200_000


class SessionStart(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)

    def test_the_vm_gets_committed_changed_and_new_files(self):
        write(self.at.mac, "README.md", "changed\n")
        write(self.at.mac, "new/file.txt")
        self.at.sync.before_session()
        self.assertEqual(snapshot_of(self.at.vm), snapshot_of(self.at.mac))
        self.assertEqual(
            git(self.at.vm, "rev-parse", "HEAD"), git(self.at.mac, "rev-parse", "HEAD")
        )

    def test_an_ignored_file_stays_on_the_mac(self):
        write(self.at.mac, "token.secret", "password\n")
        self.at.sync.before_session()
        self.assertNotIn("token.secret", snapshot_of(self.at.vm))

    def test_what_the_person_staged_stays_staged(self):
        write(self.at.mac, "staged.txt")
        git(self.at.mac, "add", "staged.txt")
        write(self.at.mac, "loose.txt")
        before = git(self.at.mac, "status", "--porcelain")
        self.at.sync.before_session()
        self.assertEqual(git(self.at.mac, "status", "--porcelain"), before)

    def test_a_hook_of_the_project_does_not_run(self):
        hook = write(
            self.at.mac, ".hooks/reference-transaction", "#!/bin/sh\ntouch ran\n"
        )
        hook.chmod(0o755)
        git(self.at.mac, "config", "core.hooksPath", ".hooks")
        self.at.sync.before_session()
        self.assertFalse((self.at.mac / "ran").exists())

    def test_no_git_setting_or_hook_reaches_the_vm(self):
        git(self.at.mac, "config", "remote.origin.url", "https://token@example.com/x")
        write(self.at.mac, ".git/hooks/post-checkout", "#!/bin/sh\n")
        self.at.sync.before_session()
        self.assertNotIn("example.com", (self.at.vm / ".git/config").read_text())
        self.assertFalse((self.at.vm / ".git/hooks/post-checkout").exists())

    def test_a_project_without_a_commit_is_carried(self):
        fresh = self.at.root / "mac" / "fresh"
        fresh.mkdir()
        git(fresh, "init", "-q", "-b", "main")
        write(fresh, "idea.txt")
        self.at.mac = fresh
        first = self.at.a_sync(self.at.guest)
        first.before_session()
        copy = self.at.root / "home" / "work" / first.project.folder
        self.assertEqual(snapshot_of(copy), {"idea.txt": "content\n"})
        commit(copy, "the first one")
        self.assertTrue(first.after_session())
        self.assertEqual(git(fresh, "log", "--format=%s"), "the first one")

    def test_a_second_session_in_the_same_project_is_refused(self):
        with (
            sync.only_session(self.at.sync.project),
            self.assertRaisesRegex(ps.StateError, "another claude-vm session"),
            sync.only_session(self.at.sync.project),
        ):
            pass

    def test_two_folders_of_one_name_get_two_copies(self):
        other = sync.open_project(
            a_repository(self.at.root / "elsewhere" / "my project"), MACHINE
        )
        self.assertNotEqual(other.folder, self.at.sync.project.folder)

    def test_a_shallow_clone_is_refused_with_its_remedy(self):
        commit(self.at.mac, "x") if write(self.at.mac, "x") else None
        shallow = self.at.root / "mac" / "shallow"
        git(
            self.at.root,
            "clone",
            "-q",
            "--depth=1",
            f"file://{self.at.mac}",
            str(shallow),
        )
        self.at.mac = shallow
        with self.assertRaisesRegex(ps.StateError, "git fetch --unshallow"):
            self.at.a_sync(self.at.guest).before_session()

    def test_a_folder_with_a_content_filter_is_refused(self):
        write(self.at.mac, ".gitattributes", "*.bin filter=lfs\n")
        write(self.at.mac, "a.bin")
        commit(self.at.mac, "a large file")
        with self.assertRaisesRegex(ps.StateError, r"content filter.*a\.bin"):
            self.at.sync.before_session()

    def test_an_unfinished_merge_is_refused(self):
        write(
            self.at.mac, ".git/MERGE_HEAD", git(self.at.mac, "rev-parse", "HEAD") + "\n"
        )
        with self.assertRaisesRegex(ps.StateError, "MERGE_HEAD"):
            self.at.sync.before_session()

    def test_a_folder_outside_git_is_refused_with_its_remedy(self):
        bare = self.at.root / "plain"
        bare.mkdir()
        with self.assertRaisesRegex(ps.StateError, "git init"):
            sync.open_project(bare, MACHINE)


class SessionEnd(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        self.at.sync.before_session()

    def test_the_vms_commits_and_loose_files_arrive(self):
        write(self.at.vm, "done.txt")
        head = commit(self.at.vm, "work of the session")
        write(self.at.vm, "loose.txt")
        (self.at.vm / "README.md").unlink()
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual(git(self.at.mac, "rev-parse", "main"), head)
        self.assertEqual(snapshot_of(self.at.mac), snapshot_of(self.at.vm))
        self.assertEqual(
            git(self.at.mac, "status", "--porcelain"), "D README.md\n?? loose.txt"
        )
        self.assertIn("work of the session", self.at.heard())

    def test_a_branch_made_in_the_vm_is_checked_out(self):
        git(self.at.vm, "checkout", "-q", "-b", "feature/x")
        write(self.at.vm, "x.txt")
        commit(self.at.vm, "x")
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual(
            git(self.at.mac, "symbolic-ref", "HEAD"), "refs/heads/feature/x"
        )

    def test_nothing_is_reported_when_nothing_changed(self):
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual(self.at.said, ["Nothing changed in the VM."])

    def test_a_folder_changed_on_both_sides_stays_as_it_is(self):
        write(self.at.vm, "README.md", "from the VM\n")
        write(self.at.mac, "README.md", "from the Mac\n")
        self.assertFalse(self.at.sync.after_session())
        self.assertEqual((self.at.mac / "README.md").read_text(), "from the Mac\n")
        self.assertEqual(
            git(self.at.mac, "show", "claude-vm/main:README.md"), "from the VM"
        )
        self.assertIn("git merge --squash claude-vm/main", self.at.heard())

    def test_both_versions_meet_again_through_use_local(self):
        write(self.at.vm, "vm.txt")
        write(self.at.mac, "mac.txt")
        self.at.sync.after_session()
        with self.assertRaisesRegex(ps.StateError, "both changed"):
            self.at.sync.before_session()
        self.assertTrue((self.at.vm / "vm.txt").exists())
        self.at.sync.before_session(use_local=True)
        self.assertEqual(snapshot_of(self.at.vm), snapshot_of(self.at.mac))
        self.assertIn(
            "vm.txt", git(self.at.mac, "ls-tree", "--name-only", "claude-vm/main")
        )

    def test_rewritten_commits_are_kept_aside(self):
        git(self.at.vm, "commit", "-q", "--amend", "-m", "another history")
        self.assertFalse(self.at.sync.after_session())
        self.assertEqual(git(self.at.mac, "log", "--format=%s"), "first commit")
        self.assertIn("was rewritten", self.at.heard())

    def test_an_ignored_file_on_the_mac_is_never_replaced(self):
        write(self.at.mac, "token.secret", "password\n")
        write(self.at.vm, "token.secret", "planted\n")
        git(self.at.vm, "add", "-f", "token.secret")
        commit(self.at.vm, "track it")
        self.assertFalse(self.at.sync.after_session())
        self.assertEqual((self.at.mac / "token.secret").read_text(), "password\n")
        self.assertIn("token.secret", self.at.heard())

    def test_an_ignored_folder_is_never_replaced_by_a_file(self):
        write(self.at.mac, "build/output.bin", "hours of work\n")
        write(self.at.vm, "build", "planted\n")
        git(self.at.vm, "add", "-f", "build")
        commit(self.at.vm, "a file named like the folder")
        self.assertFalse(self.at.sync.after_session())
        self.assertEqual(
            (self.at.mac / "build/output.bin").read_text(), "hours of work\n"
        )

    def test_nothing_is_written_through_a_link_that_leaves_the_project(self):
        outside = self.at.root / "outside"
        outside.mkdir()
        (self.at.mac / "build").symlink_to(outside)
        write(self.at.mac, ".git/info/exclude", "build\n")
        write(self.at.vm, "build/planted.txt")
        git(self.at.vm, "add", "-f", "build/planted.txt")
        commit(self.at.vm, "write below the link")
        self.at.sync.after_session()
        self.assertEqual(list(outside.iterdir()), [])
        self.assertTrue((self.at.mac / "build").is_symlink())

    def test_files_that_act_by_themselves_are_listed_first(self):
        write(self.at.vm, "a.txt")
        write(self.at.vm, ".githooks/pre-push", "#!/bin/sh\n")
        (self.at.vm / "link").symlink_to("../../.ssh")
        commit(self.at.vm, "three files")
        self.at.sync.after_session()
        heard = self.at.heard()
        self.assertLess(heard.index(".githooks/pre-push"), heard.index("a.txt"))
        self.assertIn("link -> ../../.ssh (a link, which may leave the project)", heard)

    def test_a_hook_arriving_from_the_vm_does_not_run_during_the_sync(self):
        git(self.at.mac, "config", "core.hooksPath", ".githooks")
        for name in ("reference-transaction", "post-checkout", "post-index-change"):
            write(self.at.vm, f".githooks/{name}", "#!/bin/sh\ntouch ran\n").chmod(
                0o755
            )
        commit(self.at.vm, "hooks")
        self.assertTrue(self.at.sync.after_session())
        self.assertFalse((self.at.mac / "ran").exists())

    def test_a_filter_the_vm_selects_does_not_run(self):
        ran = self.at.root / "ran"
        git(self.at.mac, "config", "filter.lfs.smudge", f"touch '{ran}'; cat")
        git(self.at.mac, "config", "filter.lfs.required", "true")
        write(self.at.vm, ".gitattributes", "*.bin filter=lfs\n")
        write(self.at.vm, "a.bin")
        commit(self.at.vm, "select the filter")
        self.assertTrue(self.at.sync.after_session())
        self.assertFalse(ran.exists())
        self.assertEqual((self.at.mac / "a.bin").read_text(), "content\n")

    def test_undo_brings_the_folder_and_its_branch_back(self):
        before, head = snapshot_of(self.at.mac), git(self.at.mac, "rev-parse", "HEAD")
        write(self.at.vm, "done.txt")
        commit(self.at.vm, "work")
        self.at.sync.after_session()
        self.at.sync.undo()
        self.assertEqual(snapshot_of(self.at.mac), before)
        self.assertEqual(git(self.at.mac, "rev-parse", "HEAD"), head)
        self.assertIn(
            "done.txt", git(self.at.mac, "ls-tree", "--name-only", "claude-vm/main")
        )

    def test_undo_refuses_a_folder_changed_since(self):
        write(self.at.vm, "done.txt")
        self.at.sync.after_session()
        write(self.at.mac, "own.txt")
        with self.assertRaisesRegex(ps.StateError, "changed since"):
            self.at.sync.undo()
        self.assertTrue((self.at.mac / "own.txt").exists())

    def test_work_left_in_the_vm_is_taken_over_at_the_next_start(self):
        write(self.at.vm, "left.txt")
        self.at.sync.before_session()
        self.assertTrue((self.at.mac / "left.txt").exists())

    def test_a_branch_left_in_the_vm_is_named(self):
        git(self.at.vm, "checkout", "-q", "-b", "side")
        write(self.at.vm, "side.txt")
        commit(self.at.vm, "side")
        git(self.at.vm, "checkout", "-q", "main")
        self.at.sync.after_session()
        self.assertIn("stay in the VM: side", self.at.heard())

    def test_a_lost_connection_leaves_the_folder_and_fetch_repeats_it(self):
        write(self.at.vm, "done.txt")

        class Broken:
            def ask(self, _verb, _folder, out):
                out.write(sync.MARK + b'{"exists": tr')

        with self.assertRaises(ps.StateError):
            self.at.a_sync(Broken()).after_session()
        self.assertFalse((self.at.mac / "done.txt").exists())
        self.assertTrue(self.at.sync.after_session())
        self.assertTrue((self.at.mac / "done.txt").exists())

    def test_the_vm_keeps_work_the_mac_has_not_seen(self):
        known = ps.capture(ps.open_repository(self.at.vm)).commit
        write(self.at.vm, "late.txt")
        write(self.at.mac, "mac.txt")
        here = ps.capture(self.at.sync.repo)
        with self.assertRaisesRegex(ps.StateError, "changed in the meantime"):
            self.at.sync._send(here, sync.Copy(known))
        self.assertTrue((self.at.vm / "late.txt").exists())


class HostileVm(unittest.TestCase):
    """What a VM under someone else's control can answer."""

    def setUp(self):
        self.at = HostileMachines(self)

    def test_a_tree_that_writes_into_the_git_folder_is_refused(self):
        content = blob(self.at.evil, "#!/bin/sh\n")
        inner = git(
            self.at.evil,
            "mktree",
            stdin=f"100755 blob {content}\tpost-checkout\n".encode(),
        )
        names = (".git", ".GIT", ".Git", ".g\u200cit", "GIT~1", "..", ".")
        for name in names:
            with self.subTest(name=name):
                state = forged_state(
                    self.at.evil, [("40000", name, inner)], parent=self.at.head
                )
                try:
                    self.at.fetch(state)
                except ps.StateError:
                    pass
                self.at.assert_untouched()
                self.assertFalse((self.at.mac / ".git/post-checkout").exists())

    def test_a_path_that_leaves_the_folder_is_refused(self):
        content = blob(self.at.evil, "planted\n")
        for name in ("../planted", "/srv/planted", "a/../../planted"):
            with self.subTest(name=name):
                state = forged_state(
                    self.at.evil, [("100644", name, content)], parent=self.at.head
                )
                with self.assertRaises(ps.StateError):
                    self.at.fetch(state)
                self.at.assert_untouched()
        self.assertFalse((self.at.mac.parent / "planted").exists())

    def test_a_link_and_a_file_below_it_in_one_tree_are_refused(self):
        outside = self.at.root / "outside"
        outside.mkdir()
        link = blob(self.at.evil, str(outside))
        content = blob(self.at.evil, "planted\n")
        inner = git(
            self.at.evil, "mktree", stdin=f"100644 blob {content}\tp\n".encode()
        )
        state = forged_state(
            self.at.evil,
            [("120000", "a", link), ("40000", "a", inner)],
            parent=self.at.head,
        )
        with self.assertRaises(ps.StateError):
            self.at.fetch(state)
        self.assertEqual(list(outside.iterdir()), [])

    def test_two_names_the_mac_stores_as_one_file_are_kept_aside(self):
        first, second = blob(self.at.evil, "one\n"), blob(self.at.evil, "two\n")
        state = forged_state(
            self.at.evil,
            [("100644", "File", first), ("100644", "file", second)],
            parent=self.at.head,
        )
        self.at.fetch(state)
        self.at.assert_untouched()
        self.assertIn("cannot tell apart", self.at.heard())

    def test_a_commit_that_is_no_state_is_refused(self):
        with self.assertRaisesRegex(ps.StateError, "not a state"):
            self.at.fetch(git(self.at.evil, "rev-parse", "HEAD"))
        self.at.assert_untouched()

    def test_a_state_naming_an_invalid_branch_is_refused(self):
        tree = git(self.at.evil, "rev-parse", "HEAD^{tree}")
        for branch in ("../../hooks/x", "a b", "\x1b[2Jmain", "x.lock"):
            with self.subTest(branch=branch):
                state = forged_state(
                    self.at.evil, [], message=ps._state_text(tree, self.at.head, branch)
                )
                with self.assertRaises(ps.StateError):
                    self.at.fetch(state)
                self.at.assert_untouched()

    def test_a_branch_named_like_an_option_is_kept_under_a_plain_name(self):
        tree = git(self.at.evil, "rev-parse", "HEAD^{tree}")
        text = ps._state_text(tree, self.at.head, "--output=x")
        self.at.fetch(forged_state(self.at.evil, [], message=text))
        self.at.assert_untouched()
        self.assertIn("kept in claude-vm/output-x.", self.at.heard())

    def test_a_state_with_a_header_line_of_one_word_is_refused(self):
        tree = git(self.at.evil, "rev-parse", "HEAD^{tree}")
        text = ps._state_text(tree, self.at.head, "main")
        text = text.replace(b"\n\n", b"\n" + A_HEADER_LINE_OF_ONE_WORD + b"\n\n", 1)
        with self.assertRaisesRegex(ps.StateError, "not a state this tool recorded"):
            self.at.fetch(forged_state(self.at.evil, [], message=text))
        self.at.assert_untouched()

    def test_data_that_lacks_an_object_is_refused(self):
        missing = "ab" * 20
        state = forged_state(
            self.at.evil, [("100644", "ghost", missing)], parent=self.at.head
        )
        tree = git(self.at.evil, "rev-parse", f"{state}^{{tree}}")
        with self.assertRaisesRegex(ps.StateError, "incomplete|refused"):
            self.at.fetch(state, only=(state, tree))
        self.at.assert_untouched()

    def test_an_answer_of_the_wrong_shape_is_refused(self):
        for value in ("--upload-pack=x", "HEAD", 7, ["a"], "a" * 39, "A" * 40):
            with self.subTest(value=value), self.assertRaises(ps.StateError):
                self.at.fetch(value)

    def test_endless_output_before_the_answer_is_refused(self):
        state = git(self.at.evil, "rev-parse", "HEAD")
        with self.assertRaisesRegex(ps.StateError, "no usable answer"):
            self.at.fetch(state, noise=b"line\n" * (sync.MAX_NOISE_LINES + 1))

    def test_control_characters_never_reach_the_terminal(self):
        name = "\x1b]0;owned\x07.sh"
        content = blob(self.at.evil, "x\n")
        state = forged_state(
            self.at.evil, [("100644", name, content)], parent=self.at.head
        )
        self.at.fetch(state, other_branches=["\x1b[31mred"])
        self.assertTrue(self.at.said)
        self.assertTrue(all(ps.printable(line) == line for line in self.at.said))

    def test_a_pack_above_the_limit_is_refused(self):
        write(self.at.evil, "noise", os.urandom(4096).hex())
        head = commit(self.at.evil, "noise")
        for limit, refused in ((1 << 20, False), (512, True)):
            with self.subTest(limit=limit), tempfile.TemporaryFile() as pack:
                ps.write_pack(ps.open_repository(self.at.evil), head, None, pack)
                pack.seek(0)
                expected = self.assertRaisesRegex(ps.StateError, "refused")
                with expected if refused else contextlib.nullcontext():
                    ps.read_pack(self.at.sync.repo, pack, head, untrusted_limit=limit)

    def test_one_object_that_unpacks_to_too_much_memory_is_refused(self):
        tree = git(
            self.at.evil,
            "hash-object",
            "-t",
            "tree",
            "-w",
            "--literally",
            "--stdin",
            stdin=bytes(8 << 20),
        )
        text = ps._state_text(tree, self.at.head, "main")
        state = forged_state(self.at.evil, [], message=text)
        with (
            mock.patch.object(ps, "ALLOCATION_LIMIT", "4m"),
            self.assertRaisesRegex(ps.StateError, "over limit"),
        ):
            self.at.fetch(state, only=(state, tree))

    def test_a_few_bytes_that_unpack_to_too_much_are_refused(self):
        content = blob(self.at.evil, "x\n")
        tree = git(self.at.evil, "mktree", stdin=f"100644 blob {content}\tf\n".encode())
        for _ in range(8):
            rows = "".join(f"040000 tree {tree}\t{n}\n" for n in range(20))
            tree = git(self.at.evil, "mktree", stdin=rows.encode())
        text = ps._state_text(tree, self.at.head, "main")
        with self.assertRaisesRegex(ps.StateError, "larger than a sync"):
            self.at.fetch(forged_state(self.at.evil, [], message=text))
        self.at.assert_untouched()


class SettingsInTheVm(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        self.settings = self.at.guest.home / ".claude" / "settings.json"
        self.settings.parent.mkdir()

    def chosen_settings(self):
        """Pack the settings the person chose, as the Mac sends them."""
        chosen = self.at.root / "claude-vm-settings.json"
        chosen.write_text("{}")
        packed = self.at.root / "settings.tar"
        with tarfile.open(packed, "w") as archive:
            archive.add(chosen, arcname=chosen.name)
        return packed

    def test_settings_that_are_no_json_object_are_refused_by_name(self):
        self.settings.write_text(A_JSON_LIST)
        with (
            self.chosen_settings().open("rb") as source,
            self.assertRaisesRegex(ps.StateError, "holds no JSON object"),
        ):
            self.at.guest.run(["take-settings"], source, subprocess.DEVNULL)
        self.assertEqual(self.settings.read_text(), A_JSON_LIST)

    def test_deeply_nested_json_settings_are_refused_by_name(self):
        self.settings.write_text(DEEPLY_NESTED_JSON)
        with (
            self.chosen_settings().open("rb") as source,
            self.assertRaisesRegex(ps.StateError, "is no valid JSON"),
        ):
            self.at.guest.run(["take-settings"], source, subprocess.DEVNULL)


class SelfActingFiles(unittest.TestCase):
    def test_hooks_builds_agents_and_scripts_count(self):
        for path in (
            ".githooks/pre-push",
            ".github/workflows/x.yml",
            "sub/.claude/settings.json",
            "build.gradle",
            "Makefile",
            "web/package.json",
            "run.SH",
            ".gitattributes",
        ):
            with self.subTest(path=path):
                self.assertTrue(sync.acts_by_itself(ps.Change(path, "0", "100644", "")))

    def test_an_executable_and_a_link_count_under_any_name(self):
        for mode in (ps.MODE_EXECUTABLE, ps.MODE_SYMLINK):
            with self.subTest(mode=mode):
                self.assertTrue(sync.acts_by_itself(ps.Change("a.txt", "0", mode, "")))

    def test_plain_text_and_a_deleted_script_do_not(self):
        self.assertFalse(sync.acts_by_itself(ps.Change("a.txt", "0", "100644", "")))
        self.assertFalse(sync.acts_by_itself(ps.Change("a.sh", "100755", "000000", "")))
